# Firmware

One ESP-IDF build for both node types, on top of
[CarlosDerSeher/snapclient](https://github.com/CarlosDerSeher/snapclient) (pinned in `SNAPCLIENT_REF`).

| Variant | Hostname / Snapcast name | Extras |
|---|---|---|
| `speaker` | `snap-speaker` | motorized knob, track keys |
| `speaker-drum` | `snap-speaker` | drum case: EC11 knob = volume + the only key |
| `hs3` | `snap-hs3` | — |

## Build

Requirements: ESP-IDF v5.5.x (`~/esp/esp-idf` or `$IDF_PATH`; its venv needs Python ≤ 3.12), git, curl.

```bash
./build.sh speaker              # build only (also speaker-drum, hs3)
./build.sh speaker flash [PORT] # flash over USB + serial monitor
./build.sh speaker ota [HOST]   # flash over WiFi (HOST defaults to the IP snapserver reports for snap-speaker)
```

`build.sh` clones snapclient into `snapclient/` (gitignored), checks out the pinned ref, applies `patches/*.patch`
and builds into `build/<variant>/`. Config layers, later wins:

1. snapclient `sdkconfig.defaults` + `sdkconfig.defaults.esp32s3`
2. `config/sdkconfig.common` — board, PCM5102A, I2S pins, Improv, soft volume, full TX power
3. `config/sdkconfig.<variant>` — name, enabled components, pins
4. `config/sdkconfig.wifi` (optional, gitignored) — copy from `sdkconfig.wifi.example` to bake in WiFi
   credentials instead of using Improv

**WiFi setup (Improv):** after the first USB flash, open [web.esphome.io](https://web.esphome.io), connect and enter WiFi.
The node finds snapserver via mDNS.

**OTA:** the node runs an update server on TCP 8032; it accepts one upload per boot. Don't port-scan it.

## Components

| Component | What |
|---|---|
| `status_led` | RGB status LED (LEDC PWM, active-low), audio-level + WiFi health log, resync-storm recovery |
| `motor_knob` | Motorized pot as bidirectional volume: turning it sets the client volume over JSON-RPC; app changes drive the motor. Self-calibrates the log-taper curve at first boot. Works as a plain pot with `CONFIG_MOTOR_KNOB_HAS_MOTOR=n` |
| `track_keys` | Debounced Prev / Play-Pause / Next → JSON-RPC `Stream.Control` on the client's stream (hold to repeat). `CONFIG_TRACK_KEYS_SINGLE`: one key, 1 / 2 / 3 presses = play-pause / next / previous |
| `encoder_knob` | EC11 volume encoder (PCNT, A/B on GPIO 38/39): turning sets the client volume over JSON-RPC; app changes become the base for the next turn. counts per 1 % = `CONFIG_ENCODER_KNOB_COUNTS_PER_PCT` (drum knob: 2 → 1 detent = 2 %) |

Pure logic (`*_logic.c`) is host-tested:

```bash
make -C components/status_led/test_host test
make -C components/motor_knob/test_host test
make -C components/track_keys/test_host test
make -C components/encoder_knob/test_host test
```

### Status LED

| State | Colour / pattern |
|---|---|
| Booting / connecting WiFi | blue, slow breathe |
| No WiFi | red, 2 Hz blink |
| WiFi OK, no snapserver | amber, 1 Hz blink |
| Playing | white, solid (dim) |
| Stream idle / paused | white, slow breathe |
| Muted | red, solid (dim) |
| Volume change / key press | short white flash |
| Knob motor moving | cyan |
| OTA update | purple, fast breathe |
| Fault (e.g. knob calibration) | magenta, fast blink |

The white tint differs per LED: balance it by eye with `LED_WHITE_R/G/B` in `components/status_led/include/led_logic.h`.

## Patches to snapclient

| Patch | Why |
|---|---|
| `0001-status-led-hooks` | Report WiFi / server / playback / OTA state to `status_led` |
| `0002-wifi-no-powersave` | WiFi modem sleep off and HT20 — fixes dropouts at short buffers |
| `0003-ota-task-stack` | Bigger OTA task stack (stock one overflowed on the first write) |
| `0004-audio-level-log` | Log decoded audio level every 10 s |
| `0005-i2s-output-level` | Log the level written to I2S, to tell DAC faults from player faults |
| `0007-ota-recv-timeout` | 15 s receive timeout so a stalled connection can't hang the OTA server |
| `0008-prime-i2s-every-start` | Prime the I2S DMA with silence on every player start (no static burst) |
| `0009-track-keys-knob-hooks` | Start `motor_knob` / `encoder_knob` / `track_keys` |
| `0010-resync-storm-recovery` | Sustained resync storm → reconnect WiFi, then reboot if it repeats |
| `0011-mute-until-initial-sync` | Keep the DAC muted (XSMT) until initial sync, then `CONFIG_SNAPCLIENT_UNMUTE_DELAY_MS` longer (non-blocking timer; default 2 ms, hs3 1000 ms): hs3's DAC played a loud static burst when unmuted right after the I2S clocks restart (first sound after boot or idle) |

## Debugging

Logs are broadcast over UDP and collected on the server (`journalctl -u esp-log-collector`), so they survive a
power cycle. Every 10 s while audio flows a node logs `audio level: in X, out Y (vol V), resyncs N, rssi …`:

- out = music but silence → DAC / wiring
- in = music, out = silence → player on the ESP32
- in = silence → sender / server
