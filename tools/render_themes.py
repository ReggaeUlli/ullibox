"""Painted concept renders of the three themes (painting ideas, not print files).

Splits the printed parts into colour regions with simple prisms and renders
each theme from the front. Writes doc/theme_<name>.png and doc/themes.png.

    xvfb-run python tools/render_themes.py
"""

import importlib.util
import sys
from pathlib import Path

import pyvista as pv
from build123d import Circle, Ellipse, Polygon, Pos, Rectangle, RectangleRounded, export_stl, extrude

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hd", ROOT / "hardware-design.py")
hd = importlib.util.module_from_spec(spec)
sys.modules["hd"] = hd
spec.loader.exec_module(hd)

W, H = hd.W, hd.H
TMP = ROOT / "output" / "paint"
DOC = ROOT / "doc"


def prism(face):
	return extrude(Pos(0, 0, -50) * face, 200)


def handle_zone():
	return prism(Pos(W + 100, 50) * Rectangle(200, 300))


SCHEMES = {
	"basis": {
		"base": {"body": "#f4d58d", "front_plate": "#fbe6b0", "volume_knob": "#9fd8b5", "cartridge": "#c3b2ea", "bumper_tpu": "#f6b8c8"},
		"regions": [("body", handle_zone(), "#9fd8b5")],
	},
	"bagger": {
		"base": {"body": "#f6c453", "front_plate": "#f6c453", "volume_knob": "#4a4a55", "cartridge": "#a9d4f5", "bumper_tpu": "#5a5a66"},
		"regions": [
			("front_plate", prism(Pos(73.5, 24.5) * RectangleRounded(137, 41, 20.4)), "#5a5a66"),  # crawler track
			("front_plate", prism(Pos(44.5, 75) * Rectangle(61, 50)), "#e9edf2"),  # cab
			("body", prism(Polygon((W + 26, 40), (W + 28, 28), (W + 46, 26), (W + 57, 40), (W + 56, 60), (W + 36, 64), align=None)), "#8d939b"),  # bucket
			("body", prism(Pos(W + 15, 34) * Rectangle(26, 14)), "#c9ced6"),  # hydraulic arm
			("body", prism(Pos(W + 28, 99) * Circle(4.5)), "#4a4a55"),  # pins
			("body", prism(Pos(W + 46, 58) * Circle(4.5)), "#4a4a55"),
			("volume_knob", prism(Pos(*hd.ENC) * Circle(11)), "#f6c453"),  # hub
		],
	},
	"elefant": {
		"base": {"body": "#b8c6d9", "front_plate": "#b8c6d9", "volume_knob": "#9fb0c6", "cartridge": "#f4d58d", "bumper_tpu": "#c3b2ea"},
		"regions": [
			("front_plate", prism(Pos(hd.SPK_C[0] - 6, hd.SPK_C[1]) * Ellipse(24, 23)), "#f6c1cf"),  # ear
			("front_plate", prism(Pos(138.5, 87) * Circle(2.6)), "#2f2a3d"),  # eye
			("front_plate", prism(Pos(139.3, 87.8) * Circle(0.8)), "#ffffff"),
			("body", prism(Pos(W + 6, 37) * Rectangle(12, 20)), "#f6c1cf"),  # trunk tip
		]
		+ [("volume_knob", prism(Pos(hd.ENC[0] + 12 * c, hd.ENC[1] + 12 * s) * Circle(2.9)), "#fff6e5") for c, s in ((-0.53, -0.848), (0, -1), (0.53, -0.848))],
	},
}
FIXED = {"button_play": "#f29a8c", "button_pause": "#8fbfe6", "nfc_carrier": "#e6e4ee"}


def paint(theme):
	parts = hd.build_printed_parts(theme)
	scheme = SCHEMES[theme]
	pieces = []  # (shape, colour)
	for name, part in parts.items():
		colour = FIXED.get(name) or scheme["base"].get(name, "#dddddd")
		rest = part
		for target, zone, zone_colour in scheme["regions"]:
			if target != name:
				continue
			piece = rest & zone
			if piece.volume > 0.01:
				pieces.append((piece, zone_colour))
				rest = rest - zone
		pieces.append((rest, colour))
	folder = TMP / theme
	folder.mkdir(parents=True, exist_ok=True)
	files = []
	for i, (shape, colour) in enumerate(pieces):
		f = folder / f"{i:02d}.stl"
		export_stl(shape, str(f), tolerance=0.02, angular_tolerance=0.15)
		files.append((f, colour))
	led = ROOT / "output" / "assembly" / "elec_status_led.stl"
	if led.exists():
		files.append((led, "#ffffff"))
	return files


def render(files, out):
	plotter = pv.Plotter(off_screen=True, window_size=(1200, 900))
	for f, colour in files:
		plotter.add_mesh(pv.read(f), color=colour, smooth_shading=False, specular=0.25, ambient=0.25, diffuse=0.8)
	plotter.camera_position = [(205, -95, 265), (100, 54, 12), (0, 1, 0)]
	plotter.enable_anti_aliasing("ssaa")
	plotter.screenshot(str(out), transparent_background=True)
	plotter.close()
	print("wrote", out)


def main():
	from PIL import Image

	shots = []
	for theme in hd.THEMES:
		out = DOC / f"theme_{theme}.png"
		render(paint(theme), out)
		shots.append(Image.open(out))
	w, h = shots[0].size
	sheet = Image.new("RGBA", (w * len(shots), h), (246, 241, 251, 255))
	for i, im in enumerate(shots):
		sheet.alpha_composite(im, (i * w, 0))
	sheet.convert("RGB").save(DOC / "themes.png")
	print("wrote", DOC / "themes.png")


if __name__ == "__main__":
	main()
