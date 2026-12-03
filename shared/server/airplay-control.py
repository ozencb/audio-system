#!/usr/bin/env python3
"""snapserver stream control script for the Multiroom (AirPlay) pipe stream.

snapserver starts it (controlscript= in snapserver.conf) and talks JSON-RPC over stdin/stdout.
Stream.Control next / previous / playPause / play / pause / stop (from the speaker's track keys
or Snapweb) become shairport-sync D-Bus RemoteControl calls, which reach the sender over DACP.
Works only while the sending app accepts AirPlay remote control (Apple Music, Mac, iPhone).
"""
import json
import subprocess
import sys

METHODS = {"next": "Next", "previous": "Previous", "playPause": "PlayPause",
           "play": "Play", "pause": "Pause", "stop": "Stop"}
PROPERTIES = {"canControl": True, "canGoNext": True, "canGoPrevious": True,
              "canPlay": True, "canPause": True, "canSeek": False}


def send(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def remote(method):
    r = subprocess.run(["busctl", "--system", "call", "org.gnome.ShairportSync", "/org/gnome/ShairportSync",
                        "org.gnome.ShairportSync.RemoteControl", method],
                       capture_output=True, text=True, timeout=5)
    return r.returncode == 0, r.stderr.strip()


def handle(req):
    rid, method = req.get("id"), req.get("method", "")
    if method == "Plugin.Stream.Player.GetProperties":
        return send({"jsonrpc": "2.0", "id": rid, "result": PROPERTIES})
    if method == "Plugin.Stream.Player.Control":
        command = req.get("params", {}).get("command")
        if command not in METHODS:
            return send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"unsupported command {command}"}})
        ok, err = remote(METHODS[command])
        print(f"airplay-control: {command} -> {'ok' if ok else err}", file=sys.stderr, flush=True)
        if ok:
            return send({"jsonrpc": "2.0", "id": rid, "result": "ok"})
        return send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": err or "AirPlay remote control failed"}})
    if rid is not None:
        send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}})


send({"jsonrpc": "2.0", "method": "Plugin.Stream.Ready"})
for line in sys.stdin:
    try:
        handle(json.loads(line))
    except Exception as e:  # keep running: snapserver would otherwise lose control of the stream
        print(f"airplay-control: {e}", file=sys.stderr, flush=True)
