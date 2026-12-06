"""Split a fitted skin into printable pieces and check them.
Usage: split_gen.py SP WORK NAME MODE   (MODE cap: cap lifts up, mask forward, nape back; two: mask/hood at x=-3)"""
import sys, json, numpy as np, trimesh, manifold3d as mf
SP, W, NAME, MODE = sys.argv[1:5]
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
def est(t):
    V, A = t.volume / 1000, t.area / 100
    shell = min(V, A * 0.08); return 1.24 * (shell + 0.15 * max(V - shell, 0)), 1.24 * V
Z_CAP, RISE, X_SEAM = 121.0, 0.6, -3.0
xs = np.linspace(-80, 80, 161); zs = Z_CAP + RISE * np.maximum(xs, 0)
cap_zone = mf.Manifold.extrude(mf.CrossSection([[(x, z) for x, z in zip(xs, zs)] + [(80, 400), (-80, 400)]]), 300).translate([0, 0, -150]).rotate([90, 0, 0])
front = mf.Manifold.cube([400, 400, 400]).translate([X_SEAM, -200, -50])
back = mf.Manifold.cube([400, 400, 400]).translate([X_SEAM - 400, -200, -50])
H = M(f'{W}/head_skin.stl'); B = M(f'{W}/body_skin.stl')
import os
if os.environ.get('EARS'):     # "ymin,zmin,xmin,xmax": side ears that hang below the cap seam go whole with the cap
    ymin, zmin, xmin, xmax = map(float, os.environ['EARS'].split(','))
    # only the relief outside the shell (core + 2.3 mm), and outside the shell's widest section carried straight
    # down, so the cap still lifts straight up off the mask
    sh = M(f'{SP}/skin/ko/head_out_23.stl'); zw = 118.0
    shadow = mf.Manifold.extrude(sh.slice(zw), zw - zmin + 2).translate([0, 0, zmin - 2])
    ears = mf.Manifold.cube([xmax - xmin, 400, 400]).translate([xmin, -200, zmin])
    ears = ears - mf.Manifold.cube([400, 2 * ymin, 400]).translate([-200, -ymin, 0])
    cap_zone = cap_zone + (ears - sh - shadow)
P = {}; way = {}
if MODE == 'cap':
    P['gorro'] = H ^ cap_zone; way['gorro'] = (0, 0, 1)
    P['mascara'] = (H - cap_zone) ^ front; P['nuca'] = (H - cap_zone) ^ back
else:
    P['mascara'] = H ^ front; P['capucha'] = H ^ back; way['capucha'] = (-1, 0, 0)
way['mascara'] = (1, 0, 0); way.setdefault('nuca', (-1, 0, 0))
P['pecho'] = B ^ mf.Manifold.cube([400, 400, 400]).translate([0, -200, -50]); way['pecho'] = (1, 0, 0)
P['espalda'] = B ^ mf.Manifold.cube([400, 400, 400]).translate([-400, -200, -50]); way['espalda'] = (-1, 0, 0)
core_h = M(f'{SP}/skin/ko/head_out_03.stl'); core_b = M(f'{SP}/skin/ko/base_out_03.stl') + M(f'{SP}/skin/ko/neck.stl')
rep = {}
for n, m in P.items():
    t = T(m)
    parts = t.split(only_watertight=False); t = trimesh.util.concatenate([c for c in parts if len(c.faces) >= 100])
    t.export(f'{W}/{NAME}_{n}.stl')
    core = core_h if n in ('gorro', 'mascara', 'nuca', 'capucha') else core_b
    lo = M(t.simplify_quadric_decimation(face_count=60000)) if len(t.faces) > 60000 else M(t)
    hits = [s for s in (1, 2, 4, 8, 15, 25, 40) if (lo.translate([s * c for c in way[n]]) ^ core).volume() > 0.5]
    pr, so = est(t)
    rep[n] = dict(g_printed=round(pr, 1), size_mm=np.ptp(t.bounds, 0).round(1).tolist(), parts=len(t.split(only_watertight=False)), watertight=bool(t.is_watertight), slides_off=way[n], slide_hits_mm=hits)
h = trimesh.load(f'{W}/head_skin.stl'); pr, so = est(h); com = h.center_mass
piv = np.array([0, 0, 116.0]); dx, dz = com[0] - piv[0], com[2] - piv[2]
rep['head'] = dict(g_printed=round(pr, 1), com=com.round(1).tolist(), torque_kgcm={t: round(pr / 1000 * abs(dx * np.cos(np.radians(t)) - dz * np.sin(np.radians(t))) / 10, 3) for t in (-8, 0, 35)})
Hl = M(h)  # full resolution: a decimated mesh shifts by more than the 1 mm room
fixed = {'base': M(f'{SP}/skin/ko/base_out.stl'), 'neck': M(f'{SP}/skin/ko/neck.stl'), 'body_skin': B}
rep['tilt_overlap_mm3'] = {t: {k: round((Hl.translate(-piv).rotate([0, -t, 0]).translate(piv) ^ v).volume(), 2) for k, v in fixed.items()} for t in (-8, 0, 12, 24, 35)}
# screw cover: does a ray from the screw head pocket outward along +-y meet the skin?
ray = trimesh.ray.ray_pyembree.RayMeshIntersector(h) if hasattr(trimesh.ray, 'ray_pyembree') else h.ray
rep['screws_covered'] = [bool(len(h.ray.intersects_location([[0, s * 50.0, 116.0]], [[0, s, 0]])[0])) for s in (1, -1)]
print(json.dumps(rep, indent=1)); json.dump(rep, open(f'{W}/{NAME}_report.json', 'w'), indent=1)
