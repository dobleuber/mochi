"""Split a skin cap's ears off so every piece prints with few supports.

The panda cap's ears are solid discs that hang out past the dome: printed whole, they need supports on the
visible outside. Each ear is cut off along a plane a few millimetres above the dome (the stub stays on the cap),
so the ear prints flat on its cut face with no supports and the cap prints upright with supports only inside.
Two 3.5 mm printed pins per ear line them up (holes drawn 4.1 mm, 3.8 mm deep each side: the fit validated on
the P1P with pin_holes).

usage: python3 skins/fit/split_ears.py <cap.stl in print orientation> <placement key, e.g. panda/gorro> <out dir>
"""
import json, pathlib, sys
import numpy as np, trimesh, manifold3d as mf
from scipy.spatial.transform import Rotation as Rot

HEAD_C = np.array([0.0, 0.0, 118.0])
HOLE_D, HOLE_DEPTH, CHAMFER = 4.1, 3.8, 0.3
PIN_D, PIN_L = 3.5, 7.0
STUB = 3.0          # least stub thickness left on the cap under each ear


def M(t): return mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
def T(a): g = a.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
def big(a): return max(a.decompose(), key=lambda p: p.volume())


def to_minus_z(n):
    r, _ = Rot.align_vectors([[0, 0, -1]], [np.asarray(n, float) / np.linalg.norm(n)])
    return r.as_matrix()


def cyl(p, n, r0, z0, z1, r1=None):
    c = mf.Manifold.cylinder(z1 - z0, r0, r0 if r1 is None else r1, 64).translate([0, 0, z0])
    a = np.eye(4); a[:3, :3] = np.linalg.inv(to_minus_z(-np.asarray(n))); a[:3, 3] = p
    return c.transform(a[:3, :])


def ear_box(side):   # robot frame: the ears sit on the cap's sides, behind the eyes, above z 135
    return mf.Manifold.cube([36, 61, 60]).translate([-22, 15 if side > 0 else -76, 135])


def main(src, key, dst):
    place = json.load(open(pathlib.Path(__file__).with_name("print_placement.json")))[key]
    cap = trimesh.load(src, force="mesh"); cap.apply_transform(np.array(place))
    A = M(cap)
    planes = json.load(open(pathlib.Path(__file__).with_name("ear_planes.json")))[key]
    dome, ears = A, {}
    for side in ("1", "-1"):
        n, off = np.array(planes[side]["n"]), planes[side]["off"]
        ear = big((A ^ ear_box(int(side))).trim_by_plane(tuple(n), float(off)))
        dome = dome - ear
        for w in planes[side]["holes"]:
            w = np.array(w)
            h = (cyl(w, n, HOLE_D / 2, -HOLE_DEPTH, HOLE_DEPTH)
                 + cyl(w, n, HOLE_D / 2 + CHAMFER + 0.1, -0.01, CHAMFER + 0.1, HOLE_D / 2)
                 + cyl(w, n, HOLE_D / 2, -(CHAMFER + 0.1), 0.01, HOLE_D / 2 + CHAMFER + 0.1))
            ear, dome = ear - h, dome - h
        ears[side] = (big(ear), to_minus_z(-n))
    dome = big(dome)
    dst = pathlib.Path(dst); dst.mkdir(parents=True, exist_ok=True)
    name = key.split("/")[0]

    def save(a, R, f):
        t = T(a); v = t.vertices @ R.T
        v -= [(v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2, v[:, 2].min()]
        t.vertices = v; t.export(dst / f); print(f, np.round(t.extents, 1), round(a.volume() / 1000, 2), "cm3")

    save(dome, np.eye(3), f"{name}_gorro_dividido.stl")          # upright, as worn: supports only inside
    save(ears["1"][0], ears["1"][1], f"{name}_oreja_izquierda.stl")  # flat on the cut face
    save(ears["-1"][0], ears["-1"][1], f"{name}_oreja_derecha.stl")
    pin = (mf.Manifold.cylinder(PIN_L - CHAMFER, PIN_D / 2, PIN_D / 2, 64)
           + mf.Manifold.cylinder(CHAMFER, PIN_D / 2, PIN_D / 2 - CHAMFER, 64).translate([0, 0, PIN_L - CHAMFER]))
    pins = pin
    for i in range(1, 4): pins = pins + pin.translate([8.0 * i, 0, 0])
    T(pins).export(dst / f"{name}_oreja_pines.stl")
    u = dome + ears["1"][0] + ears["-1"][0]
    print("assembled minus original (cm3):", round((u - A).volume() / 1000, 4), " original minus assembled:",
          round((A - u).volume() / 1000, 3), "(the pin holes)")


if __name__ == "__main__":
    main(*sys.argv[1:4])
