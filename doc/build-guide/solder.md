[soldering iron]:Parts.yaml#SolderingIron
[side cutter]:Parts.yaml#SideCutter
[perfboard]:Parts.yaml#Perfboard
[tactile switches]:Parts.yaml#Switch
[100 kΩ resistors]:Parts.yaml#R100k
[100 nF capacitor]:Parts.yaml#C100n
[68 Ω resistors]:Parts.yaml#R68
[RGB LED]:Parts.yaml#LED
[RC522 NFC reader]:Parts.yaml#RC522
[wire]:Parts.yaml#Wire

# Solder the small boards

{{BOM}}

Keep the [wiring diagram](images/wiring.png) open while you solder. All
wires about 10 cm long, trim them later. Use a [soldering iron]{Qty: 1, Cat: tool},
a [side cutter]{Qty: 1, Cat: tool} and [wire]{Qty: 1}.

## Button board {pagestep}

Cut a [perfboard]{Qty: 2} to 41 × 28 mm and solder two
[tactile switches]{Qty: 2} 23 mm apart. Drill or widen two M2 holes 20.5 mm
from the left edge, 3 mm and 25 mm from the bottom. Each switch goes between
its own wire (Play, Pause) and a shared GND wire.

## Sense board {pagestep}

On a small piece of perfboard, about 20 × 30 mm, solder five
[100 kΩ resistors]{Qty: 5} and the [100 nF capacitor]{Qty: 1}:

* Battery: BAT+ → 100 kΩ → *BAT/2 out* → 100 kΩ → GND, 100 nF from
  *BAT/2 out* to GND.
* USB: VIN → two 100 kΩ in parallel → *USB sense out* → 100 kΩ → GND.

Five wires: BAT/2 out, USB sense out, VIN, GND, BAT+.

## Status LED {pagestep}

Solder one [68 Ω resistors]{Qty: 3} into each colour leg of the
[RGB LED]{Qty: 1} (R, G, B), shrink tube over them. The longest leg is the
common anode: wire it to 3V3 (not GND).

## NFC reader {pagestep}

Do **not** fit the pin header of the [RC522 NFC reader]{Qty: 1}. Solder the
wires into the header holes from the component side so the back stays flat.
Solder one [100 kΩ resistors]{Qty: 1} from SDA to 3.3V right on the reader.
