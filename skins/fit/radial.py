"""Radial transfer of a Meshy model's relief onto the CAD core shape.

The Meshy mesh is read as a radius per direction from its centre, r(d). Its large-scale shape is
taken out (a wide blur of r on the sphere), leaving the relief r / blur(r): the visor rim, pods,
panel lines, antenna. That relief is then laid on the CAD core grown by the skin's wall, so the skin
follows our head (or base) and keeps Meshy's details.
"""
import numpy as np, trimesh
from scipy.ndimage import gaussian_filter

def sphere_grid(nu=1440, nv=720):
    u = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    v = np.linspace(-np.pi / 2, np.pi / 2, nv + 2)[1:-1]
    U, V = np.meshgrid(u, v)                    # (nv, nu)
    d = np.stack([np.cos(V) * np.cos(U), np.cos(V) * np.sin(U), np.sin(V)], -1)
    return U, V, d

def grid_mesh(P, south, north):
    """Closed mesh from a (nv, nu, 3) lat-long grid of points plus the two poles."""
    nv, nu, _ = P.shape
    verts = np.vstack([P.reshape(-1, 3), south, north])
    idx = np.arange(nv * nu).reshape(nv, nu)
    a, b = idx[:-1], np.roll(idx[:-1], -1, 1)
    c, d = idx[1:], np.roll(idx[1:], -1, 1)
    f = np.vstack([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, c], -1).reshape(-1, 3)])
    s, n = nv * nu, nv * nu + 1
    r0, r1 = idx[0], np.roll(idx[0], -1)
    t0, t1 = idx[-1], np.roll(idx[-1], -1)
    f = np.vstack([f, np.stack([np.full(nu, s), r1, r0], -1), np.stack([np.full(nu, n), t0, t1], -1)])
    m = trimesh.Trimesh(verts, f, process=False)
    if m.volume < 0: m.invert()
    return m

def radius(mesh, centre, d):
    """Farthest hit along each direction from centre (NaN where nothing is hit)."""
    o = np.repeat(np.asarray(centre, float)[None], len(d), 0)
    loc, ri, _ = mesh.ray.intersects_location(o, d, multiple_hits=True)
    r = np.full(len(d), np.nan)
    dist = np.linalg.norm(loc - o[ri], axis=1)
    np.fmax.at(r, ri, dist)
    return r

def blur_sphere(R, sigma_deg, V):
    """Blur a lat-long field: rows by sigma in degrees, longitude wrapped and widened towards the poles."""
    nv, nu = R.shape
    dv = 180.0 / (nv + 1); du = 360.0 / nu
    out = gaussian_filter(R, sigma=(sigma_deg / dv, 0), mode='nearest')
    res = np.empty_like(out)
    for i in range(nv):
        s = sigma_deg / du / max(np.cos(V[i, 0]), 0.08)
        res[i] = gaussian_filter(out[i], sigma=min(s, nu / 4), mode='wrap')
    return res

def superellipsoid_r(d, a, b, ctop, cbot, E, grow=0.0):
    a, b, ctop, cbot = a + grow, b + grow, ctop + grow, cbot + grow
    c = np.where(d[..., 2] >= 0, ctop, cbot)
    F = np.abs(d[..., 0] / a) ** E + np.abs(d[..., 1] / b) ** E + np.abs(d[..., 2] / c) ** E
    return F ** (-1.0 / E)

def robust_base(r, V, sigma=22, iters=3, cap=1.03):
    """Large-scale shape of r, ignoring bumps (antenna, pods, rims) by clipping them before each blur."""
    base = blur_sphere(r, sigma, V)
    for _ in range(iters):
        base = blur_sphere(np.minimum(r, base * cap), sigma, V)
    return base

def warp_front(rel, sx, dlat, lon_r=85, lat_c=-5, lat_r=50):
    """Stretch the front of a lat-long field: longitudes by sx, latitudes shifted by dlat, fading out
    towards an ellipse round the face so the sides and back stay as they are."""
    nv, nu = rel.shape
    lon = (np.arange(nu) * 360 / nu + 180) % 360 - 180
    lat = np.linspace(-90, 90, nv + 2)[1:-1]
    L, A = np.meshgrid(lon, lat)
    e = (L / lon_r) ** 2 + ((A - lat_c) / lat_r) ** 2
    w = np.clip((1 - e) / 0.4, 0, 1); w = w * w * (3 - 2 * w)
    Ls = L / (1 + (sx - 1) * w); As = A - dlat * w
    from scipy.ndimage import map_coordinates
    ci = (As + 90) / 180 * (nv + 1) - 1
    cj = (Ls % 360) / 360 * nu
    pad = np.concatenate([rel, rel[:, :1]], 1)
    return map_coordinates(pad, [ci, cj], order=1, mode='nearest')
