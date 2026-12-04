# Drum speaker node

Mono DIY speaker in a Ø200 drum: the 4″ full-range driver fires down onto a cone in the plinth and the sound
leaves all round through the perforated shell (360°). Same electronics as the box [speaker](../speaker/),
but one EC11 knob on top does volume and track control. RGB status LED under a light pipe. One cord (24 V adapter).

![Drum speaker](images/speaker-drum.png)

## Files

| Path | What |
|---|---|
| `cad/speaker-drum.f3d` | Fusion 360 model (`REF_*` bodies: bought parts; hidden `SRC_*`: frozen copies of box-speaker bodies used by `build.py`) |
| `cad/build.py` | Generates every `DRM_*` / `REF_DRM_*` body. All dimensions are constants at the top; heights stack from the baffle (`BAF_Z0`) |
| `cad/check.py` | Read-only fit checks: volumes, gaps, interference, screw seats. Run after any change, must print `ALL PASS` |
| `print/*.3mf` | One file per printed part, already in print orientation |
| [`wiring-soldering.html`](wiring-soldering.html) | Step-by-step soldering guide with checks after each step (open in a browser) |
| Firmware | [`../shared/firmware`](../shared/firmware/) — `./build.sh speaker-drum` |

## Electronics

**Signal:** ESP32-S3 → I2S → PCM5102A → L+R passive sum (2× 10 kΩ) → TPA3116 mono amp → driver.

**Power:** 24 V 2 A adapter → 5.5×2.5 mm panel jack (centre +) → toggle switch (+ only), both in the plinth's
back panel → two wires up the conduit through the chamber → amp VCC and MP1584 buck (5.0 V) → ESP32 5V pin + DAC VIN.
Star ground at the buck output.

### Pin map (YD-ESP32-S3 / DevKitC-1 N16R8)

| Signal | GPIO |
|---|---|
| I2S BCK → PCM5102A BCK | 4 |
| I2S WS → PCM5102A LRCK | 5 |
| I2S DOUT → PCM5102A DIN | 3 |
| I2S MCLK → PCM5102A SCK | 17 |
| PCM5102A XSMT (soft mute, firmware-driven) | 13 |
| EC11 A / B (C to GND, internal pull-ups) | 38 / 39 |
| EC11 push switch (to GND, internal pull-up) | 41 |
| RGB LED cathodes R / G / B (common anode → 3.3 V, via 330 / 100 / 100 Ω) | 7 / 10 / 11 |

**Knob:** turn = volume (1 detent = 2 %, follows app changes). Press 1× / 2× / 3× = play-pause / next / previous,
hold = mute this speaker. If clockwise turns the volume down, swap the A and B wires.

DAC straps, IN-OUT pads, amp gain and adapter notes are the same as the box speaker: see its
[README](../speaker/README.md#pcm5102a-purple-board-straps).

## Enclosure

Ø200 × 190.5 mm. White perforated shell and top plate, grey core inside. Driver and electronics are one
stack (the core) that slides out of the shell from below.

| Section | Height (z, mm) | What |
|---|---|---|
| Plinth | 3–41.5 | Dispersion cone (Ø60), back panel with DC jack + power switch, 2 struts, wire spine |
| Chamber | 41.5–139.5 | Sealed acoustic chamber, ≈ 2.2–2.3 L net (box speaker: 2.77 L, so a little less bass). Driver hangs under the baffle |
| Bay | 139.5–183 | Closes the chamber; ventilated ring around the electronics |
| Tray | 146.5–183 | All boards (same layout as the box speaker's mount plate), EC11 tower (open underneath), light-pipe column |
| Shell | 3–183.5 | 2.5 mm tube, Ø2.05 holes (≈ 35 % open where the sound exits), keyed tongue on top |
| Top plate | 183.5–190.5 | Dish around the knob, Ø3.2 light-pipe hole, screwed to the shell from below |

- **Driver:** mounted **from below** (the Ø95 baffle hole is smaller than the frame), M4 into heat-set inserts.
  Its front sticks 10 mm below the baffle; the cone tip in the plinth clears it by 3.5 mm.
- **Sealing:** the chamber is airtight only if the driver frame and the chamber rim (under the bay floor) are
  gasketed, and the conduit and driver-wire holes are sealed with hot glue. Gasket thickness lowers the driver:
  keep it ≤ 2 mm or raise `CONE_GAP` in `build.py`.
- **Grooves:** three channels (30° / 150° / 270°) run up the whole core. They let it slide past the shell's
  screw tabs: 3 at the bottom (plinth → shell) and 3 at the top (shell → top plate).
- **Power switch:** mounted sideways so its body clears the driver: the lever moves left / right.
- **Status LED:** 5 mm RGB LED pushed up through the tray floor until its flange stops; a Ø3 acrylic rod
  carries the light to the top plate.
- **Knob:** not designed yet (printed later). The model has a Ø44 × 13 placeholder on the EC11's Ø6 knurled shaft.
- **EC11:** cut off its two mounting legs (no PCB). It goes into the tower from below, pins first-up: the tower is
  13.6 × 19 mm inside because the pin rows sit 7.5 / 7.0 mm off-axis. The roof has reliefs for the two 0.7 mm locating tabs.
  A shorter shaft (L = 15 / 18.5 / 19) ends lower: set `EC11_SHAFT_L` in `build.py` before designing the knob.

### Printing

Bambu Lab A1, 0.4 mm nozzle, one part per plate (all are 186–200 mm wide). No supports except the shell.

| File | Filament | Layer | Walls | Infill | Notes |
|---|---|---|---|---|---|
| `shell.3mf` | white PLA+ HS | 0.16 | 3 | 20 % | upright; 5 mm brim; seam at the back; supports from the build plate under the 3 bottom tabs |
| `top.3mf` | white PLA+ HS | 0.08 | 3 | 15 % | flat side down, dish up; 12 top / 10 bottom layers; no ironing |
| `plinth.3mf` | grey PLA | 0.24 | 4 | 20 % | flat side down |
| `chamber.3mf` | grey PLA | 0.24 | 4 | 25 % | baffle down (insert holes face the bed) |
| `bay.3mf` | grey PLA | 0.24 | 4 | 15 % | floor down |
| `tray.3mf` | grey PLA | 0.24 | 4 | 20 % | floor down |

**Before printing:** the insert holes are tight (M3 Ø3.8, M4 Ø5.2) and not yet tested; if your inserts don't
seat straight, widen `INS_M3` / `INS_M4` in `build.py`, rebuild, run `check.py` and re-export.

## Parts

| Part | Pick | Qty |
|---|---|---|
| MCU | ESP32-S3 N16R8 dev board (YD-ESP32-S3 / DevKitC-1 layout) | 1 |
| DAC | PCM5102A I2S module (purple board) | 1 |
| Amp | XH-M542 TPA3116D2 mono, 12–26 V | 1 |
| Driver | Lavoce FSF041.00, 4″ full-range, 8 Ω | 1 |
| Power | 24 V 2 A wall adapter, 5.5×2.5 mm plug | 1 |
| DC jack | 5.5×2.5 mm panel socket, nut mount (same as the box speaker) | 1 |
| Power switch | Toggle, M12 bushing, 15 mm lever (same as the box speaker) | 1 |
| Buck | MP1584, set to 5.0 V before connecting | 1 |
| Knob | EC11 rotary encoder with push switch, M7 bushing + nut, Ø6 knurled shaft (18 teeth), L = 20 mm (20K9) | 1 |
| Status LED | 5 mm RGB, common anode + 330 Ω + 2× 100 Ω | 1 |
| Light pipe | Ø3 mm clear acrylic rod, ≈ 9.5 mm | 1 |
| Mono sum | 10 kΩ resistor | 2 |

**Hardware & consumables**

| Item | Qty | Use |
|---|---|---|
| M3 heat-set inserts (Ø3.8 holes) | 15 | chamber (4 baffle, 4 rim posts), bay posts (4), shell bottom tabs (3) |
| M4 heat-set inserts (Ø5.2 holes) | 4 | driver |
| M3×10 | 4 | plinth → chamber (from below, through the long counterbores) |
| M3×8 | 11 | bay → chamber (4), tray → bay (4), plinth → shell tabs (3) |
| M3×8 self-tapping | 3 | top plate, from below through the shell's top tabs (Ø2.5 pilots) |
| M4×12 button head | 4 | driver |
| M2.5×6 self-tapping | 4 | amp standoffs |
| Silicone bumper feet, Ø16 | 3 | under the plinth |
| Foam gasket tape | ~1 m | driver frame, chamber rim |
| Polyester fill | ~40 g | acoustic chamber |
| Hot glue, VHB tape, 22 AWG silicone wire, heat-shrink | — | wiring, sealing the conduit and driver-wire holes |

## Assembly

1. Heat-set all inserts. Set the buck to 5.0 V.
2. Flash over USB now (`./build.sh speaker-drum flash`) and set WiFi with Improv: the USB port is out of reach
   once the core is in the shell. Use OTA afterwards.
3. Solder per [`wiring-soldering.html`](wiring-soldering.html): driver wires, then the 24 V pair threaded up the conduit.
4. Bay onto the chamber (gasket on the rim, 4× M3×8). Driver onto the baffle from below (gasket, 4× M4).
   Airtight check now: press the cone gently, it should return slowly. Then plinth onto the chamber (4× M3×10),
   EC11 and LED pushed up into the tray from below (nut on the EC11 bushing), then tray onto the bay (4× M3×8).
5. Top plate onto the shell (3× M3×8 self-tapping from inside, before the core goes in), light pipe into its hole.
6. Slide the core up into the shell along the grooves until the plinth meets the bottom tabs; 3× M3×8 from below. Feet on.
7. Check: plays; volume and presses work; amp and adapter not hot after 30 min loud; no hiss/hum at volume 0.
