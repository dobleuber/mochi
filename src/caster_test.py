"""Fit coupon for the bought ball casters: one caster pocket with the floor around it, as the base tub has them.

    python3 src/caster_test.py          # stl/test/caster_pocket.stl
"""
import build123d as bd

import params as p
import parts as P
from build import ROOT, export

if __name__ == "__main__":
    add, cut = P.caster_pocket()
    a = P.box(-13, 13, -16, 16, p.FLOOR_Z, P.FLOOR_TOP) + add - cut
    hits = [round(((bd.Pos(0, 0, -d) * P.caster()) & a).volume, 2) for d in (0, 1, 3, 6, 10)]
    print("solids", len(a.solids()), "overlap on the way in", hits)
    export(bd.Pos(0, 0, -p.FLOOR_Z) * a, ROOT / "stl" / "test" / "caster_pocket.stl")
