import importlib
import os
import sys
from pathlib import Path

from ocp_vscode import show

# Keep the local OCP viewer connection off any system HTTP proxy.
for proxy_bypass_variable in ("NO_PROXY", "no_proxy"):
	current_bypass = os.environ.get(proxy_bypass_variable, "")
	os.environ[proxy_bypass_variable] = ",".join(
		filter(None, [current_bypass, "127.0.0.1", "localhost"])
	)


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
Compound = build123d.Compound
Polygon = build123d.Polygon
Pos = build123d.Pos
export_step = build123d.export_step
export_stl = build123d.export_stl
extrude = build123d.extrude
fillet = build123d.fillet
make_face = build123d.make_face


# Overall size in millimetres. The form is small enough for a child's hand.
WIDTH = 120
HEIGHT = 78
DEPTH = 32
WALL = 5
CORNER_RADIUS = 8
COVER_SPLIT_Z = 16


def rounded_box(width, height, depth, radius):
	box = Box(width, height, depth, align=(Align.MIN, Align.MIN, Align.MIN))
	return fillet(box.edges(), radius=radius)


def speaker_holes():
	holes = []
	for row in range(3):
		for column in range(7):
			holes.append(
				Pos(86 + column * 4, 17 + row * 4, DEPTH - 2)
				* Cylinder(1.4, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
			)
	return holes


def symbol_cutter(points, x, y):
	symbol = make_face(Polygon(*points))
	return Pos(x, y, DEPTH + 3.5) * extrude(symbol, amount=2.5)


def button_assembly(x, y, symbol):
	# The wide foot seats into the top wall; the smaller pin remains easy to press.
	foot = Pos(x, y, DEPTH - 3) * Cylinder(
		8, 5, align=(Align.CENTER, Align.CENTER, Align.MIN)
	)
	pin = Pos(x, y, DEPTH - 1) * Cylinder(
		5.5, 6, align=(Align.CENTER, Align.CENTER, Align.MIN)
	)
	return foot + pin - symbol


def button_hole(x, y):
	return Pos(x, y, DEPTH - 3) * Cylinder(
		8, 5, align=(Align.CENTER, Align.CENTER, Align.MIN)
	)


def button_specs():
	play_sign = [(-3, -3), (4, 0), (-3, 3)]
	pause_sign = [(-3, -3), (-1, -3), (-1, 3), (-3, 3)]
	forward_sign = [(-4, -3), (-2, 0), (-4, 3)]
	backward_sign = [(4, -3), (2, 0), (4, 3)]

	buttons_y_pos = 20
	play_position = (17, buttons_y_pos)
	pause_position = (36, buttons_y_pos)
	forward_position = (74, buttons_y_pos)
	backward_position = (55, buttons_y_pos)

	return [
		("play_button", play_position, symbol_cutter(play_sign, *play_position)),
		(
			"pause_button",
			pause_position,
			symbol_cutter(pause_sign, *pause_position)
			+ symbol_cutter(pause_sign, pause_position[0] + 5, buttons_y_pos),
		),
		(
			"back_button",
			backward_position,
			symbol_cutter(backward_sign, backward_position[0] - 5.5, backward_position[1])
			+ symbol_cutter(backward_sign, backward_position[0] - 2, backward_position[1]),
		),
		(
			"forward_button",
			forward_position,
			symbol_cutter(forward_sign, forward_position[0] + 2, forward_position[1])
			+ symbol_cutter(forward_sign, forward_position[0] + 5, forward_position[1]),
		),
	]


def housing_shell():
	outer = rounded_box(WIDTH, HEIGHT, DEPTH, CORNER_RADIUS)
	inner = Pos(WALL, WALL, WALL) * rounded_box(
		WIDTH - 2 * WALL,
		HEIGHT - 2 * WALL,
		DEPTH - 2 * WALL - 10,
		CORNER_RADIUS - WALL,
	)
	return outer - inner


def build_back_cover(housing):
	back_clip = Box(
		WIDTH,
		HEIGHT,
		COVER_SPLIT_Z,
		align=(Align.MIN, Align.MIN, Align.MIN),
	)
	return housing & back_clip


def build_front_cover(housing):
	front_clip = Pos(0, 0, COVER_SPLIT_Z) * Box(
		WIDTH,
		HEIGHT,
		DEPTH - COVER_SPLIT_Z,
		align=(Align.MIN, Align.MIN, Align.MIN),
	)
	front = housing & front_clip

	# A shallow top recess accepts a simple cartridge, like a handheld game slot.
	cartridge_pos = Pos(18, 43, DEPTH - 10)
	cartridge_slot = cartridge_pos * Box(
		62, 50, 5, align=(Align.MIN, Align.MIN, Align.MIN)
	)
	cartridge_see_through = Pos(24, 43, DEPTH - 5) * Box(
		50, 50, 10, align=(Align.MIN, Align.MIN, Align.MIN)
	)
	front = front - cartridge_slot
	front = front - cartridge_see_through

	for hole in speaker_holes():
		front = front - hole
	for _, (x, y), _ in button_specs():
		front = front - button_hole(x, y)
	return front


def build_buttons():
	button_parts = []
	for name, (x, y), symbol in button_specs():
		button = button_assembly(x, y, symbol)
		button.label = name
		button_parts.append(button)
	return button_parts


def build_player():
	housing = housing_shell()
	back_cover = build_back_cover(housing)
	front_cover = build_front_cover(housing)
	back_cover.label = "back_cover"
	front_cover.label = "front_cover"
	button_parts = build_buttons()
	buttons = Compound(button_parts, label="buttons", children=button_parts)
	return Compound(
		[back_cover, front_cover, buttons],
		label="ulli_box",
		children=[back_cover, front_cover, buttons],
	)


def main():
	name = "ulli_box"
	player = build_player()
	os.makedirs("output", exist_ok=True)
	export_stl(player, f"output/{name}.stl")
	export_step(player, f"output/{name}.step")
	show(player)
	print(f"Created {name}.stl and {name}.step in output directory")


if __name__ == "__main__":
	main()
