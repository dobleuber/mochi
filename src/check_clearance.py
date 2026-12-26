"""Clearance over the tilt range: the head and what rides in it against the base, neck and wheels, and the
link against the parts in the head and the neck; and, at rest, every pair of parts inside the base and the head. Prints overlap volumes (mm^3); all should be about 0.

Run from the repository root:  python3 src/check_clearance.py  ->  results/clearance.json
"""
import itertools
import json
import math
import pathlib

import build123d as bd
import numpy as np

import params as p
import parts as P


def vol(a, b):
    r = a & b
    return sum(s.volume for s in r.solids()) if r is not None else 0.0

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    tub, dome = P.base_parts()
    clamp, rim, tire = P.motor_clamp(), P.wheel_rim(), P.tire()
    base = {"tub": tub, "dome": dome, "shelf": P.battery_shelf(), "neck": P.neck(), "clamp": clamp, "rim": rim, "tire": tire,
            "motor": P.n20(1), "other motor": P.n20(-1), "battery": P.battery(), "buck": P.buck(), "front caster": bd.Pos(p.CASTER_X[0], 0, 0) * P.caster(), "back caster": bd.Pos(p.CASTER_X[1], 0, 0) * P.caster(), "link": P.link()}
    fixed = {"base": tub + dome + base["shelf"], "neck": P.neck(), "base parts": P.base_inside()}
    head = P.head_shell()
    inside = {"pi + crickit": P.pi_stack(), "eyes": P.eyes(), "camera": P.camera(), "speaker": P.speaker(), "servo": P.servo(), "mic": P.mic(), "pico": P.pico(), "pico carrier": P.pico_carrier()}
    out = {}
    face, back = P.split_head(head)
    rest = {}
    for group in (base, {"face": face, "back": back, **inside}):
        for (a, pa), (b, pb) in itertools.combinations(group.items(), 2):
            v = vol(pa, pb)
            if v > 0.05 and {a, b} != {"rim", "motor"}:      # the D bore grips the (round) shaft drawn for the motor
                rest[f"{a} x {b}"] = round(v, 2)
    # the widest motor stop, against everything it does not hold, and one that fits on its way down past the motors' backs
    for k, part in base.items():
        if "motor" not in k and vol(P.motor_stop(p.STOP_WIDTHS[-1]), part) > 0.05:
            rest[f"motor stop x {k}"] = round(vol(P.motor_stop(p.STOP_WIDTHS[-1]), part), 2)
    fits = max(w for w in p.STOP_WIDTHS if w <= 2 * (p.MOTOR_Y1 - p.N20_BODY_L))
    motors = P.n20_back(1) + P.n20_back(-1)
    down = max(vol(bd.Pos(0, 0, d) * P.motor_stop(fits), motors) for d in range(0, 16, 2))
    if down > 0.05:
        rest["motor stop x motors, going in"] = round(down, 2)
    out["parts at rest, mm3"] = rest
    # what rides in the head must stay inside its shell
    inner = P.HEAD_IN()
    out["outside the head shell, mm3"] = {k: round((part - inner).volume, 1) for k, part in inside.items()}
    print(out, flush=True)
    for t in (-p.TILT_DOWN, 0.0, 12.0, 24.0, p.TILT_UP):
        row = {}
        moving = {"head shell": head, **inside}
        for mk, m in moving.items():
            mr = P.rot_y(m, t, p.PIVOT_X, p.PIVOT_Z)
            for fk, f in fixed.items():
                v = vol(mr, f)
                if v > 0.5:
                    row[f"{mk} x {fk}"] = round(v, 1)
        # the link (world) against the parts in the head (head frame -> world)
        phi = P.horn_angle(t)
        h = P.horn_tip(phi, t)
        y0, y1 = P.link_y()
        link = P._bar(h, p.NECK_PIN, y0, y1, 6)
        horn = P.rot_y(P.horn(phi), t, p.PIVOT_X, p.PIVOT_Z)
        for mk, m in {"head shell": head, **inside}.items():
            if mk == "servo":
                continue
            mr = P.rot_y(m, t, p.PIVOT_X, p.PIVOT_Z)
            for lk, l in (("link", link), ("horn", horn)):
                v = vol(mr, l)
                if v > 0.5:
                    row[f"{lk} x {mk}"] = round(v, 1)
        for lk, l in (("link", link), ("horn", horn)):
            for fk, f in fixed.items():
                v = vol(l, f)
                if v > 0.5:
                    row[f"{lk} x {fk}"] = round(v, 1)
        out[f"{t:+.0f} deg"] = {"horn_deg": round(phi, 1), "overlaps_mm3": row}
        print(t, round(phi, 1), row, flush=True)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "clearance.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
