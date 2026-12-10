# Prototype 1 – build guide

Everything below matches the parameters in `hardware-design.py`. If one of your
parts has different dimensions, change the parameter, run
`python hardware-design.py --check-only` and the fit check tells you whether
everything still fits.

![Front](proto1_front.png)

| X-ray (front plate transparent) | Exploded |
|---|---|
| ![X-ray](proto1_xray.png) | ![Exploded](proto1_exploded.png) |

| Body: battery, board, amp | Back of the front plate: reader, speaker, buttons, encoder, LED |
|---|---|
| ![Body inside](proto1_body_inside.png) | ![Front plate inside](proto1_front_plate_inside.png) |

## What changed compared to the first sketch

* **Bigger box: 136 × 100 × 30 mm** (was 120 × 78 × 32). The old interior was
  only 12 mm deep and the battery, speaker, amp, charger and switches were not
  modelled. A 3000 mAh LiPo (60 × 50 mm) and a 40 mm speaker (20 mm deep) do
  not fit next to the RC522 in the old footprint.
* **2.4 mm walls** instead of 5 mm (6 perimeters with a 0.4 mm nozzle; plenty
  for a kids' toy, and it gives back 5 mm of depth).
* **Split into body + front plate.** Both print without supports. Everything
  that touches the front (reader, speaker, buttons, knob, LED) is mounted on
  the front plate; battery, board and amp sit in the body. Four M3 screws from
  the back hold it together.
* **One board instead of five:** the LOLIN S3 Pro has the ESP32‑S3 (native
  USB for mass storage), USB‑C, a microSD slot and a 500 mA LiPo charger. This
  replaces the separate BQ24074, AP2112K, SD module and USB‑C wiring from the
  README circuit. The bare `assets/esp32.stp` (a WROOM module) and the
  DFPlayer model are no longer used.
* **Audio: MAX98357A** as in the README (the CAD had a DFPlayer instead).
* **Real buttons:** printed caps with a retaining flange press 12 × 12 mm
  tactile switches on a small perfboard (before, the caps were plugs without a
  switch and with zero clearance).
* **Volume:** EC11 rotary encoder with push switch (software volume limit for
  kids, push = play/pause or power).
* **Cartridge slot:** the card slides in from the top as before, but the
  channel floor is now a separate *NFC carrier* plate. The RC522 is mounted
  back-side-up directly behind it, so the tag is ~3 mm from the antenna.
* **Fit check:** every electronic part has a keep-out volume; the script fails
  if anything collides.

## Parts list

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

## Wiring

All signals are 3.3 V. The SPI bus is shared between the board's own microSD
slot and the RC522.

| Function | Part pin | ESP32‑S3 GPIO | Comment |
|---|---|---|---|
| SPI SCK | RC522 SCK | 12 | shared with the onboard SD slot |
| SPI MOSI | RC522 MOSI | 11 | shared |
| SPI MISO | RC522 MISO | 13 | shared |
| SD card CS | (onboard) | 46 | fixed by the board |
| RC522 chip select | RC522 SDA | 10 | |
| RC522 reset / power-down | RC522 RST | 9 | pull low in sleep (≈ µA) |
| I²S bit clock | amp BCLK | 15 | |
| I²S word select | amp LRC | 16 | |
| I²S data | amp DIN | 17 | |
| Amp shutdown | amp SD | 18 | low = off; high = left channel → send mono data |
| Play button | switch → GND | 4 | internal pull-up, wake from deep sleep |
| Pause button | switch → GND | 5 | internal pull-up, wake from deep sleep |
| Encoder A / B | EC11 A, B → GND common | 6, 7 | internal pull-ups |
| Encoder push | EC11 SW → GND | 8 | |
| Status LED data | PL9823 DIN | 14 | |
| Battery voltage | 100 k / 100 k divider | 1 | ADC1, reads half of V_BAT |

Power:

* LiPo → battery connector of the LOLIN board (charged over USB‑C, 500 mA,
  ≈ 6–7 h from empty).
* Amp VIN, LED VDD and the divider come straight from the battery + (splice
  into the battery lead). The amp then delivers ~1.5 W into 4 Ω – loud enough
  for a child's room.
* RC522 VCC → 3V3 pin of the board (never 5 V).
* GPIOs 9 and 10 are on the board's I²C connector, which we don't use.
  Avoid 0, 3, 45, 46 (strapping), 19/20 (USB), 35–37 (PSRAM) and 38 (onboard
  RGB LED).

There is no hardware power switch: the firmware should go to deep sleep after a
few idle minutes (RC522 RST low, amp SD low) and wake on the play button.
With the board's LDO and LEDs the sleep current is probably in the 0.1–1 mA
range, i.e. weeks to months on one charge – measure it on your prototype.

Rough runtime: ESP32 (Wi‑Fi off) ~40 mA + RC522 ~15–25 mA + amp ~100–200 mA at
normal volume → 10–15 h of playback per charge.

## Printing

PLA or PETG, 0.4 mm nozzle, 0.2 mm layers. All parts fit a 180 × 180 mm bed.
The STL files in `output/stl/` are already rotated into print orientation.

| Part | Orientation (already in the STL) | Supports | Notes |
|---|---|---|---|
| `body` | floor down | none | 15 % infill is fine |
| `front_plate` | face down | none | the screw bosses are 25 mm tall columns – use 3 perimeters |
| `nfc_carrier` | card side down | none | 100 % infill (it's thin) |
| `button_play`, `button_pause` | top down | none | the 2 mm flange overhang prints fine |
| `volume_knob` | as is | none | |
| `cartridge` | back down | none | print one per story, add a label in the front recess |

## Assembly

1. **RC522:** do *not* fit the pin header. Solder 8 cm wires into the header
   holes **from the component side** and keep the back flat. Push the board
   (back side first) onto the four pegs of the NFC carrier and melt the peg
   tips with a soldering iron.
2. Screw the carrier onto the guide rails of the front plate (4 × M2). Slide a
   cartridge in to check it moves freely.
3. **Speaker:** place it into the square fence, screw it on with 4 × M2.5 × 4.
4. **Buttons:** insert both caps from the inside, then screw the switch board
   onto the two standoffs (switch actuators centred under the caps).
5. **Encoder:** through the hole, nut on the front, then push the knob on.
6. **LED:** press it into the holder tube from inside, a drop of hot glue.
7. **Body:** press the LOLIN board into the cradle, USB‑C through the wall
   opening. Stick the amp into its frame with foam tape. Put the battery into
   its pocket (foam tape, never squeeze or pierce a LiPo).
8. Wire everything (table above), flash a test firmware, test.
9. Close with 4 × M3 × 12 from the back.

## Measure before you print

These values come from datasheets or typical parts. Check them with calipers on
*your* parts and adjust the parameters in `hardware-design.py`:

* LOLIN S3 Pro: height of the USB‑C centre above the PCB bottom and whether it
  sticks out past the PCB edge (`USB_C`, `MCU_PCB_T`), tallest part on top/bottom.
* Battery length × width × thickness (`BAT_L`, `BAT_W`, `BAT_T`).
* Speaker frame size, depth, hole pitch (`SPK*`).
* EC11 shaft length and flat length (`ENC_SHAFT_L`, `ENC_FLAT_L`), bushing length.
* Tactile switch total height (`TACT_TOTAL_H`).

Print the `front_plate` first: it carries most of the fits (card channel,
button holes, encoder hole, speaker fence). With the carrier, one cartridge
and one button you can test whether your printer's tolerances suit the
0.25–0.5 mm clearances before printing the body.
