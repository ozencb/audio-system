# Server

AirPlay receiver + Snapcast server for a small Debian 13 machine or container (1 vCPU, 512 MB RAM, 4 GB disk is
plenty). It must be on the same L2 network as the phones (bridged, no NAT) with a fixed IP; UDP 319/320 reachable
(AirPlay 2 timing via nqptp).

```bash
sudo ./setup.sh    # installs packages, builds shairport-sync (AirPlay 2) + nqptp, installs configs and services
sudo ./verify.sh   # all PASS = ready
```

Then cast to **Multiroom** and open Snapweb at `http://<server>:1780`. To use another AirPlay name, change it in
both `shairport-sync.conf` (`name`) and `snapserver.conf` (`name=`) — they must match.

## Pipeline

```
shairport-sync ─► /tmp/shairport-out ─► snapfifo-relay ─► /tmp/snapfifo ─► snapserver (flac, buffer 800 ms)
```

| File | What |
|---|---|
| `shairport-sync.conf` | AirPlay 2 receiver, pipe backend, 44.1 kHz S16, soxr, 40 dB volume range |
| `snapserver.conf` | Pipe source, 800 ms buffer, Snapweb on :1780, JSON-RPC on :1705 |
| `snapfifo-relay.py/.service` | Forwards audio; fills pauses with real-time silence so clients never restart their player (a restart cut the first ~0.5 s of every sound) |
| `snapfifo-holder.service` | Keeps the write end of `/tmp/snapfifo` open forever (see below) |
| `airplay-control.py` | snapserver `controlscript`: track keys / Snapweb play, pause, next, previous → shairport-sync D-Bus → sender (DACP) |
| `airplay-watchdog.sh/.service` | Restarts nqptp + shairport-sync when a session starts but no audio arrives in 15 s (iPhone "NQPTP clock information is not valid" hang) |
| `esp-log-collector.py/.service` | Collects ESP32 node logs into journald |
| `setup.sh` / `verify.sh` | Idempotent install / health check |

## Lip-sync

AirPlay 2 senders delay video to match the receiver's advertised latency. Snapcast adds its buffer on top, so
shairport-sync's `audio_backend_latency_offset_in_seconds` cancels it:

```
offset = −(snapserver buffer + ~70 ms relay pipe cushion)   → −0.87 s at buffer 800 ms
```

**Change buffer and offset together.** `verify.sh` checks they match. Measure with
[`../latency-tools`](../latency-tools/) and trim by the measured gap. A bigger buffer is more robust on weak WiFi;
800 ms was needed once one node sat at −80 dBm.

Measured end to end (Mac system audio → speaker): ~2.3 s; iPhone music ~1 s — both mostly Apple's own AirPlay 2
buffering. Play/pause lag ~2 s.

## Gotchas

- **Pipe EOF trap:** snapserver 0.31 stops reading a pipe for good after one EOF — i.e. whenever shairport-sync
  restarts. `snapfifo-holder` (running as `_snapserver`; `fs.protected_fifos` blocks root) keeps a writer open.
- On a Proxmox bridge, turn off multicast snooping on the bridge if AirPlay discovery is flaky.
- Windows: TuneBlade (classic AirPlay) works; track keys don't.
