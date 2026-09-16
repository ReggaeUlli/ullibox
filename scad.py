from solid import (
    cube,
    cylinder,
    difference,
    minkowski,
    scad_render_to_file,
    translate,
    union,
)


# Main enclosure dimensions in millimetres.
WIDTH = 120
HEIGHT = 78
DEPTH = 32
WALL = 3
CORNER = 8


def rounded_box(width, height, depth, radius):
    return minkowski()(
        cube([width - 2 * radius, height - 2 * radius, depth - 2 * radius]),
        cylinder(r=radius, h=1),
    )


def speaker_grille():
    holes = []
    for row in range(3):
        for column in range(7):
            x = 76 + column * 5
            y = 17 + row * 5
            holes.append(translate((x, y, -1))(cylinder(r=1.4, h=5)))
    return union()(*holes)


def front_controls():
    # Cassette-style window and two large child-friendly buttons.
    window = translate((18, 43, DEPTH))(cube([58, 22, 3]))
    left_button = translate((16, 16, DEPTH))(cylinder(r=7, h=4))
    right_button = translate((39, 16, DEPTH))(cylinder(r=7, h=4))
    return union()(window, left_button, right_button)


def cassette_window_cutout():
    return translate((21, 46, DEPTH - 2))(cube([52, 16, 5]))


def nfc_card_slot():
    # A shallow front slot accepts a cassette-shaped NFC card or tag holder.
    return translate((91, 43, DEPTH - 2))(cube([20, 24, 5]))


def model():
    outer = rounded_box(WIDTH, HEIGHT, DEPTH, CORNER)
    inner = (
        rounded_box(WIDTH - 2 * WALL, HEIGHT - 2 * WALL, DEPTH - 2 * WALL, CORNER - WALL)
    )

    shell = difference()(
        outer,
        inner,
        #cassette_window_cutout(),
        #nfc_card_slot(),
        #speaker_grille(),
    )

    # Raised parts are separate in the design so they can be printed in a
    # contrasting colour or replaced with soft buttons during prototyping.
    return union()(shell, front_controls())


def main():
    scad_render_to_file(model(), "music_player.scad", file_header="$fn = 48;")
    print("Created music_player.scad")


if __name__ == "__main__":
    main()
