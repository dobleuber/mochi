"""Magnet test coupons (stl/test/iman_*): patches of the real skeleton and the real panda pieces around one head
magnet (mask, x 15) and one floor magnet (chest, x 46.5), cut out after skins/fit/screws.py. Each lies the way its
whole piece prints, so its layers run the same way and the test shows how the real one comes out.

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

VERSION = {"iman_cabeza_esqueleto": "v3"}      # of the file's name, raised when a coupon changes
SKINS = pathlib.Path(sys.argv[1])
PLACE = json.loads((HERE / "print_placement.json").read_text())


def piece(name):
    m = trimesh.load(SKINS / "skin_panda" / f"panda_{name}.stl")
    m.apply_transform(rigid(PLACE[f"panda/{name}"]))
    return to_mf(m)


def largest(m):
    return max(from_mf(m).split(only_watertight=False), key=lambda c: c.volume)


def as_printed(name):
    """The rotation from the robot frame to the way a panda piece prints."""
    T = np.eye(4)
    T[:3, :3] = np.linalg.inv(rigid(PLACE[f"panda/{name}"]))[:3, :3]
    return T


# the same for head_back.stl, from the repository's file to the one that is printed (imprimir/esqueleto)
HEAD_BACK_PRINT = np.array([[-0.004755, -0.263756, -0.964578, 0.000000],
                            [-0.034835, 0.964047, -0.263439, 0.000000],
                            [0.999382, 0.032348, -0.013772, 0.000000],
                            [0.000000, 0.000000, 0.000000, 1.000000]])


def main():
    skeleton = {n: to_mf(trimesh.load(ROOT / "stl" / f"{n}.stl")) for n in ("head_back", "base_tub")}
    out = {}
    x, y = p.SKIN_MAGNETS_HEAD[0]
    q, _ = P.underside_point(p.HEAD, x, y)
    ball = mf.Manifold.sphere(14, 96).translate(list(q))
    for name, part, turn in (("iman_cabeza_esqueleto", skeleton["head_back"], HEAD_BACK_PRINT),
                             ("iman_cabeza_mascara", piece("mascara"), as_printed("mascara"))):
        out[name] = largest(part ^ ball)
        out[name].apply_transform(turn)
    x, y = p.SKIN_MAGNETS_BASE[0]
    out["iman_piso_esqueleto"] = largest(skeleton["base_tub"] ^ mf.Manifold.cube([24, 16, 12]).translate([x - 11, y - 8, 6]))
    chest = largest(piece("pecho") ^ mf.Manifold.cube([24, 16, 12]).translate([x - 11, y - 8, 6]))
    chest.apply_transform(as_printed("pecho"))
    out["iman_piso_pecho"] = chest
    for name, m in out.items():
        m.apply_translation(-m.bounds[0])
        m.export(ROOT / "stl" / "test" / f"{name}_{VERSION.get(name, 'v2')}.stl")
        print(name, "watertight", m.is_watertight, "bodies", m.body_count, m.extents.round(1), f"{m.volume / 1000:.2f} cm3")


if __name__ == "__main__":
    main()
