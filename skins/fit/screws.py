"""Add the skin-magnet features to the printed skin pieces (imprimir/skin_<theme>/): pads with a magnet pocket under the
head (mask x 15, nape / hood x -32.5, with the cable hole beside it), tabs under the floor (chest x 46.5, back x -41.5), the ears-cap tongues and the
grooves in the mask and nape that their lips slide along.

    python3 skins/fit/screws.py IN_DIR OUT_DIR [THEME ...]     (IN_DIR/OUT_DIR hold skin_<theme>/ folders)

The pieces in IN_DIR are the first ones, made for the first, smaller robot: they are scaled by p.S about the origin of the robot frame, as
the shells were. The eye holes would then show the skeleton around the displays, which did not grow, so a ring closes them again.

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

EYE_RING_T = 1.6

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
    out = mf.Manifold()
    for solid in part.solids():
        f = tempfile.mktemp(suffix=".stl")
        for tol, ang in ((0.02, 0.1), (0.03, 0.15), (0.01, 0.08), (0.05, 0.2), (0.005, 0.05)):      # some leave hairline gaps
            bd.export_stl(solid, f, tolerance=tol, angular_tolerance=ang)
            m = trimesh.load(f)
            if m.is_watertight or (m.fill_holes() and m.is_watertight):
                break
        else:
            raise RuntimeError(f"no closed mesh for a solid of {solid.volume:.1f} mm3 at {solid.center()}")
        out = out + to_mf(m)
    return out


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
        return add, cut + P.cap_lip_groove(-3.5 * p.S, 30.0 * p.S), P.cap_rib(-3.5 * p.S, 30.0 * p.S)
    if role == "nape":
        add, cut = P.skin_head_pads(p.SKIN_MAGNETS_HEAD[1][0])
        cut += P.head_cable_hole(0.5)
        if theme in NO_CAP:
            return add, cut, None
        return add, cut + P.cap_lip_groove(-2.5 * p.S, -30.0 * p.S), P.cap_rib(-2.5 * p.S, -30.0 * p.S)
    if role == "chest":
        return (*P.skin_base_tabs(p.SKIN_MAGNETS_BASE[0][0]), None)
    if role == "back":
        return (*P.skin_base_tabs(p.SKIN_MAGNETS_BASE[1][0]), None)
    if role == "cap":
        use = [not (theme in CAP_OVER_MASK and x > 0) for x, _ in p.CAP_TONGUES]
        return P.cap_tongues([seam_z(piece, x) for x, _ in p.CAP_TONGUES], use), None, None
    return None, None, None


def eye_rings():
    """What closes the scaled eye holes down to the skeleton's window: a layer on the shell, 0.3 off it."""
    ring = bd.Part()
    for s in (1, -1):
        ring += P.xcyl(0, P.FAR, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D * p.S + 2.0) - P.xcyl(0, P.FAR, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
    return ring & (P.HEAD_OUT(0.3 + EYE_RING_T) - P.HEAD_OUT(0.3))


def arm_sweep(clear=0.5, steps=30):
    """Where the neck arms pass, seen from the head over the whole tilt: a thick skin must not reach in there."""
    out = mf.Manifold()
    h, w = p.PIVOT_Z - 80.0, p.ARM_W + 2 * clear
    for t in np.linspace(-p.TILT_DOWN - 1, p.TILT_UP + 1, steps):
        T = trimesh.transformations.rotation_matrix(np.radians(t), [0, 1, 0], [p.PIVOT_X, 0, p.PIVOT_Z])
        for y in (p.ARM_Y0 - clear, -p.ARM_Y1 - clear):
            arm = mf.Manifold.cube([w, p.ARM_Y1 - p.ARM_Y0 + 2 * clear, h]).translate([p.PIVOT_X - w / 2, y, 80.0])
            out = out + arm.transform(T[:3])
    return out


def build(role, robot, theme):
    """The piece (robot frame, trimesh) with its magnet features, as a manifold."""
    add, cut, rib = features(role, robot, theme)
    out = to_mf(robot) + cad(add)
    if role == "mask":
        out = out + cad(eye_rings())
    if rib is not None:
        out = out + clip_rib(cad(rib), robot)
    if cut is not None:
        out = out - cad(cut)
    if role in ("mask", "nape", "cap"):         # the skins' microphone hole, made longer down to the capsule's axis
        out = out - cad(P.ycyl(p.MIC_X, 40, P.FAR, p.MIC_CAP_Z, 10))
    if role in ("mask", "nape"):
        out = out - arm_sweep()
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
        robot.apply_scale(p.S)
        res = from_mf(build(role, robot, theme))
        res.apply_transform(np.linalg.inv(M))
        (dst / f"skin_{theme}").mkdir(parents=True, exist_ok=True)
        res.export(dst / f"skin_{theme}" / f"{theme}_{name}.stl")
        print(key, role, "watertight", res.is_watertight, "bodies", res.body_count,
              "volume %.1f -> %.1f cm3" % (m.volume / 1000, res.volume / 1000), flush=True)


if __name__ == "__main__":
    main()
