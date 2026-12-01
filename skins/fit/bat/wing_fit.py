import sys, numpy as np, trimesh
SP = sys.argv[1]
w = trimesh.load(f'{SP}/bat/wing_raw.stl')
wl = w.simplify_quadric_decimation(face_count=20000)
def ld(p, n=40000):
    t = trimesh.load(p); return t if len(t.faces) <= n else t.simplify_quadric_decimation(face_count=n)
obs = {'tires': ld(f'{SP}/bat/tires.stl'), 'neck': ld(f'{SP}/skin/ko/neck.stl'), 'cover': ld(f'{SP}/bat/body_skin.stl'), 'base': ld(f'{SP}/skin/ko/base_out.stl')}
head = ld(f'{SP}/bat/head_outer.stl', 30000)
PIV = np.array([0, 0, 116.0])
def rot_y(t):
    a = np.radians(-t); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
heads = []
for t in range(-8, 36, 3):
    h = head.copy(); M = np.eye(4); M[:3, :3] = rot_y(t); M[:3, 3] = PIV - rot_y(t) @ PIV; h.apply_transform(M); heads.append(h)
def place(mesh, s, stretch, alpha, xc, zb, y_in, side=-1):
    """Right wing (side=-1): Meshy X -> robot x (root forward), Meshy -Y face (ribs) outward, Meshy Z up.
    Leaned by alpha (top towards the body); bottom inner edge at (zb, y_in)."""
    v = mesh.vertices.copy()
    X, Y, Z = v[:, 0], v[:, 1], v[:, 2]
    X = (X - (X.max() + X.min()) / 2) * s * stretch + xc
    th = (Y.max() - Y) * s                      # 0 on the flat back (inner) face, grows outward
    hz = (Z - Z.min()) * s                      # slant height from the bottom
    a = np.radians(alpha)
    y = -(y_in + th * np.cos(a)) + hz * np.sin(a)   # side -1: inner face at y = -y_in at the bottom, leaning in
    z = zb + hz * np.cos(a) - th * np.sin(a) * 0
    P = np.c_[X, y, z]
    if side > 0: P[:, 1] *= -1
    t = trimesh.Trimesh(P, mesh.faces, process=False)
    if side > 0: t.invert()
    return t
def report(t):
    pts = t.vertices
    out = {}
    for k, o in list(obs.items()) + [('head', None)]:
        if k == 'head':
            dmin = 1e9; inside = 0
            for h in heads:
                _, dd, _ = trimesh.proximity.closest_point(h, pts[::3]); dmin = min(dmin, dd.min()); inside += h.contains(pts[::7]).sum()
            out[k] = (round(dmin, 1), int(inside))
        else:
            _, dd, _ = trimesh.proximity.closest_point(o, pts[::3]); out[k] = (round(dd.min(), 1), int(o.contains(pts[::7]).sum()))
    return out
if __name__ == '__main__':
    for cfg in [dict(s=26, stretch=1.3, alpha=20, xc=-4, zb=42.5, y_in=41.0), dict(s=26, stretch=1.3, alpha=28, xc=-4, zb=42.5, y_in=41.0), dict(s=24, stretch=1.35, alpha=24, xc=-4, zb=42.5, y_in=41.0)]:
        t = place(wl, **cfg); print(cfg, t.bounds.round(1).tolist(), report(t))
