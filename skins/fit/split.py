import sys, numpy as np, trimesh, manifold3d as mf, json
SP, OUT = sys.argv[1], sys.argv[2]
def M(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
def est(m):
    """Printed mass with 2 perimeters (~0.8 mm per surface) and 15 % infill inside thick parts."""
    V, A = m.volume / 1000, m.area / 100            # cm3, cm2
    shell = min(V, A * 0.08)
    return 1.24 * (shell + 0.15 * max(V - shell, 0)), 1.24 * V
piv = np.array([0, 0, 116.0]); rep = {}
# Seam x per skin: the head seam sits 3 mm behind the axis so Meshy's antenna (x -1..11) stays whole on the mask.
SEAM = {'head': -3.0, 'body': 0.0}
for name, f, parts in (('head', 'head_skin', (('mascara', 1), ('capucha', -1))), ('body', 'body_skin', (('pecho', 1), ('espalda', -1)))):
    whole = trimesh.load(f'{SP}/skin/{f}.stl'); W = M(whole)
    for pn, s in parts:
        half = mf.Manifold.cube([400, 400, 400]).translate([SEAM[name] if s > 0 else SEAM[name] - 400, -200, -50])
        t = T(W ^ half)
        if len(t.faces) > 600000: t = t.simplify_quadric_decimation(face_count=600000)
        t = trimesh.util.concatenate([c for c in t.split(only_watertight=False) if len(c.faces) >= 100])   # drop decimation slivers
        t.export(f'{OUT}/astronauta_{pn}.stl')
        printed, solid = est(t)
        rep[pn] = dict(g_printed=round(printed, 1), g_solid=round(solid, 1), size_mm=np.ptp(t.bounds, 0).round(1).tolist(), faces=len(t.faces))
    printed, solid = est(whole); com = whole.center_mass
    rep[name] = dict(g_printed=round(printed, 1), g_solid=round(solid, 1), com=com.round(1).tolist())
h = rep['head']; dx = h['com'][0] - piv[0]; dz = h['com'][2] - piv[2]
rep['head']['torque_kgcm_level'] = round(h['g_printed'] / 1000 * abs(dx) / 10, 3)
print(json.dumps(rep, indent=1)); json.dump(rep, open(f'{OUT}/astronauta_report.json', 'w'), indent=1)
