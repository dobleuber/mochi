import sys, json, numpy as np, trimesh, manifold3d as mf
SP, RAW, HO, OUT = sys.argv[1:5]; sys.path.insert(0, f'{SP}/skin')
from radial import *
BASE = dict(cx=2.0, cz=32.0, a=55.4, b=39.57, ctop=31.66, cbot=39.57); E = 2.5
WALL, GAP, Z0 = 1.6, 0.3, 40.0          # the cover starts at the dome split
PIVOT = np.array([0.0, 0, 116.0]); TILT = (-9, 36)

def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)

raw = trimesh.load(RAW)
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)
raw.apply_transform(np.r_[np.c_[R, np.zeros(3)], [[0, 0, 0, 1]]])
lo, hi = raw.bounds
c0 = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 0.02 * (hi[2] - lo[2])])
U, V, d = sphere_grid()
r = radius(raw, c0, d.reshape(-1, 3)).reshape(U.shape)
r = np.where(np.isnan(r), np.nanmedian(r[V > 0.3]), r)
r[V < np.radians(1)] = np.nan
up = V >= np.radians(1)
r = np.where(up, r, np.nanmedian(r[up]))
base = robust_base(r, V, sigma=20)
rel = np.where(up, r / base, 1.0)
# our dome from (cx, 0, cz): the latitude where it meets z = Z0 at each longitude
C = np.array([BASE['cx'], 0, BASE['cz']])
rc_out = superellipsoid_r(d, BASE['a'], BASE['b'], BASE['ctop'], BASE['cbot'], E, GAP + WALL)
z_on = C[2] + rc_out * d[..., 2]
nv, nu = rel.shape
lat = np.degrees(V[:, 0])
edge = np.array([lat[np.argmax(z_on[:, j] >= Z0)] for j in range(nu)])           # per longitude
from scipy.ndimage import map_coordinates
L = np.degrees(V) * 0 + lat[:, None]
src = np.clip((L - edge[None]) / (90 - edge[None]) * 90, 1, 89.5)
rel_m = map_coordinates(np.concatenate([rel, rel[:, :1]], 1), [(src + 90) / 180 * (nv + 1) - 1, np.tile(np.arange(nu), (nv, 1))], order=1, mode='nearest')
rel_m = np.where(L >= edge[None] - 2, rel_m, 1.0)
rc_min = superellipsoid_r(d, BASE['a'], BASE['b'], BASE['ctop'], BASE['cbot'], E, GAP + 1.0)
import os; rel_m = np.clip(rel_m, 0, float(os.environ.get('REL_MAX', 9)))
ro = np.maximum(rc_out * rel_m, rc_min)
# only the backpack (behind x = -40, where the head never comes down) may stand out; elsewhere the
# cover stays within 5 mm of the dome
rc5 = superellipsoid_r(d, BASE['a'], BASE['b'], BASE['ctop'], BASE['cbot'], E, 5.0)
xw = C[0] + ro * d[..., 0]
back = np.clip((-30 - xw) / 10, 0, 1)
ro = np.minimum(ro, rc5 * (1 - back) + ro * back)
P = C + ro[..., None] * d
outer = grid_mesh(P, C + [0, 0, -rc_out.min()], C + [0, 0, ro[-1].mean()])
print('outer bounds', outer.bounds.round(1).tolist(), 'relief', rel_m.max().round(3), rel_m.min().round(3))

# what the head skin sweeps when the head tilts, with ~2 mm of room (decimated, scaled 2 mm about its centre)
hs = trimesh.load(HO).simplify_quadric_decimation(face_count=20000)
hc = hs.bounds.mean(0); k = 1 + 2.0 / (np.ptp(hs.bounds[:, :2], 0).min() / 2)
hs.apply_translation(-hc); hs.apply_scale(k); hs.apply_translation(hc)
H = M(hs); sweep = None
for t in np.arange(TILT[0], TILT[1] + 0.1, 3.0):
    h = H.translate(-PIVOT).rotate([0, -t, 0]).translate(PIVOT)        # head-down tilt = nose down
    sweep = h if sweep is None else sweep + h
keep = mf.Manifold.cube([400, 400, 300]).translate([-200, -200, Z0])
sk = (M(outer) ^ keep) - M(f'{SP}/skin/ko/base_out_03.stl') - M(f'{SP}/skin/ko/wells.stl') - M(f'{SP}/skin/ko/body_neck.stl') - sweep
skin = T(sk); skin.export(f'{OUT}/body_skin.stl')
vol = sk.volume() / 1000
print('body skin', round(vol, 1), 'cm3', round(vol * 1.24, 1), 'g PLA; bounds', skin.bounds.round(1).tolist(), 'watertight', skin.is_watertight)
json.dump({'vol_cm3': vol}, open(f'{OUT}/body_skin.json', 'w'))
