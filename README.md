# Ullibox

A simple, bring-your-own-media music player for kids. It was developed as an
alternative to the Toniebox, which charges around 16 € per story – and my
parents already have plenty of stories at home on cassettes and CDs.

Just like on the Toniebox, you insert an NFC tag – here in the form of a small
printed cartridge with an NTAG215 sticker – and the box plays the matching
audio files from its microSD card.

Everything – print files, parts list, firmware – is free and open. If you'd
rather not build it all yourself, two packs are planned (prices to be
announced):

- **Kit** – all parts plus the printed case; soldering and screwing is up to you
- **Prebuilt** – fully assembled and tested, ready to play. This one comes
  later: a finished music box for children counts as a toy in the EU and needs
  testing, CE marking and battery/WEEE registration before it can be sold.

If you have a 3D printer, just order the parts from the
[parts list](doc/parts-list.md).

Please only put recordings on the box that you own or that are freely
available (your own CDs and cassettes, purchased downloads, self-recorded
stories, public-domain tales).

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
| Enclosure | 146 × 100 × 30 mm, body + front plate, 4 × M3, PETG recommended |

```
USB-C ──► LOLIN S3 Pro ──┬── SPI ──┬── microSD (onboard)
          (ESP32-S3,     │         └── RC522 ◄── cartridge (NTAG215)
           charger) ◄─── LiPo 3000 mAh
                         ├── I²S ───── MAX98357A ── 4 Ω speaker
                         ├── GPIO ──── 2 buttons, EC11 encoder
                         └── GPIO ──── RGB status LED
```

## Firmware

[firmware/](firmware/README.md) – PlatformIO project for the LOLIN S3 Pro:

- each NFC card plays its own folder on the SD card and resumes where it stopped
- volume knob with a hard cap for children's ears
- USB-C: shows up as a USB drive on a computer or phone to copy files
- Wi‑Fi: upload page on the box's own access point
- deep sleep after 5 idle minutes, low-battery cutoff, charge indication

Every release contains the ready-to-flash firmware (`ullibox-firmware-full.bin`).
The firmware compiles in CI but hasn't run on real hardware yet – expect
some fixes when the first box is assembled.

## Website

[site/](site/index.html) is the German project page: the idea, a playful cost
calculator, how it works, controls, safety and the planned packs. It is a single
static HTML file with one image (`site/img/hero.png`, rendered by
`tools/render.py`), so it can be served by GitHub Pages as soon as the repository
is public.

## Support

If you like the Ullibox, you can [buy me a coffee](https://buymeacoffee.com/kontakt0r) –
every euro goes into filament and the next prototype.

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
and attaches them, the firmware, the parts list and the build guides to a GitHub
Release:

```
git tag 0.2
git push origin 0.2
```

For easy development on the hardware side, use the `OCP CAD Viewer` VS Code
extension; running the script then shows the assembly in the viewer.

![Development using OCP CAD Viewer](doc/OCP-CAD-viewer.png)

To regenerate the images in `doc/` (needs the `render` extra, i.e. pyvista):

```
uv sync --extra render
python tools/render.py        # on a headless Linux box: xvfb-run python tools/render.py
```

## License

Copyleft: the Ullibox – CAD model, firmware, documentation and website – is
licensed under the [GNU General Public License v3.0 or later](LICENSE).
You may build, modify, share and sell it, as long as everything you pass on
stays under the same license and comes with its source (CAD script, firmware
source). The firmware already has to be GPL anyway, because the audio library
it uses (ESP32-audioI2S) is GPL-3.0.
