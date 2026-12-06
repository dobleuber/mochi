"""Carry a finished body cover (chest + back, robot frame) down the base tub to the floor, for the skins fitted
before the covers did (their raw Meshy bodies were mapped onto the dome only). The skirt follows the base grown by
the wall; at the top it starts as thick as the cover's lower edge, so the two meet without a ledge, and eases to
the plain wall by z 26. Fenders (base_openings.wheel_pods) cover the wheels, hollowed by the wheel space; cut by the core and
base_openings (VL53 field of view, power switch).
Usage: full_skirt.py WORK CHEST.stl BACK.stl OUT_CHEST.stl OUT_BACK.stl"""
import sys, os, numpy as np, trimesh, manifold3d as mf
SP, CH, BK, OCH, OBK = sys.argv[1:6]; sys.path.insert(0, f'{SP}/skin')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import base_openings
from radial import *
from scipy.ndimage import gaussian_filter1d
BASE = dict(cx=2.0, cz=32.0, a=55.4, b=39.57, ctop=31.66, cbot=39.57); E = 2.5
WALL, GAP, Z_TOP, Z_EASE = 1.6, 0.3, 40.6, 26.0
def se(dd, g): return superellipsoid_r(dd, BASE['a'], BASE['b'], BASE['ctop'], BASE['cbot'], E, g)
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
C = np.array([BASE['cx'], 0, BASE['cz']])
old = trimesh.util.concatenate([trimesh.load(CH), trimesh.load(BK)])
# the cover's lower edge: per longitude, how far it stands off the base just above its bottom
lons = np.radians(np.arange(0, 360, 0.5)); dirs = []
for L in lons:
    ls = np.radians(np.linspace(-10, 60, 1401)); dd = np.stack([np.cos(ls) * np.cos(L), np.cos(ls) * np.sin(L), np.sin(ls)], -1)
    z = C[2] + se(dd, GAP + WALL) * dd[:, 2]; dirs.append(dd[np.argmax(z >= Z_TOP)])
dirs = np.array(dirs)
loc, ri, _ = old.ray.intersects_location(np.repeat(C[None], len(dirs), 0), dirs, multiple_hits=True)
far = np.full(len(dirs), np.nan)
for i in range(len(dirs)):
    h = ri == i
    if h.any(): far[i] = np.linalg.norm(loc[h] - C, axis=1).max()
extra = np.clip(far - se(dirs, 0.0) - (GAP + WALL), 0, 14)
extra = np.where(np.isnan(extra), 0, extra)
extra = gaussian_filter1d(extra, 2, mode='wrap')
U, V, d = sphere_grid(720, 360)
lon_d = np.degrees(U) % 360
ex = np.interp(lon_d, np.r_[np.degrees(lons), 360], np.r_[extra, extra[0]])
z = C[2] + se(d, GAP + WALL) * d[..., 2]
s = np.clip((z - Z_EASE) / (Z_TOP - Z_EASE), 0, 1); s = s * s * (3 - 2 * s)
r_out = se(d, GAP + WALL) + ex * s
outer = grid_mesh(C + r_out[..., None] * d, C + [0, 0, -r_out.min()], C + [0, 0, r_out[-1].mean()])
slab = mf.Manifold.cube([400, 400, Z_TOP + 0.4 - base_openings.Z_BOTTOM]).translate([-200, -200, base_openings.Z_BOTTOM])
low = mf.Manifold.cube([400, 400, 300]).translate([-200, -200, base_openings.Z_BOTTOM])
sk = ((M(outer) ^ slab) + (base_openings.wheel_pods() ^ low)) - M(f'{SP}/skin/ko/base_out_03.stl') - base_openings.wheel_space() - base_openings.openings()
front = mf.Manifold.cube([400, 400, 400]).translate([0, -200, -50]); back = mf.Manifold.cube([400, 400, 400]).translate([-400, -200, -50])
for src, dst, half in ((CH, OCH, front), (BK, OBK, back)):
    t = T(M(src) + (sk ^ half)); t.export(dst)
    print(dst.split('/')[-1], 'cm3', round(t.volume / 1000, 1), 'bounds', t.bounds.round(1).tolist(), 'watertight', t.is_watertight, 'parts', len(t.split(only_watertight=False)), 'edge stand-off mm', round(float(extra.min()), 1), '-', round(float(extra.max()), 1))
