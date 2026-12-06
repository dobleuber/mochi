"""Body cover that keeps the Meshy body's own shape: the whole Meshy mesh deformed onto our dome. Meshy's body,
seen from its middle, is a fitted superellipsoid; each vertex is scaled along its direction by our dome (grown by
the wall) over that superellipsoid, so paws, tail and collar keep their proportions, and latitudes from LMIN up
are spread over what the cover shows (from the dome split up), so the paws at Meshy's floor end up on the
cover's lower edge. What stands out more than OUT_MAX mm is squashed (not cut); the core, wheel wells, neck
opening and everything the head skin sweeps while tilting are cut away.
Usage: build_body_meshy.py WORK RAW.stl head_outer.stl OUTDIR   (env LMIN, default -45; OUT_MAX, default 14;
FULL=1: the cover reaches down the tub to base_openings.Z_BOTTOM, with fenders over the wheels, instead of
starting at the dome split)"""
import sys, os, numpy as np, trimesh, manifold3d as mf
SP, RAW, HO, OUT = sys.argv[1:5]; sys.path.insert(0, f'{SP}/skin')
from radial import *
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
BASE = dict(cx=2.0, cz=32.0, a=55.4, b=39.57, ctop=31.66, cbot=39.57); E = 2.5
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import base_openings
FULL = bool(os.environ.get('FULL'))
WALL, GAP, Z0 = 1.6, 0.3, base_openings.Z_BOTTOM if FULL else 40.0
PIVOT = np.array([0.0, 0, 116.0]); TILT = (-9, 36)
LMIN, OUT_MAX = float(os.environ.get('LMIN', -45)), float(os.environ.get('OUT_MAX', 14))
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
raw = trimesh.load(RAW)
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)
raw.apply_transform(np.r_[np.c_[R, np.zeros(3)], [[0, 0, 0, 1]]])
lo, hi = raw.bounds
c0 = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 0.5 * (hi[2] - lo[2])])
U, V, d = sphere_grid(720, 360)
r = radius(raw, c0, d.reshape(-1, 3)).reshape(U.shape)
lat = np.degrees(V); 
ok = ~np.isnan(r) & (lat < 45) & (lat > -60); sub = np.zeros_like(ok); sub[::3, ::3] = True; ok &= sub
D, rr = d[ok], r[ok]
def res(p):
    c = np.where(D[:, 2] >= 0, p[2], p[3])
    F = np.abs(D[:, 0] / p[0]) ** p[4] + np.abs(D[:, 1] / p[1]) ** p[4] + np.abs(D[:, 2] / c) ** p[4]
    return F ** (-1 / p[4]) - rr
p = least_squares(res, [0.8, 0.9, 0.4, 0.4, 2.5], bounds=([.1] * 4 + [1.5], [3] * 4 + [6]), loss='soft_l1', f_scale=0.01).x
print('meshy body fit', p.round(3))
C = np.array([BASE['cx'], 0, BASE['cz']])
pts = raw.vertices - c0; rad = np.linalg.norm(pts, axis=1); dirs = pts / rad[:, None]
la = np.degrees(np.arcsin(np.clip(dirs[:, 2], -1, 1))); lo_ = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0]))
# where the cover starts, per longitude (dome split z = Z0), on our dome
def se_ours(dd, g): return superellipsoid_r(dd, BASE['a'], BASE['b'], BASE['ctop'], BASE['cbot'], E, g)
lon_s = np.radians(np.arange(0, 360, 1.0)); edge = []
for L in lon_s:
    ls = np.radians(np.linspace(-80, 60, 1401)); dd = np.stack([np.cos(ls) * np.cos(L), np.cos(ls) * np.sin(L), np.sin(ls)], -1)
    z = C[2] + se_ours(dd, GAP + WALL) * dd[:, 2]; edge.append(np.degrees(ls[np.argmax(z >= Z0)]))
edge = np.array(edge); ed = np.interp(lo_ % 360, np.r_[np.degrees(lon_s), 360], np.r_[edge, edge[0]])
# Meshy's opening edge (per longitude, the lowest latitude where a ray from the middle escapes) goes onto the
# edge of our neck opening, so a collar or anything round Meshy's opening ends up round ours
lonv = np.degrees(U[0]); latv = lat[:, 0]
lop = np.array([np.nanmin(np.where(np.isnan(r[:, j]) & (latv > 10), latv, np.nan)) for j in range(r.shape[1])])
lop = np.where(np.isnan(lop), np.nanmedian(lop), lop)
our = []
for L in lon_s:
    ls = np.radians(np.linspace(0, 89, 891)); dd = np.stack([np.cos(ls) * np.cos(L), np.cos(ls) * np.sin(L), np.sin(ls)], -1)
    P_ = C + se_ours(dd, GAP + WALL)[:, None] * dd
    inside = ((P_[:, 0] - 8) / 29.5) ** 2 + (P_[:, 1] / 35.5) ** 2 < 1
    our.append(np.degrees(ls[np.argmax(inside)]) if inside.any() else 89.0)
our = np.array(our) + float(os.environ.get('OP_PAD', -1.5))
LOP = np.interp(lo_ % 360, np.r_[lonv, 360], np.r_[lop, lop[0]])
OP = np.interp(lo_ % 360, np.r_[np.degrees(lon_s), 360], np.r_[our, our[0]])
print('meshy opening lat %.0f-%.0f, ours %.0f-%.0f' % (lop.min(), lop.max(), our.min(), our.max()))
la2 = np.where(la < LOP, ed - 3 + (np.maximum(la, LMIN) - LMIN) * (OP - ed + 3) / (LOP - LMIN), OP + (la - LOP) * 0.15)                       # the opening's inner wall folds onto its edge
la2, lo2 = np.radians(np.clip(la2, -89.9, 89.9)), np.radians(lo_)
nd = np.stack([np.cos(la2) * np.cos(lo2), np.cos(la2) * np.sin(lo2), np.sin(la2)], -1)
rn = rad * se_ours(nd, GAP + WALL) / superellipsoid_r(dirs, *p)
zt = C[2] + se_ours(nd, GAP + WALL) * nd[:, 2]                # low on the cover (paws, tail) may stand out OUT_MAX,
wt = np.clip((zt - 50) / 6, 0, 1)                             # the top only TOP_MAX
L_ = se_ours(nd, OUT_MAX) * (1 - wt) + se_ours(nd, float(os.environ.get('TOP_MAX', 5))) * wt; SOFT = 1.5
if os.environ.get('LIP_MAX'):                                 # Meshy's lip round its opening: kept low, so it blends in
    wl = np.clip((la - (LOP - 14)) / 6, 0, 1); L_ = L_ * (1 - wl) + se_ours(nd, float(os.environ['LIP_MAX'])) * wl
rn = np.where(rn < L_ - 4 * SOFT, rn, np.minimum(rn, L_ - SOFT * np.logaddexp(0, (L_ - rn) / SOFT)))
body = trimesh.Trimesh(C + nd * rn[:, None], raw.faces, process=False)
if os.environ.get('DUMP'): body.export(f'{OUT}/body_meshy.stl')
Bm = M(body); print('meshy body', round(Bm.volume() / 1000, 1), 'cm3', Bm.status())
rc_min = se_ours(d, GAP + 1.0)
shell = grid_mesh(C + rc_min[..., None] * d, C + [0, 0, -rc_min.min()], C + [0, 0, rc_min[-1].mean()])
hs = trimesh.load(HO).simplify_quadric_decimation(face_count=20000)
hc = hs.bounds.mean(0); k = 1 + 2.0 / (np.ptp(hs.bounds[:, :2], 0).min() / 2)
hs.apply_translation(-hc); hs.apply_scale(k); hs.apply_translation(hc)
H = M(hs); sweep = None
for t in np.arange(TILT[0], TILT[1] + 0.1, 3.0):
    h = H.translate(-PIVOT).rotate([0, -t, 0]).translate(PIVOT); sweep = h if sweep is None else sweep + h
keep = mf.Manifold.cube([400, 400, 300]).translate([-200, -200, Z0])
if FULL:      # down to the floor, with fenders over the wheels
    sk = ((Bm + M(shell) + base_openings.wheel_pods()) ^ keep) - M(f'{SP}/skin/ko/base_out_03.stl') - base_openings.wheel_space() - M(f'{SP}/skin/ko/body_neck.stl') - sweep - base_openings.openings()
else:
    sk = ((Bm + M(shell)) ^ keep) - M(f'{SP}/skin/ko/base_out_03.stl') - M(f'{SP}/skin/ko/wells.stl') - M(f'{SP}/skin/ko/body_neck.stl') - sweep
skin = T(sk); parts = skin.split(only_watertight=False); skin = trimesh.util.concatenate([c for c in parts if len(c.faces) >= 200])
skin.export(f'{OUT}/body_skin.stl')
print('body skin', round(skin.volume / 1000, 1), 'cm3; bounds', skin.bounds.round(1).tolist(), 'watertight', skin.is_watertight, 'parts', len(skin.split(only_watertight=False)))
