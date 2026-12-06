"""Body cover that is Meshy's body as it is, only scaled: no warping. Meshy's body (front at its open end's side,
tail behind) is scaled along x, y and z so its bottom sits at Z_BOT, its top at Z_TOP and it holds the base (grown by
the wall) and the wheel space inside; SX and SY are the smallest that do that (cat 70 x 76 mm per Meshy unit; the dog
is narrower than our base, so it is widened, 70 x 91). The core plus the wall fills what Meshy leaves open (its
cup); the core, the wheel space, the neck opening, base_openings and what the head sweeps are cut away.
Usage: build_body_affine.py WORK RAW.stl head_outer.stl OUTDIR   (env SX, SY: mm per Meshy unit; DX: shift, mm;
Z_TOP, default 66; FRONT: Meshy's front axis, -x (default) or -y; COLLAR=1: a round collar that covers the neck saddle up to its top)"""
import sys, os, numpy as np, trimesh, manifold3d as mf
SP, RAW, HO, OUT = sys.argv[1:5]; sys.path.insert(0, f'{SP}/skin')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import base_openings as bo
from radial import *
BASE = dict(cx=2.0, cz=32.0, a=55.4, b=39.57, ctop=31.66, cbot=39.57); E = 2.5
GAP = 0.3; PIVOT = np.array([0.0, 0, 116.0]); TILT = (-9, 36)
SX, SY, DX = float(os.environ['SX']), float(os.environ['SY']), float(os.environ.get('DX', 0))
Z_TOP = float(os.environ.get('Z_TOP', 66.0))
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
raw = trimesh.load(RAW)
if os.environ.get('FRONT', '-x') == '-y':                     # Meshy's front: -x (the first cat and the dog) or -y
    raw.apply_transform(np.array([[0, -1.0, 0, 0], [1.0, 0, 0, 0], [0, 0, 1.0, 0], [0, 0, 0, 1.0]]))
else:
    raw.apply_transform(np.diag([-1.0, -1.0, 1.0, 1.0]))      # ... onto +x
lo, hi = raw.bounds; SZ = (Z_TOP - bo.Z_BOTTOM) / (hi[2] - lo[2])
v = (raw.vertices - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * [SX, SY, SZ] + [DX, 0, bo.Z_BOTTOM]
body = trimesh.Trimesh(v, raw.faces, process=False)
print('meshy body scaled to', np.ptp(body.bounds, 0).round(1), 'mm; scale', SX, SY, round(SZ, 1))
if os.environ.get('DUMP'): body.export(f'{OUT}/body_meshy.stl')
C = np.array([BASE['cx'], 0, BASE['cz']]); U, V, d = sphere_grid(720, 360)
rc = superellipsoid_r(d, BASE['a'], BASE['b'], BASE['ctop'], BASE['cbot'], E, GAP + 1.0)
shell = grid_mesh(C + rc[..., None] * d, C + [0, 0, -rc.min()], C + [0, 0, rc[-1].mean()])
hs = trimesh.load(HO).simplify_quadric_decimation(face_count=20000)
hc = hs.bounds.mean(0); k = 1 + 2.0 / (np.ptp(hs.bounds[:, :2], 0).min() / 2)
hs.apply_translation(-hc); hs.apply_scale(k); hs.apply_translation(hc)
H = M(hs); sweep = None
for t in np.arange(TILT[0], TILT[1] + 0.1, 3.0):
    h = H.translate(-PIVOT).rotate([0, -t, 0]).translate(PIVOT); sweep = h if sweep is None else sweep + h
extra = mf.Manifold()
if os.environ.get('COLLAR'):           # round collar round the neck saddle (x -20..36, |y| < 34, up to z 67)
    import math
    Z0, Z1, W = 54.0, 68.0, 5.5
    for z in np.arange(Z0, Z1, 0.5):
        w = W * math.sqrt(max(0.0, 1 - ((z + 0.25 - (Z0 + Z1) / 2) / ((Z1 - Z0) / 2)) ** 2))
        el = mf.CrossSection.circle(1.0, 128).scale([30.0 + w, 36.0 + w]).translate([8.0, 0])
        extra = extra + mf.Manifold.extrude(el, 0.5).translate([0, 0, z])
keep = mf.Manifold.cube([400, 400, 300]).translate([-200, -200, bo.Z_BOTTOM])
sk = ((M(body) + M(shell) + extra) ^ keep) - M(f'{SP}/skin/ko/base_out_03.stl') - bo.wheel_space() - M(f'{SP}/skin/ko/body_neck.stl') - sweep - bo.openings()
skin = T(sk); parts = skin.split(only_watertight=False); skin = trimesh.util.concatenate([c for c in parts if len(c.faces) >= 200])
skin.export(f'{OUT}/body_skin.stl')
print('body skin', round(skin.volume / 1000, 1), 'cm3; bounds', skin.bounds.round(1).tolist(), 'watertight', skin.is_watertight, 'parts', len(skin.split(only_watertight=False)))
