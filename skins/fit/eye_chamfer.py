"""Bevel the inside of a mask's eye and camera holes so their tops print without supports.

The hole's top wall is a 1.6 mm flat ceiling: the slicer grows a 50 mm support up the inside of the mask to it.
An oblique cut from the front edge of the hole, rising 1 mm per 1 mm inwards (56 degrees from the bed in the
mask's print orientation), turns it into a slope. The front outline of each hole does not change.

usage: python3 skins/fit/eye_chamfer.py <mask in robot frame.stl> <out.stl>
Holes (y, z, r) and the front x of each are the panda mask's, measured by casting rays along -x.
"""
import sys
import numpy as np, trimesh, manifold3d as mf

HOLES = [(-21.95, 110.93, 16.52, 41.3, 3.0), (22.03, 110.95, 16.50, 41.3, 3.0), (0.0, 135.45, 5.25, 39.6, 2.0)]


def disc(x, y, z, r):
    return mf.Manifold.cylinder(0.02, r, r, 96).rotate([0, 90, 0]).translate([x, y, z])


def main(src, dst):
    t = trimesh.load(src, force="mesh")
    a = mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    for y, z, r, xf, depth in HOLES:
        a -= mf.Manifold.batch_hull([disc(xf + 0.3, y, z, r), disc(xf - depth, y, z + depth, r)])
    g = a.to_mesh()
    trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts).export(dst)
    print("removed", round(t.volume / 1000 - a.volume() / 1000, 3), "cm3")


if __name__ == "__main__":
    main(*sys.argv[1:3])
