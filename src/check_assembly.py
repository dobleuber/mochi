"""Can each part get to its place, in the order of docs/assembly.md, and can a screwdriver reach its screws?

    python3 src/check_assembly.py  ->  results/assembly.json

check_clearance.py looks at the parts once they are in place. This one moves each part along the way it goes in, past what is already
there, and lists the overlaps (mm3); then it lays a driver (4 mm shank) on every screw's axis and gives how far back it is free."""
import json
import pathlib

import build123d as bd
import numpy as np

import check_pi_fit as C
import params as p
import parts as P
from check_clearance import vol

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHANK = 4.0
STEPS = (0.5, 1, 2, 3, 5, 8, 12, 16, 20, 25, 30, 40, 50, 60)


def main():
    out = {"ways in, overlaps in mm3": {}, "screws, free length for the driver in mm": {}}

    def goes_in(name, part, away, static, steps=STEPS):
        """`away`: direction the part comes from, or a function of the distance left that gives its offset."""
        at = away if callable(away) else lambda d: tuple(np.array(away) * d)
        bad = {}
        for d in steps:
            q = bd.Pos(*map(float, at(d))) * part
            for n, s in static.items():
                v = vol(q, s)
                if v > 0.3:
                    bad[f"{n}, {d} mm before the end"] = round(v, 1)
        out["ways in, overlaps in mm3"][name] = bad
        print(name, bad or "free", flush=True)

    def reach(name, head, away, static, longest=100):
        a = np.array(away, float)
        c = np.array(head, float) + 0.3 * a

        def rod(l):
            return bd.Plane(origin=tuple(c), z_dir=tuple(a)) * bd.Cylinder(SHANK / 2, l, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        lo, by = longest, ""
        for n, s in static.items():
            r = rod(longest) & s
            sol = [q for q in (r.solids() if r is not None else []) if q.volume > 0.3]
            if sol:
                d = min(min(float(np.dot(np.array(tuple(v)) - c, a)) for v in q.vertices()) for q in sol)
                if d < lo:
                    lo, by = d, n
        out["screws, free length for the driver in mm"][name] = [round(lo), by]
        print(name, round(lo), by, flush=True)

    UP, FRONT, BACK = (0, 0, 1), (1, 0, 0), (-1, 0, 0)
    tub, dome = P.base_parts()
    here = {"tub": tub, "casters": bd.Pos(p.CASTER_X[0], 0, 0) * P.caster() + bd.Pos(p.CASTER_X[1], 0, 0) * P.caster()}
    for s, n in ((1, "left"), (-1, "right")):
        m = P.n20_back(s) + P.ycyl(p.AXLE_X, *sorted((s * p.MOTOR_Y1, s * (p.MOTOR_Y1 + p.N20_SHAFT_L))), p.AXLE_Z, p.N20_SHAFT_D)
        goes_in(f"{n} motor with its shaft, straight down", m, UP, here)
        here[f"{n} motor"] = m
    for s, n in ((1, "left"), (-1, "right")):
        c = P.motor_clamp() if s > 0 else bd.Rot(0, 0, 180) * P.motor_clamp()
        goes_in(f"{n} clamp", c, UP, here)
        here[f"{n} clamp"] = c
    for s, n in ((1, "left"), (-1, "right")):
        for dx in (-8.5, 8.5):
            top = p.AXLE_Z + p.N20_H / 2 + p.CLAMP_T
            reach(f"{n} clamp {dx:+}", (dx, s * (P.MOTOR_Y0 + p.MOTOR_Y1) / 2, top), UP, here)
    for x, n in zip(p.BUCK_XS, ("front", "back")):
        goes_in(f"{n} regulator", P.buck(x), UP, here)
        here[f"{n} regulator"] = P.buck(x)
    goes_in("distance sensor, down behind its bosses and then forward", P.vl53(), lambda d: (-min(d, 8), 0, max(d - 8, 0)), here)
    here["distance sensor"] = P.vl53()
    for s in (1, -1):
        reach(f"distance sensor {s:+}", (p.VL53_X - p.VL53_T, s * p.VL53_HOLES / 2, p.VL53_Z + p.VL53_HOLE_UP), BACK, here)
    shelf = P.battery_shelf() + P.battery()
    goes_in("shelf with the battery", shelf, UP, here)
    here["shelf and battery"] = shelf
    for x, y in p.SHELF_POSTS:
        for s in (1, -1):
            reach(f"shelf {x:+} {s * y:+}", (x, s * y, p.SHELF_Z), UP, here)
    neck = P.neck()
    goes_in("neck onto the dome", neck, UP, {"dome": dome})
    for x, y in p.NECK_SCREWS:
        reach(f"neck {x:+} {y:+}", (x, y, P.dome_z(x, y) - p.NECK_SCREW_GRIP), (0, 0, -1), {"dome": dome})
    goes_in("dome and neck", dome + neck, UP, here)
    here |= {"dome": dome, "neck": neck}
    for x, y in p.DOME_POSTS:
        reach(f"dome {x:+} {y:+}", (x, y, p.SPLIT_Z - p.DOME_SEAT), (0, 0, -1), here)
    for s, n in ((1, "left"), (-1, "right")):
        w = P.wheel_rim() + P.tire()
        w = w if s > 0 else bd.Rot(0, 0, 180) * w
        goes_in(f"{n} wheel", w, (0, s, 0), {k: v for k, v in here.items() if "motor" not in k})

    face, back = P.split_head(P.head_shell())
    inside = {"back": back}
    eyes, cam = P.eyes(), P.camera()
    goes_in("displays into the face, from behind", eyes, BACK, {"face": face})
    goes_in("camera into the face, from behind", cam, BACK, {"face": face})
    goes_in("speaker", P.speaker(), FRONT, inside)
    inside["speaker"] = P.speaker()
    goes_in("servo, down beside its blocks and then left, shaft first", P.servo(), lambda d: (0, -min(d, 12), max(d - 12, 0)), inside)
    inside["servo"] = P.servo()
    x0, x1 = P.servo_x()
    ty = p.SERVO_Y0 + p.SERVO_TAB_Z
    for x in (x0 - p.SERVO_TAB_L / 2, x1 + p.SERVO_TAB_L / 2):
        reach(f"servo {x:+.0f}", (x, ty - p.SERVO_TAB_T, p.SERVO_SHAFT[1] + p.SERVO_BLOCK_EXTRA), (0, -1, 0), inside)
    goes_in("microphone, forward half a board and then left", P.mic(), lambda d: (max(d - 9, 0), -min(d, 9), 0), inside)
    inside["microphone"] = P.mic()
    head = back + P.speaker() + P.servo() + P.mic() + P.horn()
    goes_in("back of the head over the neck", head, UP, {"neck": neck, "dome": dome})
    around = inside | {"neck": neck, "horn": P.horn(), "link": P.link()}
    y0, y1 = P.link_y()
    hx, hz = P.horn_tip(p.HORN_ANGLE0)
    reach("link to the horn", (hx, y1, hz), (0, 1, 0), around)
    reach("link to the neck pin", (p.NECK_PIN[0], y0, p.NECK_PIN[1]), (0, -1, 0), around)
    b = C.boards()
    tray = P.head_tray() + P.pico_carrier() + P.pico()
    for n, q in b.items():
        if "cable" not in n and "wires" not in n:
            tray = tray + q
    goes_in("tray with its boards and plugs, 3.5 mm low until it is past the top post", tray, lambda d: (d, 0, -min(3.5, d / 4)), around)
    around["tray"] = tray
    for y, z in p.TRAY_SCREWS:
        reach(f"tray {y:+} {z}", (p.TRAY_X + p.TRAY_T, y, z), FRONT, around)
    up = {"neck": P.rot_y(neck, -p.TILT_UP, p.PIVOT_X, p.PIVOT_Z), "tray": tray, "back": back}
    goes_in("face with the displays and the camera, head tilted up", face + eyes + cam, FRONT, up)
    for y, z in p.JOINTS:
        reach(f"face {y:+} {z}", (p.JOIN_SEAT_X, y, z), FRONT, {"face": face, "displays": eyes, "camera": cam})
    (ROOT / "results" / "assembly.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
