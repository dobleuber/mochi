"""Add the skin-magnet features to the printed skin pieces (imprimir/skin_<theme>/): pads with a magnet pocket under the
head (mask x 15, nape / hood x -32.5, with the cable hole beside it), tabs under the floor (chest x 46.5, back x -41.5), the ears-cap tongues and the
grooves in the mask and nape that their lips slide along.

    python3 skins/fit/screws.py IN_DIR OUT_DIR [THEME ...]     (IN_DIR/OUT_DIR hold skin_<theme>/ folders)

The pieces are printed in their own orientation; print_placement.json has, for each one, the rigid transform to
the robot frame (found by matching it to skins/fitted/<name>/skin.glb, ICP, ~0.5 mm). The features come from
src/parts.py (skin_head_pads, skin_base_tabs, cap_tongues), the same numbers the skeleton's pockets use.
"""
import json, pathlib, sys, tempfile
import numpy as np, trimesh, manifold3d as mf
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import build123d as bd
import params as p
import parts as P

# The dog's cap comes down over the front of the mask, so the mask goes on first and the cap after it: no front
# tongues (they would hit the mask) and no groove in the mask; the rear lips under the nape hold the cap,
# and the cap holds the mask.
CAP_OVER_MASK = {"perro"}

# Themes with no ears cap (a hood instead): no grooves in the mask and hood.
NO_CAP = {"astronauta", "muneco_nieve"}

ROLE = {"mascara": "mask", "nuca": "nape", "capucha": "nape", "gorro": "cap", "orejas": "cap",
        "pecho": "chest", "espalda": "back"}


def to_mf(m):
    return mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def from_mf(m):
    o = m.to_mesh()
    return trimesh.Trimesh(o.vert_properties[:, :3], o.tri_verts)


def cad(part):
    if part is None or not part.solids():
        return mf.Manifold()
    f = tempfile.mktemp(suffix=".stl")
    bd.export_stl(part, f, tolerance=0.02, angular_tolerance=0.1)
    return to_mf(trimesh.load(f))


def rigid(M):
    M = np.array(M)
    u, _, vt = np.linalg.svd(M[:3, :3])
    M[:3, :3] = u @ vt
    return M


def seam_z(piece, x):
    """The cap's lower edge across a tongue at x, on the sides (robot frame): the highest of its lowest points,
    so the tongue's joining block stays above the mask / nape everywhere along the tongue's width."""
    v = piece.vertices
    zs = []
    for xx in np.linspace(x - p.CAP_TONGUE_W / 2, x + p.CAP_TONGUE_W / 2, 9):
        sel = (np.abs(v[:, 0] - xx) < 0.75) & (np.abs(v[:, 1]) > 30)
        zs.append(v[sel][:, 2].min())
    return float(max(zs))


def clip_rib(rib, piece):
    """Keep a rib only under the piece: the piece moved 0.6 mm in towards the head, on each side, covers it."""
    out = mf.Manifold()
    m = to_mf(piece)
    for s in (1, -1):
        half = mf.Manifold.cube([400, 200, 400]).translate([-200, 0 if s > 0 else -200, -100])
        out = out + ((rib ^ half) ^ m.translate([0, -s * 0.6, 0]))
    return out


def features(role, piece, theme=""):
    if role == "mask":
        add, cut = P.skin_head_pads(p.SKIN_MAGNETS_HEAD[0][0])
        if theme in CAP_OVER_MASK or theme in NO_CAP:
            return add, cut, None
        return add, cut + P.cap_lip_groove(-3.5, 30.0), P.cap_rib(-3.5, 30.0)
    if role == "nape":
        add, cut = P.skin_head_pads(p.SKIN_MAGNETS_HEAD[1][0])
        cut += P.head_cable_hole(0.5)
        if theme in NO_CAP:
            return add, cut, None
        return add, cut + P.cap_lip_groove(-2.5, -30.0), P.cap_rib(-2.5, -30.0)
    if role == "chest":
        return (*P.skin_base_tabs(p.SKIN_MAGNETS_BASE[0][0]), None)
    if role == "back":
        return (*P.skin_base_tabs(p.SKIN_MAGNETS_BASE[1][0]), None)
    if role == "cap":
        use = [not (theme in CAP_OVER_MASK and x > 0) for x, _ in p.CAP_TONGUES]
        return P.cap_tongues([seam_z(piece, x) for x, _ in p.CAP_TONGUES], use), None, None
    return None, None, None


def build(role, robot, theme):
    """The piece (robot frame, trimesh) with its magnet features, as a manifold."""
    add, cut, rib = features(role, robot, theme)
    out = to_mf(robot) + cad(add)
    if rib is not None:
        out = out + clip_rib(cad(rib), robot)
    if cut is not None:
        out = out - cad(cut)
    if role in ("mask", "nape", "cap"):         # the skins' microphone hole, made longer down to the capsule's axis
        out = out - cad(P.ycyl(p.MIC_X, 40, 80, p.MIC_CAP_Z, 10))
    return out


def main():
    src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    only = set(sys.argv[3:])
    place = json.load(open(pathlib.Path(__file__).with_name("print_placement.json")))
    for key, M in sorted(place.items()):
        theme, name = key.split("/")
        if only and theme not in only:
            continue
        role = ROLE.get(name)
        f = src / f"skin_{theme}" / f"{theme}_{name}.stl"
        M = rigid(M)
        m = trimesh.load(f)
        robot = m.copy()
        robot.apply_transform(M)
        res = from_mf(build(role, robot, theme))
        res.apply_transform(np.linalg.inv(M))
        (dst / f"skin_{theme}").mkdir(parents=True, exist_ok=True)
        res.export(dst / f"skin_{theme}" / f"{theme}_{name}.stl")
        print(key, role, "watertight", res.is_watertight, "bodies", res.body_count,
              "volume %.1f -> %.1f cm3" % (m.volume / 1000, res.volume / 1000), flush=True)


if __name__ == "__main__":
    main()
