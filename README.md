# Ullibox

Should be a simple, bring your own media music player for kids. Was developed as alternative to tooniebox as they charge 16€ per audio which my parents have plenty at home in form of casettes and cds.

Just as in the Tonniebox we put in nfc tags (here in the form of )

![Current design.](doc/design.png)

![See through version of the design.](doc/design_skeleton.png)

## Hardware

### Logic

- 1× ESP32-S3: Allows to be treated as mass storage when connected to pc for easy file transfer
- 1× RC522: Allows to read NFC chips
- 1× USB-C-Port: Should allow to transfer files and load battery
- 1× RGB-LED: To show status (loading, playing, syncing)
- 2x buttons: one for start/stop each (needed? or start stop via card in/out)
- 1x knob for volume control

### Power

- 1× 3,7-V / 3000-mAh LiPo
- 1× BQ24074-basierte Lade-/Power-Path-Schaltung
- 1x 3.3V Controller
- some resistors/capacitors (really needed?)

### Storage

- 1× microSD-Modul: Allow for File storage of audio files
- 1× 32/64-GB microSD

### Audio

- 1× MAX98357A I²S-Modul
- 1× 4-Ω / 3-W-Lautsprecher
- Sicherung/Schutzbeschaltung

### Circuit Diagram

                              USB-C
                         ┌─────────────┐
              VBUS ──────┤             │
                         │             │
          D+ ──ESD─22R───┤ D+          │
          D- ──ESD─22R───┤ D-          │
                         │             │
        CC1 ──5.1k──GND  ├ CC1         │
        CC2 ──5.1k──GND  ├ CC2         │
                         └──────┬──────┘
                                │
                               VBUS
                                │
                              10µF
                                │
                                ▼
                       ┌────────────────┐
                       │   BQ24074      │
                       │                │
                       │ IN         OUT ├────── SYS
                       │ BAT            │
                       │ TS             │
                       │ ISET           │
                       │ ILIM           │
                       │ ITERM          │
                       │ TMR            │
                       └───┬────────────┘
                           │
                         LiPo
                       3.7V/3000mAh
                           │
                          GND


                 SYS 4.2–4.4V
                     │
             ┌───────┴─────────┐
             │                 │
             ▼                 ▼
       ┌───────────┐      ┌────────────┐
       │ AP2112K   │      │ MAX98357A  │
       │ 3.3V LDO  │      │            │
       └─────┬─────┘      │ VDD ← SYS  │
             │            │            │
            3V3           │ I²S        │
             │            └─────┬──────┘
      ┌──────┼──────┐           │
      │      │      │           │
      ▼      ▼                  ▼
    ESP32  RC522   SD        4Ω SPEAKER
      │
      │
      ├── GPIO19 ───────── USB D-
      ├── GPIO20 ───────── USB D+
      │
      ├── GPIO4-7 ──────── SD
      ├── GPIO15-16 ────── SD
      │
      ├── GPIO8-12 ─────── RC522
      │
      ├── GPIO17 ───────── BCLK
      ├── GPIO18 ───────── LRCLK
      └── GPIO21 ───────── DIN

## Software

- MCU code to handle wifi connection, read out nfc, read files and start/stop music
- Webapp, or mobile app. Should allow for file transfer over wifi, (ullibox creates access point or in same wifi) or to sync with a given media server

## Developmet

All dependencies are in pyproject.toml. Therefore a simple `pip install .`  or `uv sync` should install everything that is needed. For easy development on the hardware side i suggest to use `OCP CAD Viewer` as VSCode extension. After that running `python hardware-design.py` should open an OCP CAD Viewer window and show the design as seen in this screenshot.

![Development using OCP CAD Viewer](doc/OCP-CAD-viewer.png)
