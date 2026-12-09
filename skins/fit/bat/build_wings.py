"""Bat wings: Meshy's wing, stretched 1.4x along its length, standing almost upright beside the body cover,
held by two 3.5 mm pins pressed into holes in the cover."""
import sys, json, numpy as np, trimesh, manifold3d as mf
SP = sys.argv[1]
src = open(f'{SP}/bat/wing_fit.py').read().split('w = trimesh.load')[0]
exec(src)
from importlib import util
ns = {}
exec(open(f'{SP}/bat/wing_fit.py').read().split("if __name__")[0].replace("SP = sys.argv[1]", f"SP = '{SP}'"), ns)
CFG = dict(s=22.6, stretch=1.4, alpha=4, xc=-8, zb=42.5, y_in=42.8)
PIN_D, HOLE_D, PIN_Z, PIN_X, DEPTH = 3.5, 4.1, 51.0, (-22.0, 10.0), 4.0   # 4.1: what a 3.5 pin fits on the P1P (was 3.7)
raw = trimesh.load(f'{SP}/bat/wing_raw.stl')
def M(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
cover = trimesh.load(f'{SP}/bat/body_skin.stl')
a = np.radians(CFG['alpha'])
y_wing = CFG['y_in'] - (PIN_Z - CFG['zb']) * np.tan(a)      # inner face of the wing at the pin height
holes = None; out = {}
for side in (-1, 1):
    w = M(ns['place'](raw, side=side, **CFG))
    for px in PIN_X:
        loc, _, _ = cover.ray.intersects_location([[px, 0, PIN_Z]], [[0, side, 0]])
        yc = np.abs(loc[:, 1]).max()                           # cover outer surface
        y0, y1 = yc - DEPTH, y_wing + 1.0                      # pin from inside the cover hole into the wing
        pin = mf.Manifold.cylinder(y1 - (y0 + 0.4), PIN_D / 2, PIN_D / 2, 32).rotate([-90, 0, 0]).translate([px, y0 + 0.4, PIN_Z])
        hole = mf.Manifold.cylinder(y1 - y0 + 2, HOLE_D / 2, HOLE_D / 2, 32).rotate([-90, 0, 0]).translate([px, y0, PIN_Z])
        if side < 0:
            pin = pin.mirror([0, 1, 0]); hole = hole.mirror([0, 1, 0])
        w = w + pin; holes = hole if holes is None else holes + hole
        print('side', side, 'pin x', px, 'cover y %.1f wing y %.1f gap %.1f' % (yc, y_wing, y_wing - yc))
    t = T(w); t.export(f'{SP}/bat/wing_{"izq" if side > 0 else "der"}.stl')
    out[side] = t; print('wing', t.bounds.round(1).tolist(), 'vol', round(t.volume / 1000, 2), 'cm3', t.is_watertight)
c = T(M(cover) - holes); c.export(f'{SP}/bat/body_skin.stl'); print('cover with holes', c.is_watertight, round(c.volume / 1000, 1))
