"""Fit coupon for the bought ball casters: two pockets side by side, each with the floor around it.

    python3 src/caster_test.py          # stl/test/caster_pocket.stl

The one with a notch in its edge is the base tub's; the other is 10 mm deep, to compare how the caster holds.
"""
import build123d as bd

import params as p
import parts as P
from build import ROOT, export

DEEP, STEP = 10.0, 27.0

if __name__ == "__main__":
    a = P.box(-14, 14 + STEP, -16, 16, p.FLOOR_Z, P.FLOOR_TOP)
    pockets = [P.caster_pocket(), P.caster_pocket(p.FLOOR_Z + DEEP)]
    for k, (add, _) in enumerate(pockets):
        a += bd.Pos(k * STEP, 0, 0) * add
    for k, (_, cut) in enumerate(pockets):
        a -= bd.Pos(k * STEP, 0, 0) * cut
    a -= P.box(-15, -12.5, -1.5, 1.5, 0, 20)
    for k, up in enumerate((p.CASTER_LIFT, p.FLOOR_Z + DEEP - p.CASTER_H)):
        c = bd.Pos(k * STEP, 0, up) * P.caster()
        print("pocket", k, "overlap on the way in", [round(((bd.Pos(0, 0, -d) * c) & a).volume, 2) for d in (0, 1, 3, 6, 10)],
              "ball below the floor", round(p.FLOOR_Z - up, 2))
    print("solids", len(a.solids()))
    export(bd.Pos(0, 0, -p.FLOOR_Z) * a, ROOT / "stl" / "test" / "caster_pocket.stl")
