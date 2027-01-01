#!/usr/bin/env python3
"""Ullibox v2 mainboard - parametric PCB design.

Two-layer board for the custom ESP32-S3-WROOM-1 based electronics: module,
USB-C, LiPo charger, power mux, 3.3 V regulator, microSD slot, passives and
board-mount JST connectors for everything off-board (RC522, front buttons,
encoder, status LED, amplifier, battery).

Outputs (written to output/pcb/ by --export):
    ullibox-mainboard.kicad_pcb   editable KiCad layout (placed + netlisted)
    bom.md                        bill of materials
    netlist.csv                   net -> pads
    assembly.svg                  top assembly drawing

Usage:
    python pcb-design.py --check      # run the design checks only
    python pcb-design.py --preview    # print an ASCII top view
    python pcb-design.py --export     # run checks and write output/pcb/

Coordinates are millimetres in board space (origin bottom left, y up).
The KiCad and SVG exports flip y to match their conventions.

The board is placed and netlisted but **not routed** — routing, DRC and
Gerber/drill export are the next step (open the .kicad_pcb in KiCad).

Footprint pad dimensions come from manufacturer datasheets and the public
KiCad reference libraries (Espressif module, GCT USB-C, Molex microSD); see
doc/mainboard.md for sources and the points to verify against the physical
parts before ordering boards.

The design is **not fabricated or tested**.  Read doc/mainboard.md for the
bring-up checklist and the footprint/mechanical items to verify first.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "pcb"

BOARD_W, BOARD_H = 73.0, 51.0
BOARD_T = 1.6
TRACK = 0.25
TRACK_PWR = 0.6
CLEAR = 0.25
VIA_DRILL, VIA_DIA = 0.4, 0.8
POUR_STEP = 0.25
POUR_W = 0.3

# Enclosure fit (see hardware-design.py).  The board sits at enclosure
# (3.0, 2.4); these are board-local keep-outs for tall parts.
# Button perfboard above the board: enclosure x15..56, y10..38 -> board-local
# x12..53, y7.6..35.6.  Parts there must stay below 6.0 mm so they clear the
# perfboard underside.
BUTTONS_TALL = (12.0, 7.6, 53.0, 35.6)
MAX_H_STANDARD = 6.0
MAX_H_OPEN = 12.0

# Net names used by the firmware pin mapping (firmware/include/config.h).
NETS = {
    "GND", "3V3", "VBAT", "VBUS", "VIN", "EN", "BOOT",
    "BTN_PLAY", "BTN_PAUSE", "ENC_A", "ENC_B", "ENC_SW",
    "I2S_BCLK", "I2S_LRC", "I2S_DOUT", "AMP_SD",
    "SPI_SCK", "SPI_MOSI", "SPI_MISO", "SD_CS", "RC522_CS", "RC522_RST",
    "LED_R", "LED_G", "LED_B", "VBAT_SENSE", "VBUS_SENSE",
    "USB_DM", "USB_DP", "CC1", "CC2", "PROG", "CHRG", "CHRG_LED",
}
POWER_NETS = {"GND", "3V3", "VBAT", "VBUS", "VIN"}


# ---------------------------------------------------------------------------
# Footprints: pads as (number, x, y, sx, sy, drill[, rot]) in footprint coords.
# SMD pads have drill None.  Repeated pad numbers are listed multiple times.
# ---------------------------------------------------------------------------


def _module_pads():
    pads = []
    for i, n in enumerate(range(1, 15)):  # left edge, pins 1-14
        pads.append((str(n), -8.75, -8.26 + i * 1.27, 1.5, 0.9, None, 0))
    for i, n in enumerate(range(15, 27)):  # top edge, pins 15-26 (pads rotated 90)
        pads.append((str(n), -6.985 + i * 1.27, 9.5, 1.5, 0.9, None, 90))
    for i, n in enumerate(range(27, 41)):  # right edge, pins 27-40 (pads rotated 180)
        pads.append((str(n), 8.75, 8.25 - i * 1.27, 1.5, 0.9, None, 180))
    for ix in range(4):  # pin 41: exposed thermal pad (GND)
        for iy in range(3):
            pads.append(("41", -2.9 + ix * 1.4, -1.94 + iy * 1.4, 0.9, 0.9, None, 180))
    return pads


def _usb_c_pads():
    # GCT USB4085, USB 2.0 right-angle through-hole receptacle.
    a = [("A1", 0.0), ("A4", 0.85), ("A5", 1.7), ("A6", 2.55),
         ("A7", 3.4), ("A8", 4.25), ("A9", 5.1), ("A12", 5.95)]
    b = [("B12", 0.0), ("B9", 0.85), ("B8", 1.7), ("B7", 2.55),
         ("B6", 3.4), ("B5", 4.25), ("B4", 5.1), ("B1", 5.95)]
    pads = [(n, x, 0.0, 0.7, 0.7, 0.4) for n, x in a]
    pads += [(n, x, 1.35, 0.7, 0.7, 0.4) for n, x in b]
    for x, y, dy in ((-1.35, 0.98, 2.4), (7.3, 0.98, 2.4),
                     (-1.35, 4.36, 1.7), (7.3, 4.36, 1.7)):
        pads.append(("S1", x, y, 0.9, dy, 1.4))
    return pads


def _microsd_pads():
    # Molex 104031-0811.  Pads 1-8 are card contacts, 9-11 shell anchors (GND).
    pads = [(str(i + 1), -3.105 + i * 1.1, -5.45, 0.85, 1.1, None) for i in range(8)]
    pads += [("9", -5.74, 0.7, 1.2, 1.0, None), ("10", -5.74, 4.4, 1.2, 1.0, None),
             ("11", 5.755, -5.1, 1.17, 1.8, None), ("11", -5.565, -5.325, 1.55, 1.35, None),
             ("11", -2.24, 5.375, 1.9, 1.35, None), ("11", 3.73, 5.375, 1.9, 1.35, None)]
    return pads


def _sot23_pads():
    return [("1", -1.0, -0.95, 0.9, 0.8, None), ("2", -1.0, 0.95, 0.9, 0.8, None),
            ("3", 1.0, 0.0, 0.9, 0.8, None)]


def _sot23_5_pads():
    return [("1", -1.137, -0.95, 1.32, 0.6, None), ("2", -1.137, 0.0, 1.32, 0.6, None),
            ("3", -1.137, 0.95, 1.32, 0.6, None), ("4", 1.137, 0.95, 1.32, 0.6, None),
            ("5", 1.137, -0.95, 1.32, 0.6, None)]


def _button_pads():
    return [("1", 0.0, 0.0, 2.0, 2.0, 1.1), ("1", 6.5, 0.0, 2.0, 2.0, 1.1),
            ("2", 0.0, 4.5, 2.0, 2.0, 1.1), ("2", 6.5, 4.5, 2.0, 2.0, 1.1)]


def _jst_pads(n):
    return [(str(i + 1), i * 2.0, 0.0, 1.6, 1.6, 0.9) for i in range(n)]


def _axial_pads():
    # DO-41 Schottky, leads formed to 5.08 mm pitch.
    return [("1", -2.54, 0.0, 1.6, 1.6, 0.8), ("2", 2.54, 0.0, 1.6, 1.6, 0.8)]


def _radial_pads(pitch):
    return [("1", 0.0, 0.0, 1.6, 1.6, 0.8), ("2", pitch, 0.0, 1.6, 1.6, 0.8)]


def _r_0805_pads():
    return [("1", -0.9125, 0.0, 1.025, 1.4, None), ("2", 0.9125, 0.0, 1.025, 1.4, None)]


def _c_0805_pads():
    return [("1", -0.95, 0.0, 1.0, 1.45, None), ("2", 0.95, 0.0, 1.0, 1.45, None)]


def _led_pads():
    return [("1", 0.0, 0.0, 1.6, 1.6, 0.8), ("2", 2.54, 0.0, 1.6, 1.6, 0.8)]


def _mount_pad():
    return [("MP", 0.0, 0.0, 0.0, 0.0, 3.2)]


FOOTPRINTS = {
    "module": {"pads": _module_pads(), "body": (-9.0, -15.75, 9.0, 9.75),
               "height": 3.1, "antenna": (-9.0, -15.75, 9.0, -9.0)},
    "usb_c": {"pads": _usb_c_pads(), "body": (-1.62, -0.68, 7.57, 8.73),
              "height": 7.5},
    "microsd": {"pads": _microsd_pads(), "body": (-6.5, -6.5, 6.5, 6.5), "height": 2.2},
    "tp4054": {"pads": _sot23_5_pads(), "body": (-1.6, -1.6, 1.6, 1.6), "height": 1.1},
    "me6211": {"pads": _sot23_5_pads(), "body": (-1.6, -1.6, 1.6, 1.6), "height": 1.1},
    "cj2301": {"pads": _sot23_pads(), "body": (-1.3, -1.3, 1.3, 1.3), "height": 1.1},
    "button": {"pads": _button_pads(), "body": (-0.75, -0.75, 7.25, 5.25), "height": 4.3},
    "jst2": {"pads": _jst_pads(2), "body": (-1.0, -1.0, 3.0, 1.0), "height": 6.0},
    "jst4": {"pads": _jst_pads(4), "body": (-1.0, -1.0, 7.0, 1.0), "height": 6.0},
    "jst6": {"pads": _jst_pads(6), "body": (-1.0, -1.0, 11.0, 1.0), "height": 6.0},
    "jst8": {"pads": _jst_pads(8), "body": (-1.0, -1.0, 15.0, 1.0), "height": 6.0},
    "jst10": {"pads": _jst_pads(10), "body": (-1.0, -1.0, 19.0, 1.0), "height": 6.0},
    "d_axial": {"pads": _axial_pads(), "body": (-3.0, -1.3, 3.0, 1.3), "height": 2.5},
    "r_0805": {"pads": _r_0805_pads(), "body": (-1.0, -0.625, 1.0, 0.625), "height": 0.6},
    "c_0805": {"pads": _c_0805_pads(), "body": (-1.0, -0.625, 1.0, 0.625), "height": 0.6},
    "c_radial5": {"pads": _radial_pads(5.0), "body": (-1.5, -1.5, 6.5, 1.5), "height": 5.0},
    "led": {"pads": _led_pads(), "body": (-1.0, -1.0, 3.54, 1.0), "height": 5.0},
    "mount": {"pads": _mount_pad(), "body": (-1.6, -1.6, 1.6, 1.6), "height": 0.0},
}


# ---------------------------------------------------------------------------
# Placement.  rot is a multiple of 90 degrees, counterclockwise in board space.
# pads maps footprint pad number to net name; a list assigns repeated pads in
# order.  Pads not listed stay unconnected (NC).
# ---------------------------------------------------------------------------


@dataclass
class Component:
    ref: str
    footprint: str
    x: float
    y: float
    rot: int = 0
    pads: dict = field(default_factory=dict)


COMPONENTS = [
    # ESP32-S3-WROOM-1.  rot=270 puts the antenna at the left board edge (the
    # enclosure antenna keep-out then runs out through the left wall) and the
    # dense pin 1..14 row facing up into the clear fan-out corridor.
    Component("U3", "module", 15.75, 23.0, rot=270, pads={
        "1": "GND", "2": "3V3", "3": "EN", "4": "BTN_PLAY", "5": "BTN_PAUSE",
        "6": "ENC_A", "7": "ENC_B", "8": "I2S_BCLK", "9": "I2S_LRC",
        "10": "I2S_DOUT", "11": "AMP_SD", "12": "ENC_SW",
        "13": "USB_DM", "14": "USB_DP",
        "16": "SD_CS", "17": "RC522_RST", "18": "RC522_CS",
        "19": "SPI_MOSI", "20": "SPI_SCK", "21": "SPI_MISO",
        "22": "LED_R", "23": "LED_G", "24": "LED_B",
        "27": "BOOT", "38": "VBUS_SENSE", "39": "VBAT_SENSE",
        "40": "GND", "41": "GND",
    }),
    # USB-C on the left board edge, high up, clear of the antenna keep-out.
    # rot=90 puts the footprint PCB-edge line (y=6.1) on the board edge x=0.
    Component("J1", "usb_c", 6.1, 39.62, rot=90, pads={
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
        "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
        "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B7": "USB_DP",
        "A7": "USB_DM", "B6": "USB_DM",
    }),
    # microSD slot right of the module, contacts facing the module pins.
    Component("J2", "microsd", 44.0, 26.9, rot=270, pads={
        "2": "SD_CS", "3": "SPI_MOSI", "4": "3V3", "5": "SPI_SCK",
        "6": "GND", "7": "SPI_MISO",
        "9": "GND", "10": "GND", "11": "GND",
    }),
    # Flash buttons, just outside the module fan-out corridors.
    Component("SW1", "button", 26.0, 36.0, rot=0, pads={"1": "EN", "2": "GND"}),
    Component("SW2", "button", 28.0, 8.0, rot=0, pads={"1": "BOOT", "2": "GND"}),
    # LiPo charger and 3.3 V regulator, bottom right.
    Component("U2", "tp4054", 56.0, 10.0, rot=0, pads={
        "1": "CHRG", "2": "GND", "3": "VBAT", "4": "VBUS", "5": "PROG",
    }),
    Component("U1", "me6211", 64.0, 10.0, rot=0, pads={
        "1": "VIN", "2": "GND", "3": "VIN", "5": "3V3",
    }),
    # P-channel power mux, gate driven by VBUS.
    Component("Q1", "cj2301", 56.0, 4.0, rot=0, pads={
        "1": "VBUS", "2": "VBAT", "3": "VIN",
    }),
    # USB Schottky diode, anode to VBUS, cathode (band) to VIN.
    Component("D1", "d_axial", 64.0, 4.0, rot=0, pads={"1": "VBUS", "2": "VIN"}),
    # Battery input at the right edge, next to the battery.
    Component("J3", "jst2", 70.0, 4.0, rot=90, pads={"1": "VBAT", "2": "GND"}),
    # RC522 reader + front button link along the top edge.
    Component("J4", "jst10", 40.0, 48.0, rot=0, pads={
        "1": "3V3", "2": "GND", "3": "SPI_SCK", "4": "SPI_MOSI", "5": "SPI_MISO",
        "6": "RC522_CS", "7": "RC522_RST", "8": "BTN_PLAY", "9": "BTN_PAUSE",
        "10": "GND",
    }),
    # Amplifier link (I2S + shutdown + supply), top right.
    Component("J5", "jst6", 60.0, 44.0, rot=0, pads={
        "1": "I2S_BCLK", "2": "I2S_LRC", "3": "I2S_DOUT", "4": "AMP_SD",
        "5": "VBAT", "6": "GND",
    }),
    # Encoder + status LED link, right edge.
    Component("J7", "jst8", 71.0, 21.0, rot=90, pads={
        "1": "LED_R", "2": "LED_G", "3": "LED_B", "4": "3V3",
        "5": "ENC_A", "6": "ENC_B", "7": "ENC_SW", "8": "GND",
    }),
    # EN pull-up and auto-reset capacitor, by the EN button.
    Component("R1", "r_0805", 35.0, 36.0, rot=0, pads={"1": "3V3", "2": "EN"}),
    Component("C9", "c_0805", 35.0, 39.0, rot=0, pads={"1": "EN", "2": "GND"}),
    # BOOT pull-up, by the BOOT button.
    Component("R2", "r_0805", 28.0, 15.0, rot=0, pads={"1": "3V3", "2": "BOOT"}),
    # USB-C CC pull-downs (5.1k), below the receptacle.
    Component("R3", "r_0805", 3.0, 34.5, rot=0, pads={"1": "CC1", "2": "GND"}),
    Component("R4", "r_0805", 3.0, 36.5, rot=0, pads={"1": "CC2", "2": "GND"}),
    # Charger programming resistor 2k = 500 mA, and charge indicator LED.
    Component("R5", "r_0805", 60.0, 13.0, rot=0, pads={"1": "PROG", "2": "GND"}),
    Component("R6", "r_0805", 48.0, 14.0, rot=0, pads={"1": "3V3", "2": "CHRG_LED"}),
    Component("D2", "led", 52.0, 14.0, rot=0, pads={"1": "CHRG_LED", "2": "CHRG"}),
    # Battery divider: VBAT -> 100k -> VBAT_SENSE -> 100k -> GND, 100 nF.
    Component("R7", "r_0805", 12.0, 3.0, rot=0, pads={"1": "VBAT", "2": "VBAT_SENSE"}),
    Component("R8", "r_0805", 16.0, 3.0, rot=0, pads={"1": "VBAT_SENSE", "2": "GND"}),
    Component("C1", "c_0805", 14.0, 6.0, rot=0, pads={"1": "VBAT_SENSE", "2": "GND"}),
    # USB power sense divider: VBUS -> 2 x 100k parallel -> VBUS_SENSE -> 100k -> GND.
    Component("R9", "r_0805", 12.0, 9.0, rot=0, pads={"1": "VBUS", "2": "VBUS_SENSE"}),
    Component("R10", "r_0805", 16.0, 9.0, rot=0, pads={"1": "VBUS", "2": "VBUS_SENSE"}),
    Component("R11", "r_0805", 14.0, 12.0, rot=0, pads={"1": "VBUS_SENSE", "2": "GND"}),
    # Regulator and charger capacitors (ceramic).
    Component("C2", "c_0805", 68.0, 10.0, rot=0, pads={"1": "VIN", "2": "GND"}),
    Component("C3", "c_0805", 68.0, 13.0, rot=0, pads={"1": "3V3", "2": "GND"}),
    Component("C4", "c_0805", 52.0, 10.0, rot=0, pads={"1": "VBUS", "2": "GND"}),
    Component("C5", "c_0805", 52.0, 4.0, rot=0, pads={"1": "VBAT", "2": "GND"}),
    # Module 3V3 decoupling, in the fan-out corridor (routed around).
    Component("C7", "c_0805", 8.76, 40.0, rot=90, pads={"1": "3V3", "2": "GND"}),
    Component("C8", "c_0805", 11.5, 40.0, rot=90, pads={"1": "3V3", "2": "GND"}),
    # Board mounting holes (NPTH), M2 screws into printed standoffs.
    Component("MP1", "mount", 4.0, 4.0, rot=0),
    Component("MP2", "mount", 28.0, 4.0, rot=0),
    Component("MP3", "mount", 69.0, 48.0, rot=0),
    Component("MP4", "mount", 66.0, 28.0, rot=0),
]


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------


def rot_point(x, y, rot):
    r = rot % 360
    if r == 0:
        return x, y
    if r == 90:
        return -y, x
    if r == 180:
        return -x, -y
    if r == 270:
        return y, -x
    raise ValueError(f"rotation must be a multiple of 90, got {rot}")


@dataclass
class Pad:
    ref: str
    num: str
    index: int
    x: float
    y: float
    sx: float
    sy: float
    drill: float | None
    net: str

    @property
    def key(self):
        return f"{self.ref}.{self.num}" if self.index == 0 else f"{self.ref}.{self.num}#{self.index}"

    @property
    def through_hole(self):
        return self.drill is not None and self.drill > 0

    @property
    def radius(self):
        return max(self.sx, self.sy, self.drill or 0) / 2


def placed_pads():
    pads = []
    for comp in COMPONENTS:
        fp = FOOTPRINTS[comp.footprint]
        counters = {}
        for pad_def in fp["pads"]:
            num, px, py, sx, sy, drill = pad_def[:6]
            pad_rot = pad_def[6] if len(pad_def) > 6 else 0
            idx = counters.get(num, 0)
            counters[num] = idx + 1
            rx, ry = rot_point(px, py, comp.rot)
            if (comp.rot + pad_rot) % 180 == 90:
                sx, sy = sy, sx
            net = comp.pads.get(num, "")
            if isinstance(net, list):
                net = net[idx] if idx < len(net) else ""
            pads.append(Pad(comp.ref, num, idx, comp.x + rx, comp.y + ry,
                            sx, sy, drill, net))
    return pads


def component_body(comp):
    x0, y0, x1, y1 = FOOTPRINTS[comp.footprint]["body"]
    corners = [rot_point(x, y, comp.rot) for x, y in
               ((x0, y0), (x0, y1), (x1, y0), (x1, y1))]
    xs = [comp.x + p[0] for p in corners]
    ys = [comp.y + p[1] for p in corners]
    return min(xs), min(ys), max(xs), max(ys)


def antenna_keepout():
    """Module antenna keep-out rectangle in board space."""
    comp = next(c for c in COMPONENTS if c.footprint == "module")
    x0, y0, x1, y1 = FOOTPRINTS["module"]["antenna"]
    corners = [rot_point(x, y, comp.rot) for x, y in
               ((x0, y0), (x0, y1), (x1, y0), (x1, y1))]
    xs = [comp.x + p[0] for p in corners]
    ys = [comp.y + p[1] for p in corners]
    return min(xs), min(ys), max(xs), max(ys)


# ---------------------------------------------------------------------------
# Placement checks
# ---------------------------------------------------------------------------


def rect_overlap(a, b, gap=0.0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or
                a[3] + gap <= b[1] or b[3] + gap <= a[1])


def check_placement():
    errors = []
    pads = placed_pads()
    for p in pads:
        if p.sx == 0:  # mounting hole
            if not (p.radius <= p.x <= BOARD_W - p.radius and
                    p.radius <= p.y <= BOARD_H - p.radius):
                errors.append(f"mounting hole {p.ref} too close to board edge")
            continue
        if p.x - p.sx / 2 < -0.01 or p.x + p.sx / 2 > BOARD_W + 0.01 or \
                p.y - p.sy / 2 < -0.01 or p.y + p.sy / 2 > BOARD_H + 0.01:
            errors.append(f"pad {p.key} outside board: ({p.x:.2f},{p.y:.2f})")
    bodies = []
    for comp in COMPONENTS:
        if comp.footprint == "mount":
            continue
        body = component_body(comp)
        bodies.append((comp.ref, body))
        if comp.footprint != "usb_c":  # USB-C overhangs the board edge by design
            if body[0] < -0.01 or body[1] < -0.01 or body[2] > BOARD_W + 0.01 or body[3] > BOARD_H + 0.01:
                errors.append(f"{comp.ref} body outside board: "
                              f"{body[0]:.2f},{body[1]:.2f} - {body[2]:.2f},{body[3]:.2f}")
    for i, (ref_a, a) in enumerate(bodies):
        for ref_b, b in bodies[i + 1:]:
            if rect_overlap(a, b, gap=0.5):
                errors.append(f"components {ref_a} and {ref_b} overlap: "
                              f"{tuple(round(v,2) for v in a)} vs {tuple(round(v,2) for v in b)}")
    # keep-outs for tall components and the module antenna
    ant = antenna_keepout()
    for comp in COMPONENTS:
        if comp.footprint in ("mount", "module"):
            continue
        body = component_body(comp)
        height = FOOTPRINTS[comp.footprint]["height"]
        if rect_overlap(body, ant, gap=0.5):
            errors.append(f"{comp.ref} inside module antenna keep-out "
                          f"{tuple(round(v,2) for v in body)}")
        if height > MAX_H_STANDARD and rect_overlap(body, BUTTONS_TALL, gap=0.5):
            errors.append(f"{comp.ref} too tall ({height} mm) in button keep-out "
                          f"{tuple(round(v,2) for v in body)}")
        if height > MAX_H_OPEN:
            errors.append(f"{comp.ref} too tall ({height} mm)")
    for p in pads:
        if p.net and p.net not in NETS:
            errors.append(f"pad {p.key} has unknown net {p.net!r}")
    return errors


# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------


def preview(pads, tracks=(), vias=(), pour=()):
    cols, rows = int(BOARD_W * 2), int(BOARD_H * 2)
    grid = [[" " for _ in range(cols)] for _ in range(rows)]

    def plot(x, y, ch):
        cx, cy = int(x * 2), int((BOARD_H - y) * 2)
        if 0 <= cx < cols and 0 <= cy < rows:
            grid[cy][cx] = ch

    for comp in COMPONENTS:
        if comp.footprint == "mount":
            plot(comp.x, comp.y, "O")
            continue
        x0, y0, x1, y1 = component_body(comp)
        for i in range(int((x1 - x0) * 2) + 1):
            plot(x0 + i * 0.5, y0, "-")
            plot(x0 + i * 0.5, y1, "-")
        for i in range(int((y1 - y0) * 2) + 1):
            plot(x0, y0 + i * 0.5, "|")
            plot(x1, y0 + i * 0.5, "|")
        plot(comp.x, comp.y, comp.ref[0])
    for p in pads:
        if p.sx:
            plot(p.x, p.y, "#")
    for net, layer, width, points in tracks:
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 4) + 1
            for i in range(steps + 1):
                t = i / steps
                plot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, "*" if layer == 0 else "+")
    for net, x, y in vias:
        plot(x, y, "o")
    lines = ["".join(row) for row in grid]
    header = "   " + "".join(str((i // 10) % 10) if i % 10 == 0 else " " for i in range(cols))
    return "\n".join([header] + [f"{i:2} " + line for i, line in enumerate(lines)])


# ---------------------------------------------------------------------------
# Exporters
# ---------------------------------------------------------------------------

# KiCad 6 layer table: (number, name, type[, display name]).
_KICAD_LAYERS = [
    (0, "F.Cu", "signal"), (31, "B.Cu", "signal"),
    (32, "B.Adhes", "user", "B.Adhesive"), (33, "B.Paste", "user"),
    (34, "B.SilkS", "user", "B.Silkscreen"), (35, "B.Mask", "user"),
    (36, "Dwires", "user", "Drawing"), (37, "Cmts", "user", "Comments"),
    (38, "Eco1", "user", "Economic 1"), (39, "Eco2", "user", "Economic 2"),
    (40, "Edge.Cuts", "user"), (41, "F.Adhes", "user", "F.Adhesive"),
    (42, "F.Paste", "user"), (43, "F.SilkS", "user", "F.Silkscreen"),
    (44, "F.Mask", "user"), (45, "F.CrtYd", "user", "F.Courtyard"),
    (46, "F.Fab", "user"), (47, "B.CrtYd", "user", "B.Courtyard"),
    (48, "B.Fab", "user"),
] + [(49 + i, f"User.{i + 1}", "user", f"User {i + 1}") for i in range(9)]

_FOOTPRINT_NAMES = {
    "module": "ESP32-S3-WROOM-1", "usb_c": "USB4085", "microsd": "Molex-104031-0811",
    "tp4054": "TP4054", "me6211": "ME6211C33", "cj2301": "CJ2301",
    "button": "SW_PUSH_6mm", "jst2": "JST-PH-2", "jst6": "JST-PH-6",
    "jst8": "JST-PH-8", "jst10": "JST-PH-10", "d_axial": "DO-41",
    "r_0805": "R_0805", "c_0805": "C_0805", "led": "LED_5mm",
    "mount": "MoutingHole_M2",
}


def _kicad_y(y):
    return BOARD_H - y


def _pad_name(pad):
    return pad.num if pad.index == 0 else f"{pad.num}_{pad.index}"


def _footprint_sexp(comp, pads, net_num):
    """Footprint with pads only (pads are footprint-relative; rotation is baked
    into the pad positions/sizes, so footprint rot is 0 and there is no
    rotation-convention ambiguity).  Outlines and reference text are emitted as
    top-level items with absolute coordinates by export_kicad()."""
    fx, fy = comp.x, _kicad_y(comp.y)
    comp_pads = [p for p in pads if p.ref == comp.ref]
    through_hole = any(p.through_hole for p in comp_pads)
    attr = "through_hole" if through_hole else "smd"
    fp_name = _FOOTPRINT_NAMES.get(comp.footprint, comp.footprint)
    out = [f'  (footprint "ullibox:{fp_name}" (layer "F.Cu") (at {fx:.3f} {fy:.3f} 0)',
           f'    (attr {attr})']
    for p in comp_pads:
        if p.sx == 0:  # NPTH mounting hole
            out.append(f'    (pad "MP" np_thru_hole circle (at {p.x - comp.x:.3f} {comp.y - p.y:.3f} 0)'
                       f' (size 3.2 3.2) (drill 3.2) (layers "F.Cu" "B.Cu"))')
            continue
        dx, dy = p.x - comp.x, comp.y - p.y
        if p.through_hole:
            d = max(p.sx, p.sy)
            kind = "thru_hole circle"
            drill = f" (drill {p.drill:.3f})"
            size = f"{d:.3f} {d:.3f}"
            layers = '"F.Cu" "B.Cu"'
        else:
            kind = "smd rect"
            drill = ""
            size = f"{p.sx:.3f} {p.sy:.3f}"
            layers = '"F.Cu"'
        net = f' (net {net_num[p.net]} "{p.net}")' if p.net else ""
        out.append(f'    (pad "{_pad_name(p)}" {kind} (at {dx:.3f} {dy:.3f} 0)'
                   f' (size {size}){drill} (layers {layers}){net})')
    out.append("  )")
    return out


def _top_level_graphics(comp):
    """Absolute-coordinate outlines and reference text (top-level items use
    absolute coordinates, like the board outline)."""
    out = []
    if comp.footprint != "mount":
        x0, y0, x1, y1 = component_body(comp)
        for layer, w in (("F.Fab", 0.1), ("F.SilkS", 0.12)):
            out.append(f'  (gr_rect (start {x0:.3f} {_kicad_y(y1):.3f}) ({x1:.3f} {_kicad_y(y0):.3f})'
                       f' (stroke (width {w}) (type default)) (fill none) (layer "{layer}"))')
    out.append(f'  (gr_text "{comp.ref}" (at {comp.x:.3f} {_kicad_y(comp.y):.3f} 0)'
               f' (layer "F.SilkS") (effects (font (size 1.2 1.2) (thickness 0.2))))')
    return out


def export_kicad(path):
    pads = placed_pads()
    nets = sorted({p.net for p in pads if p.net})
    net_num = {n: i + 1 for i, n in enumerate(nets)}
    L = ['(kicad_pcb (version 20211014) (generator "pcb-design")',
         f'  (general (thickness {BOARD_T:.2f}))',
         '  (paper "A4")', '  (layers']
    for entry in _KICAD_LAYERS:
        num, name, typ = entry[0], entry[1], entry[2]
        extra = f' "{entry[3]}"' if len(entry) > 3 else ""
        L.append(f'    ({num} "{name}" {typ}{extra})')
    L.append('  )')
    L.append('  (setup (pad_to_mask_clearance 0))')
    L.append('  (net 0 "")')
    for n in nets:
        L.append(f'  (net {net_num[n]} "{n}")')
    for comp in COMPONENTS:
        L.extend(_footprint_sexp(comp, pads, net_num))
    for comp in COMPONENTS:
        L.extend(_top_level_graphics(comp))
    L.append(f'  (gr_rect (start 0 0) (end {BOARD_W:.2f} {BOARD_H:.2f})'
             f' (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts"))')
    L.append(')')
    path.write_text("\n".join(L) + "\n")


def _component_value(comp):
    values = {
        "R1": "100k", "R2": "100k", "R3": "5.1k", "R4": "5.1k", "R5": "2k",
        "R6": "1k", "R7": "100k", "R8": "100k", "R9": "100k", "R10": "100k",
        "R11": "100k",
        "C1": "100nF", "C2": "1uF", "C3": "1uF", "C4": "4.7uF", "C5": "10uF",
        "C7": "1uF", "C8": "100nF", "C9": "100nF",
        "D1": "1N5819", "D2": "LED (charge)",
    }
    if comp.ref in values:
        return values[comp.ref]
    return _FOOTPRINT_NAMES.get(comp.footprint, comp.footprint)


_BOM_NOTES = {
    "module": "certified radio module (keep as-is for CE)",
    "usb_c": "USB 2.0 right-angle receptacle; verify height/pitch",
    "microsd": "verify pin-1 orientation against datasheet",
    "tp4054": "LiPo charger, PROG 2k = 500 mA",
    "me6211": "3.3 V LDO",
    "cj2301": "P-ch MOSFET power mux",
    "button": "EN / BOOT flash buttons",
    "d_axial": "leads formed to 5.08 mm pitch",
    "led": "charge indicator",
}


def export_bom(path):
    groups = {}
    for comp in COMPONENTS:
        if comp.footprint == "mount":
            continue
        key = (comp.footprint, _component_value(comp))
        groups.setdefault(key, []).append(comp.ref)
    lines = ["# Ullibox v2 mainboard - bill of materials", "",
             "Generated by `pcb-design.py --export`. Bare-board parts only; off-board",
             "parts (RC522, front buttons, encoder, RGB LED, amplifier, speaker,",
             "battery) are in `doc/parts-list.md`.", "",
             "| Qty | References | Value / part | Footprint | Notes |",
             "|-----|------------|--------------|-----------|-------|"]
    for (fp, val), refs in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        lines.append(f"| {len(refs)} | {', '.join(sorted(refs))} | {val} | {fp} | {_BOM_NOTES.get(fp, '')} |")
    lines += ["", "## Mounting hardware", "",
              "- 4 x M2 screws into printed standoffs (see `hardware-design.py`).",
              "- Board mounting holes MP1-MP4 are NPTH, 3.2 mm.", ""]
    path.write_text("\n".join(lines))


def export_netlist_csv(path):
    pads = placed_pads()
    by_net = {}
    for p in pads:
        if p.net:
            by_net.setdefault(p.net, []).append(p.key)
    lines = ["net,pads"]
    for net in sorted(by_net):
        lines.append(f'"{net}","{" ".join(sorted(by_net[net]))}"')
    path.write_text("\n".join(lines) + "\n")


def export_assembly_svg(path):
    scale = 6  # px per mm
    W, H = int(BOARD_W * scale) + 40, int(BOARD_H * scale) + 40
    def X(x):
        return 20 + x * scale
    def Y(y):
        return 20 + (BOARD_H - y) * scale
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"'
             f' viewBox="0 0 {W} {H}">',
             f'<rect x="{X(0)}" y="{Y(BOARD_H)}" width="{BOARD_W * scale}"'
             f' height="{BOARD_H * scale}" fill="#f4f4f0" stroke="#333" stroke-width="2"/>']
    for comp in COMPONENTS:
        if comp.footprint == "mount":
            parts.append(f'<circle cx="{X(comp.x)}" cy="{Y(comp.y)}" r="{1.6 * scale}"'
                         f' fill="none" stroke="#888" stroke-width="1"/>')
            continue
        x0, y0, x1, y1 = component_body(comp)
        color = "#cfe8ff" if comp.footprint == "module" else "#eeeeee"
        parts.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1 - x0) * scale}"'
                     f' height="{(y1 - y0) * scale}" fill="{color}" stroke="#666" stroke-width="1"/>')
        parts.append(f'<text x="{X(comp.x)}" y="{Y(comp.y)}" font-size="11"'
                     f' text-anchor="middle" fill="#000">{comp.ref}</text>')
    for p in placed_pads():
        if p.sx and not p.through_hole:
            parts.append(f'<rect x="{X(p.x - p.sx / 2)}" y="{Y(p.y + p.sy / 2)}"'
                         f' width="{p.sx * scale}" height="{p.sy * scale}" fill="#d4a017"/>')
    parts.append("</svg>")
    path.write_text("\n".join(parts))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--export", action="store_true",
                        help="write KiCad PCB, BOM, netlist and assembly SVG to output/pcb/")
    args = parser.parse_args()
    pads = placed_pads()
    errors = check_placement()
    if args.preview:
        print(preview(pads))
    if errors:
        print("PLACEMENT ERRORS:")
        for e in errors:
            print(" -", e)
        raise SystemExit(1)
    print(f"placement OK: {len(COMPONENTS)} components, {len(pads)} pads")
    print("antenna keep-out:", tuple(round(v, 2) for v in antenna_keepout()))
    if args.export:
        OUT.mkdir(parents=True, exist_ok=True)
        export_kicad(OUT / "ullibox-mainboard.kicad_pcb")
        export_bom(OUT / "bom.md")
        export_netlist_csv(OUT / "netlist.csv")
        export_assembly_svg(OUT / "assembly.svg")
        print(f"exported design package to {OUT.relative_to(HERE)}/")
        print("  ullibox-mainboard.kicad_pcb  (placed + netlisted, NOT yet routed)")
        print("  bom.md  netlist.csv  assembly.svg")


if __name__ == "__main__":
    main()
