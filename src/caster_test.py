"""Fit coupon for the bought ball casters: one caster pocket with the floor around it, as the base tub has them.

    python3 src/caster_test.py          # stl/test/caster_pocket.stl

The owner tried this pocket 7.3 and 10 mm deep on 2026-12-24: both fit, and they chose the 10 mm one.
"""
import build123d as bd

import params as p
import parts as P
from build import ROOT, export

if __name__ == "__main__":
    add, cut = P.caster_pocket()
    a = P.box(-14, 14, -16, 16, p.KEEL_Z, P.FLOOR_TOP) + add - cut
    c = bd.Pos(0, 0, p.CASTER_LIFT) * P.caster()
    print("overlap on the way in", [round(((bd.Pos(0, 0, -d) * c) & a).volume, 2) for d in (0, 1, 3, 6, 10)], "solids", len(a.solids()))
    export(bd.Pos(0, 0, -p.KEEL_Z) * a, ROOT / "stl" / "test" / "caster_pocket.stl")
