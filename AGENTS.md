# AGENTS.md

DIY multi-room audio: AirPlay → shairport-sync → snapserver → ESP32-S3 snapclient nodes. See [README.md](README.md) for the system overview.

## Layout

| Path | What |
|---|---|
| `shared/firmware/` | ESP-IDF build on top of pinned upstream snapclient (`SNAPCLIENT_REF`) + `patches/` + own `components/` |
| `shared/server/` | shairport-sync / snapserver / relay / log collector setup for Debian (systemd units, Python, shell) |
| `shared/cad/` | `fusion_export.py`: save active Fusion design to cloud + export `.f3d` / `.3mf` into the repo |
| `shared/latency-tools/` | macOS Swift/Python scripts for lip-sync + latency measurement |
| `speaker/`, `hs3-mixer/`, `speaker-drum/` | Hardware variants: README/BOM, wiring guides (`*.html`), CAD, `print/*.3mf` |
| `index.html` | Landing page for wiring guides (GitHub Pages) |

## Firmware

- Variants: `speaker`, `speaker-drum`, `hs3` — one `config/sdkconfig.<variant>` each, layered over `config/sdkconfig.common`.
- Build: `shared/firmware/build.sh <variant>`; `flash [PORT]` over USB, `ota [HOST]` over WiFi. Needs ESP-IDF 5.5 (venv Python ≤ 3.12).
- `snapclient/` and `build/` are generated (gitignored). Never edit `snapclient/` as the source of truth: change it via a new numbered patch in `patches/` (`git -C snapclient diff > ../patches/NNNN-name.patch`), and list it in the firmware README patch table.
- Components split hardware glue (`<name>.c`) from pure logic (`*_logic.c`). Put testable logic in `*_logic.c` and add host tests.
- Host tests (run after touching any component):
  ```bash
  for c in status_led motor_knob track_keys encoder_knob; do make -C shared/firmware/components/$c/test_host test; done
  ```
- Run `build.sh <variant>` for every affected variant before calling firmware work done. Don't flash/OTA real nodes unless asked.
- Never commit `config/sdkconfig.wifi` (credentials).
- New Kconfig options: default in component `Kconfig`, per-variant overrides in `config/sdkconfig.<variant>`.

## CAD

- One Fusion design per product, named like its folder: **speaker**, **hs3-mixer**, **speaker-drum** (Fusion cloud, Admin Project). Don't create other Fusion documents; add parts to the product's design and use `REF_*` bodies for bought parts. **AudioSystem** is the old combined design: archive only, don't edit.
- Other sessions edit these designs concurrently. Ask before deleting geometry you didn't create.
- After every design change: save to the Fusion cloud and export `<variant>/cad/<variant>.f3d` + `<variant>/print/*.3mf` — run `shared/cad/fusion_export.py` in Fusion (exec file, then `main(description)`). Add new printed bodies to its `PRINTS` map.
- `speaker-drum/cad/build.py` regenerates `DRM_*` / `REF_DRM_*` features (run inside Fusion: exec file, then `main(parts)`); `check.py` is read-only interference/fit checks — run it after any drum geometry change.
- Already-printed parts are frozen (e.g. speaker Body): adapt mating parts instead of changing them.
- Print files: `.3mf` in `<variant>/print/`, units mm.

## Server

- Target: Debian 13 box/LXC. `setup.sh` installs, `verify.sh` must report all PASS.
- Don't run commands against the live server or nodes (snapcast.local, OTA port 8032) unless asked.

## Conventions

- Work directly on `main`. Don't create branches or worktrees unless absolutely necessary.
- Never commit agent working docs (brainstorming, specs, plans, scratch notes). Keep them in gitignored `docs/superpowers/` or `.superpowers/`.
- Commits: conventional, scoped by area — `feat(firmware): …`, `fix(speaker-drum): …`.
- Keep READMEs in sync when changing pins, components, patches, variants or BOM.
- Wiring guides are standalone HTML; keep them self-contained (no build step).
- License GPL-3.0 (snapclient-derived).
