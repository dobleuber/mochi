import sys, json, numpy as np, trimesh, manifold3d as mf
SP = sys.argv[1]; sys.path.insert(0, f'{SP}/skin')
from radial import *
HEAD = dict(cx=0.0, cz=118.0, a=41.04, b=58.63, ctop=46.91, cbot=46.91); E = 2.5
WALL, GAP, LOW_Z, LOW_MAX = 1.6, 0.3, 100.0, 5.0

raw = trimesh.load(f'{SP}/skin/head_raw.stl')
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)
raw.apply_transform(np.r_[np.c_[R, np.zeros(3)], [[0, 0, 0, 1]]])
v = raw.vertices
body = v[v[:, 2] < v[:, 2].min() + 0.82 * np.ptp(v[:, 2])]
c0 = (body.max(0) + body.min(0)) / 2
U, V, d = sphere_grid()
dd = d.reshape(-1, 3)
r = radius(raw, c0, dd).reshape(U.shape)
print('rays missed', int(np.isnan(r).sum()))
r = np.where(np.isnan(r), np.nanmedian(r), r)
base = robust_base(r, V)
rel = r / base                                             # Meshy relief, 1 = smooth
# Meshy's eye recesses sit at +-24 deg, lat 0; our windows at +-27.6 deg, lat -8.4: move the visor there
rel = warp_front(rel, sx=1.12, dlat=-8.0)
# Meshy's camera ring: move it onto our camera hole (lat ~22 deg, from the CAD), flatten where it was
_lon = np.degrees(np.arctan2(d[...,1], d[...,0])); _lat = np.degrees(np.arcsin(d[...,2]))
win = (np.abs(_lon) < 14) & (_lat > 24) & (_lat < 50)
ring_lat = (_lat[win] * np.abs(rel[win] - 1)).sum() / np.abs(rel[win] - 1).sum()
cam = np.array([44.0, 0, 136.0]) - [HEAD['cx'], 0, HEAD['cz']]
cam_lat = np.degrees(np.arctan2(cam[2], np.hypot(cam[0], cam[1])))
from scipy.ndimage import map_coordinates
nv, nu = rel.shape
src_lat = _lat + (ring_lat - cam_lat)
moved = map_coordinates(np.concatenate([rel, rel[:, :1]], 1), [(src_lat + 90) / 180 * (nv + 1) - 1, (_lon % 360) / 360 * nu], order=1, mode='nearest')
dist_old = np.hypot(_lon, _lat - ring_lat); dist_new = np.hypot(_lon, _lat - cam_lat)
fade = lambda dd: np.clip((13 - dd) / 3, 0, 1)
rel = rel * (1 - fade(dist_old)) + fade(dist_old)            # flatten the old ring
rel = rel * (1 - fade(dist_new)) + moved * fade(dist_new)    # put it round our camera
print('camera ring moved from lat %.1f to %.1f' % (ring_lat, cam_lat))
C = np.array([HEAD['cx'], 0, HEAD['cz']])
rc_out = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + WALL)
rc_min = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + 1.0)
rc_low = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, LOW_MAX)
ro = np.maximum(rc_out * rel, rc_min)                      # grooves keep at least 1 mm of wall
z = C[2] + ro * d[..., 2]
ro = np.where(z < LOW_Z, np.minimum(ro, rc_low), ro)        # lower half: at most 5 mm past the core
P = C + ro[..., None] * d
outer = grid_mesh(P, C + [0, 0, -rc_out.min()], C + [0, 0, ro[-1].mean()])
outer.export(f'{SP}/skin/head_outer.stl')
print('outer bounds', outer.bounds.round(1).tolist(), 'relief max/min', rel.max().round(3), rel.min().round(3))

def M(path):
    t = trimesh.load(path)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
sk = M(f'{SP}/skin/head_outer.stl') - M(f'{SP}/skin/ko/head_out_03.stl') - M(f'{SP}/skin/ko/head_slots.stl') - M(f'{SP}/skin/ko/head_cuts.stl')
skin = T(sk)
skin.export(f'{SP}/skin/head_skin.stl')
vol = sk.volume() / 1000
com = skin.center_mass
print('skin', round(vol, 1), 'cm3', round(vol * 1.24, 1), 'g PLA; com', com.round(1), 'watertight', skin.is_watertight)
json.dump({'c0': c0.tolist(), 'vol_cm3': vol, 'com': com.tolist()}, open(f'{SP}/skin/head_skin.json', 'w'))
