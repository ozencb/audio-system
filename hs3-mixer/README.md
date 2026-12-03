# HS3 mixer wedge

A tilt stand for a pair of Yamaha HS3 monitors. The stand under the active (left) speaker holds a wireless
snapclient node plus a 3-channel passive mixer: **Wireless** (ESP32 + DAC), **PC** and **Guitar amp** go into
one stereo cable to the HS3, with a knob for each. The right speaker gets a plain matching wedge.

![HS3 mixer wedge](images/hs3-mixer.png)

## Files

| Path | What |
|---|---|
| `cad/hs3-mixer.f3d` | Fusion 360 model (`REF_WEDGE_*` bodies are reference models of parts and the HS3 cabinets) |
| `print/*.3mf` | Print files, already in print orientation |
| [`wiring-breadboard.html`](wiring-breadboard.html) | Breadboard prototype guide (open in a browser) |
| [`wiring-soldering.html`](wiring-soldering.html) | Final soldering guide on perfboard |
| Firmware | [`../shared/firmware`](../shared/firmware/) — `./build.sh hs3` |

## Circuit

Passive, unpowered audio path:

```
DAC L/R ──► [W pot, 10k dual]   wiper ──10k──┐
PC  L/R ──► [PC pot, 10k dual]  wiper ──10k──┼──► bus L / bus R ──► OUT 3.5 mm ──(stereo-mini → RCA)──► HS3 LINE 2
GTR (mono TS, tip to both gang tops) ─► [GTR pot, 10k dual] each wiper ──10k──┘   (mono → both L and R)
```

- Guitar amp LINE OUT is usually mono → a mono 6.35 mm jack feeds both channels via both gangs. The jack's
  switch contact grounds the input when nothing is plugged in.
- Levels: the passive network is ≈ −12 dB into the HS3 (10 kΩ, −10 dBu sensitivity). DAC 2.1 Vrms ≈ −3.4 dBu
  → full HS3 volume reachable without clipping. A PC headphone out at max is about the same.
- Linear (B) pots are fine: the 10 kΩ summing resistor bends them toward a log-like curve.
- Single ground star at the OUT jack sleeve; the ESP32/DAC ground joins there.
- Pot lugs, seen from above with the knobs toward you: gnd · wiper · in.

**Power:** 5 V USB wall charger → ESP32 USB-C (also the flash port). Bridge the YD-ESP32-S3 **IN-OUT** pads so
the 5V pin carries USB power to the DAC. Don't power it from the PC you also plug in as a source (ground loop).

**Pins:** same I2S / DAC / LED pins as the [speaker](../speaker/README.md#pin-map-yd-esp32-s3--devkitc-1-n16r8)
(BCK 4, WS 5, DOUT 3, MCLK 17, XSMT 13, LED 7/10/11); no knob motor or keys.

**Fallback:** if the ESP32 is noisy in the mix, a Pi Zero 2 W running Linux snapclient can feed the same mixer.

## Housing

The wedge continues the HS3's own surfaces downward (sides, front and rear extended, bottom cut flat), so the
speaker and stand read as one taller cabinet tilted up 10°.

- **Fit:** 134 mm wide (HS3 132 + 1 mm per side), 170 mm deep (cabinet depth without knobs/jacks). Concave
  filler strips along the top edges match the HS3's R 12 edges and locate it sideways.
- **Front:** 3 red bar knobs (Wireless · PC · Guitar) sunk in cups, RGB status LED behind a Ø3 mm acrylic
  light pipe (15 mm rod, glued).
- **Rear:** USB-C, PC IN 3.5 mm, GUITAR IN 6.35 mm, OUT 3.5 mm — right under the HS3's own input panel.
- **Anti-slide:** 4 pockets in the lid for silicone bumpers. The wedge is the jig: drop the bumpers in sticky
  side up, lower the HS3 on, press — they stick to the speaker in exactly the right spots.
- **Service from the top:** lift the speaker off, unscrew the lid (5× M3 countersunk) and everything is exposed.
  The ESP32 mounts module-up with its header pins in floor slots — no tape or screws.
- The passive wedge is one closed solid body (slicer infill), same pockets and feet.

### Printing

| File | Colour | Notes |
|---|---|---|
| `stand_active.3mf` | black | bottom down, no supports |
| `stand_lid.3mf` | black | top face down |
| `stand_passive.3mf` | black | bottom down, 3–4 walls + ~15 % gyroid |
| `knob_caps_x3.3mf` | red | 3 knobs |

About 600 g black + 15 g red.

## Parts

| Part | Qty |
|---|---|
| ESP32-S3 N16R8 dev board (YD-ESP32-S3 layout) | 1 |
| PCM5102A I2S DAC module (purple board) | 1 |
| 10 kΩ dual (stereo) potentiometer | 3 |
| 3.5 mm stereo panel jack, nut mount | 2 |
| 6.35 mm mono panel jack with switch (4-pin) | 1 |
| 10 kΩ resistor | 6 |
| 5 mm RGB LED, common anode + 330 Ω + 2× 100 Ω | 1 |
| Ø3 mm acrylic rod, 15 mm | 1 |
| Small perfboard (~5×5 cm) | 1 |
| M3 heat-set insert (Ø4.0 holes) + M3×10 countersunk | 5 |
| Silicone bumpers Ø16.4 × 2.5 mm | 16 (4 pads + 4 feet per wedge) |
| 5 V USB charger + USB-C cable | 1 |
| Cables: stereo-mini → RCA (OUT → HS3), 3.5 mm male–male (PC), 6.35 mm instrument cable (guitar amp) | — |

## Notes

- Mixer levels with a real guitar amp are untested beyond trimming on the amp itself.
- This node hit weak WiFi (−80 dBm) inside the carbon-filled print; that caused resync storms on every node.
  If you print in CF-PLA, keep the ESP32's antenna end near a wall and away from wires.
