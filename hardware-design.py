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
Rot = build123d.Rot
import_step = build123d.import_step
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

class Button:
	def __init__(self, name, x, y, symbol, x_offsets=(0,)):
		self.name:str = name
		self.x:float = x
		self.y:float = y
		self.symbol:list[tuple[float, float]] = symbol
		self.x_offsets:list[float] = x_offsets

	def cut_out_symbol(self, x_offset: float = 0):
		symbol = make_face(Polygon(*self.symbol))
		return Pos(self.x + x_offset, self.y, DEPTH + 3.5) * extrude(
			symbol, amount=2.5
		)

	def assembly(self):
		# The wide foot seats into the top wall; the smaller pin remains easy to press.
		foot = Pos(self.x, self.y, DEPTH - 3) * Cylinder(
			8, 5, align=(Align.CENTER, Align.CENTER, Align.MIN)
		)
		pin = Pos(self.x, self.y, DEPTH - 1) * Cylinder(
			5.5, 6, align=(Align.CENTER, Align.CENTER, Align.MIN)
		)
		cutters = Compound(
			[self.cut_out_symbol(x_offset) for x_offset in self.x_offsets]
		)
		return foot + pin - cutters
	
	def hole(self):
		return Pos(self.x, self.y, DEPTH - 3) * Cylinder(
			8, 5, align=(Align.CENTER, Align.CENTER, Align.MIN)
		)


buttons_y_pos = 20
play_button = Button("play_button", 17, buttons_y_pos, [(-3, -3), (4, 0), (-3, 3)])
pause_button = Button(
	"pause_button",
	36,
	buttons_y_pos,
	[(-1, -3), (1, -3), (1, 3), (-1, 3)],
	(-2.5, 2.5),
)
"""
forward_button = Button(
	"forward_button",
	74,
	buttons_y_pos,
	[(-2, -3), (0, 0), (-2, 3)],
	(0, 3),
)
backward_button = Button(
	"back_button",
	55,
	buttons_y_pos,
	[(2, -3), (0, 0), (2, 3)],
	(-3, 0),
)
"""

buttons = [play_button, pause_button]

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
	for button in buttons:
		front = front - button.hole()
	return front


def build_buttons():
	button_parts = []
	for button in buttons:
		part = button.assembly()
		part.label = button.name
		button_parts.append(part)
	return button_parts


def place_asset(filename, rotation, minimum, label):
	asset = import_step(script_directory / "assets" / filename)
	rotated_asset = Rot(*rotation) * asset
	asset_minimum = rotated_asset.bounding_box().min
	translation = tuple(
		desired - actual for desired, actual in zip(minimum, asset_minimum)
	)
	placed_asset = Pos(*translation) * rotated_asset
	placed_asset.label = label
	return placed_asset


def build_electronics():
	# The RC522 lies directly below the cartridge wall, with its antenna facing it.
	rc522 = place_asset("RC522.stp", (90,180, 0), (25, 33, 8), "rc522")
	dfplayer = place_asset(
		"DFPlayer Mini Assem v1.step",
		(90, 0, 0),
		(85, 8, 5.2),
		"dfplayer",
	)
	esp32 = place_asset("esp32.stp", (0, 0, 0), (85, 40, 8), "esp32")
	return [rc522, dfplayer, esp32]


def build_player():
	housing = housing_shell()
	back_cover = build_back_cover(housing)
	front_cover = build_front_cover(housing)
	back_cover.label = "back_cover"
	front_cover.label = "front_cover"
	button_parts = build_buttons()
	buttons = Compound(button_parts, label="buttons", children=button_parts)
	electronic_parts = build_electronics()
	electronics = Compound(
		electronic_parts,
		label="electronics",
		children=electronic_parts,
	)
	return Compound(
		[back_cover, front_cover, buttons, electronics],
		label="ulli_box",
		children=[back_cover, front_cover, buttons, electronics],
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
