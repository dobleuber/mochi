"""Clearance over the tilt range: the head and what rides in it against the base, neck and wheels, and the
link against the parts in the head. Prints overlap volumes (mm^3); all should be about 0.

Run from the repository root:  python3 src/check_clearance.py  ->  results/clearance.json
"""
import json
import math
import pathlib

import numpy as np

import params as p
import parts as P


def vol(a, b):
    r = a & b
    return r.volume if r is not None else 0.0

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    tub, dome = P.base_parts()
    fixed = {"base": tub + dome, "neck": P.neck(), "base parts": P.base_inside()}
    head = P.head_shell()
    inside = {"pi + crickit": P.pi_stack(), "eyes": P.eyes(), "camera": P.camera(), "speaker": P.speaker(), "servo": P.servo()}
    out = {}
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
                if fk == "neck" and lk == "link":
                    continue
                v = vol(l, f)
                if v > 0.5:
                    row[f"{lk} x {fk}"] = round(v, 1)
        out[f"{t:+.0f} deg"] = {"horn_deg": round(phi, 1), "overlaps_mm3": row}
        print(t, round(phi, 1), row, flush=True)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "clearance.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
