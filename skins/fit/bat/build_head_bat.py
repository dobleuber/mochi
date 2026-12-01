"""Bat head skin: radial relief for the face, the Meshy ears themselves (deformed onto our head) on top."""
import sys, json, numpy as np, trimesh, manifold3d as mf
SP = sys.argv[1]; sys.path.insert(0, f'{SP}/skin')
from radial import *
from scipy.ndimage import map_coordinates, binary_dilation, gaussian_filter
HEAD = dict(cx=0.0, cz=118.0, a=41.04, b=58.63, ctop=46.91, cbot=46.91); E = 2.5
WALL, GAP, LOW_Z, LOW_MAX = 1.6, 0.3, 100.0, 5.0
EYE_MESHY, EYE_OURS = (32.0, -6.0), (27.6, -8.4)

raw = trimesh.load(f'{SP}/bat/head_raw.stl')
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)
raw.apply_transform(np.r_[np.c_[R, np.zeros(3)], [[0, 0, 0, 1]]])
v = raw.vertices; lo, hi = raw.bounds
top = v[np.abs(v[:, 1]) < 0.08][:, 2].max()                 # head top between the ears
c0 = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + top) / 2])
U, V, d = sphere_grid()
lat = np.degrees(V); lon = (np.degrees(U) + 180) % 360 - 180
r = radius(raw, c0, d.reshape(-1, 3)).reshape(U.shape)
r = np.where(np.isnan(r), np.nanmedian(r), r)
# large-scale shape: a superellipsoid fitted away from the ears and face, then a blur that skips the features
from scipy.optimize import least_squares
ear0 = (np.abs(np.abs(lon) - 97) < 40) & (lat > 5); face0 = (np.abs(lon) < 60) & (lat > -35) & (lat < 55)
ok = ~ear0 & ~face0 & (lat > -60); sub = np.zeros_like(ok); sub[::6, ::6] = True; ok &= sub
D, rr = d[ok], r[ok]
def res(p):
    c = np.where(D[:, 2] >= 0, p[2], p[3]); F = sum(np.abs(D[:, i] / (p[i] if i < 2 else 1)) ** p[4] for i in range(2)) + np.abs(D[:, 2] / c) ** p[4]
    return F ** (-1 / p[4]) - rr
p = least_squares(res, [0.7, 0.9, 0.6, 0.6, 2.5], bounds=([.2] * 4 + [1.5], [2] * 4 + [6])).x
fitr = superellipsoid_r(d, *p); q = r / fitr
rel2 = q / robust_base(q, V)
ear = (np.abs(np.abs(lon) - 97) < 42) & (lat > 0) & (rel2 > 1.08)
face = (((lon / 62) ** 2 + ((lat - 8) / 50) ** 2) < 1) & (np.abs(rel2 - 1) > 0.06)
m = binary_dilation(ear | face, iterations=24)
base = blur_sphere(q, 15, V)
for _ in range(12): base = blur_sphere(np.where(m, base, q), 12, V)
base = blur_sphere(np.where(m, base, q), 6, V)
rel = q / base
B = fitr * base                                               # Meshy's smooth head radius
earm = binary_dilation(ear, iterations=16)                    # ears + ~4 deg
ear_w = np.clip(gaussian_filter(earm.astype(float), 6), 0, 1)
rel_face = rel * (1 - ear_w) + ear_w                           # ears taken out of the radial skin
# move the eyes onto our windows
rel_face = warp_front(rel_face, sx=EYE_OURS[0] / EYE_MESHY[0], dlat=EYE_OURS[1] - EYE_MESHY[1])
win = (np.abs(lon) < 14) & (lat > 24) & (lat < 55)
ring_lat = (lat[win] * np.abs(rel_face[win] - 1)).sum() / np.abs(rel_face[win] - 1).sum()
cam = np.array([44.0, 0, 136.0]) - [HEAD['cx'], 0, HEAD['cz']]
cam_lat = np.degrees(np.arctan2(cam[2], np.hypot(cam[0], cam[1])))
nv, nu = rel.shape
moved = map_coordinates(np.concatenate([rel_face, rel_face[:, :1]], 1), [(lat + ring_lat - cam_lat + 90) / 180 * (nv + 1) - 1, (lon % 360) / 360 * nu], order=1, mode='nearest')
fade = lambda dd: np.clip((13 - dd) / 3, 0, 1)
do, dn = np.hypot(lon, lat - ring_lat), np.hypot(lon, lat - cam_lat)
rel_face = rel_face * (1 - fade(do)) + fade(do)
rel_face = rel_face * (1 - fade(dn)) + moved * fade(dn)
print('fit', p.round(3), 'forehead ring moved from lat %.1f to %.1f' % (ring_lat, cam_lat))
C = np.array([HEAD['cx'], 0, HEAD['cz']])
rc_out = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + WALL)
rc_min = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, GAP + 1.0)
rc_low = superellipsoid_r(d, HEAD['a'], HEAD['b'], HEAD['ctop'], HEAD['cbot'], E, LOW_MAX)
ro = np.maximum(rc_out * rel_face, rc_min)
z = C[2] + ro * d[..., 2]
ro = np.where(z < LOW_Z, np.minimum(ro, rc_low), ro)
outer = grid_mesh(C + ro[..., None] * d, C + [0, 0, -rc_out.min()], C + [0, 0, ro[-1].mean()])

# the ears: Meshy's own mesh, each vertex scaled along its direction by our radius / Meshy's smooth radius
pts = raw.vertices - c0; rad = np.linalg.norm(pts, axis=1); dirs = pts / rad[:, None]
la = np.degrees(np.arcsin(np.clip(dirs[:, 2], -1, 1))); lo_ = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0])) % 360
ci = (la + 90) / 180 * (nv + 1) - 1; cj = lo_ / 360 * nu
k = (rc_out / B); kp = np.concatenate([k, k[:, :1]], 1)
kv = map_coordinates(kp, [ci, cj], order=1, mode='nearest')
ears = trimesh.Trimesh(C + dirs * (rad * kv)[:, None], raw.faces, process=False)
zone_r = np.where(binary_dilation(ear, iterations=8), rc_out * 4, rc_out * 0.7)
zone = grid_mesh(C + zone_r[..., None] * d, C + [0, 0, -rc_out.min() * .7], C + [0, 0, zone_r[-1].mean()])
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
E_ = M(ears) ^ M(zone)
print('ears', round(E_.volume() / 1000, 1), 'cm3', T(E_).bounds.round(1).tolist())
whole = M(outer) + E_
# round caps over the tilt screws (the astronaut's ear pods do this): a flat dome on each side, 9.5 mm
# radius, out to |y| 66, so the screw-head cut (to |y| 64) stays a closed pocket under 2 mm of cap
for s_ in (1, -1):
    cap = mf.Manifold.sphere(1.0, 96).scale([9.5, 6.0, 9.5]).translate([0, s_ * 60.0, 116.0])
    whole = whole + cap
T(whole).export(f'{SP}/bat/head_outer.stl')
sk = whole - M(f'{SP}/skin/ko/head_out_03.stl') - M(f'{SP}/skin/ko/head_slots.stl') - M(f'{SP}/skin/ko/head_cuts.stl')
skin = T(sk); skin.export(f'{SP}/bat/head_skin.stl')
vol = sk.volume() / 1000
print('skin', round(vol, 1), 'cm3; bounds', skin.bounds.round(1).tolist(), 'com', skin.center_mass.round(1), 'watertight', skin.is_watertight, 'parts', len(skin.split(only_watertight=False)))
