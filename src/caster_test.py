"""Fit coupon for the bought ball caster (N20 / 3PI type: 12 mm ball in a 16 mm housing with two ears): the pocket it would
have in the base's floor, as it prints, before the base changes.

    python3 src/caster_test.py          # stl/test/caster_pocket.stl

Sizes from the seller's drawing: 22 long, 15 high, holes 15 apart. Measured on the same drawing the holes are 16.2 apart, so
they are slots. The housing goes in from below against the pocket's roof; its own two screws go in from inside the base.
"""
import build123d as bd

import params as p
import parts as P
from build import ROOT, export

HOUSING_D, LENGTH, HEIGHT = 16.0, 22.0, 15.0
EAR_W, EAR_L = 5.0, 8.5                 # ears: width, height from the mounting face
BALL_D, HOUSING_H = 12.0, 11.6          # ball; height of the housing alone
HOLES = (15.0, 16.2)
GAP = 0.3                               # around the housing
ROOF, WALL = 2.0, 1.6
SLOT_W = 2.4


def ears(z0, z1, g=0.0):
    r, y = EAR_W / 2 + g, LENGTH / 2 - EAR_W / 2
    return P.box(-r, r, -y, y, z0, z1) + P.zcyl(0, y, z0, z1, 2 * r) + P.zcyl(0, -y, z0, z1, 2 * r)


def caster():
    """The caster standing on the table, ears along Y."""
    c = P.zcyl(0, 0, HEIGHT - HOUSING_H, HEIGHT, HOUSING_D) + ears(HEIGHT - EAR_L, HEIGHT)
    return c + bd.Pos(0, 0, BALL_D / 2) * bd.Sphere(BALL_D / 2)


def pocket():
    z = p.FLOOR_Z
    out = P.box(-13, 13, -16, 16, z, z + p.WALL)
    out += P.zcyl(0, 0, z, HEIGHT + ROOF, HOUSING_D + 2 * (GAP + WALL)) + ears(z, HEIGHT + ROOF, GAP + WALL)
    out -= P.zcyl(0, 0, 0, HEIGHT, HOUSING_D + 2 * GAP) + ears(0, HEIGHT, GAP)
    y0, y1 = (h / 2 for h in HOLES)
    for s in (1, -1):
        w = SLOT_W + p.HOLE_COMP
        out -= P.zcyl(0, s * y0, 0, 30, w) + P.zcyl(0, s * y1, 0, 30, w) + P.box(-w / 2, w / 2, *sorted((s * y0, s * y1)), 0, 30)
    return out


if __name__ == "__main__":
    a, c = pocket(), caster()
    hits = [round(((bd.Pos(0, 0, -d) * c) & a).volume, 2) for d in (0, 1, 3, 6, 10)]
    print("solids", len(a.solids()), "overlap on the way in", hits, "ball below the floor", p.FLOOR_Z, "roof top", HEIGHT + ROOF)
    export(bd.Pos(0, 0, -p.FLOOR_Z) * a, ROOT / "stl" / "test" / "caster_pocket.stl")
