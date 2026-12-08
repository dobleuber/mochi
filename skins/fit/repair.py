"""Close a finished skin piece for the slicer: `repair.py SRC DST`.
The booleans in full_skirt.py (and the bat's ear cap) leave a few dozen edges shared by four faces and some
zero-area slivers; MeshFix removes them without moving the surface (volume and bounds unchanged)."""
import sys, os, numpy as np, trimesh, pymeshfix
src, dst = sys.argv[1], sys.argv[2]
m = trimesh.load(src)
v0, b0 = m.volume, m.bounds.copy()
mf = pymeshfix.MeshFix(m.vertices, m.faces); mf.repair(joincomp=False, remove_smallest_components=False)
r = trimesh.Trimesh(mf.points, mf.faces)
r.export(dst)
print(os.path.basename(src), 'watertight', r.is_watertight, 'bodies', r.body_count,
      'vol %.2f -> %.2f cm3' % (v0 / 1000, r.volume / 1000), 'bounds shift %.3f mm' % np.abs(r.bounds - b0).max())
