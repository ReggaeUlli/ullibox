# Ullibox

## Needed Hardware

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
- 1× 5-V-Boost-Wandler für den Verstärker
- 1x JST-PH 2.0 akku-plug: to connect power

### Storage

- 1× microSD-Modul: Allow for File storage of audio files
- 1× 32/64-GB microSD

### Audio

- 1× MAX98357A I²S-Modul
- 1× 4-Ω / 3-W-Lautsprecher
- Sicherung/Schutzbeschaltung
- Kondensatoren für Audio/Versorgung

## Circuit Diagram

     ┌──────────────┐
     │    USB-C     │
     │  5V + D+/D-  │
     └──────┬───────┘
            │
    ┌───────┴───────────┐
    │                   │
Charger              ESP32-S3
    │                   │
   LiPo                 │
    │                   │
    │          ┌────────┼────────┐
    │          │        │        │
    │         NFC       SD      I²S
    │          │        │        │
    │        RC522     MP3    MAX98357A
    │                              │
    └──────────────────────────────┤
                                   │
                                4 Ω Speaker

## Software

- Webapp, or mobile app. Should allow for file transfer over wifi, (ullibox creates access point or in same wifi) or to sync with a given media server
