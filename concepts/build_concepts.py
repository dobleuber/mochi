"""Sizes the three body concepts around their parts, then writes meshes and a MuJoCo scene to render them.

Run from concepts/:  python3 build_concepts.py   ->  out/*.stl, out/concepts.xml, results.json
"""
import itertools
import json
import pathlib

import numpy as np
import trimesh

import layouts as L
from fit import Shell, fit

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
E = 2.5                       # shell exponent: 2 is an ellipsoid, higher is squarer
flat = lambda d: [b for v in d.values() for b in v]


CACHE = HERE / "out" / "fits.json"


def best(boxes, floor, cz0, ratios=None, slide=10):
    """Smallest bounding volume over a few proportions (cached by the boxes)."""
    key = json.dumps([boxes, floor, cz0, slide])
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if key in cache:
        return Shell(*cache[key], E, E, floor)
    s = _best(boxes, floor, cz0, ratios, slide)
    cache[key] = [s.cx, s.cz, s.a, s.b, s.ctop, s.cbot]
    CACHE.write_text(json.dumps(cache))
    return s


def _best(boxes, floor, cz0, ratios=None, slide=10):
    ratios = ratios or itertools.product((0.7, 0.85, 1.0, 1.2, 1.4), (0.6, 0.8, 1.0, 1.2, 1.4), (0.8, 1.0, 1.25))
    top = None
    for ab, cb, tb in ratios:
        s = fit(boxes, (40 * ab, 40, 40 * cb * tb, 40 * cb), floor, E, E, cx=0, cz=cz0, slide=slide)
        if s is None:
            continue
        l, w, z0, z1 = s.size()
        if top is None or l * w * (z1 - z0) < top[0]:
            top = (l * w * (z1 - z0), s)
    return top[1]


def lift_head(base, head, gap=3.0):
    """Raise the head until it clears the base by `gap` everywhere; returns the lift in mm."""
    v, _ = head.mesh(64, 48)
    for lift in np.arange(-20, 60, 0.5):
        if base.f(v[:, 0], v[:, 1], v[:, 2] + lift, grow=gap).min() > 1.0:
            return lift
    raise RuntimeError("no clearance")


def moved(shell, dz):
    return Shell(shell.cx, shell.cz + dz, shell.a, shell.b, shell.ctop, shell.cbot, shell.e, shell.n, shell.floor)


def main():
    OUT.mkdir(exist_ok=True)
    head_nopi = {k: v for k, v in L.B["head"].items() if k not in ("pi + crickit", "servo")}  # A keeps the servo in a neck tower
    # A: today's insides, rounded; its head no longer needs the Pi.
    a_body = best(flat(L.A["body"]), L.FLOOR, 40)
    a_head = best(flat(head_nopi), None, L.P + 32)
    a_lift = lift_head(a_body, a_head)
    # B: dango, the Pi in the head.
    b_body = best(flat(L.B["body"]), L.FLOOR, 32)
    b_head = best(flat(L.B["head"]), None, L.P + 32)
    b_lift = lift_head(b_body, b_head)
    # C: one egg holding everything; its top cap is the head.
    c_boxes = flat({k: v for k, v in L.B["body"].items() if k != "neck post"}) + flat(L.B["head"])
    c_body = best(c_boxes, L.FLOOR, 80, itertools.product((0.8, 0.9, 1.0, 1.1), (1.2, 1.5, 1.8, 2.1), (0.8, 1.0, 1.2)), 24)

    concepts = {
        "A_pebble": {"body": a_body, "head": moved(a_head, a_lift), "axle_x": -40.0, "casters": [48.0],
                     "boxes": {**L.A["body"], "servo": [(-16, 16, -11.5, 11.5, 69 + 2, 69 + 25)], **{k: [(x0, x1, y0, y1, z0 + a_lift, z1 + a_lift) for x0, x1, y0, y1, z0, z1 in v] for k, v in head_nopi.items()}}},
        "B_dango": {"body": b_body, "head": moved(b_head, b_lift), "axle_x": 0.0, "casters": [40.0, -40.0],
                    "boxes": {**L.B["body"], **{k: [(x0, x1, y0, y1, z0 + b_lift, z1 + b_lift) for x0, x1, y0, y1, z0, z1 in v] for k, v in L.B["head"].items()}}},
        "C_egg": {"body": c_body, "head": None, "axle_x": 0.0, "casters": [40.0, -40.0],
                  "boxes": {**{k: v for k, v in L.B["body"].items() if k != "neck post"}, **L.B["head"]}},
    }
    results = {"current": {"length": 126.0, "width": 86.0, "height": 142.0, "footprint_cm2": round(126 * 86 / 100)}}
    for name, c in concepts.items():
        shells = [c["body"]] + ([c["head"]] if c["head"] else [])
        verts = []
        for i, s in enumerate(shells):
            v, f = s.mesh()
            trimesh.Trimesh(v / 1000, f).export(OUT / f"{name}_{i}.stl")
            verts.append(v)
        v = np.vstack(verts)
        wheel_y = 36.0
        length = float(v[:, 0].max() - v[:, 0].min())
        width = float(max(v[:, 1].max() - v[:, 1].min(), 2 * (wheel_y + 5)))
        height = float(v[:, 2].max())
        results[name] = {
            "length": round(length), "width": round(width), "height": round(height),
            "footprint_cm2": round(length * width / 100),
            "shells_mm": [[round(float(x)) for x in s.size()] for s in shells],
            "pivot_z": round(L.P + (a_lift if name == "A_pebble" else b_lift if name == "B_dango" else 0)),
        }
        c["wheel_y"] = wheel_y
    (HERE / "results.json").write_text(json.dumps(results, indent=2))
    (OUT / "concepts.xml").write_text(scene(concepts))
    for k, r in results.items():
        print(k, r)


def scene(concepts):
    """One MuJoCo scene: the three concepts side by side, solid shells and see-through copies."""
    colours = {"motors": ".9 .55 .1", "battery": ".2 .4 .9", "buck": ".7 .2 .7", "pi + crickit": ".15 .6 .3",
               "servo": ".2 .2 .25", "eyes": ".35 .8 1", "camera": ".9 .9 .2", "speaker": ".5 .3 .2", "neck post": ".6 .6 .6"}
    bodies = []
    for i, (name, c) in enumerate(concepts.items()):
        for mode in ("solid", "xray"):
            y0 = (i - 1) * 0.2
            x0, y0 = (0.0, y0) if mode == "solid" else (0.0, y0 + 1.0)
            g = []
            alpha = "1" if mode == "solid" else ".18"
            for j in range(2 if c["head"] else 1):
                g.append(f'<geom type="mesh" mesh="{name}_{j}" rgba=".93 .91 .87 {alpha}"/>')
            for s in (1, -1):
                g.append(f'<geom type="cylinder" size=".02 .005" pos="{c["axle_x"] / 1000} {s * c["wheel_y"] / 1000} .02" euler="1.5708 0 0" rgba=".12 .12 .13 1"/>')
            for cx in c["casters"]:
                g.append(f'<geom type="sphere" size=".00475" pos="{cx / 1000} 0 .00475" rgba=".7 .7 .7 1"/>')
            if mode == "solid":
                eyes = c["boxes"]["eyes"][0]
                for s in (1, -1):
                    ex = eyes[1] + 4
                    ez = (eyes[4] + eyes[5]) / 2
                    g.append(f'<geom type="cylinder" size=".0165 .002" pos="{ex / 1000} {s * 0.022} {ez / 1000}" euler="0 1.5708 0" rgba=".1 .12 .15 1"/>')
                    g.append(f'<geom type="sphere" size=".006" pos="{(ex + 1) / 1000} {s * 0.022 - 0.004} {(ez + 4) / 1000}" rgba=".35 .8 1 1"/>')
                cam = c["boxes"]["camera"][0]
                g.append(f'<geom type="sphere" size=".004" pos="{(cam[1] + 3) / 1000} 0 {(cam[4] + 12) / 1000}" rgba=".05 .05 .05 1"/>')
            else:
                for k, bxs in c["boxes"].items():
                    for x0_, x1, ya, yb, z0, z1 in bxs:
                        g.append(f'<geom type="box" size="{(x1 - x0_) / 2000} {(yb - ya) / 2000} {(z1 - z0) / 2000}" '
                                 f'pos="{(x1 + x0_) / 2000} {(yb + ya) / 2000} {(z1 + z0) / 2000}" rgba="{colours[k]} 1"/>')
            bodies.append(f'<body name="{name}_{mode}" pos="{x0} {y0} 0">' + "".join(g) + "</body>")
    meshes = "".join(f'<mesh name="{p.stem}" file="{p.name}"/>' for p in sorted(OUT.glob("*.stl")))
    return f"""<mujoco model="concepts">
  <compiler meshdir="." angle="radian"/>
  <visual><global offwidth="1600" offheight="1200"/><quality shadowsize="4096"/></visual>
  <asset>
    <texture name="grid" type="2d" builtin="checker" rgb1=".92 .92 .9" rgb2=".84 .84 .82" width="512" height="512"/>
    <material name="grid" texture="grid" texrepeat="40 40"/>
    {meshes}
  </asset>
  <worldbody>
    <light pos="0.3 -0.4 1.2" dir="-0.25 0.35 -1" diffuse=".8 .8 .8" castshadow="true"/>
    <light pos="-0.5 0.5 1" dir="0.5 -0.5 -1" diffuse=".35 .35 .35" castshadow="false"/>
    <geom type="plane" size="2 2 .01" material="grid"/>
    {"".join(bodies)}
  </worldbody>
</mujoco>"""


if __name__ == "__main__":
    main()
