"""Builds every part: printable STLs in stl/, and the meshes and MuJoCo model the renders and checks use.

Run from the repository root:  python3 src/build.py
"""
import json
import pathlib

import build123d as bd

import params as p
import parts as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
STL = ROOT / "stl"
SIM = ROOT / "sim"
MESH = SIM / "meshes"


def export(part, path, tol=0.05):
    bd.export_stl(part, str(path), tolerance=tol, angular_tolerance=0.2)


def build():
    STL.mkdir(exist_ok=True)
    MESH.mkdir(parents=True, exist_ok=True)

    tray, deck, lid = P.tray(), P.deck(), P.lid()
    clamp_l = P.motor_clamp()
    clamp_r = clamp_l.mirror(bd.Plane.XZ)
    rim, tire = P.wheel_rim(), P.tire()
    head = P.head_shell()
    face, back = P.split_head(head)

    # Printable parts (assembled frame; slice them flat side down).
    printed = {
        "tray": (tray, "PLA", 1), "deck": (deck, "PLA", 1), "lid": (lid, "PLA", 1),
        "motor_clamp": (clamp_l, "PLA", 2), "wheel_rim": (rim, "PLA", 2), "tire": (tire, "TPU", 2),
        "head_face": (face, "PLA", 1), "head_back": (back, "PLA", 1),
    }
    report = {}
    for name, (part, mat, qty) in printed.items():
        export(part, STL / f"{name}.stl")
        dens = p.TPU_DENSITY if mat == "TPU" else p.PLA_DENSITY
        bb = part.bounding_box()
        report[name] = {
            "material": mat, "qty": qty, "volume_cm3": round(part.volume / 1000, 1),
            "mass_g": round(part.volume * dens * (1.0 if mat == "TPU" else p.INFILL), 1),
            "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
        }

    # Meshes for the simulation and the renders, grouped by moving body.
    chassis_print = tray + deck + lid + clamp_l + clamp_r
    export(chassis_print, MESH / "chassis.stl", 0.1)
    bought = P.n20(1) + P.n20(-1) + P.servo()
    export(bought, MESH / "chassis_bought.stl", 0.1)
    export(P.boards(), MESH / "boards.stl", 0.1)
    export(rim, MESH / "rim.stl")
    export(tire, MESH / "tire.stl")
    export(head, MESH / "head.stl", 0.1)
    export(P.eyes_and_camera(), MESH / "eyes.stl", 0.1)

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "parts.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    for k, v in build().items():
        print(k, v)
