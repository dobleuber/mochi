"""Head skin that keeps the Meshy head's own shape: the whole Meshy mesh deformed onto our head, not its relief
laid on our core. Meshy's large-scale shape (a fitted superellipsoid) is mapped onto the core grown by the wall,
so every bump, ear, muzzle and socket keeps its form and size relative to the head; the face is turned so
Meshy's eyes sit on our eye windows and its forehead ring on the camera. Then the core (plus wall) fills any
place where Meshy goes inside, the lower half is held to the dome clearance, and the keep-outs are cut.
Usage: build_head_meshy.py WORK RAW.stl OUTDIR   (env LOW_FRONT="lon,mm": more room on the lower front)"""
import sys, os, numpy as np, trimesh, manifold3d as mf
SP, RAW, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; sys.path.insert(0, f'{SP}/skin')
from radial import *
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.optimize import least_squares
HEAD = dict(cx=0.0, cz=118.0, a=41.04, b=58.63, ctop=46.91, cbot=46.91); E = 2.5
WALL, GAP, LOW_Z, LOW_MAX = 1.6, 0.3, 100.0, 5.0
EYE_OURS = (27.6, -8.4)

raw = trimesh.load(RAW)
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)
raw.apply_transform(np.r_[np.c_[R, np.zeros(3)], [[0, 0, 0, 1]]])
v = raw.vertices; lo, hi = raw.bounds
rho = np.hypot(v[:, 0] - (lo[0] + hi[0]) / 2, v[:, 1])
top = v[(rho > 0.15) & (rho < 0.3)][:, 2].max()
c0 = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + top) / 2])
U, V, d = sphere_grid()
lat = np.degrees(V); lon = (np.degrees(U) + 180) % 360 - 180
r = radius(raw, c0, d.reshape(-1, 3)).reshape(U.shape)
r = np.where(np.isnan(r), np.nanmedian(r), r)
face0 = (np.abs(lon) < 60) & (lat > -35) & (lat < 55)
ok = (lat > -60) & (lat < 55); sub = np.zeros_like(ok); sub[::6, ::6] = True; ok &= sub
D, rr = d[ok], r[ok]
def res(p):
    c = np.where(D[:, 2] >= 0, p[2], p[3])
    F = np.abs(D[:, 0] / p[0]) ** p[4] + np.abs(D[:, 1] / p[1]) ** p[4] + np.abs(D[:, 2] / c) ** p[4]
    return F ** (-1 / p[4]) - rr
p = least_squares(res, [0.7, 0.9, 0.6, 0.6, 2.5], bounds=([.2] * 4 + [1.5], [2] * 4 + [6]), loss='soft_l1', f_scale=0.01).x  # face included: its flatness is part of the head's shape
q = r / superellipsoid_r(d, *p)
sm = gaussian_filter(q, 3); eyes = []
for s in (1, -1):
    win = (s * lon > 10) & (s * lon < 55) & (lat > -35) & (lat < 25)
    k = np.argmin(np.where(win, sm, 9)); eyes.append((abs(lon.flat[k]), lat.flat[k]))
eye = np.mean(eyes, 0)
win = (np.abs(lon) < 14) & (lat > eye[1] + 14) & (lat < 60)
wgt = np.clip(np.abs(q[win] / gaussian_filter(q, 8)[win] - 1) - 0.01, 0, None)
ring_lat = (lat[win] * wgt).sum() / max(wgt.sum(), 1e-9)
cam = np.array([44.0, 0, 136.0]) - [HEAD['cx'], 0, HEAD['cz']]
cam_lat = np.degrees(np.arctan2(cam[2], np.hypot(cam[0], cam[1])))
SX, DLAT = EYE_OURS[0] / eye[0], EYE_OURS[1] - eye[1]
print('fit', p.round(3), 'eyes at lon %.1f lat %.1f' % tuple(eye), 'ring lat %.1f -> cam %.1f' % (ring_lat, cam_lat))

def remap(dirs):
    """Meshy direction -> ours: the face turned so the eyes land on our windows, the forehead ring on the camera."""
    la = np.degrees(np.arcsin(np.clip(dirs[:, 2], -1, 1))); lo_ = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0]))
    e = (lo_ / 85) ** 2 + ((la + 5) / 55) ** 2
    w = np.clip((1 - e) / 0.4, 0, 1); w = w * w * (3 - 2 * w)
    lo2 = lo_ * (1 + (SX - 1) * w); la2 = la + DLAT * w
    dr = np.hypot(lo_, la - ring_lat); wr = np.exp(-(dr / 9) ** 2)       # the ring (and what is round it) onto the camera
    la2 = la2 + (cam_lat - (ring_lat + DLAT)) * wr
    la2, lo2 = np.radians(np.clip(la2, -89.9, 89.9)), np.radians(lo2)
    return np.stack([np.cos(la2) * np.cos(lo2), np.cos(la2) * np.sin(lo2), np.sin(la2)], -1)

C = np.array([HEAD['cx'], 0, HEAD['cz']])
pts = raw.vertices - c0; rad = np.linalg.norm(pts, axis=1); dirs = pts / rad[:, None]
nd = remap(dirs)
# Meshy's large-scale radius: the fitted superellipsoid times a wide blur of what is left, with bumps (ears,
# muzzle) clipped before each blur, so the flat face maps onto our front and the bumps stay bumps
SIG = float(os.environ.get('SIG', 20))
Bq = robust_base(q, V, sigma=SIG)
nv, nu = q.shape
def at(field, dd):
    la = np.degrees(np.arcsin(np.clip(dd[:, 2], -1, 1))); lo_ = np.degrees(np.arctan2(dd[:, 1], dd[:, 0])) % 360
    return map_coordinates(np.concatenate([field, field[:, :1]], 1), [(la + 90) / 180 * (nv + 1) - 1, lo_ / 360 * nu], order=1, mode='nearest')
k = superellipsoid_r(nd, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + WALL) / (superellipsoid_r(dirs, *p) * at(Bq, dirs))
rc_out = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + WALL)
rc_min = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + 1.0)
shell = grid_mesh(C + rc_min[..., None] * d, C + [0, 0, -rc_min.min()], C + [0, 0, rc_min[-1].mean()])
# the lower half stays within LOW_MAX of the core (the dome at +35 deg); more on the front if asked
lim = np.where(C[2] + rc_out * d[..., 2] < LOW_Z, superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, LOW_MAX), rc_out * 3)
LF = os.environ.get('LOW_FRONT')
if LF:
    flon, fmm = map(float, LF.split(','))
    w = np.clip((flon - np.abs(lon)) / 10, 0, 1)
    lim = np.where(C[2] + rc_out * d[..., 2] < LOW_Z, lim * (1 - w) + superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, fmm) * w, lim)
rn = rad * k
L_ = at(lim, nd); SOFT = 1.5                                  # squash, not cut, what stands out past the limit
rn = L_ - SOFT * np.logaddexp(0, (L_ - rn) / SOFT) + SOFT * np.log(2) * 0
rn = np.where(rad * k < L_ - 4 * SOFT, rad * k, np.minimum(rad * k, rn))
head = trimesh.Trimesh(C + nd * rn[:, None], raw.faces, process=False)
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
Hm = M(head); print('meshy head', round(Hm.volume() / 1000, 1), 'cm3, status', Hm.status())
whole = Hm + M(shell)
for s_ in (1, -1):                                           # caps over the tilt screws
    whole = whole + mf.Manifold.sphere(1.0, 96).scale([9.5, 6.0, 9.5]).translate([0, s_ * 60.0, 116.0])
T(whole).export(f'{OUT}/head_outer.stl')
sk = whole - M(f'{SP}/skin/ko/head_out_03.stl') - M(f'{SP}/skin/ko/head_slots.stl') - M(f'{SP}/skin/ko/head_cuts.stl')
skin = T(sk); parts = skin.split(only_watertight=False); skin = trimesh.util.concatenate([c for c in parts if len(c.faces) >= 200])
skin.export(f'{OUT}/head_skin.stl')
print('skin', round(skin.volume / 1000, 1), 'cm3; bounds', skin.bounds.round(1).tolist(), 'com', skin.center_mass.round(1), 'watertight', skin.is_watertight, 'parts', len(skin.split(only_watertight=False)))
