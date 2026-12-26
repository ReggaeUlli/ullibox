# Design your own Ullibox

The inside of the Ullibox never changes: board, battery, reader, speaker,
amp, buttons and knob always sit in the same place. Everything you see from
the outside can be changed. Three ways, from easy to ambitious:

## 1. Paint a theme

Print `body_<theme>`, `front_plate_<theme>` and `volume_knob_<theme>` in white
and paint them. The engraved lines (0.5 mm deep) are painting guides. Use
acrylic paints made for toys (EN 71-3) and a water-based clear coat.
Painting ideas: [themes.png](themes.png).

## 2. Make a new theme in `hardware-design.py`

A theme is three small things in [hardware-design.py](../hardware-design.py):

| What | Where | Example |
|---|---|---|
| Name | `THEMES` | `("basis", "bagger", "elefant", "dino")` |
| Handle outline (2D, seen from the front) | `handle_outline()` | arch, excavator arm, trunk |
| Engraved painting guides on the front | `decor_lines()` | crawler track, ear, eye |
| Knob decoration | end of `build_knob()` | wheel hub, toenails |

Rules for the handle:

* It starts at the right wall (`x = HANDLE_X0`) and is attached **at both
  ends** – that makes it strong.
* Keep both ends between `y ≈ 8` and `y ≈ 93` (the straight part of the wall)
  and at least 12 mm thick there.
* Leave a gap of about 19 mm for little fingers.
* Stay within a 220 × 220 mm bed (about 70 mm to the right of the box).
* No electronics in the handle: if it breaks, you just print a new body.

Then run:

```
python hardware-design.py --check-only   # fit check for every theme
python hardware-design.py --theme dino   # build and show it
xvfb-run python tools/render_themes.py    # painted concept renders (add a colour scheme for your theme)
```

The fit check also checks the print bed size and that the bumper and the
USB-C plug still fit.

## 3. Design a completely new case

Use any CAD program you like. `ullibox_assembly.step` (in every release, or
`output/` after a build) contains all electronic parts and their keep-out
volumes in the right place, plus the reference case. Build your own shell
around it. Things to keep:

* USB-C reachable from the outside (left side), cable plug fully engaged
* 10 mm free around the Wi-Fi antenna end of the board, no metal near it
* the card guide with the reader right behind it (the NFC range is short)
* a grille in front of the speaker
* no small parts a child can pull off, nothing that opens without a tool

## Share it

Made something? Open an issue with a photo and the files. Pull requests with
new themes are welcome. Everything here is GPL-3.0, so your remix stays open
as well.
