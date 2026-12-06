"""Openings a body cover that reaches down the base tub needs (robot frame, mm): the VL53L0X field of view
(25 deg, plus 2 deg) from the sensor (about x 54) out through its 13 x 10 window in the front, and the power switch hole at the back. The wheel
wells are a keep-out of their own (ko/wells.stl); the TCRT windows and the casters are in the floor, which
no cover reaches (covers stop at Z_BOTTOM)."""
import math, manifold3d as mf
Z_BOTTOM = 10.0                         # 2 mm over the floor (z 8): the robot rocks a little on its casters
VL53_Z, VL53_W, VL53_H = 36.0, 13.0, 10.0
SWITCH_Z, SWITCH_D = 36.0, 12.0

def openings():
    t = math.tan(math.radians(13.5)); pts = []
    for x in (40.0, 100.0):
        g = 1.0 + max(x - 54.0, 0) * t
        for y in (-VL53_W / 2 - g, VL53_W / 2 + g):
            for z in (VL53_Z - VL53_H / 2 - g, VL53_Z + VL53_H / 2 + g): pts.append((x, y, z))
    vl53 = mf.Manifold.batch_hull([mf.Manifold.cube([0.01] * 3).translate(p) for p in pts])
    sw = mf.Manifold.cylinder(60.0, SWITCH_D / 2 + 3.0, SWITCH_D / 2 + 3.0, 64).rotate([0, -90, 0]).translate([-40.0, 0, SWITCH_Z])
    return vl53 + sw

# Wheel fenders: a rounded pod on each side that the cover grows over the wheel, with the wheel's space (tire
# 40 x 10 mm at y 32-42, plus room) hollowed out of it. The tire still meets the floor below the cover's edge.
WHEEL_R, WELL_Y0, WELL_Y1 = 23.0, 33.0, 43.5      # wheel space: tire radius 20 plus 3, |y| from-to
AXLE_Z = 20.0
POD = dict(y=37.0, z=24.0, a=32.0, b=10.0, c=26.0, E=2.5)      # pod centre (|y|, z) and half-sizes

def wheel_space():
    out = mf.Manifold()
    for s in (1, -1):
        out = out + mf.Manifold.cylinder(WELL_Y1 - WELL_Y0, WHEEL_R, WHEEL_R, 128).rotate([-90, 0, 0]).translate([0, WELL_Y0 if s > 0 else -WELL_Y1, AXLE_Z])
    return out

def wheel_pods():
    import numpy as np, trimesh
    out = mf.Manifold()
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 96, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, 50)[1:-1])
    d = np.stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)], -1)
    F = np.abs(d[..., 0] / POD['a']) ** POD['E'] + np.abs(d[..., 1] / POD['b']) ** POD['E'] + np.abs(d[..., 2] / POD['c']) ** POD['E']
    P = d * F[..., None] ** (-1 / POD['E'])
    nv, nu = u.shape; idx = np.arange(nv * nu).reshape(nv, nu)
    a, b, c, e = idx[:-1], np.roll(idx[:-1], -1, 1), idx[1:], np.roll(idx[1:], -1, 1)
    f = np.vstack([np.stack([a, b, e], -1).reshape(-1, 3), np.stack([a, e, c], -1).reshape(-1, 3),
                   np.stack([np.full(nu, nv * nu), np.roll(idx[0], -1), idx[0]], -1), np.stack([np.full(nu, nv * nu + 1), idx[-1], np.roll(idx[-1], -1)], -1)])
    t = trimesh.Trimesh(np.vstack([P.reshape(-1, 3), [0, 0, -POD['c']], [0, 0, POD['c']]]), f, process=False)
    if t.volume < 0: t.invert()
    pod = mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
    for s in (1, -1): out = out + pod.translate([0, s * POD['y'], POD['z']])
    return out
