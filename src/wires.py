"""Routes for every cable in the closed head and in the base, found around the real parts, and the room each one keeps.

    python3 src/wires.py

Each bundle is routed on a 1 mm grid (cheapest path that stays away from things), smoothed, laid as a round tube and then measured
against the meshes and against the other bundles. Ends: the parts' own pins and the Crickit's connectors (check_pi_fit.py). Wires are
taken as 1.3 mm over the insulation (1.8 for the 5 V pair): an assumption. The list itself, pin by pin, is in docs/wiring.md."""
import json, pathlib

import build123d as bd
import numpy as np
import trimesh
from scipy.interpolate import splev, splprep
from scipy.ndimage import distance_transform_edt
from skimage.graph import MCP_Geometric

import check_pi_fit as C
import params as p
import parts as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
Y0, Z0 = p.PI_Y0 - p.PI_L / 2, p.PI_Z0
HX, HY = p.HEAD_CABLE_X, p.HEAD_CABLE_Y
PINS = p.PICO_Z - p.PICO_PIN_L + 2.0         # solder height on the Pico's pins
EYE_PIN = (p.EYE_BOARD_X - p.EYE_BOARD_T - p.EYE_PIN_X - 1, p.EYE_Z + p.EYE_CENTRE_L - p.EYE_PIN_L)


def pin(n, out=2.5):
    """A Pico pin (USB at +Y, parts up), a little to the outside of its row."""
    s, y = (-1, 24.13 - (n - 1) * 2.54) if n <= 20 else (1, -24.13 + (n - 21) * 2.54)
    return (p.PICO_X + s * (p.PICO_ROW + out), y, PINS)


def on_crickit(u, v, out):
    return (C.CRICKIT_FACE + out, Y0 + u, Z0 + v)


# name: (wires, diameter of the bundle, from, to)
BUNDLES = {
    "5 V": (2, 3.6, (HX + 5, HY - 3, 88), (C.CRICKIT_FACE + 5.5, Y0 - 24.5, Z0 + 41.7)),
    "5 V to the Pi": (2, 3.6, (HX - 1, HY + 5, 88), (C.PI_FACE + 1.6, Y0 + 11.2, Z0 - 16.5)),
    "motors": (4, 3.1, (HX + 5, HY + 3, 88), on_crickit(58.7, 17, 11.5)),
    "edge sensors": (4, 3.1, (HX + 1, HY, 88), on_crickit(28.7, 12, 11.5)),
    "distance sensor": (4, 3.1, (HX - 1, HY - 5, 88), pin(7, 5)),
    "left display": (7, 3.9, (EYE_PIN[0] - 2, p.EYE_Y, EYE_PIN[1]), pin(25, 3)),
    "right display": (7, 3.9, (EYE_PIN[0] - 2, -p.EYE_Y, EYE_PIN[1]), pin(23, 3)),
    "microphone": (3, 2.8, (p.MIC_X + p.MIC_IN - p.MIC_L - 2.5, p.MIC_CAP_Y - p.MIC_CAP_L - 1.0, p.MIC_CAP_Z), pin(32)),
    "speaker": (2, 2.6, (-41.0, 0, p.SPEAKER_Z - 14), on_crickit(40.2, 4.5, 11.0)),
    "servo": (3, 2.8, (p.SERVO_SHAFT[0] + 19, p.SERVO_Y0 + 2, p.SERVO_SHAFT[1] + 8), on_crickit(28.5, 42.5, 17.0)),
    "Pico USB": (4, 3.6, (p.PICO_X, 25.5 + 1.3 + 12.5, p.PICO_Z + 2.4), (C.PI_FACE + 3.5, Y0 + 101.5, Z0 + 27)),
}


def around():
    m = {n: trimesh.load(ROOT / "stl" / f"{n}.stl") for n in ("head_back", "head_face", "head_tray", "pico_carrier")}
    m |= {n: C.mesh(s) for n, s in C.boards().items() if n not in ("USB cable", "USB-C cable", "5 V cable", "wires on the terminals")}
    m |= {n: C.mesh(s) for n, s in {
        "pico": P.pico(), "speaker": P.speaker(), "servo": P.servo(), "displays": P.eyes(), "camera": P.camera(), "microphone": P.mic(),
        "neck arms": P.neck_sweep_in_head(grow=0), "link": P.link_sweep_in_head(), "horn": P.horn_sweep(),
        "Pico USB plug": P.box(p.PICO_X - 4.5, p.PICO_X + 4.5, 26.8, 26.8 + 9, p.PICO_Z + 0.4, p.PICO_Z + 4.4),
        "servo plug": P.box(C.CRICKIT_FACE + 2.5, C.CRICKIT_FACE + 16.5, Y0 + 27.2, Y0 + 29.8, Z0 + 38.5, Z0 + 46.5),
        "camera ribbon": P.box(12, 12.6, -8, 8, 131, 145)}.items()}
    return m


def tube(pts, d):
    """The tube around a path, as a mesh."""
    t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.cross(t[0], [0.3, 0.5, 0.8]); rings, k = [], 12
    for q, a in zip(pts, t):
        n = n - a * (n @ a); n /= np.linalg.norm(n); b = np.cross(a, n)
        w = np.linspace(0, 2 * np.pi, k, endpoint=False)
        rings.append(q + d / 2 * (np.outer(np.cos(w), n) + np.outer(np.sin(w), b)))
    v = np.vstack(rings + [pts[:1], pts[-1:]]); f = []; e = len(pts) * k
    for i in range(len(pts) - 1):
        for j in range(k):
            a, b, c, g = i * k + j, i * k + (j + 1) % k, (i + 1) * k + j, (i + 1) * k + (j + 1) % k
            f += [[a, b, g], [a, g, c]]
    for j in range(k):
        f += [[e, (j + 1) % k, j], [e + 1, e - k + j, e - k + (j + 1) % k]]
    return trimesh.Trimesh(v, f)


CX, CY = p.CABLE_X, p.CABLE_Y
BF, BR = p.BUCK_XS
TAB = (p.BATT_TAB_GAP + p.BATT_TAB_W) / 2
BB = {
    "5 V to the Crickit": (2, 3.6, (BF + 2, -p.BUCK_L / 2 - 2.5, p.BUCK_Z + 3), (CX - 4.5, CY - 3, 77)),
    "5 V to the Pi": (2, 3.6, (BR + 2, -p.BUCK_L / 2 - 2.5, p.BUCK_Z + 3), (CX - 5, CY + 1, 77)),
    "left motor": (2, 2.6, (0, 9.0, p.AXLE_Z + 1), (CX - 3, CY + 4, 77)),
    "right motor": (2, 2.6, (0, -9.0, p.AXLE_Z + 1), (CX + 1, CY + 5, 77)),
    "left edge sensor": (3, 2.8, (p.TCRT_X, p.TCRT_Y, P.FLOOR_TOP + 7), (CX + 5, CY + 1, 77)),
    "right edge sensor": (3, 2.8, (p.TCRT_X, -p.TCRT_Y, P.FLOOR_TOP + 7), (CX + 4, CY - 4, 77)),
    "distance sensor": (4, 3.1, (p.VL53_X - 3.5, 0, p.VL53_Z + p.VL53_HOLE_UP + 4), (CX, CY - 1, 77)),
    "cells to regulator": (1, 1.8, (p.BATT_X + p.BATT_L / 2 + p.BATT_TAB_L + 1.5, TAB, p.BATT_Z), (BF + 4, p.BUCK_L / 2 + 2, p.BUCK_Z + 3)),
    "cells to switch": (1, 1.8, (p.BATT_X - p.BATT_L / 2 - p.BATT_TAB_L - 1.5, TAB, p.BATT_Z), (-49, 4, p.VL53_Z)),
    "switch to regulator": (1, 1.8, (-49, -4, p.VL53_Z), (BR - 4, p.BUCK_L / 2 + 2, p.BUCK_Z + 3)),
    "regulator to regulator": (2, 3.6, (BR + 4, p.BUCK_L / 2 + 2, p.BUCK_Z + 3), (BF - 4, p.BUCK_L / 2 + 2, p.BUCK_Z + 3)),
}


def base_around():
    m = {n: trimesh.load(ROOT / "stl" / f"{n}.stl") for n in ("base_tub", "base_dome")}
    c = P.motor_clamp()
    m |= {n: C.mesh(q) for n, q in {
        "battery shelf": P.battery_shelf(), "neck": P.neck(), "battery": P.battery(), "regulator": P.buck(BF), "back regulator": P.buck(BR), "left motor body": P.n20_back(1),
        "right motor body": P.n20_back(-1), "front caster": bd.Pos(p.CASTER_X[0], 0, 0) * P.caster(), "back caster": bd.Pos(p.CASTER_X[1], 0, 0) * P.caster(),
        "switch": P.box(-62, -52, -6, 6, p.VL53_Z - 6, p.VL53_Z + 6), "distance sensor board": P.vl53(),
        "clamp": c}.items()}
    for s in (1, -1):
        m[f"edge sensor {s:+d}"] = C.mesh(P.tcrt_place(s, True))
    return m


def main():
    out = {}
    for group, bundles, meshes, h, w, lo, hi, hole in (
            ("head", BUNDLES, around, p.HEAD, p.HEAD_WALL, (-52, -73, 84), (52, 73, 200), (HX, HY)),
            ("base", BB, base_around, p.BASE, p.WALL, (-68, -50, 4), (72, 50, 82), (CX, CY))):
        print(group, flush=True)
        out[group] = route(bundles, meshes(), h, w, np.array(lo), np.array(hi), hole)
    (ROOT / "results" / "wires.json").write_text(json.dumps(out))


def route(bundles, meshes, h, w, lo, hi, hole):
    X, Y, Z = np.meshgrid(*[np.arange(a, b) for a, b in zip(lo, hi)], indexing="ij")
    c = np.where(Z > h["cz"], h["ctop"], h["cbot"]) - w
    E = p.E
    solid = (np.abs((X - h["cx"]) / (h["a"] - w)) ** E + np.abs(Y / (h["b"] - w)) ** E + np.abs((Z - h["cz"]) / c) ** E) > 1
    solid &= ~((X - hole[0]) ** 2 + (Y - hole[1]) ** 2 < (p.CABLE_D / 2 - 0.3) ** 2)
    for m in meshes.values():
        for part in (m.split(only_watertight=False) if len(m.faces) < 40000 else [m]):
            i = np.round(part.voxelized(1.0).fill().points - lo).astype(int)
            i = i[((i >= 0) & (i < solid.shape)).all(1)]
            solid[tuple(i.T)] = True
    laid, out = {}, {}
    for name, (n, d, a, b) in bundles.items():
        gap = distance_transform_edt(~solid) - 0.5 - d / 2
        for q in (a, b):                                    # the ends touch their connectors
            gap[np.linalg.norm(np.stack([X, Y, Z], -1) - q, axis=-1) < 5] += 2.0
        cost = np.where(gap < 0, 400.0, 1 + 6 * np.exp(-np.maximum(gap, 0) / 1.5))
        mcp = MCP_Geometric(cost)
        ia, ib = [tuple(np.round(np.array(q) - lo).astype(int)) for q in (a, b)]
        mcp.find_costs([ia], [ib])
        path = np.array(mcp.traceback(ib), float)
        bad = int((gap[tuple(path.astype(int).T)] < 0).sum())
        path = path + lo; path[0], path[-1] = a, b
        tck, _ = splprep(path.T, s=len(path) * 0.35, k=3)
        pts = np.array(splev(np.linspace(0, 1, 90), tck)).T
        t = tube(pts, d)
        length = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        d1 = np.gradient(pts, axis=0); d2 = np.gradient(d1, axis=0)
        bend = 1 / (np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3)[3:-3].max()
        near = {}
        mid = pts[5:-5]
        for o, m in {**meshes, **laid}.items():
            if (np.maximum(m.bounds[0] - mid.max(0), mid.min(0) - m.bounds[1]) > 8).any():
                continue
            s = trimesh.proximity.signed_distance(m, mid)
            near[o] = round(float(-s.max() - d / 2), 1)
        near = dict(sorted(near.items(), key=lambda kv: kv[1])[:4])
        print(f"{name:16s} {n} wires, {d} mm, {length:4.0f} mm long, tightest bend {bend:4.1f}, blocked cells {bad}: {near}", flush=True)
        laid[name] = t
        out[name] = {"wires": n, "diameter": d, "length": round(length), "bend": round(float(bend), 1), "near": near, "path": pts.round(2).tolist()}
        i = np.round(np.vstack([t.vertices, pts]) - lo).astype(int)
        i = i[((i >= 0) & (i < solid.shape)).all(1)]
        solid[tuple(i.T)] = True
    return out


if __name__ == "__main__":
    main()
