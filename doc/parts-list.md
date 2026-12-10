# Ullibox prototype 1 – parts list

Build guide (wiring, printing, assembly): [prototype-1.md](prototype-1.md)

| # | Part | Notes |
|---|---|---|
| 1 | LOLIN S3 Pro (ESP32‑S3, 16 MB flash, 8 MB PSRAM) | 65.3 × 25.4 mm, USB‑C, microSD slot, 500 mA LiPo charger, battery JST‑PH 2.0 |
| 1 | RC522 RFID module (13.56 MHz) | Do **not** solder the pin header (see assembly) |
| 1 | MAX98357A I²S amp breakout (Adafruit 3006 or clone) | 19.4 × 17.8 mm |
| 1 | Speaker 4 Ω 3 W, 40 × 40 mm square frame, ≤ 20 mm deep | Hole pitch 32.5 mm (M2.5) |
| 1 | LiPo 3.7 V 3000 mAh with protection board, ≤ 9 × 51 × 61 mm, JST‑PH 2.0 | e.g. "805060" / "755060"; **check the polarity of the plug against the board!** |
| 1 | EC11 rotary encoder with switch, 15 mm D‑shaft, M7 bushing | Snip off the small anti-rotation tab or drill a hole for it |
| 2 | Tactile switch 12 × 12 × 7.3 mm | |
| 1 | Perfboard, cut to 41 × 28 mm | For the two switches |
| 1 | 5 mm addressable RGB LED (PL9823 / WS2812 compatible) | Status LED |
| 1 | microSD card 32–64 GB | FAT32 |
| 2 | Resistor 100 kΩ | Battery voltage divider |
| 4 | M3 × 12 countersunk screw | Body → front plate |
| 4 | M2 × 6 self-tapping screw | NFC carrier → front plate |
| 2 | M2 × 6 self-tapping screw | Switch board → standoffs |
| 4 | M2.5 × 4 screw | Speaker (must be ≤ 4 mm, the front is only 3.9 mm thick there) |
| n | NTAG215 stickers, 25 mm round | One per cartridge |
| – | Silicone wire 26–28 AWG, foam tape, hot glue | |

Printed parts (STL files in the release, or `output/stl/` after running `hardware-design.py`):
body, front_plate, nfc_carrier, button_play, button_pause, volume_knob, cartridge (one per story).
