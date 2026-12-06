"""Head skin for a Meshy head (no transplanted parts): radial relief on our core, like the bat's face.
Usage: build_head_gen.py WORK RAW.stl OUTDIR"""
import sys, json, numpy as np, trimesh, manifold3d as mf
SP, RAW, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; sys.path.insert(0, f'{SP}/skin')
from radial import *
from scipy.ndimage import map_coordinates, binary_dilation, gaussian_filter
from scipy.optimize import least_squares
HEAD = dict(cx=0.0, cz=118.0, a=41.04, b=58.63, ctop=46.91, cbot=46.91); E = 2.5
WALL, GAP, LOW_Z, LOW_MAX = 1.6, 0.3, 100.0, 5.0
EYE_OURS = (27.6, -8.4)

raw = trimesh.load(RAW)
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)
raw.apply_transform(np.r_[np.c_[R, np.zeros(3)], [[0, 0, 0, 1]]])
v = raw.vertices; lo, hi = raw.bounds
rho = np.hypot(v[:, 0] - (lo[0] + hi[0]) / 2, v[:, 1])
top = v[(rho > 0.15) & (rho < 0.3)][:, 2].max()               # dome top beside any stem
c0 = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + top) / 2])
U, V, d = sphere_grid()
lat = np.degrees(V); lon = (np.degrees(U) + 180) % 360 - 180
r = radius(raw, c0, d.reshape(-1, 3)).reshape(U.shape)
r = np.where(np.isnan(r), np.nanmedian(r), r)
face0 = (np.abs(lon) < 60) & (lat > -35) & (lat < 55)
ok = ~face0 & (lat > -60) & (lat < 60); sub = np.zeros_like(ok); sub[::6, ::6] = True; ok &= sub
D, rr = d[ok], r[ok]
def res(p):
    c = np.where(D[:, 2] >= 0, p[2], p[3])
    F = np.abs(D[:, 0] / p[0]) ** p[4] + np.abs(D[:, 1] / p[1]) ** p[4] + np.abs(D[:, 2] / c) ** p[4]
    return F ** (-1 / p[4]) - rr
p = least_squares(res, [0.7, 0.9, 0.6, 0.6, 2.5], bounds=([.2] * 4 + [1.5], [2] * 4 + [6])).x
fitr = superellipsoid_r(d, *p); q = r / fitr
rel2 = q / robust_base(q, V)
feat = (np.abs(rel2 - 1) > 0.06) & (face0 | (lat > 55)) | (rel2 > 1.08)
m = binary_dilation(feat, iterations=24)
base = blur_sphere(q, 15, V)
for _ in range(12): base = blur_sphere(np.where(m, base, q), 12, V)
base = blur_sphere(np.where(m, base, q), 6, V)
rel = q / base
import os
if os.environ.get('LOW_TREND'):                              # Meshy head wider low down: take out what every side shares,
    back = (np.abs(lon) > 75) & (np.abs(lon) < 160)            # per latitude (median of the sides), so the face relief shows
    tr = np.array([np.median(rel[i][back[i]]) for i in range(rel.shape[0])])
    tr = np.where(lat[:, 0] < 10, tr, 1.0); rel = rel / tr[:, None]
# eyes: the deepest spot each side in the face
sm = gaussian_filter(rel, 3)
eyes = []
for s in (1, -1):
    win = (s * lon > 10) & (s * lon < 55) & (lat > -35) & (lat < 25)
    k = np.argmin(np.where(win, sm, 9)); eyes.append((abs(lon.flat[k]), lat.flat[k]))
eye = np.mean(eyes, 0)
rel_face = warp_front(rel, sx=EYE_OURS[0] / eye[0], dlat=EYE_OURS[1] - eye[1])
SY = float(os.environ.get('FACE_SY', 1))                     # squeeze the face below the eyes towards them
if SY != 1:
    src_lat = np.where(lat < EYE_OURS[1], EYE_OURS[1] + (lat - EYE_OURS[1]) * SY, lat)
    src_lat = np.where(np.abs(lon) < 70, src_lat, lat)
    rel_face = map_coordinates(np.concatenate([rel_face, rel_face[:, :1]], 1), [(src_lat + 90) / 180 * (rel.shape[0] + 1) - 1, (lon % 360) / 360 * rel.shape[1]], order=1, mode='nearest')
win = (np.abs(lon) < 14) & (lat > EYE_OURS[1] + 14) & (lat < 60)
wgt = np.clip(np.abs(rel_face[win] - 1) - 0.01, 0, None)
ring_lat = (lat[win] * wgt).sum() / max(wgt.sum(), 1e-9)
cam = np.array([44.0, 0, 136.0]) - [HEAD['cx'], 0, HEAD['cz']]
cam_lat = np.degrees(np.arctan2(cam[2], np.hypot(cam[0], cam[1])))
nv, nu = rel.shape
moved = map_coordinates(np.concatenate([rel_face, rel_face[:, :1]], 1), [(lat + ring_lat - cam_lat + 90) / 180 * (nv + 1) - 1, (lon % 360) / 360 * nu], order=1, mode='nearest')
fade = lambda dd: np.clip((13 - dd) / 3, 0, 1)
do, dn = np.hypot(lon, lat - ring_lat), np.hypot(lon, lat - cam_lat)
rel_face = rel_face * (1 - fade(do)) + fade(do)
rel_face = rel_face * (1 - fade(dn)) + moved * fade(dn)
NOSE = os.environ.get('CARROT')                              # "lat,lon": smooth Meshy's nose away there, a carrot goes on later
if NOSE:
    nlat, nlon = map(float, NOSE.split(','))
    dd = np.hypot(lon - nlon, lat - nlat); fd = np.clip((11 - dd) / 4, 0, 1)
    rel_face = rel_face * (1 - fd) + fd
print('fit', p.round(3), 'eyes at lon %.1f lat %.1f' % tuple(eye), 'ring lat %.1f -> %.1f' % (ring_lat, cam_lat), 'relief', rel_face.min().round(3), rel_face.max().round(3))
C = np.array([HEAD['cx'], 0, HEAD['cz']])
rc_out = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + WALL)
rc_min = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + 1.0)
rc_low = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, LOW_MAX)
ro = np.maximum(rc_out * rel_face, rc_min)
z = C[2] + ro * d[..., 2]
LF = os.environ.get('LOW_FRONT')                             # "lon,mm": more room on the front of the lower half (muzzle)
if LF:
    flon, fmm = map(float, LF.split(','))
    rc_front = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, fmm)
    w = np.clip((flon - np.abs(lon)) / 10, 0, 1); rc_low = rc_low * (1 - w) + rc_front * w
ro = np.where(z < LOW_Z, np.minimum(ro, rc_low), ro)
outer = grid_mesh(C + ro[..., None] * d, C + [0, 0, -rc_out.min()], C + [0, 0, ro[-1].mean()])
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
whole = M(outer)
for s_ in (1, -1):                                           # caps over the tilt screws
    whole = whole + mf.Manifold.sphere(1.0, 96).scale([9.5, 6.0, 9.5]).translate([0, s_ * 60.0, 116.0])
if NOSE:                                                      # a carrot: tapered, three grooves, round tip
    L, R0 = 24.0, 6.0
    zs = np.linspace(-5, L, 60); rs = np.where(zs < 0, R0, R0 * np.clip(1 - zs / L, 0, 1) ** 0.75)
    rs = np.maximum(rs - sum(0.55 * np.exp(-((zs - g) / 0.8) ** 2) for g in (4.5, 9.5, 14.5)), 0.9)
    prof = [(0.0, -5.0)] + [(float(r), float(z)) for r, z in zip(rs, zs)] + [(0.0, L + 0.6)]
    car = mf.Manifold.revolve(mf.CrossSection([prof]), 64)
    la, lo_ = np.radians(nlat), np.radians(nlon)
    dn = np.array([np.cos(la) * np.cos(lo_), np.cos(la) * np.sin(lo_), np.sin(la)])
    rn = float(superellipsoid_r(dn[None, None], HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + WALL)[0, 0])
    base_pt = C + rn * dn
    whole = whole + car.rotate([0, 102, 0]).translate(base_pt.tolist())
    print('carrot at', base_pt.round(1))
T(whole).export(f'{OUT}/head_outer.stl')
sk = whole - M(f'{SP}/skin/ko/head_out_03.stl') - M(f'{SP}/skin/ko/head_slots.stl') - M(f'{SP}/skin/ko/head_cuts.stl')
skin = T(sk); skin.export(f'{OUT}/head_skin.stl')
print('skin', round(sk.volume() / 1000, 1), 'cm3; bounds', skin.bounds.round(1).tolist(), 'com', skin.center_mass.round(1), 'watertight', skin.is_watertight, 'parts', len(skin.split(only_watertight=False)))
