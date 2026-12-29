# Ullibox prototype 1 – parts list

Build guide (wiring, printing, assembly): [prototype-1.md](prototype-1.md)

| # | Part | Notes |
|---|---|---|
| 1 | LOLIN S3 Pro (ESP32‑S3, 16 MB flash, 8 MB PSRAM) | 65.3 × 25.4 mm, USB‑C, microSD slot, 500 mA LiPo charger, battery JST‑PH 2.0 |
| 1 | RC522 RFID module (13.56 MHz) | Do **not** solder the pin header (see assembly) |
| 1 | MAX98357A I²S amp breakout (Adafruit 3006 or clone) | 19.4 × 17.8 mm |
| 1 | Speaker 4 Ω 3 W, 40 × 40 mm square frame, ≤ 20 mm deep | Hole pitch 32.5 mm (M2.5 holes); held by heat-staked pegs, no screws |
| 1 | LiPo 3.7 V **PKCELL LP785060, 2500 mAh**, JST‑PH 2.0, with protection board (max. 63 × 51 × 8.1 mm) | Reference battery, e.g. Kiwi Electronics, BerryBase, TinyTronics. 755060 (3000 mAh) and 805060 packs fit the same pocket. **Check the plug polarity against the board before connecting!** |
| 1 | EC11 rotary encoder with switch, 15 mm D‑shaft, M7 bushing | Snip off the small anti-rotation tab or drill a hole for it |
| 2 | Tactile switch 12 × 12 × 7.3 mm | |
| 1 | Perfboard, cut to 41 × 28 mm | For the two switches |
| 1 | 5 mm RGB LED, **common anode**, diffused (e.g. Adafruit 159, 25-pack) | Status LED. A common-cathode LED works too: set `LED_COMMON_ANODE = false` in `firmware/include/config.h` and wire the long leg to GND. Not a PL9823/WS2812: those need 4.5–6 V, the battery only gives 3.0–4.2 V |
| 3 | Resistor 68 Ω | LED: one per colour (the firmware balances the brightness) |
| 1 | microSD card 32–64 GB | FAT32 |
| 6 | Resistor 100 kΩ | 2 × battery voltage divider, 3 × USB‑power sense divider from the board's VIN pin (2 in parallel on top, 1 at the bottom; charge LED, wake on plug-in), 1 × pull-up on RC522 SDA/CS → 3V3 (keeps the reader off the SPI bus during boot) |
| 1 | Capacitor 100 nF ceramic | Across the lower battery-divider resistor (stable ADC reading) |
| 1 | Electrolytic capacitor 470 µF, ≥ 6.3 V | On the amp VIN/GND pins, buffers bass peaks |
| 1 | JST‑PH 2.0 2‑pin pigtails, 1 male + 1 female | Splice the battery lead for the amp and divider without cutting the battery cable |
| 1 | USB‑C to USB‑C cable + USB‑A to USB‑C cable | For phone, PC and charger |
| 5 | M3 × 12 countersunk screw | 4 × body → front plate, 1 × locks the volume knob on the shaft (sunk into the side of the knob, so it can't be pulled off) |
| 6 | M2 × 6 self-tapping screw | 4 × NFC carrier → front plate, 2 × switch board → standoffs |
| n | NTAG215 stickers, 25 mm round | One per cartridge |
| – | Silicone wire 26–28 AWG, foam tape, hot glue | |
| – | **PETG** filament | Body, front plate, knob, buttons, carrier, cartridges: tougher than PLA and doesn't soften in a warm car |
| – | **TPU 95A** filament, ~45 g | The soft bumper around the box |

Printed parts (STL files in the release, or `output/stl/` after running `hardware-design.py`):
body, front_plate and volume_knob in one theme (`_basis`, `_bagger` or `_elefant`), plus nfc_carrier, button_play, button_pause, cartridge (one per story) in PETG, bumper_tpu in TPU. The body with handle needs a 220 × 220 mm bed.
