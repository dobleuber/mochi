"""Cut from a head skin what the neck sweeps (seen from the head) over the tilt range, with ~1 mm room."""
import sys, numpy as np, trimesh, manifold3d as mf
SP, F = sys.argv[1], sys.argv[2]
def M(t):
    if isinstance(t, str): t = trimesh.load(t)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
n = trimesh.load(f'{SP}/skin/ko/neck.stl'); c = n.bounds.mean(0)
k = 1 + 1.0 / (np.ptp(n.bounds, 0).min() / 2); n.apply_translation(-c); n.apply_scale(k); n.apply_translation(c)
N = M(n); piv = np.array([0, 0, 116.0]); sw = None
for t in np.arange(-9, 37, 1.5):
    r = N.translate(-piv).rotate([0, t, 0]).translate(piv); sw = r if sw is None else sw + r
h = M(F); before = h.volume(); h = h - sw
t = T(h); parts = t.split(only_watertight=False); t = trimesh.util.concatenate([p for p in parts if len(p.faces) >= 100])
t.export(F); print(F, 'removed mm3', round(before - h.volume(), 1))
