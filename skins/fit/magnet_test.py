"""Magnet test coupons (stl/test/iman_*): patches of the real skeleton and the real panda pieces around one head
magnet (mask, x 15) and one floor magnet (chest, x 49), turned the way they print, cut out after skins/fit/screws.py.

    python3 src/build.py                                       # the skeleton, in stl/
    python3 skins/fit/screws.py <originals> <out> panda        # panda pieces with the magnet features
    python3 skins/fit/magnet_test.py <out>
"""
import json
import pathlib
import sys

import manifold3d as mf
import numpy as np
import trimesh

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / "src")]
import params as p
import parts as P
from screws import from_mf, rigid, to_mf

SKINS = pathlib.Path(sys.argv[1])
PLACE = json.loads((HERE / "print_placement.json").read_text())


def piece(name):
    m = trimesh.load(SKINS / "skin_panda" / f"panda_{name}.stl")
    m.apply_transform(rigid(PLACE[f"panda/{name}"]))
    return to_mf(m)


def largest(m):
    return max(from_mf(m).split(only_watertight=False), key=lambda c: c.volume)


def to_z(v):
    """The transform turning unit vector v to +z."""
    return trimesh.geometry.align_vectors(v, [0, 0, 1])


def main():
    skeleton = {n: to_mf(trimesh.load(ROOT / "stl" / f"{n}.stl")) for n in ("head_back", "base_tub")}
    out = {}
    x, y = p.SKIN_MAGNETS_HEAD[0]
    q, n = P.underside_point(p.HEAD, x, y)
    ball = mf.Manifold.sphere(14, 96).translate(list(q))
    # pockets open upwards: the skeleton's opens inwards (-n), the mask's outwards (n)
    for name, part, up in (("iman_cabeza_esqueleto", skeleton["head_back"], -n), ("iman_cabeza_mascara", piece("mascara"), n)):
        out[name] = largest(part ^ ball)
        out[name].apply_transform(to_z(up))
    x, y = p.SKIN_MAGNETS_BASE[0]
    out["iman_piso_esqueleto"] = largest(skeleton["base_tub"] ^ mf.Manifold.cube([24, 16, 12]).translate([x - 11, y - 8, 6]))
    chest = largest(piece("pecho") ^ mf.Manifold.cube([24, 16, 12]).translate([x - 11, y - 8, 6]))
    chest.apply_transform(to_z(np.array([0, 0, -1.0])))
    out["iman_piso_pecho"] = chest
    for name, m in out.items():
        m.apply_translation(-m.bounds[0])
        m.export(ROOT / "stl" / "test" / f"{name}.stl")
        print(name, "watertight", m.is_watertight, "bodies", m.body_count, m.extents.round(1), f"{m.volume / 1000:.2f} cm3")


if __name__ == "__main__":
    main()
