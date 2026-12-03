# Speaker node

Mono DIY speaker: 4″ full-range driver in a sealed 3D-printed box, class-D amp, ESP32-S3 snapclient.
Motorized volume knob that follows the app, cassette-style track keys, RGB status LED. One cord (24 V adapter).

![Speaker](images/speaker.png)

## Files

| Path | What |
|---|---|
| `cad/speaker.f3d` | Fusion 360 model (parametric history; `REF_*` bodies are reference models of the bought parts) |
| `print/*.3mf` | One file per printed part, in model orientation — rotate in the slicer (see [Printing](#printing)) |
| [`wiring.html`](wiring.html) | Step-by-step soldering / wiring guide with checks after each step (open in a browser) |
| Firmware | [`../shared/firmware`](../shared/firmware/) — `./build.sh speaker` |

## Electronics

**Signal:** ESP32-S3 → I2S → PCM5102A → L+R passive sum (2× 10 kΩ) → TPA3116 mono amp → driver.

**Power:** 24 V 2 A adapter → 5.5×2.5 mm panel jack (centre +) → toggle switch (+ only) → amp VCC and
MP1584 buck (5.0 V) → ESP32 5V pin + DAC VIN. Star ground at the buck output. Optional 2 A inline fuse.

### Pin map (YD-ESP32-S3 / DevKitC-1 N16R8)

Avoid GPIO 26–32 (flash), 35–37 (octal PSRAM), 19/20 (USB), 0/45/46 (strapping), 43/44 (UART0).

| Signal | GPIO |
|---|---|
| I2S BCK → PCM5102A BCK | 4 |
| I2S WS → PCM5102A LRCK | 5 |
| I2S DOUT → PCM5102A DIN | 3 |
| I2S MCLK → PCM5102A SCK | 17 |
| PCM5102A XSMT (soft mute, firmware-driven) | 13 |
| Motor pot IN1 / IN2 → DRV8833 AIN1 / AIN2 | 38 / 39 |
| DRV8833 STBY | not wired (module pull-up keeps it awake) |
| Pot wiper (one gang, 3.3 V ↔ GND) → ADC, 100 nF to GND | 1 |
| Keys Prev / Play-Pause / Next (MX switch to GND, internal pull-up) | 42 / 41 / 40 |
| RGB LED cathodes R / G / B (common anode → 3.3 V, via 330 / 100 / 100 Ω) | 7 / 10 / 11 |

### PCM5102A (purple board) straps

- **SCK ← GPIO17** (real MCLK). With SCK→GND the DAC derives its clock from BCK and can lose lock → silent mid-song.
- **XSMT ← GPIO13, jumper H3L left open.** Never bridge H3L while XSMT is on a GPIO.
- FMT, FLT, DEMP → GND. Check H1L/H2L/H4L are actually bridged: a floating FMT gives static + faint music.

### Notes

- YD-ESP32-S3: leave the **IN-OUT** pads **open** — the buck feeds 5V in; bridged, it back-feeds the USB port.
- Amp gain pot: set to max-clean once and leave it; volume is digital.
- Motor pot: one gang used only as a position sensor. 100 nF across the motor terminals, twist the motor
  wires and route them away from the DAC/I2S lines.
- Keep the MCLK/XSMT wires away from the ESP32's PCB antenna (end opposite the USB ports).
- Adapter: measure no-load voltage before first connect (TPA3116 max 26 V). If it hums at volume 0, add a
  10 µH + 470 µF LC filter on the 24 V line.

## Enclosure

200 W × 200 H × 131 D mm. Matte black body, signal-red knob and play key, flush dot-grid grille, grip recess in the top.

- **Acoustic chamber** (top): sealed, ≈ 2.77 L net — close to the driver's recommended 2.81 L sealed
  (Qtc ≈ 1.08, F3 ≈ 130 Hz). Polyester fill; firmware EQ can tame the small bump.
- **Control bay** (bottom, 40 mm): electronics hang under a mount plate from the bay ceiling, parts facing
  down. Remove the bottom cover → every board faces you. Power switch and DC jack hang from the plate, so the
  rear panel comes off with no wires attached.
- **Driver:** front-mounted in an Ø141 pocket, sealed by its own foam ring, M4 into heat-set inserts.
  Use **button-head** M4 screws — socket heads don't fit under the grille.
- **Grille:** Ø140 × 2 mm disc, flush, 4 press-fit pegs, hex hole grid.
- **Knob:** Ø24 red puck on the motorized pot's D-shaft, follows app volume.
- **Track keys:** 3 printed levers on a 3 mm steel pin, each pressing an MX switch. Paint the inset symbols white.
- **Status LED:** 5 mm RGB LED pushed into a Ø5.1 hole from inside.

### Printing

Printed on a Bambu Lab A1 (256³ mm). Body in black CF-PLA or PETG (4 walls, 25 % gyroid), accents in red.
PLA softens at ~55 °C: keep ~5 mm of air around the amp heatsink and the speaker out of direct sun.

| File | Qty | Colour | Orientation |
|---|---|---|---|
| `body.3mf` | 1 | black | front face down, no supports |
| `rear_panel.3mf` | 1 | black | flat |
| `cover.3mf` | 1 | black | flat |
| `mount_plate.3mf` | 1 | black | flat (boards side up) |
| `grille.3mf` | 1 | black / any | flat, back face down |
| `esp32_strap.3mf` | 1 | black | flat |
| `key_prev.3mf`, `key_next.3mf` | 1 each | black | on its side |
| `key_play.3mf` | 1 | red | on its side |
| `knob.3mf` | 1 | red | cap down |

**Before printing:** measure your actual boards, inserts and motor pot and adjust the model — all
outlines come from seller listings plus one set of measurements.

## Parts

| Part | Pick | Qty |
|---|---|---|
| MCU | ESP32-S3 N16R8 dev board (YD-ESP32-S3 / DevKitC-1 layout) | 1 |
| DAC | PCM5102A I2S module (purple board) | 1 |
| Amp | XH-M542 TPA3116D2 mono, 12–26 V | 1 |
| Driver | Lavoce FSF041.00, 4″ full-range, 8 Ω | 1 |
| Power | 24 V 2 A wall adapter, 5.5×2.5 mm plug | 1 |
| DC jack | 5.5×2.5 mm panel socket, nut mount (2.1 mm won't mate) | 1 |
| Power switch | Toggle, M12 bushing | 1 |
| Buck | MP1584, set to 5.0 V before connecting | 1 |
| Knob | 2× 50 kΩ motorized pot (Alps RK16, "50KAX2", 4.5–6 V motor) | 1 |
| Motor driver | DRV8833 module | 1 |
| Track keys | MX-style keyboard switches | 3 |
| Status LED | 5 mm RGB, common anode + 330 Ω + 2× 100 Ω | 1 |
| Mono sum | 10 kΩ resistor | 2 |
| Motor noise | 100 nF ceramic capacitor | 1 |

**Hardware & consumables**

| Item | Qty | Use |
|---|---|---|
| M3 heat-set inserts (Ø4.0 holes) | ~24 | rear panel, cover, mount plate, front corners |
| M4 heat-set inserts (Ø5.4 holes) | 4 | driver |
| M3×10 button head, black | 20 | rear panel, cover, mount plate |
| M3×8 button head, black | 6 | front corners, ESP32 strap |
| M4×12 button head (ISO 7380), black | 4 | driver |
| M2.5×6 self-tapping | 4 | amp standoffs |
| 3 mm steel rod, ~86 mm | 1 | key pivot |
| Foam gasket tape | ~1.5 m | rear panel seal |
| Polyester fill | ~50 g | acoustic chamber |
| Self-adhesive rubber feet, ≤ Ø12 | 4 | cover |
| VHB tape, 22 AWG silicone wire, speaker wire, heat-shrink | — | wiring |

## Bring-up

1. Set the buck to 5.0 V before connecting anything to it.
2. Wire per [`wiring.html`](wiring.html); flash once over USB (`./build.sh speaker flash`), then use OTA.
3. Check: plays; amp and adapter not hot after 30 min loud; no hiss/hum at volume 0; no echo against another room.
4. Tune per-client latency in Snapweb if needed (measure with [`../shared/latency-tools`](../shared/latency-tools/)).
5. Airtight check after assembly: press the cone gently — it should return slowly.

Troubleshooting order that works: stream status on the server → LED colour → serial / collected log →
multimeter. If logs and voltages look normal but the DAC is noisy or silent, **reflow every DAC joint** first.
