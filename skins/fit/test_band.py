"""Cut a skin test band for the head fit rings (src/coupons.py):
    test_band.py PIECE.stl FITTED.glb Z0 Z1 OUT.stl [DETENTS.json]
PIECE.stl is a finished, print-oriented skin piece; FITTED.glb is that skin joined in the robot frame
(skins/fitted/<name>/skin.glb). The piece is put back in the robot frame (the axis rotation that matches one
of the GLB's head pieces, then ICP), cut to Z0..Z1 and laid on Z0, centred.
The mask band must reach below the eye windows (z 94.5): a band inside them falls apart into three bits
(astronaut: mask and hood 88..112, the height of the fit rings). DETENTS.json (src/coupons.py detents_json)
cuts dimples for other detents, as dimples.py does, before the band is laid flat."""
import sys, itertools, numpy as np, trimesh, manifold3d as mf
from scipy.spatial.transform import Rotation as Rot
from scipy.spatial import cKDTree
src, glb, z0, z1, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
det = sys.argv[6] if len(sys.argv) > 6 else None
g = trimesh.util.concatenate(list(trimesh.load(glb).geometry.values()))
v = g.vertices * 1000; g = trimesh.Trimesh(np.c_[v[:, 0], -v[:, 2], v[:, 1]], g.faces, process=False)  # glTF y-up, m
heads = [c for c in g.split(only_watertight=False) if c.centroid[2] > 75 and len(c.faces) > 200]
m = trimesh.load(src); best = None
for comp in heads:
    tree = cKDTree(comp.vertices)
    for e in itertools.product([0, 90, 180, 270], [0, 90, 180, 270], [0, 90]):
        M = np.eye(4); M[:3, :3] = Rot.from_euler('xyz', e, degrees=True).as_matrix()
        t = m.copy().apply_transform(M)
        if np.abs(t.extents - comp.extents).max() > 3: continue
        t.apply_translation(comp.bounds.mean(0) - t.bounds.mean(0))
        d = tree.query(t.vertices[::50])[0].mean()
        if best is None or d < best[0]: best = (d, t)
t = best[1]
mat, _, _ = trimesh.registration.icp(t.vertices[::20], g, max_iterations=30, reflection=False, scale=False)
t.apply_transform(mat)
M = mf.Manifold(mf.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
band = M ^ mf.Manifold.cube([300, 300, z1 - z0]).translate([-150, -150, z0])
if det:
    import json
    D = json.load(open(det))
    for c in D['head']:
        band = band - mf.Manifold.sphere(D['r'], 64).translate(c)
o = band.to_mesh()
b = trimesh.Trimesh(o.vert_properties[:, :3], o.tri_verts)
b.apply_translation([-b.bounds[:, 0].mean(), -b.bounds[:, 1].mean(), -b.bounds[0, 2]])
b.export(out)
print(out.split('/')[-1], 'parts', b.body_count, 'watertight', b.is_watertight, 'size', np.ptp(b.bounds, 0).round(1).tolist(), 'vol %.1f cm3' % (b.volume / 1000))
