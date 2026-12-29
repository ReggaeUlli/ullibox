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

* **Bigger box: 146 × 100 × 30 mm** (was 120 × 78 × 32). The old interior was
  only 12 mm deep and the battery, speaker, amp, charger and switches were not
  modelled. A 2500–3000 mAh LiPo (50 × 60 mm) and a 40 mm speaker (20 mm deep) do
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
  kids, push = play/pause). The 36 mm knob is larger than a small-parts test
  cylinder and locked with an M3 × 12 screw from the side.
* **Layout:** board bottom left (USB‑C through the left wall), battery
  bottom right, amp between the card guide and the speaker – the right side
  stays free for the carrying handle.
* **Wi‑Fi antenna:** 10 mm free space between the ESP32 antenna and the
  battery, checked by the fit check. Route the battery lead along the top
  edge of the board, not across the antenna end.
* **Cartridge slot:** the card slides in from the top as before, but the
  channel floor is now a separate *NFC carrier* plate. The RC522 is mounted
  back-side-up directly behind it, so the tag is ~3 mm from the antenna.
* **Fit check:** every electronic part has a keep-out volume; the script fails
  if anything collides.

## Parts list

See [parts-list.md](parts-list.md).

## Wiring

![Wiring diagram](wiring/ullibox.png)

The diagram is drawn with [WireViz](https://github.com/wireviz/WireViz) from
[wiring/ullibox.yml](wiring/ullibox.yml) – change the YAML and run
`wireviz doc/wiring/ullibox.yml` (needs Graphviz) to update it. Wire colours
are suggestions; GND is always black, power red.

All signals are 3.3 V. The SPI bus is shared between the board's own microSD
slot and the RC522.

| Function | Part pin | ESP32‑S3 GPIO | Comment |
|---|---|---|---|
| SPI SCK | RC522 SCK | 12 | shared with the onboard SD slot |
| SPI MOSI | RC522 MOSI | 11 | shared |
| SPI MISO | RC522 MISO | 13 | shared |
| SD card CS | (onboard) | 46 | fixed by the board |
| RC522 chip select | RC522 SDA | 10 | 100 kΩ pull-up to 3V3 |
| RC522 reset / power-down | RC522 RST | 9 | pull low in sleep (≈ µA) |
| I²S bit clock | amp BCLK | 15 | |
| I²S word select | amp LRC | 16 | |
| I²S data | amp DIN | 17 | |
| Amp shutdown | amp SD | 18 | low = off; high = left channel → send mono data |
| Play button | switch → GND | 4 | internal pull-up, wake from deep sleep |
| Pause button | switch → GND | 5 | internal pull-up, wake from deep sleep |
| Encoder A / B | EC11 A, B → GND common | 6, 7 | internal pull-ups |
| Encoder push | EC11 SW → GND | 8 | |
| Status LED red / green / blue | RGB LED via 3 × 68 Ω | 14, 21, 47 | common anode (long leg) → 3V3, PWM, LOW = on |
| Battery voltage | 100 k / 100 k divider | 1 | ADC1, reads half of V_BAT |
| USB power sense | divider from the board's **VIN** pin: 2 × 100 k in parallel (top) / 100 k (bottom) | 2 | ~3.2 V when USB is plugged in; wakes the box and shows the charge state |

Power:

* LiPo → battery connector of the LOLIN board (charged over USB‑C, 500 mA,
  ≈ 6–7 h from empty).
* Amp VIN and the divider come straight from the battery + (JST‑PH pigtail
  splice in the battery lead). 470 µF across amp VIN/GND. The amp then
  delivers ~1.5 W into 4 Ω – loud enough for a child's room.
* The status LED runs from 3.3 V GPIOs (no addressable LED: they need ≥ 4.5 V).
* The 3.3 V regulator on the board (ME6211) needs some headroom: below about
  3.5 V battery the firmware should stop playback and go to sleep.
* RC522 VCC → 3V3 pin of the board (never 5 V).
* GPIOs 9 and 10 are on the board's I²C connector, which we don't use.
  Avoid 0, 3, 45, 46 (strapping), 19/20 (USB), 35–37 (PSRAM) and 38 (onboard
  RGB LED).

Init order for the shared SPI bus: keep RC522 CS high (pull-up), initialise
the SD card first, then the RC522. Use a mutex around SPI access and run the
RC522 at ≤ 10 MHz.

Before wiring the USB sense divider, measure the board's VIN pin: it should be
~5 V with USB plugged in and ~0 V on battery only. If it shows battery voltage
without USB, leave the divider out – everything else works, only the charge
LED and wake-on-plug-in don't.

There is no hardware power switch: the firmware goes to deep sleep after five
idle minutes (RC522 RST low, amp SD low) and wakes on any button.
With the board's LDO and LEDs the sleep current is probably in the 0.1–1 mA
range, i.e. weeks to months on one charge – measure it on your prototype.

Rough runtime: ESP32 (Wi‑Fi off) ~40 mA + RC522 ~15–25 mA + amp ~100–200 mA at
normal volume → 10–15 h of playback per charge.

## Printing

**PETG** recommended (PLA works for a first test fit), 0.4 mm nozzle, 0.2 mm
layers. PETG is tougher when the box is dropped and doesn't soften at 55 °C
like PLA (a car in summer). The body with its handle needs a **220 × 220 mm
bed** (Creality K1, Prusa MK4, Bambu A1/P1); all other parts are small.

### Themes

Body, front plate and knob come in three themes – print one set:

| Theme | Handle (part of the body) | Front plate | Knob |
|---|---|---|---|
| `basis` | round arch | plain | grip ridges |
| `bagger` | excavator arm with bucket | engraved crawler track and cab | wheel with hub and bolts |
| `elefant` | trunk | engraved ear, eye, smile, tail | foot with three toenails |

The engraved lines are 0.5 mm deep painting guides. Print in white and paint
with acrylic paint, then a water-based clear coat. Use paints made for toys
(EN 71-3). Painting ideas: [doc/themes.png](themes.png).

![Painting ideas](themes.png)

The STL files in `output/stl/` are already rotated into print orientation.

| Part | Orientation (already in the STL) | Supports | Notes |
|---|---|---|---|
| `body_<theme>` | floor down | none | 15 % infill is fine; the handle lies flat on the bed, so its layers run along the arch – use 4 perimeters there |
| `front_plate_<theme>` | face down | none | the screw bosses are 25 mm tall columns – use 3 perimeters |
| `nfc_carrier` | card side down | none | 100 % infill (it's thin) |
| `button_play`, `button_pause` | top down | none | the 2 mm flange overhang prints fine |
| `volume_knob_<theme>` | as is | none | the locking-screw hole is horizontal; the M3 screw cuts its own thread in PETG |
| `cartridge` | back down | none | print one per story, add a label in the front recess. The slot on the left edge makes a spring finger that clicks into the slot – 100 % infill |
| `bumper_tpu` | back lip down | none | **TPU 95A**, 20–30 mm/s, retraction low or off. The front lip is a 2 mm overhang, TPU handles that. C-shaped: open on the right, where the handle sits |

## Assembly

The illustrated step-by-step version is the
[build guide](https://reggaeulli.github.io/ullibox/bauplan/) (source in
[build-guide/](build-guide/), pictures rendered from the CAD with
`tools/render_steps.py`).

1. **RC522:** do *not* fit the pin header. Solder 8 cm wires into the header
   holes **from the component side** and keep the back flat. Push the board
   (back side first) onto the four pegs of the NFC carrier and melt the peg
   tips with a soldering iron.
2. Screw the carrier onto the guide rails of the front plate (4 × M2). Slide a
   cartridge in: it disappears completely in the slot and clicks in at the
   bottom. To take it out, push it up with your thumb on the grooves in the
   window.
3. **Speaker:** place it into the square fence over the four pegs and melt
   the peg tips with a soldering iron, like the RC522 (trim long tips first).
4. **Buttons:** insert both caps from the inside, then screw the switch board
   onto the two standoffs (switch actuators centred under the caps).
5. **Encoder:** from behind through the hole in the floor of the round well,
   nut on the well floor. Push the knob on and tighten an M3 × 12 countersunk
   screw (the same as for the case) through the side hole onto the flat of the
   shaft. The knob sits in the well: knocks from the side land on the well
   wall, and pressing hard lands on the well floor right after the switch has
   clicked, so the encoder is never the part that takes the hit.
6. **LED:** press it into the holder tube from inside, a drop of hot glue.
7. **Body:** press the LOLIN board into the cradle, USB‑C through the opening
   in the left wall. Stick the amp into its frame with foam tape. Put the battery into
   its pocket (foam tape, never squeeze or pierce a LiPo).
8. Wire everything (table above), flash a test firmware, test.
9. Close with 4 × M3 × 12 from the back.
10. **Bumper:** stretch the TPU bumper over the box, back lip first, then
    roll it over the front edge. It wraps top, left, bottom and the
    lower right corner; the handle protects the right side. Card slot and
    USB-C stay open.

Only two screw types in total: 5 × M3 × 12 countersunk and 6 × M2 × 6
self-tapping.

## Child safety

* **Drops and knocks:** a TPU bumper wraps all edges and corners. Nothing
  sticks out except the knob (about 10 mm, sunk into a well that takes side
  knocks and hard presses instead of the encoder) and the buttons (2.5 mm).
  The cartridge sits completely inside.
* **No shock risk:** the highest voltage anywhere is 5 V (USB) / 4.2 V
  (battery), nothing connects to mains power.
* **Small parts:** buttons are held by a flange from inside, the knob (36 mm)
  is larger than the 31.7 mm small-parts test cylinder and screwed on,
  cartridges are 58 × 49.5 mm and sit completely inside the box, the LED is glued in flush. The box only opens
  with a screwdriver.
* **Battery:** use a LiPo with protection board. The board's charger has no
  temperature sensor – charge on a shelf or desk, not in a bed or under a
  blanket. The battery sits in its own pocket; never squeeze or pierce it.
* **Hearing:** the firmware caps the volume (`VOLUME_MAX` in
  `firmware/include/config.h`).
* **Material:** PETG (see printing).
* This is a homemade device for your own family, not a certified toy.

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
