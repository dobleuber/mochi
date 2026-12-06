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
