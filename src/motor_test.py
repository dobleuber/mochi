"""One motor place cut out of the base, in four lengths, numbered: the well wall with the shaft's slot, the cradle and the step behind.

    python3 src/motor_test.py          # stl/test/motor_place_1.stl ... _4.stl

The base printed on 2026-12-29 had 24.5 mm and a closed hole for the shaft, and the owner's motor did not go in. Number 1 has that length.
"""
import pathlib

import build123d as bd

import params as p
import parts as P

LENGTHS = (24.5, 24.9, 25.3, 25.7)


def place(length, number):
    y0, y1 = p.MOTOR_Y1 - length - p.MOTOR_STOP_T, p.WELL_Y + p.WALL
    c = P._base_body(length) & P.box(-11, 11, y0, y1, p.FLOOR_Z, 36)
    side = bd.Plane(origin=(11, (y0 + y1) / 2, 17), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return c - bd.extrude(side * bd.Text(str(number), font_size=9, font_style=bd.FontStyle.BOLD), amount=-0.8)


if __name__ == "__main__":
    for i, l in enumerate(LENGTHS, 1):
        c = place(l, i)
        drop = P.n20_back(1) + P.ycyl(p.AXLE_X, p.MOTOR_Y1, p.MOTOR_Y1 + p.N20_SHAFT_L, p.AXLE_Z, p.N20_SHAFT_D)
        hits = [round(((bd.Pos(0, 0, d) * drop) & c).volume, 2) for d in (0, 1, 2, 4, 8, 14)]
        c = bd.Pos(0, 0, -p.FLOOR_Z) * c
        bd.export_stl(c, str(pathlib.Path(__file__).resolve().parent.parent / f"stl/test/motor_place_{i}.stl"), tolerance=0.03, angular_tolerance=0.2)
        print(i, l, "solids", len(c.solids()), "motor straight down, overlap mm3", hits, c.bounding_box().size, flush=True)
