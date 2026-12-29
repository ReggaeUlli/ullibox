"""Ullibox prototype 1 – parametric enclosure in build123d.

Coordinate system (mm):
    x = width (left -> right), y = height (bottom -> top, the card slides in
    from the top edge), z = depth (z = 0 is the back, z = D the front face).

Every electronic part is represented by a *keep-out* volume: a simple solid
that is a little larger than the real part. `check_fit()` intersects all
keep-outs and printed parts with each other and fails loudly if anything
collides, so you can change a parameter and immediately see whether
everything still fits.

Usage:
    python hardware-design.py              # build, check, export, show in OCP viewer
    python hardware-design.py --no-show    # same without the viewer (CI / headless)
    python hardware-design.py --check-only # only run the fit check
"""

from __future__ import annotations

import argparse
import itertools
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from build123d import (
	Align,
	Axis,
	Box,
	Circle,
	Compound,
	Cone,
	Cylinder,
	Ellipse,
	Part,
	Polygon,
	Pos,
	Rectangle,
	RectangleRounded,
	Rot,
	SlotCenterToCenter,
	offset,
	Vector,
	Spline,
	Side,
	chamfer,
	export_step,
	export_stl,
	extrude,
	fillet,
	import_step,
	make_face,
)

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
MIN3 = (Align.MIN, Align.MIN, Align.MIN)
C_C_MIN = (Align.CENTER, Align.CENTER, Align.MIN)

# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

# Enclosure ------------------------------------------------------------------
W, H, D = 146.0, 100.0, 30.0  # outer size
WALL = 2.4  # side walls (6 perimeters at 0.4 mm nozzle)
FLOOR = 2.4  # back of the body
PANEL = 2.4  # front plate
R_CORNER = 7.0  # vertical corner radius
R_EDGE = 1.6  # rounding of the front and back edges
CLR = 0.25  # general fit clearance between printed parts
LIP_T, LIP_H = 1.6, 2.0  # alignment lip of the front plate
Z_PANEL = D - PANEL  # inner face of the front plate
X_IN0, X_IN1 = WALL, W - WALL  # interior
Y_IN0, Y_IN1 = WALL, H - WALL

# Card / cartridge slot ------------------------------------------------------
CARD_W, CARD_T = 58.0, 4.0  # printed cartridge with NFC sticker
NFC_STICKER_D = 25.0  # NTAG215 sticker, 25 mm round
CH_W = CARD_W + 1.0  # channel width
CH_H = CARD_T + 0.6  # channel height
CH_X0 = 15.0
CH_X1 = CH_X0 + CH_W
CARD_STOP = 50.0  # lower end of the channel (card rests here)
# Game Boy style: the cartridge disappears completely in the slot (top edge
# 0.5 mm below the body). It clicks into place with a flexible finger on its
# left edge, and you push it out with your thumb on the ridges in the window.
CARD_L = H - CARD_STOP - 0.5
CARD_CLICK_Y = 13.0  # detent bump, measured from the lower end of the card
CARD_CLICK_BUMP = 1.0  # how far the bump sticks out of the card edge
RAIL = 5.0  # width of the guide rails / bottom stop
WINDOW_LIP = 5.0  # how far the front plate overlaps the card
CARRIER_T = 1.6  # NFC reader carrier = floor of the card channel
Z_CH0 = Z_PANEL - CH_H  # channel floor
Z_CARRIER0 = Z_CH0 - CARRIER_T  # back of the carrier, RC522 sits here

# RC522 (measured from assets/RC522.stp, model coordinates X / Z) -----------
RC522_X = (-33.55, 26.45)
RC522_Z = (-19.75, 19.75)
RC522_PCB_T = 1.2
RC522_PARTS_X = (-31.4, -8.1)  # components only on the left half
RC522_PARTS_H = 3.8
RC522_HEADER_X = (-33.4, -30.5)  # header pads along the left short edge
RC522_HEADER_Z = (-11.5, 11.5)
RC522_HOLES = [  # (x, z, diameter)
	(21.2, -12.6, 3.3),
	(21.5, 12.7, 3.3),
	(-16.2, -17.4, 3.0),
	(-16.2, 16.9, 3.0),
]
RC522_ANTENNA = (9.0, 0.0)  # centre of the antenna loop
# Placement: centre the board on the channel, centred in the channel height.
RC522_DX = (CH_X0 + CH_X1) / 2 - (RC522_X[0] + RC522_X[1]) / 2
RC522_DY = (CARD_STOP + Y_IN1 - CLR) / 2

# Speaker: 40 x 40 mm square frame, 4 Ohm 3 W, 20 mm deep -------------------
SPK = 40.0
SPK_DEPTH = 20.0
SPK_HOLE_PITCH = 32.5  # M2.5 holes, square pattern
SPK_FRAME_T = 3.0  # max. frame thickness at the mounting holes
SPK_PEG_D = 2.3  # heat-stake pegs through the frame holes (no screws)
SPK_GASKET = 1.5  # spacer / seal between front plate and speaker
SPK_X0, SPK_Y0 = 96.8, 54.0
SPK_C = (SPK_X0 + SPK / 2, SPK_Y0 + SPK / 2)
GRILLE_D, GRILLE_HOLE, GRILLE_PITCH = 33.0, 2.4, 4.0

# Battery: any 50 x 60 mm LiPo pouch with JST-PH and protection board ------
# Reference: PKCELL LP785060 2500 mAh, max. 63 x 51 x 8.1 mm. Also fits the
# common 755060 (3000 mAh, 7.5 x 50 x 60) and 805060 (8 x 50 x 60) packs.
BAT_X0, BAT_Y0 = X_IN1 - 1.6 - 63.5, 4.0  # bottom right (clear of the rounded inner corner)
BAT_L, BAT_W, BAT_T = 63.5, 51.5, 8.6

# LOLIN S3 Pro (ESP32-S3, USB-C, microSD, LiPo charger), 65.3 x 25.4 -------
MCU_L, MCU_W = 65.3, 25.4
MCU_PCB_T = 1.6
MCU_STANDOFF = 3.0
MCU_TOP_H = 6.0  # tallest top-side part (battery JST plug)
MCU_BOT_H = 2.5
# USB-C on the LEFT side, so the whole right side is free for the handle
MCU_X0 = X_IN0 + 0.6  # USB-C end close to the left wall
MCU_X1 = MCU_X0 + MCU_L  # antenna end
MCU_Y0 = 5.0
MCU_Z_PCB = FLOOR + MCU_STANDOFF
USB_C = (MCU_Y0 + MCU_W / 2, MCU_Z_PCB + MCU_PCB_T + 1.6)  # (y, z) centre
USB_HOLE = (11.0, 5.5)  # through the wall around the receptacle
USB_RECESS = (15.0, 10.0)  # outside pocket for the plug over-mould
USB_RECESS_DEPTH = 1.4  # leaves 1.0 mm of wall around the receptacle

# MAX98357A breakout (19.4 x 17.8, with screw terminal) ---------------------
AMP_X0, AMP_Y0 = 79.8, 59.0  # between card guide and speaker, turned 90 degrees
AMP_L, AMP_W, AMP_H = 17.8, 19.4, 12.0

# Buttons: printed caps on 12 x 12 x 7.3 mm tactile switches ---------------
BUTTON_Y = 24.0
BUTTONS = {"play": 24.0, "pause": 47.0}  # name -> x
BTN_CAP_D, BTN_HOLE_D = 14.0, 14.6
BTN_FLANGE_D, BTN_FLANGE_T = 18.0, 1.2
BTN_PROTRUDE = 2.5
BTN_GAP = 0.3  # flange to panel when not pressed
TACT, TACT_BODY_H, TACT_TOTAL_H, TACT_ACT_D = 12.0, 3.6, 7.3, 6.8
Z_FLANGE1 = Z_PANEL - BTN_GAP
Z_FLANGE0 = Z_FLANGE1 - BTN_FLANGE_T
Z_STEM0 = Z_FLANGE0 - 1.5
Z_ACTUATOR = Z_STEM0 - 0.2
Z_BTN_PCB_TOP = Z_ACTUATOR - TACT_TOTAL_H
BTN_PCB = (15.0, 10.0, 56.0, 38.0)  # perfboard x0, y0, x1, y1
BTN_PCB_T = 1.6
BTN_PCB_HOLES = [(35.5, 13.0), (35.5, 35.0)]  # M2 x 6 self-tapping

# Volume: EC11 rotary encoder with push switch, 15 mm D-shaft ---------------
ENC = (120.0, 24.0)
ENC_BODY = (12.4, 13.2, 6.6)
ENC_BUSHING_D, ENC_BUSHING_L = 7.0, 7.0
ENC_SHAFT_D, ENC_SHAFT_L = 6.0, 15.0  # L measured from the mounting face
ENC_FLAT_L = 7.0  # length of the D-flat at the shaft tip
ENC_HOLE_D = 7.4
# Child safety: the knob is larger than the 31.7 mm small-parts cylinder and
# locked on the D-flat with one of the M3 x 12 case screws (sunk in from the
# side), so it cannot be pulled off and no extra set screw is needed.
# Kid-proof: the encoder sits in a well, so the knob only sticks out ~10 mm
# (was ~15). Knocks from the side land on the well wall, a push or a drop onto
# the knob lands on the well floor right after the push switch has clicked;
# the encoder shaft only has to turn the knob.
KNOB_WELL = 3.5  # depth of the well in the front plate (0.5 mm left above the board)
KNOB_WELL_CLR = 0.75  # radial gap knob <-> well wall
KNOB_PUSH_STOP = 1.0  # knob <-> well floor (> EC11 push travel)
Z_ENC = D - KNOB_WELL - PANEL  # encoder mounting face (back of the well floor)
KNOB_D = 36.0
KNOB_SET_SCREW_D = 2.5  # pilot for the M3 x 12 locking screw (self-threading)
KNOB_SCREW_L = 12.0

# Status LED: 5 mm RGB LED, common cathode, driven from 3.3 V GPIOs ---------
LED = (80.0, 24.0)

# Screws front plate <-> body: M3 x 12 countersunk from the back -----------
SCREWS = [(6.6, 62.0), (140.4, 59.6), (88.0, 93.0), (73.5, 41.0)]

# Wi-Fi: keep metal (battery, speaker, amp) away from the module antenna,
# which sits at the end of the board opposite the USB-C port.
ANTENNA_CLEAR = 10.0  # mm in front of the board end
ANTENNA_LEN = 7.0  # antenna area on the module
SCREW_BOSS_D, SCREW_PILOT_D, SCREW_CLEAR_D, SCREW_HEAD_D = 6.0, 2.5, 3.4, 6.6

# TPU bumper: soft sleeve around all four sides, wraps over the front and back
# edges like a phone case. Stretched on, no screws, no glue.
BUMPER_T = 3.0  # side wall thickness
BUMPER_LIP = 2.0  # how far it reaches over the front and back faces
BUMPER_LIP_T = 1.6  # thickness over the faces
BUMPER_R = 2.5  # rounding of the outer edges

# Carrying handle on the right side, printed in one piece with the body
# (lies flat on the bed, so the layers run along the arch). Both ends are
# attached to the box in every theme. Needs a 220 x 220 mm bed.
#   basis    plain round arch
#   bagger   excavator arm with bucket, the volume knob is a track wheel
#   elefant  elephant trunk, the speaker is the ear, the volume knob a foot
THEMES = ("bagger", "basis", "elefant")
DEFAULT_THEME = "bagger"  # used for the assembly, renders and the viewer
HANDLE_T = 27.6  # full depth of the body, flush with its front edge
HANDLE_R = 6.0  # rounding of the edges you hold
HANDLE_X0 = W - 1.5  # handle starts inside the right wall
DECOR_DEPTH = 0.5  # engraved painting guides
DECOR_W = 1.0
BED = 220.0  # Creality K1, Prusa MK4, Bambu A1 / P1


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------


def block(x0, y0, z0, x1, y1, z1) -> Part:
	"""Axis aligned box from its two corners."""
	return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def rod(x, y, z0, z1, d) -> Part:
	"""Cylinder along z."""
	return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=C_C_MIN)


def slab(x0, y0, x1, y1, z0, z1, r) -> Part:
	"""Box with rounded vertical edges."""
	face = Pos(x0, y0, z0) * RectangleRounded(x1 - x0, y1 - y0, r, align=(Align.MIN, Align.MIN))
	return extrude(face, amount=z1 - z0)


def union(parts) -> Part:
	parts = list(parts)
	result = parts[0]
	for p in parts[1:]:
		result = result + p
	return result


def rc522_to_assembly(x, z):
	"""Map RC522 model (X, Z) to assembly (x, y)."""
	return x + RC522_DX, z + RC522_DY


# ---------------------------------------------------------------------------
# Electronics keep-outs
# ---------------------------------------------------------------------------


@dataclass
class Component:
	name: str
	keepout: Part
	detail: Part | None = None
	clearance_only: bool = False  # zone for other electronics only (e.g. antenna)
	ignore: tuple[str, ...] = ()


def rc522_keepout() -> Part:
	x0, y0 = rc522_to_assembly(RC522_X[0], RC522_Z[0])
	x1, y1 = rc522_to_assembly(RC522_X[1], RC522_Z[1])
	pcb = block(x0, y0, Z_CARRIER0 - RC522_PCB_T, x1, y1, Z_CARRIER0)
	px0, _ = rc522_to_assembly(RC522_PARTS_X[0], 0)
	px1, _ = rc522_to_assembly(RC522_PARTS_X[1], 0)
	z_parts = Z_CARRIER0 - RC522_PCB_T - RC522_PARTS_H
	parts = block(px0, y0, z_parts, px1, y1, Z_CARRIER0 - RC522_PCB_T)
	# solder joints of the wires on the back of the header row (no header!)
	hx0, hy0 = rc522_to_assembly(RC522_HEADER_X[0], RC522_HEADER_Z[0])
	hx1, hy1 = rc522_to_assembly(RC522_HEADER_X[1], RC522_HEADER_Z[1])
	joints = block(hx0, hy0, Z_CARRIER0, hx1, hy1, Z_CARRIER0 + 0.8)
	# wires leave the header row towards the back
	wires = block(hx0, hy0, z_parts - 4, hx1 + 3, hy1, z_parts)
	keepout = pcb + parts + joints + wires
	for hx, hz, d in RC522_HOLES:
		x, y = rc522_to_assembly(hx, hz)
		keepout = keepout - rod(x, y, z_parts - 1, Z_CARRIER0 + 1, d)
	return keepout


def rc522_detail() -> Part | None:
	path = HERE / "assets" / "RC522.stp"
	if not path.exists():
		return None
	model = import_step(path)
	# model +Y (component side) points to the back of the box (-z)
	return Pos(RC522_DX, RC522_DY, Z_CARRIER0 + 1.29) * (Rot(-90, 0, 0) * model)


def speaker_keepout() -> Part:
	z1 = Z_PANEL - SPK_GASKET
	frame = block(SPK_X0, SPK_Y0, z1 - SPK_FRAME_T, SPK_X0 + SPK, SPK_Y0 + SPK, z1)
	for x, y in speaker_holes():
		frame = frame - rod(x, y, z1 - SPK_FRAME_T - 1, z1 + 1, 2.7)
	magnet = rod(*SPK_C, z1 - SPK_DEPTH, z1 - SPK_FRAME_T, 34)
	return frame + magnet


def speaker_holes():
	return [(SPK_C[0] + dx * SPK_HOLE_PITCH / 2, SPK_C[1] + dy * SPK_HOLE_PITCH / 2) for dx, dy in itertools.product((-1, 1), repeat=2)]


def mcu_keepout() -> Part:
	z_pcb = MCU_Z_PCB
	board = block(MCU_X0, MCU_Y0, z_pcb, MCU_X1, MCU_Y0 + MCU_W, z_pcb + MCU_PCB_T + MCU_TOP_H)
	# bottom-side parts; the outer 2.5 mm at both ends rest on the cradle ribs
	board = board + block(MCU_X0 + 2.5, MCU_Y0, z_pcb - MCU_BOT_H, MCU_X1 - 2.5, MCU_Y0 + MCU_W, z_pcb)
	usb_y, usb_z = USB_C
	receptacle = block(MCU_X0 - 0.5, usb_y - 4.5, usb_z - 1.65, MCU_X0 + 7.5, usb_y + 4.5, usb_z + 1.65)
	return board + receptacle


def antenna_clearance() -> Part:
	"""No metal (battery, amp, speaker, wires bundles) near the Wi-Fi antenna."""
	z0 = FLOOR
	z1 = MCU_Z_PCB + MCU_PCB_T + 8.0
	return block(MCU_X1 - ANTENNA_LEN, MCU_Y0, z0, MCU_X1 + ANTENNA_CLEAR, MCU_Y0 + MCU_W, z1)


def usb_plug_keepout() -> Part:
	"""USB-C plug: metal shell inside the wall, over-mould outside."""
	usb_y, usb_z = USB_C
	shell = block(USB_RECESS_DEPTH, usb_y - 4.2, usb_z - 1.3, MCU_X0 - 0.5, usb_y + 4.2, usb_z + 1.3)
	overmold = block(-25, usb_y - 6.0, usb_z - 3.2, USB_RECESS_DEPTH, usb_y + 6.0, usb_z + 3.2)
	return shell + overmold


def button_switch_keepout() -> Part:
	x0, y0, x1, y1 = BTN_PCB
	z_top = Z_BTN_PCB_TOP
	board = block(x0, y0, z_top - BTN_PCB_T - 2.0, x1, y1, z_top)  # incl. solder side
	for bx, by in BTN_PCB_HOLES:
		board = board - rod(bx, by, z_top - 10, z_top + 1, 2.6)
	parts = [board]
	for bx in BUTTONS.values():
		parts.append(block(bx - TACT / 2, BUTTON_Y - TACT / 2, z_top, bx + TACT / 2, BUTTON_Y + TACT / 2, z_top + TACT_BODY_H))
		parts.append(rod(bx, BUTTON_Y, z_top + TACT_BODY_H, Z_ACTUATOR, TACT_ACT_D))
	return union(parts)


def encoder_keepout() -> Part:
	x, y = ENC
	bx, by, bh = ENC_BODY
	z = Z_ENC
	body = block(x - bx / 2, y - by / 2, z - bh, x + bx / 2, y + by / 2, z)
	pins = block(x - bx / 2, y - by / 2 - 1.5, z - bh - 4.0, x + bx / 2, y + by / 2 + 1.5, z - bh)
	bushing = rod(x, y, z, z + ENC_BUSHING_L, ENC_BUSHING_D)
	nut = rod(x, y, z + PANEL, z + PANEL + 2.0, 11.0)
	shaft = rod(x, y, z + ENC_BUSHING_L, z + ENC_SHAFT_L, ENC_SHAFT_D)
	shaft = shaft - block(x - 4, y + 1.5, z + ENC_SHAFT_L - ENC_FLAT_L, x + 4, y + 4, z + ENC_SHAFT_L + 1)  # D-flat
	return body + pins + bushing + nut + shaft


def led_keepout() -> Part:
	x, y = LED
	dome = rod(x, y, D - 6.4, D, 5.0)
	flange = rod(x, y, D - 7.4, D - 6.4, 5.9)
	leads = block(x - 1.5, y - 1.5, D - 14.0, x + 1.5, y + 1.5, D - 7.4)
	return dome + flange + leads


def build_components(detail: bool) -> list[Component]:
	return [
		Component("battery_3000mAh", block(BAT_X0, BAT_Y0, FLOOR, BAT_X0 + BAT_L, BAT_Y0 + BAT_W, FLOOR + BAT_T)),
		Component("lolin_s3_pro", mcu_keepout()),
		Component("usb_c_plug", usb_plug_keepout()),
		Component("wifi_antenna_clearance", antenna_clearance(), clearance_only=True, ignore=("lolin_s3_pro",)),
		Component("max98357a", block(AMP_X0, AMP_Y0, FLOOR, AMP_X0 + AMP_L, AMP_Y0 + AMP_W, FLOOR + AMP_H)),
		Component("speaker_40mm", speaker_keepout()),
		Component("rc522", rc522_keepout(), rc522_detail() if detail else None),
		Component("buttons_switches", button_switch_keepout()),
		Component("encoder_ec11", encoder_keepout()),
		Component("status_led", led_keepout()),
	]


# ---------------------------------------------------------------------------
# Printed parts
# ---------------------------------------------------------------------------


def slot2d(p, q, w):
	(x1, y1), (x2, y2) = p, q
	angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
	return Pos((x1 + x2) / 2, (y1 + y2) / 2) * Rot(0, 0, angle) * SlotCenterToCenter(math.hypot(x2 - x1, y2 - y1), w)


def handle_outline(theme: str) -> list:
	"""2D faces of the handle (they may overlap); x < HANDLE_X0 is cut off."""
	x0 = HANDLE_X0
	if theme == "basis":
		# full height, short and chunky: 32 mm out, 13 mm arch, 19 mm gap
		outer = Pos(W - 3, 50.5) * RectangleRounded(70, 85, 18)
		hole = Pos(W, 50.5) * RectangleRounded(38, 57, 9)
		return [outer - hole]
	if theme == "bagger":
		elbow, wrist = (W + 20, 97), (W + 29, 48)
		return [
			slot2d((x0, 85), elbow, 14),  # boom
			slot2d(elbow, wrist, 13),  # stick
			slot2d((x0, 17), (W + 22, 17), 14),  # lower arm back to the box
			Pos(*elbow) * Circle(8),
			Pos(*wrist) * Circle(8),
			Polygon((W + 18, 26), (W + 20, 12), (W + 32, 11), (W + 40, 26), (W + 38, 48), (W + 24, 52), align=None),  # bucket
		]
	if theme == "elefant":
		# trunk: one smooth curve out of the head, down and back to the box
		pts = [(x0, 84), (W + 14, 95), (W + 28, 88), (W + 34, 62), (W + 30, 38), (W + 20, 23), (W + 8, 19), (x0, 20)]
		trunk = offset(Spline(*[Vector(x, y, 0) for x, y in pts]), 8.0, side=Side.BOTH)
		return [make_face(trunk)]
	raise ValueError(f"unknown theme {theme!r}")


def build_handle(theme: str) -> Part:
	keep = Pos(HANDLE_X0 + 100, 50) * Rectangle(200, 300)
	handle = None
	for face in handle_outline(theme):
		solid = extrude(face & keep, HANDLE_T)
		handle = solid if handle is None else handle + solid
	top = [e for e in handle.edges().group_by(Axis.Z)[-1] if e.center().X > HANDLE_X0 + 0.3]
	for r in (HANDLE_R, HANDLE_R - 1, HANDLE_R - 2):  # largest rounding the shape allows
		try:
			handle = fillet(top, r)
			break
		except (ValueError, Exception):
			continue
	try:  # 45 degree bottom edge: no elephant foot, prints without support
		handle = chamfer([e for e in handle.edges().group_by(Axis.Z)[0] if e.center().X > HANDLE_X0 + 0.3], 1.0)
	except Exception:
		pass
	return handle


def decor_lines(theme: str) -> list[Part]:
	"""Shallow engraved lines on the front as painting guides."""
	z0, z1 = D - DECOR_DEPTH, D + 1
	cuts = []
	if theme == "bagger":
		# crawler track around the buttons (front wheels) and the knob (drive wheel)
		track = Pos(73.5, 24.5) * RectangleRounded(137, 41, 20.4)
		inner = Pos(73.5, 24.5) * RectangleRounded(137 - 2 * DECOR_W, 41 - 2 * DECOR_W, 20.4 - DECOR_W)
		cuts.append(extrude(Pos(0, 0, z0) * (track - inner), z1 - z0))
		# cab around the card window (open at the top)
		for x0_, y0_, x1_, y1_ in ((13.5, 49.5, 14.5, H + 1), (74.5, 49.5, 75.5, H + 1), (13.5, 49.5, 75.5, 50.5)):
			cuts.append(block(x0_, y0_, z0, x1_, y1_, z1))
	elif theme == "elefant":
		cx, cy = SPK_C
		ear = Pos(cx - 6, cy) * Ellipse(24, 23)
		cuts.append(extrude(Pos(0, 0, z0) * (ear - Pos(cx - 6, cy) * Ellipse(24 - DECOR_W, 23 - DECOR_W)), z1 - z0))
		cuts.append(rod(138.5, 87.0, z0 - 0.3, z1, 4.0))  # eye
		smile = Pos(134, 72) * Circle(5) - Pos(134, 72) * Circle(5 - DECOR_W) - Pos(134, 75) * Rectangle(12, 8)
		cuts.append(extrude(Pos(0, 0, z0) * smile, z1 - z0))
		tail = Pos(6, 64) * Circle(6) - Pos(6, 64) * Circle(6 - DECOR_W) - Pos(-1, 64) * Rectangle(10, 14)
		cuts.append(extrude(Pos(0, 0, z0) * tail, z1 - z0))
	return cuts


def build_body(theme: str = DEFAULT_THEME) -> Part:
	"""Back shell: floor + four walls, printed floor-down without supports."""
	outer = slab(0, 0, W, H, 0, Z_PANEL, R_CORNER)
	outer = fillet(outer.edges().group_by(Axis.Z)[0], R_EDGE)
	inner = slab(X_IN0, Y_IN0, X_IN1, Y_IN1, FLOOR, D, R_CORNER - WALL)
	body = outer - inner

	# card slot through the top wall (open towards the front plate)
	body = body - block(CH_X0, Y_IN1 - 1, Z_CH0, CH_X1, H + 1, D)

	# USB-C opening in the left wall
	usb_y, usb_z = USB_C
	uw, uh = USB_HOLE
	usb = Pos(-1, usb_y, usb_z) * Rot(0, 90, 0) * Box(uh, uw, WALL + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
	usb = fillet(usb.edges().filter_by(Axis.X), 2.5)
	body = body - usb
	# outside recess: brings the receptacle within ~1 mm of the surface so
	# that the cable plug engages fully
	rw, rh = USB_RECESS
	recess = Pos(-5 + USB_RECESS_DEPTH, usb_y, usb_z) * Rot(0, 90, 0) * Box(rh, rw, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
	body = body - fillet(recess.edges().filter_by(Axis.X), 3.0)

	# battery fence (right and bottom are the body walls); the left fence
	# stops above the antenna end of the board
	f_h = FLOOR + 6.0
	body = body + block(BAT_X0 + 20, BAT_Y0 + BAT_W + 0.4, FLOOR - 0.1, BAT_X0 + BAT_L - 8, BAT_Y0 + BAT_W + 1.4, f_h)
	body = body + block(BAT_X0 - 1.6, MCU_Y0 + MCU_W + 0.5, FLOOR - 0.1, BAT_X0 - 0.4, BAT_Y0 + BAT_W, f_h)

	# LOLIN S3 Pro cradle: end ribs carry the board, side fences locate it
	y0, y1 = MCU_Y0, MCU_Y0 + MCU_W
	body = body + block(MCU_X0, y0, FLOOR - 0.1, MCU_X0 + 2.5, y1, MCU_Z_PCB)
	body = body + block(MCU_X1 - 2.5, y0, FLOOR - 0.1, MCU_X1, y1, MCU_Z_PCB)
	fence_top = MCU_Z_PCB + MCU_PCB_T + 1.0
	body = body + block(MCU_X1 + 0.4, y0 - 1.6, FLOOR - 0.1, MCU_X1 + 1.6, y1 + 1.6, fence_top)
	for ya, yb in ((y0 - 1.6, y0 - 0.4), (y1 + 0.4, y1 + 1.6)):
		body = body + block(MCU_X0 + 12, ya, FLOOR - 0.1, MCU_X1 - 8, yb, fence_top)

	# low locating frame for the amplifier (stick it down with foam tape)
	frame = block(AMP_X0 - 1.6, AMP_Y0 - 1.6, FLOOR - 0.1, AMP_X0 + AMP_L + 1.6, AMP_Y0 + AMP_W + 1.6, FLOOR + 1.5)
	frame = frame - block(AMP_X0 - 0.4, AMP_Y0 - 0.4, FLOOR, AMP_X0 + AMP_L + 0.4, AMP_Y0 + AMP_W + 0.4, FLOOR + 2)
	frame = frame - block(AMP_X0 + 4, AMP_Y0 - 2, FLOOR, AMP_X0 + AMP_L - 4, AMP_Y0 + AMP_W + 2, FLOOR + 2)
	body = body + frame

	# countersunk screw holes
	for x, y in SCREWS:
		body = body - rod(x, y, -1, FLOOR + 1, SCREW_CLEAR_D)
		body = body - Pos(x, y, 0) * Cone(SCREW_HEAD_D / 2, SCREW_CLEAR_D / 2, (SCREW_HEAD_D - SCREW_CLEAR_D) / 2, align=C_C_MIN)
		body = body - rod(x, y, -1, 0.01, SCREW_HEAD_D)
	return body + build_handle(theme)


def speaker_grille() -> list[Part]:
	holes = []
	cx, cy = SPK_C
	rows = int(GRILLE_D / GRILLE_PITCH) + 2
	for row in range(-rows, rows + 1):
		y = cy + row * GRILLE_PITCH * 0.866
		offset = GRILLE_PITCH / 2 if row % 2 else 0
		for col in range(-rows, rows + 1):
			x = cx + col * GRILLE_PITCH + offset
			if (x - cx) ** 2 + (y - cy) ** 2 <= (GRILLE_D / 2 - GRILLE_HOLE / 2) ** 2:
				holes.append(rod(x, y, Z_PANEL - 1, D + 1, GRILLE_HOLE))
	return holes


def build_front_plate(theme: str = DEFAULT_THEME) -> Part:
	"""Front plate with everything that is mounted to it; printed face-down."""
	plate = slab(0, 0, W, H, Z_PANEL, D, R_CORNER)
	plate = fillet(plate.edges().group_by(Axis.Z)[-1], R_EDGE)

	# alignment lip sliding inside the body walls
	o = WALL + CLR
	lip = slab(o, o, W - o, H - o, Z_PANEL - LIP_H, Z_PANEL, R_CORNER - o)
	lip = lip - slab(o + LIP_T, o + LIP_T, W - o - LIP_T, H - o - LIP_T, Z_PANEL - LIP_H - 1, Z_PANEL + 1, R_CORNER - o - LIP_T)
	lip = lip - block(CH_X0, H - o - LIP_T - 1, Z_PANEL - LIP_H - 1, CH_X1, H, Z_PANEL + 1)
	plate = plate + lip

	# card channel: U-shaped rails, the NFC carrier closes it from behind
	y_top = Y_IN1 - CLR
	plate = plate + block(CH_X0 - RAIL, CARD_STOP - RAIL, Z_CH0, CH_X0, y_top, Z_PANEL + 0.1)
	plate = plate + block(CH_X1, CARD_STOP - RAIL, Z_CH0, CH_X1 + RAIL, y_top, Z_PANEL + 0.1)
	plate = plate + block(CH_X0 - RAIL, CARD_STOP - RAIL, Z_CH0, CH_X1 + RAIL, CARD_STOP, Z_PANEL + 0.1)
	for x, y in carrier_screws():
		plate = plate - rod(x, y, Z_CH0 - 1, Z_CH0 + 6, 1.6)
	# detent groove in the left rail for the click finger of the cartridge
	plate = plate - rod(CH_X0 + 0.3, CARD_STOP + CARD_CLICK_Y, Z_CH0 - 1, Z_PANEL, 2.6)
	# window to see and grab the card, open to the top edge
	plate = plate - block(CH_X0 + WINDOW_LIP, CARD_STOP + WINDOW_LIP, Z_PANEL - 1, CH_X1 - WINDOW_LIP, H + 1, D + 1)

	# speaker: gasket ring with heat-stake pegs, locating fence, grille
	sx0, sy0 = SPK_X0, SPK_Y0
	gasket = block(sx0, sy0, Z_PANEL - SPK_GASKET, sx0 + SPK, sy0 + SPK, Z_PANEL + 0.1)
	gasket = gasket - rod(*SPK_C, Z_PANEL - 5, Z_PANEL + 1, GRILLE_D + 2)
	fence = block(sx0 - 1.5, sy0 - 1.5, Z_PANEL - 8, sx0 + SPK + 1.5, sy0 + SPK + 1.5, Z_PANEL + 0.1)
	fence = fence - block(sx0 - 0.3, sy0 - 0.3, Z_PANEL - 9, sx0 + SPK + 0.3, sy0 + SPK + 0.3, Z_PANEL + 1)
	fence = fence - block(sx0 + 12, sy0 - 3, Z_PANEL - 9, sx0 + 28, sy0 + 1, Z_PANEL - 3)  # cable exit
	plate = plate + gasket + fence
	z_gasket = Z_PANEL - SPK_GASKET
	for x, y in speaker_holes():  # melt the tips with a soldering iron, like the RC522
		plate = plate + rod(x, y, z_gasket - SPK_FRAME_T - 1.5, z_gasket + 0.1, SPK_PEG_D)
	for hole in speaker_grille():
		plate = plate - hole

	# buttons + standoffs for the switch board
	for bx in BUTTONS.values():
		plate = plate - rod(bx, BUTTON_Y, Z_PANEL - 1, D + 1, BTN_HOLE_D)
	for bx, by in BTN_PCB_HOLES:
		plate = plate + rod(bx, by, Z_BTN_PCB_TOP, Z_PANEL + 0.1, 5.5)
		plate = plate - rod(bx, by, Z_BTN_PCB_TOP - 1, Z_BTN_PCB_TOP + 6, 1.6)

	# encoder in a well (panel mount with its nut on the well floor)
	well_d = KNOB_D + 2 * KNOB_WELL_CLR
	plate = plate + rod(*ENC, Z_ENC, Z_PANEL + 0.1, well_d + 2 * 1.6)
	plate = plate - rod(*ENC, Z_ENC + PANEL, D + 1, well_d)
	plate = plate - rod(*ENC, Z_ENC - 1, D + 1, ENC_HOLE_D)

	# status LED: holder tube + light hole
	plate = plate + rod(*LED, D - 7.9, Z_PANEL + 0.1, 8.5)
	plate = plate - rod(*LED, D - 8.0, D - 6.4, 6.2)
	plate = plate - rod(*LED, D - 7.0, D + 1, 5.2)

	# screw bosses reaching down to the floor of the body
	for x, y in SCREWS:
		plate = plate + rod(x, y, FLOOR + 0.3, Z_PANEL + 0.1, SCREW_BOSS_D)
		plate = plate - rod(x, y, FLOOR, FLOOR + 14, SCREW_PILOT_D)
	for cut in decor_lines(theme):
		plate = plate - cut
	return plate


def carrier_screws():
	return [
		(CH_X0 - RAIL / 2, CARD_STOP + 3.0),
		(CH_X0 - RAIL / 2, Y_IN1 - 5.0),
		(CH_X1 + RAIL / 2, CARD_STOP + 3.0),
		(CH_X1 + RAIL / 2, Y_IN1 - 5.0),
	]


def build_carrier() -> Part:
	"""NFC carrier: floor of the card channel, holds the RC522 on pegs."""
	carrier = block(CH_X0 - RAIL, CARD_STOP - RAIL, Z_CARRIER0, CH_X1 + RAIL, Y_IN1 - CLR, Z_CH0)
	for x, y in carrier_screws():
		carrier = carrier - rod(x, y, Z_CARRIER0 - 1, Z_CH0 + 1, 2.2)
	# pegs through the RC522 mounting holes (melt the tips with a soldering iron)
	for hx, hz, d in RC522_HOLES:
		x, y = rc522_to_assembly(hx, hz)
		carrier = carrier + rod(x, y, Z_CARRIER0 - RC522_PCB_T - 1.0, Z_CARRIER0 + 0.1, d - 0.4)
	# relief for the solder joints of the header row
	hx0, hy0 = rc522_to_assembly(RC522_HEADER_X[0], RC522_HEADER_Z[0])
	hx1, hy1 = rc522_to_assembly(RC522_HEADER_X[1], RC522_HEADER_Z[1])
	carrier = carrier - block(hx0 - 0.3, hy0 - 0.3, Z_CARRIER0 - 1, hx1 + 0.3, hy1 + 0.3, Z_CARRIER0 + 1.0)
	return carrier


def symbol(name: str):
	if name == "play":
		return [[(-3, -4), (4.5, 0), (-3, 4)]]
	if name == "pause":
		return [[(-3.5, -4), (-1, -4), (-1, 4), (-3.5, 4)], [(1, -4), (3.5, -4), (3.5, 4), (1, 4)]]
	raise ValueError(name)


def build_button(name: str, x: float) -> Part:
	y = BUTTON_Y
	cap = rod(x, y, Z_FLANGE1, D + BTN_PROTRUDE, BTN_CAP_D)
	cap = fillet(cap.edges().group_by(Axis.Z)[-1], 1.0)
	part = cap + rod(x, y, Z_FLANGE0, Z_FLANGE1, BTN_FLANGE_D) + rod(x, y, Z_STEM0, Z_FLANGE0, 7.0)
	for poly in symbol(name):
		face = make_face(Polygon(*poly))
		part = part - Pos(x, y, D + BTN_PROTRUDE - 0.6) * extrude(face, amount=1.0)
	return part


def build_knob(theme: str = DEFAULT_THEME) -> Part:
	x, y = ENC
	z_floor = Z_ENC + PANEL  # top of the well floor
	z0 = z_floor + KNOB_PUSH_STOP
	shaft_top = Z_ENC + ENC_SHAFT_L
	knob_h = shaft_top + 1.5 - z0
	knob = rod(x, y, z0, z0 + knob_h, KNOB_D)
	knob = fillet(knob.edges().group_by(Axis.Z)[-1], 3.0)
	for i in range(30):  # grip ridges, only on the part above the front plate
		knob = knob - (Pos(x, y, D + 0.8) * Rot(0, 0, i * 12) * Pos(KNOB_D / 2 + 0.6, 0, 0) * Cylinder(1.2, z0 + knob_h - D - 3.0, align=C_C_MIN))
	knob = knob - rod(x, y, z0 - 1, z_floor + 2.0 + 1.1, 12.5)  # nut recess
	knob = knob - rod(x, y, z0 - 1, Z_ENC + ENC_BUSHING_L + 0.6, ENC_BUSHING_D + 0.8)  # bushing
	bore = rod(x, y, z0 - 1, shaft_top + 0.5, ENC_SHAFT_D + 0.3)
	flat = block(x - 5, y + 1.6, shaft_top - ENC_FLAT_L + 0.5, x + 5, y + 5, shaft_top + 1.0)  # D-flat (shaft: 4.5 mm)
	knob = knob - (bore - flat)
	# locking screw onto the D-flat: an M3 x 12 countersunk case screw,
	# head sunk in a counterbore so nothing sticks out
	z_screw = shaft_top - ENC_FLAT_L / 2
	y_head = 1.6 + KNOB_SCREW_L  # head top, measured from the shaft axis
	radial = Pos(x, y, z_screw) * Rot(-90, 0, 0)
	knob = knob - radial * Cylinder(KNOB_SET_SCREW_D / 2, y_head, align=C_C_MIN)
	knob = knob - radial * Pos(0, 0, y_head - 1.7) * Cone(SCREW_CLEAR_D / 2, SCREW_HEAD_D / 2, 1.7, align=C_C_MIN)
	knob = knob - radial * Pos(0, 0, y_head - 0.01) * Cylinder(SCREW_HEAD_D / 2 + 0.3, KNOB_D, align=C_C_MIN)
	knob = knob - rod(x, y - KNOB_D / 2 + 6, z0 + knob_h - 0.8, z0 + knob_h + 1, 3.0)  # marker dot
	top = z0 + knob_h
	if theme == "bagger":  # wheel: hub ring and six bolts
		knob = knob - (rod(x, y, top - DECOR_DEPTH, top + 1, 22) - rod(x, y, top - 1, top + 2, 22 - 2 * DECOR_W))
		for i in range(6):
			a = math.radians(i * 60 + 30)
			knob = knob - rod(x + 7 * math.cos(a), y + 7 * math.sin(a), top - 0.8, top + 1, 2.4)
	elif theme == "elefant":  # foot: three toenails along the lower edge
		for a in (238, 270, 302):
			r = math.radians(a)
			knob = knob - rod(x + 12 * math.cos(r), y + 12 * math.sin(r), top - DECOR_DEPTH, top + 1, 5.6)
	return knob


def cartridge_origin():
	return CH_X0 + (CH_W - CARD_W) / 2, CARD_STOP, Z_CH0


def build_cartridge() -> Part:
	"""Example cartridge: put an NTAG215 sticker in the recess on the back."""
	x0, y0, z0 = cartridge_origin()
	card = slab(x0, y0, x0 + CARD_W, y0 + CARD_L, z0, z0 + CARD_T, 3.0)
	ax, ay = rc522_to_assembly(*RC522_ANTENNA)
	card = card - rod(ax, ay, z0 - 1, z0 + 0.6, NFC_STICKER_D + 0.6)
	label = block(x0 + 8, y0 + 8, z0 + CARD_T - 0.4, x0 + CARD_W - 8, y0 + CARD_L - 14, z0 + CARD_T + 1)
	card = card - label
	for i in range(4):  # thumb grooves, reachable through the window
		yr = y0 + CARD_L - 3 - i * 2.6
		card = card - block(x0 + 10, yr - 0.6, z0 + CARD_T - 0.6, x0 + CARD_W - 10, yr + 0.6, z0 + CARD_T + 1)
	# click finger on the left edge: a slot frees a 1.6 mm wide strip whose
	# bump snaps into the groove in the rail
	f_w, slot_w, f_l = 1.6, 1.0, 22.0
	yb = y0 + CARD_CLICK_Y
	card = card - block(x0 + f_w, yb - 3.0, z0 - 1, x0 + f_w + slot_w, yb - 3.0 + f_l, z0 + CARD_T + 1)
	card = card - block(x0 - 1, yb - 4.0, z0 - 1, x0 + f_w + slot_w, yb - 3.0, z0 + CARD_T + 1)
	card = card + rod(x0 + 1.1 - CARD_CLICK_BUMP, yb, z0, z0 + CARD_T, 2.2)
	return card


def build_bumper() -> Part:
	"""TPU sleeve around the four sides; printed back-face down."""
	t, lip, lt = BUMPER_T, BUMPER_LIP, BUMPER_LIP_T
	outer = slab(-t, -t, W + t, H + t, -lt, D + lt, R_CORNER + t)
	outer = fillet(outer.edges().group_by(Axis.Z)[0] + outer.edges().group_by(Axis.Z)[-1], BUMPER_R)
	bumper = outer - slab(0, 0, W, H, 0, D, R_CORNER)
	for z0, z1 in ((-lt - 1, 0.01), (D - 0.01, D + lt + 1)):
		bumper = bumper - slab(lip, lip, W - lip, H - lip, z0, z1, R_CORNER - lip)
	# card slot and the window above it
	bumper = bumper - block(CH_X0, H - lip - 1, Z_CH0, CH_X1, H + t + 1, D + lt + 1)
	# USB-C: same opening as the recess in the body, so the plug reaches in
	usb_y, usb_z = USB_C
	rw, rh = USB_RECESS
	hole = Pos(-t - 1, usb_y, usb_z) * Rot(0, 90, 0) * Box(rh, rw, t + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
	bumper = bumper - fillet(hole.edges().filter_by(Axis.X), 3.0)
	# open on the right above the lower corner: the handle protects that side
	bumper = bumper - block(W - R_CORNER - 1, R_CORNER, -BUMPER_LIP_T - 1, W + t + 1, H + t + 1, D + BUMPER_LIP_T + 1)
	return bumper


# ---------------------------------------------------------------------------
# Assembly, fit check, export
# ---------------------------------------------------------------------------


THEMED = ("body", "front_plate", "volume_knob")


def build_printed_parts(theme: str = DEFAULT_THEME) -> dict[str, Part]:
	parts = {
		"body": build_body(theme),
		"front_plate": build_front_plate(theme),
		"nfc_carrier": build_carrier(),
		"volume_knob": build_knob(theme),
		"cartridge": build_cartridge(),
		"bumper_tpu": build_bumper(),
	}
	for name, x in BUTTONS.items():
		parts[f"button_{name}"] = build_button(name, x)
	return parts


# Rotation that puts each part in its print orientation (face on the bed).
PRINT_ROTATION = {
	"body": (0, 0, 0),
	"front_plate": (180, 0, 0),
	"nfc_carrier": (180, 0, 0),
	"volume_knob": (0, 0, 0),
	"cartridge": (0, 0, 0),
	"bumper_tpu": (0, 0, 0),
	"button_play": (180, 0, 0),
	"button_pause": (180, 0, 0),
}


def bbox_overlap(a, b) -> bool:
	ba, bb = a.bounding_box(), b.bounding_box()
	amin, amax, bmin, bmax = (tuple(v) for v in (ba.min, ba.max, bb.min, bb.max))
	return all(amin[i] < bmax[i] and bmin[i] < amax[i] for i in range(3))


def check_fit(printed: dict[str, Part], components: list[Component], tolerance=0.01, only=None) -> list[str]:
	"""Pairwise collision check; with `only`, just the pairs that involve those parts."""
	solids = {f"part:{k}": v for k, v in printed.items()}
	solids.update({f"elec:{c.name}": c.keepout for c in components})
	skip = set()
	for c in components:
		if c.clearance_only:
			skip.update(frozenset((f"elec:{c.name}", f"part:{p}")) for p in printed)
		skip.update(frozenset((f"elec:{c.name}", f"elec:{o}")) for o in c.ignore)
	problems = []
	for (na, a), (nb, b) in itertools.combinations(solids.items(), 2):
		if frozenset((na, nb)) in skip or not bbox_overlap(a, b):
			continue
		if only and not ({na, nb} & {f"part:{p}" for p in only}):
			continue
		volume = (a & b).volume
		if volume > tolerance:
			problems.append(f"{na} <-> {nb}: {volume:.2f} mm³ overlap")
	# everything must fit on the print bed
	for name, part in printed.items():
		size = (Rot(*PRINT_ROTATION[name]) * part).bounding_box().size
		if size.X > BED - 5 or size.Y > BED - 5:
			problems.append(f"part:{name} too large for a {BED:.0f} mm bed: {size.X:.0f} x {size.Y:.0f}")
	return problems


def to_print_orientation(name: str, part: Part) -> Part:
	rotated = Rot(*PRINT_ROTATION[name]) * part
	bb = rotated.bounding_box()
	return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * rotated


def export(printed: dict[str, Part], components: list[Component], themed: dict[str, dict[str, Part]]):
	"""STLs: common parts as <name>.stl, themed ones as <name>_<theme>.stl."""
	(OUT / "stl").mkdir(parents=True, exist_ok=True)
	(OUT / "assembly").mkdir(parents=True, exist_ok=True)
	for old in (OUT / "stl").glob("*.stl"):
		old.unlink()
	for name, part in printed.items():
		if name not in THEMED:
			export_stl(to_print_orientation(name, part), str(OUT / "stl" / f"{name}.stl"))
		export_stl(part, str(OUT / "assembly" / f"part_{name}.stl"))
	for theme, parts in themed.items():
		for name, part in parts.items():
			export_stl(to_print_orientation(name, part), str(OUT / "stl" / f"{name}_{theme}.stl"))
	for c in components:
		if c.clearance_only:
			continue
		export_stl(c.detail if c.detail is not None else c.keepout, str(OUT / "assembly" / f"elec_{c.name}.stl"))
	export_step(assembly(printed, components), str(OUT / "ullibox_assembly.step"))


def assembly(printed: dict[str, Part], components: list[Component]) -> Compound:
	parts = []
	for name, part in printed.items():
		part.label = name
		parts.append(part)
	elec = []
	for c in components:
		if c.clearance_only:
			continue
		shape = c.detail if c.detail is not None else c.keepout
		shape.label = c.name
		elec.append(shape)
	return Compound(
		label="ullibox",
		children=[Compound(label="printed", children=parts), Compound(label="electronics", children=elec)],
	)


def main(argv=None):
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("--no-show", action="store_true", help="do not send the model to the OCP CAD viewer")
	parser.add_argument("--check-only", action="store_true", help="only run the fit check")
	parser.add_argument("--no-detail", action="store_true", help="skip the detailed STEP models")
	parser.add_argument("--theme", choices=THEMES, default=DEFAULT_THEME, help="theme for the assembly and the viewer")
	args = parser.parse_args(argv)

	printed = build_printed_parts(args.theme)
	components = build_components(detail=not (args.no_detail or args.check_only))
	problems = check_fit(printed, components)
	themed = {args.theme: {n: printed[n] for n in THEMED}}
	for theme in THEMES:
		if theme == args.theme:
			continue
		parts = dict(printed, body=build_body(theme), front_plate=build_front_plate(theme), volume_knob=build_knob(theme))
		problems += [f"[{theme}] {p}" for p in check_fit(parts, components, only=THEMED)]
		themed[theme] = {n: parts[n] for n in THEMED}
	if problems:
		print("FIT CHECK FAILED:")
		for p in problems:
			print("  -", p)
	else:
		print(f"Fit check OK: {len(printed)} printed parts, {len(components)} electronic parts, themes {', '.join(THEMES)}, no collisions.")
	if args.check_only:
		return 1 if problems else 0

	export(printed, components, themed)
	print(f"Exported STL files to {OUT / 'stl'} and the assembly to {OUT / 'ullibox_assembly.step'}")

	if not args.no_show:
		# Keep the local OCP viewer connection off any system HTTP proxy.
		for var in ("NO_PROXY", "no_proxy"):
			os.environ[var] = ",".join(filter(None, [os.environ.get(var, ""), "127.0.0.1", "localhost"]))
		try:
			from ocp_vscode import show
		except ImportError:
			print("ocp_vscode not installed – skipping the viewer")
		else:
			show(assembly(printed, components))
	return 1 if problems else 0


if __name__ == "__main__":
	sys.exit(main())
