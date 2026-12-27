[LOLIN S3 Pro]:Parts.yaml#LOLIN
[amplifier]:Parts.yaml#Amp
[battery]:Parts.yaml#Battery
[foam tape]:Parts.yaml#Tape
[470 µF capacitor]:Parts.yaml#C470u
[JST pigtails]:Parts.yaml#JSTPigtail
[microSD card]:Parts.yaml#SD
[multimeter]:Parts.yaml#Multimeter

# Electronics into the body

{{BOM}}

## Board, amplifier, battery {pagestep}

![](images/step_07.png)

* Press the [LOLIN S3 Pro]{Qty: 1} into its cradle at the bottom left, the
  USB-C socket through the opening in the left wall.
* Stick the [amplifier]{Qty: 1} into its frame next to the speaker with
  [foam tape]{Qty: 1}.
* Put the [battery]{Qty: 1} into its pocket at the bottom right, also on
  foam tape. Never squeeze or pierce a LiPo. Don't plug it in yet.

## Wire everything {pagestep}

![](images/wiring.png)

* Solder the [470 µF capacitor]{Qty: 1} across VIN and GND of the amplifier
  (mind the polarity).
* Make a Y-cable from the [JST pigtails]{Qty: 1}: the battery plugs into the
  board as usual, the branch feeds the amplifier VIN and the sense board.
* Connect everything as in the diagram. Route the battery lead along the
  top edge of the board, not across its antenna end on the right.

## Check before power {pagestep}

With the [multimeter]{Qty: 1, Cat: tool}: no short between BAT+ and GND,
the battery plug polarity matches the board (red = +), and the reader gets
3.3 V, not 5 V. Then plug in the battery.

## Firmware and test {pagestep}

Put the [microSD card]{Qty: 1} (FAT32) into the board. Flash the firmware
as described in the
[firmware guide](https://github.com/ReggaeUlli/ullibox/blob/main/firmware/README.md#flashing),
then test: LED lights up, a new cartridge flashes white, the box shows up
as a USB stick.
