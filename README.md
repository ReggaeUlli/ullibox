# Ullibox

A simple, bring-your-own-media music player for kids. It was developed as an
alternative to the Toniebox, which charges around 16 € per story – and my
parents already have plenty of stories at home on cassettes and CDs.

Just like on the Toniebox, you insert an NFC tag – here in the form of a small
printed cartridge with an NTAG215 sticker – and the box plays the matching
audio files from its microSD card.

![Prototype 1](doc/proto1_front.png)

**Prototype 1** is fully modelled, every part has been checked for fit, and
all printed parts print without supports. The build guide covers the parts
list ([doc/parts-list.md](doc/parts-list.md)), wiring, print settings and assembly: [doc/prototype-1.md](doc/prototype-1.md).

## Hardware overview

| Function | Part |
|---|---|
| Controller, USB‑C, charging, storage | LOLIN S3 Pro (ESP32‑S3 with native USB → shows up as a USB drive, microSD slot, 500 mA LiPo charger) |
| NFC | RC522 (13.56 MHz) behind the cartridge slot |
| Audio | MAX98357A I²S amplifier + 40 mm 4 Ω / 3 W speaker |
| Power | 3.7 V 3000 mAh LiPo (≈ 10–15 h playback) |
| Controls | 2 buttons (play, pause), EC11 rotary encoder for volume (with push), RGB status LED |
| Enclosure | 136 × 100 × 30 mm, body + front plate, 4 × M3 |

```
USB-C ──► LOLIN S3 Pro ──┬── SPI ──┬── microSD (onboard)
          (ESP32-S3,     │         └── RC522 ◄── cartridge (NTAG215)
           charger) ◄─── LiPo 3000 mAh
                         ├── I²S ───── MAX98357A ── 4 Ω speaker
                         ├── GPIO ──── 2 buttons, EC11 encoder
                         └── GPIO ──── PL9823 status LED
```

## Software (planned)

- MCU firmware: read NFC, play the files that belong to a tag, buttons/volume,
  deep sleep, USB mass storage for copying files from a PC
- Web app or mobile app: file transfer over Wi‑Fi (the box opens an access
  point or joins the home Wi‑Fi), or sync with a media server

## Development

All dependencies are in `pyproject.toml`: `uv sync` or `pip install .`.

```
python hardware-design.py              # build, fit check, export, show in OCP CAD Viewer
python hardware-design.py --no-show    # without the viewer
python hardware-design.py --check-only # only the collision check
```

The STL files (already in print orientation) end up in `output/stl/`, the full
assembly in `output/ullibox_assembly.step`. All dimensions are parameters at
the top of `hardware-design.py`.

### Releases

Every push and pull request runs the fit check in GitHub Actions. To publish
print files, push a tag – the workflow builds the STLs and the STEP assembly
and attaches them, the parts list and the build guide to a GitHub Release:

```
git tag v0.1.0
git push origin v0.1.0
```

For easy development on the hardware side, use the `OCP CAD Viewer` VS Code
extension; running the script then shows the assembly in the viewer.

![Development using OCP CAD Viewer](doc/OCP-CAD-viewer.png)

To regenerate the images in `doc/` (needs the `render` extra, i.e. pyvista):

```
uv sync --extra render
python tools/render.py        # on a headless Linux box: xvfb-run python tools/render.py
```
