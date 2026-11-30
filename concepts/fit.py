"""Body concepts: rounded shells (superellipsoids) sized to hold the bought parts.

Each shell is |x/a|^e + |y/b|^e, combined with |z/c|^n (c differs above and below the centre, for an egg).
fit() finds the smallest shell whose inside, a wall in, holds every part box.
"""
import itertools

import numpy as np

WALL = 2.5


class Shell:
    def __init__(self, cx, cz, a, b, ctop, cbot, e=2.5, n=2.5, floor=None):
        self.cx, self.cz, self.a, self.b, self.ctop, self.cbot, self.e, self.n = cx, cz, a, b, ctop, cbot, e, n
        self.floor = floor   # flat bottom at this z (outside), or None

    def f(self, x, y, z, grow=0.0):
        """<1 inside the shell grown by `grow` (negative: the inside surface)."""
        a, b = self.a + grow, self.b + grow
        c = np.where(z >= self.cz, self.ctop, self.cbot) + grow
        r = (np.abs((x - self.cx) / a) ** self.e + np.abs(y / b) ** self.e) ** (self.n / self.e)
        return r + np.abs((z - self.cz) / c) ** self.n

    def holds(self, boxes, step=2.0):
        """Worst value of the inside function over all box surfaces (<=1 means everything fits)."""
        worst = 0.0
        for (x0, x1, y0, y1, z0, z1) in boxes:
            pts = box_points(x0, x1, y0, y1, z0, z1, step)
            v = self.f(*pts.T, grow=-WALL)
            if self.floor is not None:
                v = np.where(pts[:, 2] < self.floor + WALL, 9.0, v)
            worst = max(worst, float(v.max()))
        return worst

    def size(self):
        z0 = self.cz - self.cbot if self.floor is None else max(self.floor, self.cz - self.cbot)
        return 2 * self.a, 2 * self.b, z0, self.cz + self.ctop

    def mesh(self, nu=96, nv=64):
        """Vertices and faces of the outside surface (flat bottom clipped at the floor)."""
        u = np.linspace(-np.pi, np.pi, nu, endpoint=False)
        v = np.linspace(-np.pi / 2, np.pi / 2, nv)
        U, V = np.meshgrid(u, v)
        sp = lambda t, p: np.sign(t) * np.abs(t) ** p
        cz = np.where(V >= 0, self.ctop, self.cbot)
        X = self.cx + self.a * sp(np.cos(V), 2 / self.n) * sp(np.cos(U), 2 / self.e)
        Y = self.b * sp(np.cos(V), 2 / self.n) * sp(np.sin(U), 2 / self.e)
        Z = self.cz + cz * sp(np.sin(V), 2 / self.n)
        if self.floor is not None:
            Z = np.maximum(Z, self.floor)
        verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
        faces = []
        for i in range(nv - 1):
            for j in range(nu):
                a, b = i * nu + j, i * nu + (j + 1) % nu
                c, d = a + nu, b + nu
                faces += [(a, c, b), (b, c, d)]
        return verts, np.array(faces)


def box_points(x0, x1, y0, y1, z0, z1, step):
    xs, ys, zs = (np.linspace(lo, hi, max(2, int((hi - lo) / step) + 1)) for lo, hi in ((x0, x1), (y0, y1), (z0, z1)))
    pts = []
    for X, Y, Z in ((xs, ys, [z0, z1]), (xs, [y0, y1], zs), ([x0, x1], ys, zs)):
        pts.append(np.array(list(itertools.product(X, Y, Z))))
    return np.vstack(pts)


def fit(boxes, dims, floor, e=2.5, n=2.5, cx=0.0, cz=40.0, slide=12.0):
    """Smallest shell of the given proportions that holds the boxes.

    dims: (a, b, ctop, cbot), a starting shape; it is scaled as one, and its centre slid by up to
    `slide` mm in x and z, to find the smallest scale that still holds everything.
    """
    best = None
    for dx in np.arange(-slide, slide + 1e-9, 2.0):
        for dz in np.arange(-slide, slide + 1e-9, 2.0):
            mk = lambda k: Shell(cx + dx, cz + dz, *(k * d for d in dims), e, n, floor)
            if mk(3.0).holds(boxes, 3.0) > 1.0:
                continue
            lo, hi = 0.3, 3.0
            if best is not None and mk(best[0]).holds(boxes, 3.0) > 1.0:
                continue
            for _ in range(30):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if mk(mid).holds(boxes, 3.0) <= 1.0 else (mid, hi)
            if best is None or hi < best[0]:
                best = (hi, mk(hi))
    return best[1]
