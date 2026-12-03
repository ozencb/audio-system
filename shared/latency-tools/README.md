# Latency / lip-sync measurement (macOS, Mac microphone)

Use these to set the server's lip-sync offset (see [server README](../server/README.md)) and each node's per-client latency in Snapweb.
Needs microphone permission and permission to control Music for the app running these.

- **Lip-sync** — `./run_mute.sh`, then `python3 sync.py sync_mute.wav`.
  Music plays clicks to this Mac (`$MAC`, default: its computer name) and `Multiroom` in AirPlay 2 sync; Multiroom is muted halfway. Per click it prints
  two arrivals: first = Mac, second = Multiroom (the one that disappears after the mute). Target: gap < ~10 ms.
  Trim `audio_backend_latency_offset_in_seconds` in `/etc/shairport-sync.conf` by the gap, re-run.
- **End-to-end latency and clipping** — `swift latency.swift beep.wav run 0 6 3`, then `python3 analyse.py run`.
  Plays 300 ms beeps via `afplay` to the Mac's default output and records the mic on one clock: delay per beep and
  how much of each beep was heard (clipped starts = player restarts). Make `beep.wav` with any tone generator.
- `swift setout.swift "<device>"` — set the Mac's default output device by name.
- `swift airplay-list.swift [name]` — list/select AirPlay receivers; the AirPlay device only exists while one is
  selected (System Settings > Sound), so it can't switch to Multiroom from nothing.
