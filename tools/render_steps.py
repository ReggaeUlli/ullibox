"""Step-by-step assembly pictures from the CAD model (IKEA style).

Each step shows the parts that are already in place in light grey, the new
parts in colour, pulled out along the way they go in, with an arrow.
Writes doc/build-guide/images/step_XX.png.

    python hardware-design.py --no-show        # writes output/assembly/*.stl
    xvfb-run python tools/render_steps.py
"""

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parents[1]
ASM = ROOT / "output" / "assembly"
OUT = ROOT / "doc" / "build-guide" / "images"

spec = importlib.util.spec_from_file_location("hd", ROOT / "hardware-design.py")
hd = importlib.util.module_from_spec(spec)
sys.modules["hd"] = hd
spec.loader.exec_module(hd)

DONE = "#dcd8e4"
SCREW = "#7d828c"
COLORS = {
	"part_body": "#f4d58d",
	"part_front_plate": "#f8e2a6",
	"part_nfc_carrier": "#e6e4ee",
	"part_button_play": "#f29a8c",
	"part_button_pause": "#8fbfe6",
	"part_volume_knob": "#9fd8b5",
	"part_cartridge": "#c3b2ea",
	"part_bumper_tpu": "#f6b8c8",
	"elec_battery_3000mAh": "#555555",
	"elec_lolin_s3_pro": "#7a3fa0",
	"elec_max98357a": "#2f5fa0",
	"elec_rc522": "#2f6fb0",
	"elec_speaker_40mm": "#4a4540",
	"elec_buttons_switches": "#3d7a4a",
	"elec_encoder_ec11": "#6a6f78",
	"elec_status_led": "#ffffff",
}

FRONT = ["part_front_plate", "part_nfc_carrier", "elec_rc522", "elec_speaker_40mm", "part_button_play", "part_button_pause", "elec_buttons_switches", "elec_encoder_ec11", "part_volume_knob", "elec_status_led"]
BODY = ["part_body", "elec_lolin_s3_pro", "elec_max98357a", "elec_battery_3000mAh"]


# --- screws (simple stand-ins) -------------------------------------------------
def screw(x, y, z, length, d, head_d, axis=(0, 0, 1), countersunk=False):
	"""Screw whose head sits at (x, y, z) and whose shaft points along axis."""
	a = np.array(axis, float)
	a /= np.linalg.norm(a)
	head_h = 1.7 if countersunk else 1.3
	shaft = pv.Cylinder(center=np.array((x, y, z)) + a * (head_h + length / 2), direction=a, radius=d / 2, height=length, resolution=24)
	if countersunk:
		head = pv.Cone(center=np.array((x, y, z)) + a * head_h / 2, direction=-a, height=head_h, radius=head_d / 2, resolution=24)
	else:
		head = pv.Cylinder(center=np.array((x, y, z)) + a * head_h / 2, direction=a, radius=head_d / 2, height=head_h, resolution=24)
	return shaft.triangulate() + head.triangulate()


def carrier_screws():
	return [screw(x, y, hd.Z_CARRIER0 - 1.3, 6, 2, 3.8) for x, y in hd.carrier_screws()]


def button_screws():
	z = hd.Z_BTN_PCB_TOP - hd.BTN_PCB_T - 1.3
	return [screw(x, y, z, 6, 2, 3.8) for x, y in hd.BTN_PCB_HOLES]


def case_screws():
	return [screw(x, y, 0, 12 - 1.7, 3, hd.SCREW_HEAD_D, countersunk=True) for x, y in hd.SCREWS]


def knob_screw():
	x, y = hd.ENC
	z = hd.Z_ENC + hd.ENC_SHAFT_L - hd.ENC_FLAT_L / 2
	return [screw(x, y + 1.6 + hd.KNOB_SCREW_L, z, hd.KNOB_SCREW_L - 1.7, 3, hd.SCREW_HEAD_D, axis=(0, -1, 0), countersunk=True)]


# --- steps -----------------------------------------------------------------------
# (file, done parts, [(new parts or screw meshes, offset)], camera)
UNDER = [(170, -150, -190), (73, 50, 5), (0, 0, -1)]  # looking at the inside of the front plate, at an angle
TOP = [(-60, -170, 200), (78, 50, 12), (0, 0, 1)]  # looking into the open body, at an angle
SIDE = [(250, -230, 120), (85, 45, 15), (0, 0, 1)]
FRONT_VIEW = [(205, -95, 265), (100, 54, 12), (0, 1, 0)]


def steps():
	carrier = ["part_nfc_carrier"]
	return [
		("step_01", carrier, [(["elec_rc522"], (0, 0, -18))], [(130, -40, -130), (45, 75, 5), (0, 0, -1)]),
		("step_02", ["part_front_plate"], [(["part_nfc_carrier", "elec_rc522"], (0, 0, -22)), (carrier_screws(), (0, 0, -40))], UNDER),
		("step_03", ["part_front_plate", "part_nfc_carrier", "elec_rc522"], [(["elec_speaker_40mm"], (0, 0, -28))], UNDER),
		("step_04", ["part_front_plate", "part_nfc_carrier", "elec_rc522", "elec_speaker_40mm"], [(["part_button_play", "part_button_pause"], (0, 0, -14)), (["elec_buttons_switches"], (0, 0, -30)), (button_screws(), (0, 0, -44))], UNDER),
		("step_05", FRONT[:7], [(["elec_encoder_ec11"], (0, 0, -24)), (["part_volume_knob"], (0, 0, 26)), (knob_screw(), (0, 22, 0))], [(260, -170, -60), (105, 35, 22), (0, 0, 1)]),
		("step_06", FRONT[:9], [(["elec_status_led"], (0, 0, -18))], UNDER),
		("step_07", ["part_body"], [(["elec_lolin_s3_pro"], (0, 0, 24)), (["elec_max98357a"], (0, 0, 24)), (["elec_battery_3000mAh"], (0, 0, 34))], TOP),
		("step_09", BODY, [(FRONT, (0, 0, 45)), (case_screws(), (0, 0, -30))], SIDE),
		("step_10", BODY + FRONT, [(["part_bumper_tpu"], (0, 0, -40))], [(250, -210, 140), (90, 45, 5), (0, 0, 1)]),
		("step_11", BODY + FRONT + ["part_bumper_tpu"], [(["part_cartridge"], (0, 45, 0))], FRONT_VIEW),
	]


def load(name):
	return pv.read(ASM / f"{name}.stl")


def arrow(mesh, offset, plotter):
	"""Arrow from the pulled-out position back towards where the part goes."""
	off = np.array(offset, float)
	length = np.linalg.norm(off)
	if length < 1:
		return
	c = np.array(mesh.center)
	start = c + off * 0.15
	direction = -off / length
	a = pv.Arrow(start=start, direction=direction, scale=max(length * 0.8, 18), tip_length=0.3, tip_radius=0.12, shaft_radius=0.045)
	plotter.add_mesh(a, color="#e8786a")


def render(name, done, new, camera):
	p = pv.Plotter(off_screen=True, window_size=(1400, 1050))
	for part in done:
		p.add_mesh(load(part), color=DONE, smooth_shading=False, ambient=0.3, diffuse=0.75, specular=0.1)
	for items, offset in new:
		meshes = []
		for item in items:
			if isinstance(item, str):
				meshes.append((load(item).translate(offset, inplace=False), COLORS.get(item, "#cccccc")))
			else:
				meshes.append((item.translate(offset, inplace=False), SCREW))
		for mesh, colour in meshes:
			p.add_mesh(mesh, color=colour, smooth_shading=False, ambient=0.25, diffuse=0.8, specular=0.25)
		group = meshes[0][0]
		for mesh, _ in meshes[1:]:
			group = group + mesh
		arrow(group, offset, p)
	p.camera_position = camera
	p.camera.zoom(1.05)
	p.enable_anti_aliasing("ssaa")
	OUT.mkdir(parents=True, exist_ok=True)
	path = OUT / f"{name}.png"
	p.screenshot(str(path), transparent_background=True)
	p.close()
	from PIL import Image  # crop the empty border

	im = Image.open(path)
	l, t, r, b = im.getchannel("A").getbbox()
	pad = 24
	im.crop((max(l - pad, 0), max(t - pad, 0), min(r + pad, im.width), min(b + pad, im.height))).save(path)
	print("wrote", OUT / f"{name}.png")


def main():
	if not (ASM / "part_body.stl").exists():
		sys.exit("run `python hardware-design.py --no-show` first")
	for name, done, new, camera in steps():
		render(name, done, new, camera)


if __name__ == "__main__":
	main()
