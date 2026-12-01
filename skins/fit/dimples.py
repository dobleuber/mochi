"""Cut the detent dimples into finished skin pieces, in place. Usage: dimples.py detents.json piece.stl ..."""
import sys, json, numpy as np, trimesh, manifold3d as mf
D = json.load(open(sys.argv[1]))
def M(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def T(m): g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=False)
for f in sys.argv[2:]:
    t = trimesh.load(f); m = M(t); hit = []
    for c in D['head'] + D['dome']:
        s = mf.Manifold.sphere(D['r'], 48).translate(c)
        v = (m ^ s).volume()
        if v > 0.01: m = m - s; hit.append([round(x) for x in c])
    out = T(m); out.export(f)
    print(f.split('/')[-1], 'dimples', len(hit), hit, 'watertight', out.is_watertight)
