# Ullibox firmware

Firmware for the LOLIN S3 Pro (ESP32‑S3). Built with PlatformIO
(`pio run -d firmware`); every GitHub release contains the finished files.

## Flashing

**Easiest (browser, nothing to install):** open
<https://espressif.github.io/esptool-js/> in Chrome or Edge, connect the board
by USB‑C, click *Connect*, choose the port, add
`ullibox-firmware-full.bin` at address **0x0** and click *Program*.

**Command line:**

```
pip install esptool
esptool --chip esp32s3 write-flash 0x0 ullibox-firmware-full.bin
```

**From source:** `pio run -d firmware -t upload`.

If the board isn't recognised (e.g. after a crash), hold the **BOOT** button,
press **RST**, release BOOT – it is then in download mode. For the very
first flash you may have to do this as well. Later updates only need
`ullibox-firmware-update.bin` at **0x10000**, or `pio run -t upload`.

## SD card layout

Format the microSD card as **FAT32**.

```
/cards/04A1B2C3D4E5F6/01 Chapter one.mp3    ← one folder per card (UID)
/cards/04A1B2C3D4E5F6/02 Chapter two.mp3
/cards/04A1B2C3D4E5F6/name.txt              ← optional, shown on the web page
/cards.txt                                  ← optional aliases, see below
/last_card.txt                              ← UID of the last card inserted
```

* Insert an unknown card once: the box blinks **white** and creates
  `/cards/<UID>/`. Copy the audio files into that folder (`last_card.txt`
  tells you which one is new).
* Files play in alphabetical order – number them `01 …`, `02 …`.
* Formats: mp3, m4a/aac, wav, flac, ogg, opus.
* Optional `/cards.txt` to point a card at any folder:
  `04A1B2C3D4E5F6 = /Stories/Benjamin Bluemchen`

## Using the box

| Control | Action |
|---|---|
| Insert card | plays, resumes where it stopped last time |
| Remove card | stops and remembers the position |
| ▶ (red) | play / resume · hold 1 s: next track |
| ❚❚ (blue) | pause · hold 1 s: previous track · hold 3 s: switch off |
| Knob turn | volume (capped, see below) |
| Play hold 5 s | Wi‑Fi upload on/off (with an EC11 encoder: hold the knob instead; knob push = play / pause) |

The box switches itself off after 5 minutes without playback and at low
battery. Any button wakes it up; plugging in USB wakes it to show the charge
state.

## Copying files

**USB (fastest):** connect the box to a computer or phone with USB‑C. It
appears as a drive (LED blue) and playback stops. Eject the drive when done –
the box goes back to normal and keeps charging.

**Wi‑Fi:** hold Play for 5 s (LED purple; with an encoder: hold the knob). Join the Wi‑Fi
`Ullibox-XXXX` (password in `include/config.h`, default `ullibox123`) and
open <http://192.168.4.1>. Upload files per card, name cards, delete files.
Hold Play again for 5 s or wait 15 minutes to leave Wi‑Fi mode.

## LED

| Colour | Meaning |
|---|---|
| short green blink every 3 s | on, no card |
| dim green | card inserted, paused |
| slowly pulsing green | playing |
| white flash | new card – copy files into its folder |
| orange pulsing | charging (USB plugged in) |
| steady green on USB | fully charged |
| blue | USB drive mode |
| purple pulsing | Wi‑Fi upload mode |
| red blink every 2 s | battery low |
| 3 × red | switching off |
| fast red blinking | no SD card / card unreadable |

## Settings

All in `include/config.h`: pins, **maximum volume** (`VOLUME_MAX`, default 13
of 21 – raise it carefully, children's hearing is sensitive), start volume,
sleep timeout, battery thresholds, Wi‑Fi password.

## Libraries

* [ESP32-audioI2S](https://github.com/schreibfaul1/ESP32-audioI2S) 4.0.1
  (GPL‑3.0; its author asks for private, non-commercial use)
* [MFRC522](https://github.com/miguelbalboa/rfid) 1.4.9 (Unlicense)
