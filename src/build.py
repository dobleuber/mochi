"""Builds every part: printable STLs in stl/, the meshes the MuJoCo model uses, and results/parts.json.

Run from the repository root:  python3 src/build.py
"""
import json
import pathlib

import build123d as bd
import trimesh

import params as p
import parts as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
STL = ROOT / "stl"
MESH = ROOT / "sim" / "meshes"


def export(part, path, tol=0.05, at=(0, 0, 0)):
    """STL of `part`, moved so that `at` (mm) is its origin."""
    part = bd.Pos(-at[0], -at[1], -at[2]) * part
    # some tolerances leave hairline gaps where surfaces are nearly tangent: take the first closed mesh
    for t, a in ((tol, 0.2), (tol * 0.6, 0.15), (tol * 0.4, 0.1), (tol * 1.4, 0.25), (tol * 0.2, 0.08)):
        bd.export_stl(part, str(path), tolerance=t, angular_tolerance=a)
        m = trimesh.load(path)
        if m.is_watertight:
            return
        if m.fill_holes() and m.is_watertight:         # a gap of a few edges, hundredths of a mm wide
            m.export(path)
            return
    print("NOT CLOSED:", path)


def mass_g(part, mat, solid=False):
    dens = p.TPU_DENSITY if mat == "TPU" else p.PLA_DENSITY
    fill = 1.0 if (mat == "TPU" or solid) else p.INFILL
    return part.volume * dens * fill


def export_stops():
    """The motor stop in each width, on end with its number up, the way it prints."""
    for k, width in enumerate(p.STOP_WIDTHS, 1):
        part = bd.Rot(0, -90, 0) * P.motor_stop(width, k)
        export(bd.Pos(0, 0, -part.bounding_box().min.Z) * part, STL / f"motor_stop_{k}.stl", 0.03)


def build():
    STL.mkdir(exist_ok=True)
    MESH.mkdir(parents=True, exist_ok=True)
    for old in list(STL.glob("*.stl")) + list(MESH.glob("*.stl")):
        old.unlink()

    tub, dome = P.base_parts()
    shelf = P.battery_shelf()
    neck = P.neck()
    clamp_l = P.motor_clamp()
    clamp_r = clamp_l.mirror(bd.Plane.XZ)
    rim, tire = P.wheel_rim(), P.tire()
    head = P.head_shell()
    face, back = P.split_head(head)
    link = P.link()
    carrier = P.pico_carrier()

    # Printable parts, in the assembled frame (lay them on their flat side to slice). Shells are thin,
    # so they print solid; chunky parts at the usual infill.
    printed = {
        "base_tub": (tub, "PLA", 1, True), "battery_shelf": (shelf, "PLA", 1, True),
        "base_dome": (dome, "PLA", 1, True), "neck": (neck, "PLA", 1, False),
        "motor_clamp": (clamp_l, "PLA", 2, False), "wheel_rim": (rim, "PLA", 2, False), "tire": (tire, "TPU", 2, True),
        "head_face": (face, "PLA", 1, True), "head_back": (back, "PLA", 1, True), "link": (link, "PLA", 1, True), "battery_nut": (P.battery_nut(), "PLA", 2, True),
        "pico_carrier": (carrier, "PLA", 1, True),
    }
    report = {}
    for name, (part, mat, qty, solid) in printed.items():
        export(part, STL / f"{name}.stl")
        bb = part.bounding_box()
        report[name] = {
            "material": mat, "qty": qty, "volume_cm3": round(part.volume / 1000, 1),
            "mass_g": round(mass_g(part, mat, solid), 1),
            "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
        }

    export_stops()

    # Meshes for the simulation and renders, each in its moving body's frame.
    pivot = (p.PIVOT_X, 0, p.PIVOT_Z)
    wheel_l = (p.AXLE_X, p.WHEEL_Y, p.AXLE_Z)
    export(tub + dome, MESH / "base.stl", 0.04)
    export(neck + clamp_l + clamp_r + shelf, MESH / "neck.stl", 0.1)
    export(P.base_inside(), MESH / "base_parts.stl", 0.1)
    export(rim, MESH / "rim.stl", at=wheel_l)
    export(tire, MESH / "tire.stl", at=wheel_l)
    export(head, MESH / "head.stl", 0.04, at=pivot)
    export(P.pi_stack(), MESH / "head_pi.stl", 0.1, at=pivot)
    export(P.eyes(), MESH / "head_eyes.stl", 0.1, at=pivot)
    export(P.camera() + P.speaker() + P.servo() + P.pico() + carrier, MESH / "head_parts.stl", 0.1, at=pivot)

    # Masses and centres the model uses.
    def centre(part):
        c = part.center()
        return [round(c.X, 2), round(c.Y, 2), round(c.Z, 2)]

    report["_sim"] = {
        "base_g": round(mass_g(tub + dome + shelf, "PLA", True) + mass_g(neck, "PLA") + 2 * mass_g(clamp_l, "PLA"), 1),
        "base_com": centre(tub + dome + shelf + neck),
        "head_shell_g": round(mass_g(head + carrier, "PLA", True), 1),
        "head_shell_com": centre(head),
        "rim_g": round(mass_g(rim, "PLA"), 1), "tire_g": round(mass_g(tire, "TPU"), 1),
        "link_g": round(mass_g(link, "PLA", True), 1),
        "pi_com": centre(P.pi_stack()), "eyes_com": centre(P.eyes()), "camera_com": centre(P.camera()),
        "speaker_com": centre(P.speaker()), "servo_com": centre(P.servo()),
    }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "parts.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    for k, v in build().items():
        print(k, v)
