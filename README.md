# Ullibox

[![Latest release](https://img.shields.io/badge/release-latest-f29a8c?logo=github)](https://github.com/ReggaeUlli/ullibox/releases/latest)
[![Build](https://github.com/ReggaeUlli/ullibox/actions/workflows/release.yml/badge.svg?branch=main)](https://github.com/ReggaeUlli/ullibox/actions/workflows/release.yml)
[![Website](https://github.com/ReggaeUlli/ullibox/actions/workflows/static.yml/badge.svg?branch=main)](https://reggaeulli.github.io/ullibox/)
[![Build guide](https://img.shields.io/badge/build%20guide-step%20by%20step-9fd8b5)](https://reggaeulli.github.io/ullibox/bauplan/)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL%20v3-c3b2ea)](LICENSE)
[![Buy me a coffee](https://img.shields.io/badge/buy%20me%20a%20coffee-kontakt0r-f4d58d?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/kontakt0r)

A DIY music box for kids that plays the stories you already own. Put an NFC
card into the slot and the box plays the matching audio files: old cassettes
and CDs you digitized, audio books you bought as downloads, or stories grandpa
recorded himself. No subscription, no account, no cloud – and no paying again
for a story that is already sitting in grandma's basement.

**Website:** [English](https://reggaeulli.github.io/ullibox/en/) · [Deutsch](https://reggaeulli.github.io/ullibox/)

![Three Ullibox themes: plain arch, excavator, elephant](doc/themes.png)

## Make it yours

- **Paint it.** Print the case in white and paint it – a great thing to do
  together with the kids. The themes above have engraved lines as painting
  guides.
- **Design a new case.** The electronics inside always stay the same, the
  outside is up to you – in build123d or any CAD program. See
  [doc/design-your-own.md](doc/design-your-own.md).

Made something? Open an issue with a photo.

## Don't want to build it yourself?

Coming soon:

- **DIY kit** – all parts plus the printed case; you do the soldering and screwing
- **Prebuilt box** – assembled and tested; comes later, because a finished toy
  for children needs testing and CE marking before it can be sold in the EU

Everything in this repository stays free.

## Build your own

| Step | What to do |
|---|---|
| 1. Order parts | [doc/parts-list.md](doc/parts-list.md) |
| 2. Print the case | STL files from the latest [release](https://github.com/ReggaeUlli/ullibox/releases), or build them yourself from [hardware-design.py](hardware-design.py) (see [Development](#development)). Print settings: [doc/prototype-1.md](doc/prototype-1.md#printing) |
| 3. Solder | [Wiring diagram](doc/wiring/ullibox.png) ([SVG](doc/wiring/ullibox.svg)) and the pin table in [doc/prototype-1.md](doc/prototype-1.md#wiring) |
| 4. Flash the firmware | [firmware/README.md](firmware/README.md#flashing) – `ullibox-firmware-full.bin` from the latest release, flashed from the browser or with esptool |
| 5. Assemble | Step-by-step [build guide](https://reggaeulli.github.io/ullibox/bauplan/) with pictures and parts per step ([source](doc/build-guide/)) – a photo and video guide follows after the first build |

Then plug the box into a computer via USB-C, copy your audio files onto it and
link them to a card – see [firmware/README.md](firmware/README.md#using-the-box).

Please only put recordings on the box that you own or that are freely available.

## Development

```
uv sync                                 # or: pip install .
python hardware-design.py               # build, fit check, export, show in OCP CAD Viewer
python hardware-design.py --check-only  # only the collision check
```

STLs land in `output/stl/` (already in print orientation). Every push runs the
fit check and builds the firmware in GitHub Actions; pushing a tag
(`git tag 0.2 && git push origin 0.2`) creates a release with STLs, STEP,
firmware and docs. `tools/render.py` regenerates the images (`uv sync --extra render`).

## Support

If you like the Ullibox, [buy me a coffee](https://buymeacoffee.com/kontakt0r) –
every euro goes into filament and the next prototype.

## License

[GPL-3.0-or-later](LICENSE) – CAD model, firmware, docs and website. You may
build, modify, share and sell it, as long as what you pass on stays under the
same license and comes with its source.
