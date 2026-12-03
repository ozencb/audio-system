#!/usr/bin/env python3
# shairport-sync -> /tmp/shairport-out -> this relay -> /tmp/snapfifo -> snapserver
#
# Real audio is forwarded untouched. When it stops (pause, between notification sounds), silence keeps
# flowing, so snapclients never restart their player -- a restart dropped the start of every sound that
# began from silence. Also holds both fifos open, so snapserver never reads EOF (see shared/server/README.md, "Pipe EOF trap").
#
# Fixed latency: snapserver reads the pipe on a strict real-time schedule and resyncs every client when a
# read comes up late, so the pipe needs a backlog as a cushion. That backlog used to drift between 0 and
# 371 ms (a full 64 kB pipe) depending on how many pauses had topped it up, which made Multiroom's lip-sync
# wander. Now the pipe is PIPE_BYTES small and kept full while idle, so real audio always enters behind
# exactly one full pipe; shairport's latency offset cancels it (see shared/server/README.md).
import fcntl
import os
import select
import time

IN = os.environ.get("RELAY_IN", "/tmp/shairport-out")
OUT = os.environ.get("RELAY_OUT", "/tmp/snapfifo")
FRAME = 4  # bytes per S16_LE stereo frame; only whole frames are forwarded, so silence never splits one
PIPE_BYTES = int(os.environ.get("RELAY_PIPE_BYTES", "16384"))  # 16 kB = 93 ms cushion at 44.1 kHz
GAP_S = 0.05  # start silence after this much quiet; must stay below snapserver's 120 ms idle timeout
KEEPALIVE_S = float(os.environ.get("KEEPALIVE_S", "1800"))  # stop the silence after this long without real audio
SILENCE = bytes(1024)  # < PIPE_BUF: a non-blocking write is all-or-nothing, never a partial frame
STAMP = os.environ.get("RELAY_STAMP", "/tmp/snapfifo-relay.last-real")  # mtime = last real audio (airplay-watchdog)
F_SETPIPE_SZ = getattr(fcntl, "F_SETPIPE_SZ", 1031)


def fifo(path):
    if not os.path.exists(path):
        os.mkfifo(path)
    os.chmod(path, 0o666)


def write_all(fd, data):
    view = memoryview(data)
    while view:
        try:
            view = view[os.write(fd, view):]
        except BlockingIOError:
            select.select([], [fd], [], 1.0)


def top_up(fd):
    try:
        while True:
            os.write(fd, SILENCE)
    except BlockingIOError:
        pass


fifo(IN)
fifo(OUT)
rin = os.open(IN, os.O_RDONLY | os.O_NONBLOCK)
keep_in_writer = os.open(IN, os.O_WRONLY | os.O_NONBLOCK)  # a shairport restart then isn't EOF for us
out = os.open(OUT, os.O_RDWR | os.O_NONBLOCK)  # RDWR never blocks on open and keeps a writer on snapserver's fifo


def shrink_pipe():
    """True once the pipe is PIPE_BYTES. Linux refuses (EBUSY) while it holds more than that, so retry
    until snapserver has drained the old backlog."""
    try:
        fcntl.fcntl(out, F_SETPIPE_SZ, PIPE_BYTES)
        print(f"snapfifo pipe set to {PIPE_BYTES} bytes", flush=True)
        return True
    except OSError as e:
        if e.errno == 16:  # EBUSY
            return False
        print(f"cannot resize snapfifo ({e}); keeping the default size", flush=True)
        return True


pipe_sized = shrink_pipe()

last_real = time.monotonic() - KEEPALIVE_S  # start quiet: no silence until real audio has played once
last_stamp = 0.0
pending = b""
while True:
    ready, _, _ = select.select([rin], [], [], 0.01)
    now = time.monotonic()
    if not pipe_sized:
        pipe_sized = shrink_pipe()
        if not pipe_sized:
            continue  # don't write until it's small, or the old backlog would stay
    if ready:
        try:
            data = os.read(rin, 65536)
        except BlockingIOError:
            data = b""
        if data:
            pending += data
            whole = len(pending) // FRAME * FRAME
            write_all(out, pending[:whole])
            pending = pending[whole:]
            if now - last_stamp > 1:  # touch at most once a second
                open(STAMP, "w").close()
                last_stamp = now
            last_real = now
            continue
    if GAP_S <= now - last_real < KEEPALIVE_S:
        if pending:  # audio stopped mid-frame: finish that frame with zeros before any silence
            write_all(out, pending + bytes(FRAME - len(pending)))
            pending = b""
        top_up(out)  # keep the pipe full: constant backlog, and snapserver never waits
