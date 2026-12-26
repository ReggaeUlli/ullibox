"""Render overview images of the assembly into doc/ (needs pyvista).

Run `python hardware-design.py --no-show` first, then `python tools/render.py`.
On a headless Linux machine use `xvfb-run python tools/render.py`.
"""

from pathlib import Path

import pyvista as pv

ROOT = Path(__file__).resolve().parents[1]
ASM = ROOT / "output" / "assembly"
DOC = ROOT / "doc"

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
	"elec_usb_c_plug": "#222222",
	"elec_max98357a": "#2b6cb0",
	"elec_speaker_40mm": "#333333",
	"elec_rc522": "#1f5fa8",
	"elec_buttons_switches": "#2e8b57",
	"elec_encoder_ec11": "#9aa0a6",
	"elec_status_led": "#ffffff",
}

EXPLODE = {  # z offsets for the exploded view
	"part_body": -45,
	"elec_battery_3000mAh": -30,
	"elec_lolin_s3_pro": -30,
	"elec_max98357a": -30,
	"elec_usb_c_plug": -30,
	"part_front_plate": 25,
	"elec_speaker_40mm": 10,
	"elec_rc522": 5,
	"part_nfc_carrier": 15,
	"part_cartridge": 40,
	"elec_buttons_switches": 5,
	"part_button_play": 40,
	"part_button_pause": 40,
	"elec_encoder_ec11": 10,
	"part_volume_knob": 50,
	"part_bumper_tpu": -10,
	"elec_status_led": 10,
}


def load(names=None):
	meshes = {}
	for path in sorted(ASM.glob("*.stl")):
		if names is None or path.stem in names:
			meshes[path.stem] = pv.read(path)
	return meshes


def shot(meshes, file, camera, opacity=None, offsets=None, size=(1400, 1000)):
	plotter = pv.Plotter(off_screen=True, window_size=size)
	plotter.set_background("#f6f1fb")
	for name, mesh in meshes.items():
		if offsets:
			mesh = mesh.translate((0, 0, offsets.get(name, 0)), inplace=False)
		plotter.add_mesh(
			mesh,
			color=COLORS.get(name, "#cccccc"),
			opacity=(opacity or {}).get(name, 1.0),
			smooth_shading=False,
			specular=0.2,
		)
	plotter.camera_position = camera
	plotter.enable_anti_aliasing("ssaa")
	plotter.screenshot(str(DOC / file) if not str(file).startswith("/") else file)
	plotter.close()
	print("wrote", DOC / file)


def main():
	DOC.mkdir(exist_ok=True)
	everything = load()
	centre = (73, 50, 15)
	# front view, standing upright (y is up)
	shot(everything, "proto1_front.png", [(205, -95, 265), (100, 54, 12), (0, 1, 0)])
	# without the TPU bumper
	bare = {k: v for k, v in everything.items() if k != "part_bumper_tpu"}
	shot(bare, "proto1_front_no_bumper.png", [(205, -95, 265), (100, 54, 12), (0, 1, 0)])
	# x-ray: transparent shell
	xray = {k: v for k, v in everything.items() if k not in ("usb_c_plug", "part_bumper_tpu")}
	shot(xray, "proto1_xray.png", [(73, 50, 270), centre, (0, 1, 0)], opacity={"part_body": 0.15, "part_front_plate": 0.12})
	# inside of the body (front plate removed)
	inside = {k: v for k, v in everything.items() if k in ("part_body", "elec_battery_3000mAh", "elec_lolin_s3_pro", "elec_max98357a", "elec_usb_c_plug")}
	shot(inside, "proto1_body_inside.png", [(68, -60, 220), (68, 50, 5), (0, 1, 0)])
	# back of the front plate with everything mounted to it
	front_side = {
		k: v
		for k, v in everything.items()
		if k not in ("part_body", "part_bumper_tpu", "elec_battery_3000mAh", "elec_lolin_s3_pro", "elec_max98357a", "elec_usb_c_plug")
	}
	shot(front_side, "proto1_front_plate_inside.png", [(68, -40, -200), (68, 50, 20), (0, 1, 0)])
	# exploded
	shot(everything, "proto1_exploded.png", [(330, -160, 260), (68, 50, 10), (0, 1, 0)], offsets=EXPLODE, size=(1400, 1100))


if __name__ == "__main__":
	main()
