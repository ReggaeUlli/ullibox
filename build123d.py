import importlib
import os
import sys
from pathlib import Path

# Keep the local OCP viewer connection off any system HTTP proxy.
for proxy_bypass_variable in ("NO_PROXY", "no_proxy"):
	current_bypass = os.environ.get(proxy_bypass_variable, "")
	os.environ[proxy_bypass_variable] = ",".join(
		filter(None, [current_bypass, "127.0.0.1", "localhost"])
	)

from ocp_vscode import show


# This file has the same name as the installed package, so avoid importing
# this script again when resolving the build123d library.
script_directory = Path(__file__).resolve().parent
original_path = sys.path.copy()
sys.path = [
	path
	for path in sys.path
	if Path(path or ".").resolve() != script_directory
]
build123d = importlib.import_module("build123d")
sys.path = original_path

Align = build123d.Align
Box = build123d.Box
Cylinder = build123d.Cylinder
Pos = build123d.Pos
export_step = build123d.export_step
export_stl = build123d.export_stl
fillet = build123d.fillet


# Overall size in millimetres. The form is small enough for a child's hand.
WIDTH = 120
HEIGHT = 78
DEPTH = 32
WALL = 3
CORNER_RADIUS = 8


def rounded_box(width, height, depth, radius):
	box = Box(width, height, depth, align=(Align.MIN, Align.MIN, Align.MIN))
	return fillet(box.edges(), radius=radius)


def speaker_holes():
	holes = []
	for row in range(3):
		for column in range(7):
			holes.append(
				Pos(76 + column * 5, 17 + row * 5, DEPTH - 2)
				* Cylinder(1.4, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
			)
	return holes


def build_player():
	outer = rounded_box(WIDTH, HEIGHT, DEPTH, CORNER_RADIUS)
	inner = Pos(WALL, WALL, WALL) * rounded_box(
		WIDTH - 2 * WALL,
		HEIGHT - 2 * WALL,
		DEPTH,
		CORNER_RADIUS - WALL,
	)

	player = outer - inner

	# Cassette-style viewing window and the NFC card slot on the front.
	window = Pos(21, 46, DEPTH - 2) * Box(
		52, 16, 5, align=(Align.MIN, Align.MIN, Align.MIN)
	)
	nfc_slot = Pos(91, 43, DEPTH - 2) * Box(
		20, 24, 5, align=(Align.MIN, Align.MIN, Align.MIN)
	)
	player = player - window - nfc_slot

	for hole in speaker_holes():
		player = player - hole

	# Raised controls can later be replaced with separate soft-touch parts.
	window_frame = Pos(18, 43, DEPTH - 1) * Box(
		58, 22, 3, align=(Align.MIN, Align.MIN, Align.MIN)
	)
	play_button = Pos(16, 16, DEPTH - 1) * Cylinder(
		7, 4, align=(Align.CENTER, Align.CENTER, Align.MIN)
	)
	stop_button = Pos(39, 16, DEPTH - 1) * Cylinder(
		7, 4, align=(Align.CENTER, Align.CENTER, Align.MIN)
	)

	return player + window_frame + play_button + stop_button


def main():
	player = build_player()
	export_stl(player, "music_player.stl")
	export_step(player, "music_player.step")
	show(player)
	print("Created music_player.stl and music_player.step")


if __name__ == "__main__":
	main()
