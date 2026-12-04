# ESP32 Multi-Room Audio

Whole-house audio that follows you around: every room plays the same AirPlay stream, in sync. Cheap DIY
ESP32 speakers in 3D-printed enclosures (a box and a Ø200 drum with 360° sound), plus a "smart wedge"
that turns a pair of Yamaha HS3 studio monitors into another room — with a 3-channel passive mixer built in.

| Speaker | Drum speaker | HS3 mixer wedge |
|---|---|---|
| ![Speaker](speaker/images/speaker.png) | ![Drum speaker](speaker-drum/images/speaker-drum.png) | ![HS3 mixer wedge](hs3-mixer/images/hs3-mixer.png) |

> [!NOTE]
> This project was built mostly with AI assistance: firmware, server scripts, CAD and documentation. Each
> part was built and tested on real hardware, but expect rough edges, and check measurements and wiring
> before you rely on them.

## How it works

```
iPhone / Mac ──AirPlay 2──┐
Windows ─TuneBlade (AP1)──┴─► shairport-sync ─► snapfifo-relay ─► snapserver ──WiFi──► ESP32-S3 snapclient (each room)
                              (Linux server / LXC)                    │
                                                                      └─ Snapweb: per-room volume, mute, latency
```

- **Input:** anything that can AirPlay — Apple Music, YouTube, system audio on a Mac. Windows via
  [TuneBlade](https://www.tuneblade.com/).
- **Server:** [shairport-sync](https://github.com/mikebrady/shairport-sync) receives AirPlay and writes
  raw PCM to a pipe; [Snapcast](https://github.com/badaix/snapcast) distributes it to all rooms with
  clock sync and drift correction.
- **Nodes:** ESP32-S3 + PCM5102A DAC running
  [CarlosDerSeher/snapclient](https://github.com/CarlosDerSeher/snapclient) with a few patches and
  custom components (status LED, motorized volume knob, EC11 encoder knob, track keys).
- **Lip-sync:** shairport-sync's latency offset cancels the Snapcast buffer, so AirPlay video
  (YouTube on iPhone/Mac) stays in sync with audio. Play/pause lag is ~2 s (inherent to AirPlay 2).
- **Volume:** master on the sender, per-room in Snapweb, plus a knob on each speaker that follows the app.

Nodes are independent: unplug, mute or power on any of them at any time; a late joiner syncs on its own.

## Repository layout

| Path | What |
|---|---|
| [`speaker/`](speaker/) | Mono DIY speaker: BOM, wiring guide, Fusion model, print files |
| [`speaker-drum/`](speaker-drum/) | Ø200 drum speaker, driver firing down onto a cone for 360° sound, EC11 knob on top: BOM, soldering guide, Fusion model + generator scripts, print files |
| [`hs3-mixer/`](hs3-mixer/) | Stand for Yamaha HS3 with a wireless node + passive mixer: BOM, wiring guides, Fusion model, print files |
| [`shared/firmware/`](shared/firmware/) | ESP-IDF build for both node types (snapclient + patches + components) |
| [`shared/server/`](shared/server/) | shairport-sync + snapserver setup for a Debian box/LXC |
| [`shared/cad/`](shared/cad/) | Fusion script: save a design to the cloud and export its `.f3d` + `.3mf` files |
| [`shared/latency-tools/`](shared/latency-tools/) | macOS scripts to measure lip-sync and end-to-end latency |
| [`index.html`](index.html) | Landing page linking the interactive wiring guides (open locally or via GitHub Pages) |

## Getting started

1. **Server** — on a Debian 13 machine/container on the same LAN as your phones:
   `shared/server/setup.sh`, then `shared/server/verify.sh` until all PASS. See [server README](shared/server/README.md).
2. **Firmware** — install ESP-IDF 5.5, then `shared/firmware/build.sh speaker flash` (or `speaker-drum`, `hs3`).
   Set WiFi via Improv ([web.esphome.io](https://web.esphome.io)). See [firmware README](shared/firmware/README.md).
3. **Hardware** — build a [speaker](speaker/), a [drum speaker](speaker-drum/) or the [HS3 mixer wedge](hs3-mixer/).
4. Cast to the AirPlay receiver **Multiroom**. Open Snapweb at `http://<server>:1780` for per-room volume and latency.

## Design choices

- **Snapcast + ESP32 snapclient** over Squeezelite-ESP32/Lyrion (AirPlay there is a fragile plugin) and
  over Pi Zero + Linux snapclient (sturdier but pricier; still a fallback for the HS3 node).
- **No mains voltage inside printed boxes**: speakers run from a 24 V wall adapter, the mixer from USB.
- **No custom sync protocol, no custom app**: Snapcast does sync; Snapweb / Snapdroid are the UI.
- **Non-goals:** different music per room, stereo per speaker, hi-fi, battery, Bluetooth, multi-user source arbitration.

## Known limitations

- The server is a single point of failure.
- Track keys only work when the sending app accepts AirPlay remote control (DACP) — not TuneBlade/Windows.
- No lip-sync guarantee on Windows.
- A node with weak WiFi (RSSI below ~−75 dBm) causes resync storms and can drag other nodes down by eating
  airtime. Firmware recovers automatically, but fix the signal first.

## License

[GPL-3.0](LICENSE) — the firmware builds on [snapclient](https://github.com/CarlosDerSeher/snapclient), which is GPL-3.0.
