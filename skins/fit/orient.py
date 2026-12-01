"""Pick a print orientation per part: of the 6 axis-aligned ones, the one with the least overhang area
(faces facing down more than 45 deg from vertical, not on the bed) among those with a real bed contact."""
import sys, json, numpy as np, trimesh
from scipy.spatial.transform import Rotation as Rot
ROTS = {'tal cual': [0, 0, 0], 'boca abajo': [180, 0, 0], 'de lado (+Y abajo)': [-90, 0, 0], 'de lado (-Y abajo)': [90, 0, 0],
        'frente abajo': [0, 90, 0], 'espalda abajo': [0, -90, 0]}
def score(t):
    zmin = t.bounds[0, 2]; n = t.face_normals; a = t.area_faces; zc = t.triangles_center[:, 2]
    bed = (n[:, 2] < -0.985) & (zc < zmin + 0.25)
    over = (n[:, 2] < -0.7071) & ~bed
    return a[over].sum(), a[bed].sum()
out = {}
for src, dst in zip(sys.argv[1::2], sys.argv[2::2]):
    t0 = trimesh.load(src); best = None
    for name, e in ROTS.items():
        t = t0.copy(); M = np.eye(4); M[:3, :3] = Rot.from_euler('xyz', e, degrees=True).as_matrix(); t.apply_transform(M)
        ov, bed = score(t)
        key = ov + (1e6 if bed < 40 else 0)
        if best is None or key < best[0]: best = (key, name, t, ov, bed)
    _, name, t, ov, bed = best
    t.apply_translation([-t.bounds[:, 0].mean(), -t.bounds[:, 1].mean(), -t.bounds[0, 2]])
    t.export(dst)
    tot = t.area
    out[dst.split('/')[-1]] = dict(orient=name, overhang_cm2=round(ov / 100, 1), overhang_pct=round(100 * ov / tot, 1), bed_cm2=round(bed / 100, 1), size=np.ptp(t.bounds, 0).round(1).tolist())
    print(dst.split('/')[-1], out[dst.split('/')[-1]])
json.dump(out, open('orient_report.json', 'a')); open('orient_report.json', 'a').write('\n')
