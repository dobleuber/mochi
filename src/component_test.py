"""Fit coupons for the parts in the head, cut out of stl/head_face.stl and stl/head_back.stl, each lying the way its whole
piece prints: one display, the speaker's cup, the microphone's sleeve and the bosses for the Pico's carrier
(pico_carrier.stl goes with it).

    python3 src/build.py && python3 src/component_test.py          # stl/test/ajuste_*.stl

It also checks that each part, as modelled, sits in its coupon and has a way in, without touching it.
"""
import pathlib

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh

import params as p
import parts as P

VERSION = {"ajuste_parlante": "_v2", "ajuste_microfono": "_v2", "ajuste_pico": "_v2"}      # of the file's name, raised when a coupon changes
ROOT = pathlib.Path(__file__).resolve().parent.parent
FACE_PRINT = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)      # as imprimir/esqueleto/head_face.stl
BACK_PRINT = np.array([[-0.004755, -0.263756, -0.964578], [-0.034835, 0.964047, -0.263439], [0.999382, 0.032348, -0.013772]])


def to_mf(m):
    m.merge_vertices()
    return mf.Manifold(mf.Mesh(np.array(m.vertices, np.float32), np.array(m.faces, np.uint32)))


def solid(part):
    out = mf.Manifold()
    for s in part.solids():
        v, f = s.tessellate(0.05, 0.2)
        out += to_mf(trimesh.Trimesh([tuple(q) for q in v], f))
    return out


def cube(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def main():
    face, back = (to_mf(trimesh.load(ROOT / "stl" / f"{n}.stl")) for n in ("head_face", "head_back"))
    top = p.EYE_Z + p.EYE_CENTRE_L
    eye = solid(P.eyes() & P.box(0, 60, 0, 60, 0, 200))
    x0 = P.SPEAKER_X0
    cup = mf.Manifold.cylinder(40, p.SPEAKER_D / 2 + 5, -1, 96).rotate([0, 90, 0]).translate([x0 + 7 - 40, 0, p.SPEAKER_Z])
    y = p.MIC_CAP_Y - p.MIC_CAP_L
    # the two bosses for the Pico's carrier, cut from the head and joined by a flat plate
    ys, zs = p.CARRIER_SCREW
    bosses = cube(-24, -21.9, -ys - 5, ys + 5, zs - 4.5, zs + 4.5)
    for y1 in (-ys, ys):
        bosses += back ^ cube(-22, p.PICO_X, y1 - 3.6, y1 + 3.6, zs - 3.6, zs + 3.6)
    # name: (piece, region kept, way it prints, the part, the way it comes in)
    tests = {
        "ajuste_pantalla": (face, cube(0, 60, 1, 43, top - p.EYE_BOARD_L - 2, top + 2), FACE_PRINT, eye, (-1, 0, 0)),
        "ajuste_parlante": (back, cup, BACK_PRINT, solid(P.speaker()), (1, 0, 0)),
        "ajuste_microfono": (back, cube(p.MIC_X - 24, p.MIC_X + 12, y + 0.5, 70, p.MIC_CAP_Z - 12, p.MIC_CAP_Z + 12), BACK_PRINT, solid(P.mic()), (0, -1, 0)),
        "ajuste_pico": (bosses, cube(-60, p.PICO_X, -40, 40, 100, 180), np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float),
                        solid(P.pico()) + solid(P.pico_carrier()), (1, 0, 0)),
    }
    for name, (piece, region, turn, part, way) in tests.items():
        c = max((piece ^ region).decompose(), key=lambda m: m.volume())
        dropped = (piece ^ region).volume() - c.volume()
        hits = [round((c ^ part.translate([w * d for w in way])).volume(), 2) for d in (0, 1, 2, 4, 7, 10, 15)]
        q = c.to_mesh()
        m = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts)
        T = np.eye(4)
        T[:3, :3] = turn
        m.apply_transform(T)
        m.apply_translation(-m.bounds[0])
        m.export(ROOT / "stl" / "test" / f"{name}{VERSION.get(name, '')}.stl")
        print(name, "watertight", m.is_watertight, m.extents.round(1), f"{m.volume * p.PLA_DENSITY:.1f} g, left out {dropped:.0f} mm3, "
              f"overlap on the way in (mm3) {hits}")
    # the Pico's carrier, on the side it prints on
    m = trimesh.load(ROOT / "stl" / "pico_carrier.stl")
    m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [0, 1, 0]))
    m.apply_translation(-m.bounds[0])
    m.export(ROOT / "stl" / "test" / "ajuste_pico_base.stl")


if __name__ == "__main__":
    main()
