"""Bat pieces. The head has three: the ears straddle the axis, so a front/back seam would cut them.
A cap with both ears lifts straight up (its seam stays above the head's widest line, z 118); below it the
mask slides forward and the nape back, as in the astronaut. The seam rises at the front to pass above
the camera ring."""
import sys, json, numpy as np, trimesh, manifold3d as mf
SP, OUT = sys.argv[1], sys.argv[2]
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
def est(t):
    V, A = t.volume / 1000, t.area / 100
    shell = min(V, A * 0.08); return 1.24 * (shell + 0.15 * max(V - shell, 0)), 1.24 * V
Z_CAP, RISE, X_SEAM = 121.0, 0.6, -3.0
xs = np.linspace(-80, 80, 161)
zs = Z_CAP + RISE * np.maximum(xs, 0)
poly = [(x, z) for x, z in zip(xs, zs)] + [(80, 400), (-80, 400)]
cap_zone = mf.Manifold.extrude(mf.CrossSection([poly]), 300).translate([0, 0, -150]).rotate([90, 0, 0])
# extrude goes along +z of the (x, z) plane; rotate so that plane is robot x-z and depth runs along y
pieces = {}
H = M(f'{SP}/bat/head_skin.stl')
probe = T(cap_zone); print('cap zone bounds', probe.bounds.round(0).tolist())
front = mf.Manifold.cube([400, 400, 400]).translate([X_SEAM, -200, -50])
back = mf.Manifold.cube([400, 400, 400]).translate([X_SEAM - 400, -200, -50])
pieces['orejas'] = H ^ cap_zone
pieces['mascara'] = (H - cap_zone) ^ front
pieces['nuca'] = (H - cap_zone) ^ back
B = M(f'{SP}/bat/body_skin.stl')
pieces['pecho'] = B ^ mf.Manifold.cube([400, 400, 400]).translate([0, -200, -50])
pieces['espalda'] = B ^ mf.Manifold.cube([400, 400, 400]).translate([-400, -200, -50])
rep = {}
for n, m in pieces.items():
    t = T(m)
    if len(t.faces) > 600000: t = t.simplify_quadric_decimation(face_count=600000)
    parts = t.split(only_watertight=False); t = trimesh.util.concatenate([c for c in parts if len(c.faces) >= 100])
    t.export(f'{OUT}/murcielago_{n}.stl')
    pr, so = est(t)
    rep[n] = dict(g_printed=round(pr, 1), g_solid=round(so, 1), size_mm=np.ptp(t.bounds, 0).round(1).tolist(), parts=len(t.split(only_watertight=False)), watertight=bool(t.is_watertight))
for s in ('izq', 'der'):
    t = trimesh.load(f'{SP}/bat/wing_{s}.stl'); t.export(f'{OUT}/murcielago_ala_{s}.stl')
    pr, so = est(t); rep['ala_' + s] = dict(g_printed=round(pr, 1), g_solid=round(so, 1), size_mm=np.ptp(t.bounds, 0).round(1).tolist())
h = trimesh.load(f'{SP}/bat/head_skin.stl'); pr, so = est(h); com = h.center_mass
piv = np.array([0, 0, 116.0]); dx, dz = com[0] - piv[0], com[2] - piv[2]
torque = lambda t: pr / 1000 * abs(dx * np.cos(np.radians(t)) - dz * np.sin(np.radians(t))) / 10
rep['head'] = dict(g_printed=round(pr, 1), com=com.round(1).tolist(), torque_kgcm={t: round(torque(t), 3) for t in (-8, 0, 35)})
print(json.dumps(rep, indent=1)); json.dump(rep, open(f'{OUT}/murcielago_report.json', 'w'), indent=1)
