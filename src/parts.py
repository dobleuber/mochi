"""Mochi's parts in build123d, all in the assembled frame (see params.py).

Printed: base_tub, base_dome, neck, motor_clamp (x2), wheel_rim (x2), tire (x2, TPU), head_face, head_back,
link. Bought parts are drawn as simple blocks for the renders, the checks and the simulation.
"""
import math

import build123d as bd
import numpy as np

import params as p

# ------------------------------------------------------------------ helpers


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def hole(d):
    """Drawn diameter of a screw, pin or shaft hole meant to come out at d on the printer."""
    return d + p.HOLE_COMP


def zcyl(x, y, z0, z1, d):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(d / 2, z1 - z0)


def ycyl(x, y0, y1, z, d):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, abs(y1 - y0))


def xcyl(x0, x1, y, z, d):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(d / 2, abs(x1 - x0))


def _sp(t, q):
    return np.sign(t) * np.abs(t) ** q


def superellipsoid(cx, cz, a, b, ctop, cbot, grow=0.0, floor=None, nsec=34, npts=72):
    """Solid superellipsoid (exponent p.E) lofted through superellipse sections; flat bottom at `floor`."""
    a, b, ctop, cbot = a + grow, b + grow, ctop + grow, cbot + grow
    n = p.E
    vmin = -math.pi / 2 + 0.03
    if floor is not None and cz - floor < cbot:
        vmin = -math.asin(((cz - floor) / cbot) ** (n / 2))
    wires = []
    u = np.linspace(0, 2 * math.pi, npts, endpoint=False)
    for v in np.linspace(vmin, math.pi / 2 - 0.03, nsec):
        c = ctop if v >= 0 else cbot
        z = cz + c * _sp(math.sin(v), 2 / n)
        k = _sp(math.cos(v), 2 / n)
        pts = [bd.Vector(cx + a * k * _sp(math.cos(t), 2 / p.E), b * k * _sp(math.sin(t), 2 / p.E), z) for t in u]
        wires.append(bd.Wire([bd.Edge.make_spline(pts, periodic=True)]))
    return bd.Solid.make_loft(wires, ruled=False)


def head_prism(grow, z0, z1, npts=144):
    """Vertical prism of the head's widest section (at cz) grown by `grow`, from z0 to z1: the cap tongues and
    their slots are straight in z, so the cap can come down onto them, and follow the head's curve along x."""
    h = p.HEAD
    a, b = h["a"] + grow, h["b"] + grow
    u = np.linspace(0, 2 * math.pi, npts, endpoint=False)
    pts = [bd.Vector(h["cx"] + a * _sp(math.cos(t), 2 / p.E), b * _sp(math.sin(t), 2 / p.E), z0) for t in u]
    face = bd.Face(bd.Wire([bd.Edge.make_spline(pts, periodic=True)]))
    return bd.extrude(face, amount=z1 - z0)


def inside(shell, x, y, z, grow=0.0):
    """True where (x, y, z) is inside the shell dict grown by `grow` (numeric test, for placing things)."""
    a, b = shell["a"] + grow, shell["b"] + grow
    c = (shell["ctop"] if z >= shell["cz"] else shell["cbot"]) + grow
    r = (abs((x - shell["cx"]) / a) ** p.E + abs(y / b) ** p.E) + abs((z - shell["cz"]) / c) ** p.E
    return r <= 1.0


def surface_point(shell, x, z, side):
    """Point on a shell dict's outer surface at (x, z) on the given side, and its outward normal."""
    c = shell["ctop"] if z >= shell["cz"] else shell["cbot"]
    u, w = abs((x - shell["cx"]) / shell["a"]) ** p.E, abs((z - shell["cz"]) / c) ** p.E
    y = side * shell["b"] * (1 - u - w) ** (1 / p.E)
    g = np.array([np.sign(x - shell["cx"]) * abs((x - shell["cx"]) / shell["a"]) ** (p.E - 1) / shell["a"],
                  np.sign(y) * abs(y / shell["b"]) ** (p.E - 1) / shell["b"],
                  np.sign(z - shell["cz"]) * abs((z - shell["cz"]) / c) ** (p.E - 1) / c])
    return np.array([x, y, z]), g / np.linalg.norm(g)



def underside_point(shell, x, y):
    """Point on a shell dict's outer surface below its centre at (x, y), and its outward normal."""
    c = shell["cbot"]
    w = 1 - abs((x - shell["cx"]) / shell["a"]) ** p.E - abs(y / shell["b"]) ** p.E
    z = shell["cz"] - c * w ** (1 / p.E)
    q = np.array([x, y, z])
    g = np.array([np.sign(x - shell["cx"]) * abs((x - shell["cx"]) / shell["a"]) ** (p.E - 1) / shell["a"],
                  np.sign(y) * abs(y / shell["b"]) ** (p.E - 1) / shell["b"],
                  -abs((z - shell["cz"]) / c) ** (p.E - 1) / c])
    return q, g / np.linalg.norm(g)


def axis_cyl(p0, n, length, d):
    """Cylinder of diameter d from point p0 along unit vector n for length."""
    return bd.Solid.make_cylinder(d / 2, length, bd.Plane(origin=tuple(map(float, p0)), z_dir=tuple(map(float, n))))


def head_skin_screws():
    """(boss solids, hole solids) for the skin screws under the head, along the surface normal."""
    bosses, holes = bd.Part(), bd.Part()
    for x, y in p.SKIN_SCREWS_HEAD:
        for s in (1, -1):
            q, n = underside_point(p.HEAD, x, s * y)
            inner = q - n * p.HEAD_WALL
            bosses += axis_cyl(inner + n * 0.5, -n, p.SKIN_SCREW_BOSS_L + 0.5, p.SKIN_SCREW_BOSS_D)
            holes += axis_cyl(q + n * 3, -n, 3 + p.HEAD_WALL + p.SKIN_SCREW_BOSS_L - 0.8, hole(p.SKIN_SCREW_TAP))
    return bosses, holes


def cap_tongue_slots():
    """(slot cuts, backing plates) in the head wall for the ears-cap tongues: vertical, open upwards."""
    cuts, backs = bd.Part(), bd.Part()
    w = p.CAP_TONGUE_W
    face_in = -p.CAP_TONGUE_Y_OUT - p.CAP_TONGUE_T - p.CAP_SLOT_IN   # the slot's inner face, from the surface
    for x, z0 in p.CAP_TONGUES:
        for s in (1, -1):
            y0, y1 = sorted((s * 20, s * 80))
            c = p.CAP_SLOT_SIDE
            cuts += box(x - w / 2 - c, x + w / 2 + c, y0, y1, z0 - 0.5, 150) - head_prism(face_in, z0 - 1, 151)
            backs += (box(x - w / 2 - c - 2.2, x + w / 2 + c + 2.2, y0, y1, z0 - 3, z0 + 26)
                      & head_prism(face_in + 0.5, z0 - 3, z0 + 26)) - head_prism(face_in - 2.4, z0 - 4, z0 + 27)
    return cuts, backs



# --- the skin side of the skin screws (skins/fit/screws.py adds these to the printed skin pieces) ---
CSK_D, CSK_HOLE = 5.4, 3.4            # M2.5 countersunk head seat (head 5.0) and the clearance hole, drawn


def _countersink(p0, n, depth):
    """Cut for an M2.5 countersunk screw going in along -n: seat at p0 + n * depth (the outer face of the pad),
    90 deg cone down to the clearance hole, the hole on through the pad."""
    top = p0 + n * depth
    cone = bd.Solid.make_cone(CSK_D / 2, CSK_HOLE / 2 - 0.01, (CSK_D - CSK_HOLE) / 2,
                              bd.Plane(origin=tuple(map(float, top)), z_dir=tuple(map(float, -n))))
    return cone + axis_cyl(top + n * 0.01, -n, depth + 2.0, CSK_HOLE)


def skin_head_pads(x):
    """(add, cut) for a head skin piece whose screws are at x (p.SKIN_SCREWS_HEAD): a 10 mm pad under the head,
    SKIN_TAB_T thick over the skin's inner face (0.3 off the shell), and the countersunk hole; where the skin is
    thicker, a 6.5 mm well from outside down to the seat."""
    add, cut = bd.Part(), bd.Part()
    for xx, y in p.SKIN_SCREWS_HEAD:
        if xx != x:
            continue
        for s in (1, -1):
            q, n = underside_point(p.HEAD, xx, s * y)
            base = q + n * 0.3
            add += axis_cyl(base, n, p.SKIN_TAB_T, 10.0)
            cut += _countersink(base, n, p.SKIN_TAB_T)
            cut += axis_cyl(base + n * p.SKIN_TAB_T, n, 30, 6.5)
    return add, cut


def skin_base_tabs(x):
    """(add, cut) for a body skin piece whose screws are at x (p.SKIN_SCREWS_BASE): a tab from the skin's lower
    edge in under the floor, into the tub's recess, flush with the floor, and the countersunk hole from below."""
    add, cut = bd.Part(), bd.Part()
    out = 1 if x > 0 else -1
    skin = superellipsoid(**p.BASE, grow=1.5, floor=p.FLOOR_Z) - superellipsoid(**p.BASE, grow=0.3, floor=p.FLOOR_Z)
    for xx, y in p.SKIN_SCREWS_BASE:
        if xx != x:
            continue
        for s in (1, -1):
            x0, x1 = sorted((x - out * (p.SKIN_BASE_TAB_IN - 0.3), out * 80))
            y0, y1 = s * y - p.SKIN_BASE_TAB_W / 2, s * y + p.SKIN_BASE_TAB_W / 2
            low = box(x0, x1, y0, y1, p.FLOOR_Z, p.FLOOR_Z + p.SKIN_BASE_TAB_T)
            low &= superellipsoid(**p.BASE, grow=1.5, floor=p.FLOOR_Z - 1)
            high = box(x0, x1, y0, y1, p.FLOOR_Z + p.SKIN_BASE_TAB_T - 0.01, p.FLOOR_Z + 5) & skin
            add += low + high
            cut += _countersink(np.array([x, s * y, p.FLOOR_Z + p.SKIN_BASE_TAB_T]), np.array([0, 0, -1.0]),
                                p.SKIN_BASE_TAB_T)
    return add, cut


def cap_tongues(seams, use=None):
    """The ears-cap's tongues: a 1 mm plate hanging down into each slot of cap_tongue_slots, joined to the cap
    above its seam by a block that fills the slot up to the cap's inner face. seams[i] = the cap's lower edge
    (z) at CAP_TONGUES[i]. use[i] False leaves tongue i out (a cap that comes down over the mask
    would hit it with the front ones)."""
    add = bd.Part()
    w = p.CAP_TONGUE_W
    out, inn = -p.CAP_TONGUE_Y_OUT, -p.CAP_TONGUE_Y_OUT - p.CAP_TONGUE_T
    use = use or [True] * len(p.CAP_TONGUES)
    for (x, z0), zs, on in zip(p.CAP_TONGUES, seams, use):
        if not on:
            continue
        for s in (1, -1):
            y0, y1 = sorted((s * 20, s * 80))
            plate = box(x - w / 2, x + w / 2, y0, y1, z0 + 0.3, 145) & head_prism(out, z0, 146)
            plate -= head_prism(inn, z0, 146)
            block = box(x - w / 2, x + w / 2, y0, y1, max(zs, z0) + 1.0, 145) - head_prism(inn, z0, 146)
            lip = box(x - w / 2, x + w / 2, y0, y1, z0 + 0.3, z0 + 0.3 + p.CAP_LIP_H) - head_prism(inn, z0, 146)
            add += (plate + block) & HEAD_OUT(1.0)
            add += lip & HEAD_OUT(0.3 - p.CAP_RECESS + p.CAP_LIP_DEPTH)
    return add

def cap_lip_groove(x_edge, x_far):
    """Cut for the mask's / nape's inner face: a groove the cap tongue's lip slides along (from the piece's edge at
    x_edge to past the lip at x_far) as the piece goes on, so the lip stays under it and the cap cannot lift."""
    cut = bd.Part()
    x0, x1 = sorted((x_edge, x_far))
    for x, z0 in p.CAP_TONGUES:
        if not (x0 <= x <= x1):
            continue
        for s in (1, -1):
            y0, y1 = sorted((s * 20, s * 80))
            cut += (box(x0, x1, y0, y1, z0 + 0.3 - p.CAP_GROOVE_BELOW, z0 + 0.3 + p.CAP_LIP_H + p.CAP_GROOVE_ABOVE)
                    & HEAD_OUT(0.3 - p.CAP_RECESS + p.CAP_LIP_DEPTH + p.CAP_GROOVE_TIP)) - HEAD_OUT(-p.CAP_RECESS)
    return cut


def _cap_band_z(z0, grow=0.0):
    return z0 + 0.3 - p.CAP_GROOVE_BELOW - 1.0 + grow, z0 + 0.3 + p.CAP_LIP_H + p.CAP_GROOVE_ABOVE + 1.0 - grow


def cap_recess():
    """Bands in the head's outer face along the cap grooves' path, CAP_RECESS deep, for the skin ribs."""
    cut = bd.Part()
    for (x, z0), (xa, xb) in zip(p.CAP_TONGUES, p.CAP_BANDS):
        z_lo, z_hi = _cap_band_z(z0)
        for s in (1, -1):
            y0, y1 = sorted((s * 20, s * 80))
            cut += box(xa, xb, y0, y1, z_lo, z_hi) & (HEAD_OUT(0.01) - HEAD_OUT(-p.CAP_RECESS))
    return cut


def cap_rib(x_edge, x_far):
    """The mask's / nape's rib into cap_recess (0.3 off it all round), from the piece's edge x_edge to x_far."""
    add = bd.Part()
    x0, x1 = sorted((x_edge, x_far))
    for (x, z0), (xa, xb) in zip(p.CAP_TONGUES, p.CAP_BANDS):
        if not (x0 <= x <= x1):
            continue
        z_lo, z_hi = _cap_band_z(z0, 0.3)
        for s in (1, -1):
            y0, y1 = sorted((s * 20, s * 80))
            add += box(max(x0, xa + 0.3), min(x1, xb - 0.3), y0, y1, z_lo, z_hi) & (HEAD_OUT(0.31) - HEAD_OUT(0.3 - p.CAP_RECESS))
    return add


def detent_centres(shell, pts, h=None):
    """Sphere centres for the skin detents: a sphere of DETENT_R standing DETENT_H out of the surface."""
    h = p.DETENT_H if h is None else h
    out = []
    for x, z in pts:
        for s in (1, -1):
            q, n = surface_point(shell, x, z, s)
            out.append(q + n * (h - p.DETENT_R))
    return out


def detents(shell, pts, grow=0.0):
    out = bd.Part()
    for c in detent_centres(shell, pts):
        out += bd.Pos(*c) * bd.Sphere(p.DETENT_R + grow)
    return out


def rot_y(part, deg, x, z):
    """Tilt a part nose-up by `deg` about the axis along Y through (x, z)."""
    return bd.Pos(x, 0, z) * bd.Rot(0, -deg, 0) * bd.Pos(-x, 0, -z) * part


# ------------------------------------------------------------------ base

BASE_OUT = lambda grow=0.0: superellipsoid(**p.BASE, grow=grow, floor=p.FLOOR_Z)
BASE_IN = lambda: superellipsoid(**p.BASE, grow=-p.WALL, floor=p.FLOOR_Z + p.WALL)
FLOOR_TOP = p.FLOOR_Z + p.WALL
MOTOR_Y0 = p.MOTOR_Y1 - p.N20_LEN


def n20(side=1, grow=0.0):
    """N20 gear motor on the axle, gearbox face against the well wall, shaft out through it (side +1 left)."""
    g = grow
    y0, y1 = sorted((side * (MOTOR_Y0 - g), side * (p.MOTOR_Y1 + g)))
    body = box(p.AXLE_X - p.N20_W / 2 - g, p.AXLE_X + p.N20_W / 2 + g, y0, y1,
               p.AXLE_Z - p.N20_H / 2 - g, p.AXLE_Z + p.N20_H / 2 + g)
    s0, s1 = sorted((side * p.MOTOR_Y1, side * (p.MOTOR_Y1 + p.N20_SHAFT_L)))
    return body + ycyl(p.AXLE_X, s0, s1, p.AXLE_Z, p.N20_SHAFT_D + 2 * g)


def wells(grow=0.0):
    """The two wheel wells: everything outside the well walls around each wheel."""
    out = bd.Part()
    for s in (1, -1):
        y0, y1 = sorted((s * (p.WELL_Y + p.WALL - grow), s * 60))
        out += box(-p.WELL_X - grow, p.WELL_X + grow, y0, y1, 0, p.AXLE_Z + p.WHEEL_D / 2 + 4 + grow)
    return out


def _base_body():
    """The base as one part, before it is split into tub and dome."""
    outer, inner = BASE_OUT(), BASE_IN()
    body = outer - inner
    body -= wells()
    # well walls, with the motor shaft hole
    for s in (1, -1):
        y0, y1 = sorted((s * p.WELL_Y, s * (p.WELL_Y + p.WALL)))
        wall = box(-p.WELL_X - p.WALL, p.WELL_X + p.WALL, y0, y1, FLOOR_TOP - 1, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        wall += box(-p.WELL_X - p.WALL, -p.WELL_X, *sorted((s * p.WELL_Y, s * 60)), FLOOR_TOP - 1, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        wall += box(p.WELL_X, p.WELL_X + p.WALL, *sorted((s * p.WELL_Y, s * 60)), FLOOR_TOP - 1, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        wall += box(-p.WELL_X - p.WALL, p.WELL_X + p.WALL, *sorted((s * p.WELL_Y, s * 60)),
                    p.AXLE_Z + p.WHEEL_D / 2 + 4, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        body += (wall & outer)
        body -= ycyl(p.AXLE_X, *sorted((s * (p.WELL_Y - 1), s * (p.WELL_Y + p.WALL + 1))), p.AXLE_Z, hole(p.N20_SHAFT_D + 2.5))
    keep_in = inner - wells(p.WALL)
    # motor cradles: the lower half of each N20 sits in a block on the floor; a clamp holds the top
    for s in (1, -1):
        y0, y1 = sorted((s * (MOTOR_Y0 + 1), s * p.MOTOR_Y1))
        cradle = box(p.AXLE_X - 11, p.AXLE_X + 11, y0, y1, FLOOR_TOP - 0.5, p.AXLE_Z)
        cradle -= n20(s, 0.15)
        for dx in (-8.5, 8.5):
            cradle -= zcyl(p.AXLE_X + dx, s * (MOTOR_Y0 + p.MOTOR_Y1) / 2, p.AXLE_Z - 8, p.AXLE_Z + 0.1, hole(1.8))
        body += cradle & keep_in
    # caster sockets
    r = p.CASTER_BALL_D / 2
    for cx in p.CASTER_X:
        sock = zcyl(cx, 0, r - 1.5, p.FLOOR_Z + 2, p.CASTER_BALL_D + 4)
        body += sock
        body -= bd.Pos(cx, 0, r) * bd.Sphere(r + 0.25)
        body -= zcyl(cx, 0, r - 2, r + 0.01, hole(p.CASTER_BALL_D - 1.0))
    # battery shelf on four posts, with posts on up to the dome for the screws that hold dome and neck
    shelf = box(-42, 42, -32, 32, p.SHELF_Z - p.SHELF_T, p.SHELF_Z)
    shelf -= box(-14, 14, -12, 12, p.SHELF_Z - p.SHELF_T - 1, p.SHELF_Z + 1)        # wires to the motors
    for x in (-40, 40):
        for y in (-20, 20):
            shelf += zcyl(x, y, FLOOR_TOP - 0.5, p.SHELF_Z, 6)
    for x, y in p.DOME_POSTS:
        shelf += zcyl(x, y, p.SHELF_Z - 0.5, 80, 7)
    body += shelf & keep_in
    for x, y in p.DOME_POSTS:
        body -= zcyl(x, y, p.SHELF_Z + 4, 90, hole(2.6))                                   # M3 self-tapping
    # windows: TCRT pairs in the floor, VL53L0X at the front, cable hole at the top
    for s in (1, -1):
        body -= box(p.TCRT_X - 5, p.TCRT_X + 5, s * p.TCRT_Y - 3.2, s * p.TCRT_Y + 3.2, 0, FLOOR_TOP + 0.5)
    body -= box(40, 70, -p.VL53_W / 2, p.VL53_W / 2, p.VL53_Z - 5, p.VL53_Z + 5)
    body -= zcyl(-12, 0, 50, 80, 12)
    # charge/switch: a 12 mm hole at the back for the switch
    body -= xcyl(-70, -40, 0, 36, 12)
    # skin screws under the floor: a recess for each skin tab, a boss on the floor above it
    for x, y in p.SKIN_SCREWS_BASE:
        out = 1 if x > 0 else -1                      # the tab runs from the skin's edge (outwards) to past the screw
        for s in (1, -1):
            x0, x1 = sorted((x - out * p.SKIN_BASE_TAB_IN, out * 80))
            body -= box(x0, x1, s * y - p.SKIN_BASE_TAB_W / 2 - 0.3, s * y + p.SKIN_BASE_TAB_W / 2 + 0.3,
                        -1, p.FLOOR_Z + p.SKIN_BASE_TAB_T + 0.2)
            body += zcyl(x, s * y, FLOOR_TOP - 0.5, FLOOR_TOP + p.SKIN_SCREW_BOSS_L, p.SKIN_SCREW_BOSS_D) & keep_in
            body -= zcyl(x, s * y, -1, FLOOR_TOP + p.SKIN_SCREW_BOSS_L - 0.8, hole(p.SKIN_SCREW_TAP))
    return body


def base_parts():
    """(tub, dome): the base split at SPLIT_Z, with a lip on the tub that the dome sits over."""
    body = _base_body()
    below = box(-80, 80, -80, 80, -1, p.SPLIT_Z)
    tub = body & below
    dome = body - below
    lip = (superellipsoid(**p.BASE, grow=-p.WALL + 0.01, floor=p.FLOOR_Z) - superellipsoid(**p.BASE, grow=-p.WALL - p.LIP, floor=p.FLOOR_Z))
    lip = lip & box(-80, 80, -80, 80, p.SPLIT_Z - 1, p.SPLIT_Z + 3) - wells(p.WALL)
    tub += lip
    dome -= superellipsoid(**p.BASE, grow=-p.WALL + 0.25, floor=p.FLOOR_Z) & box(-80, 80, -80, 80, p.SPLIT_Z - 1, p.SPLIT_Z + 3.2)
    # (no skin detents: see SKIN_SCREWS_BASE)
    return tub, dome


def motor_clamp():
    """Strap over the left N20's top half, two M2 screws into the cradle (mirror for the right)."""
    y0, y1 = MOTOR_Y0 + 1, p.MOTOR_Y1
    c = box(p.AXLE_X - 11, p.AXLE_X + 11, y0 + 6, y1 - 4, p.AXLE_Z + 0.2, p.AXLE_Z + p.N20_H / 2 + 2.5)
    c -= n20(1, 0.15)
    for dx in (-8.5, 8.5):
        c -= zcyl(p.AXLE_X + dx, (y0 + y1) / 2, p.AXLE_Z - 1, p.AXLE_Z + 10, hole(2.3))
    return c


# ------------------------------------------------------------------ neck


def neck(grow=0.0):
    """Saddle on the dome, held by the dome screws, with two arms up to the tilt axis and the link pin.
    grow: a fattened copy, to cut the head's slots with clearance."""
    g = grow
    out = BASE_OUT()
    saddle = bd.Pos(8, 0, 48) * bd.extrude(bd.Ellipse(28 + g, 34 + g), amount=p.NECK_TOP + g - 48)
    saddle = saddle - out
    saddle = saddle - wells(p.WALL)
    arms = bd.Part()
    for s in (1, -1):
        # diagonal from the saddle out to the arm slab, then straight up to the axis
        foot_y, top_z = s * 22, 76.0
        pts = [(foot_y - s * (2 + g), p.NECK_TOP - 4), (foot_y + s * (2 + g), p.NECK_TOP - 4),
               (s * (p.ARM_Y1 + g), top_z), (s * (p.ARM_Y1 + g), p.PIVOT_Z + 7 + g),
               (s * (p.ARM_Y0 - g), p.PIVOT_Z + 7 + g), (s * (p.ARM_Y0 - g), top_z + 4)]
        prof = bd.Polyline(*[(y, z) for y, z in pts], close=True)
        face = bd.make_face(bd.Plane.YZ * prof)
        arm = bd.extrude(face, amount=p.ARM_W / 2 + g, both=True)
        arm += ycyl(p.PIVOT_X, s * (p.ARM_Y0 - g), s * (p.ARM_Y1 + g), p.PIVOT_Z, p.ARM_W + 4 + 2 * g)
        arm -= ycyl(p.PIVOT_X, s * (p.ARM_Y0 - 1), s * (p.ARM_Y1 + 1), p.PIVOT_Z, hole(2.6))  # M3 into the arm
        arms += arm
    nx, nz = p.NECK_PIN
    y0 = link_y()[1]
    post = box(nx - 4 - g, nx + 4 + g, y0 + 0.3 - g, y0 + 5 + g, 52, nz + 4 + g) - out
    post += ycyl(nx, y0 + 0.3 - g, y0 + 5 + g, nz, 8 + 2 * g)
    post -= ycyl(nx, y0 - 1, y0 + 6, nz, hole(1.8))                                          # M2 pin
    part = saddle + arms + post
    hy = link_y()[0]                                  # pocket in the saddle for the horn when the head tilts up
    part -= box(-6 + g, 16 - g, hy - 4.5 + g, hy + 1.5 - g, 58 + g, 80)
    for x, y in p.DOME_POSTS:
        part -= zcyl(x, y, 40, 90, hole(3.4))
        part -= zcyl(x, y, p.NECK_TOP - 1.5, 90, hole(6.2))
    return part


# ------------------------------------------------------------------ head (world frame, head level)

HEAD_OUT = lambda grow=0.0: superellipsoid(**p.HEAD, grow=grow)
HEAD_IN = lambda: superellipsoid(**p.HEAD, grow=-p.HEAD_WALL)


def link_y():
    """Y slab of the link: just outside the horn, which sits on the servo's spline."""
    y0 = p.SERVO_Y0 + p.SERVO_H + p.SERVO_SPLINE
    return y0, y0 + p.LINK_T


def servo_x():
    """X span of the servo case: the shaft sits SERVO_SHAFT_X from one end, the body runs to SERVO_BODY's side."""
    sx = p.SERVO_SHAFT[0]
    a, b = sx - p.SERVO_SHAFT_X, sx + (p.SERVO_L - p.SERVO_SHAFT_X)
    return (a, b) if p.SERVO_BODY > 0 else (2 * sx - b, 2 * sx - a)


def servo(grow=0.0):
    """TS90A lying in the bottom of the head, shaft along +Y at SERVO_SHAFT."""
    sx, sz = p.SERVO_SHAFT
    x0, x1 = servo_x()
    g = grow
    s = box(x0 - g, x1 + g, p.SERVO_Y0 - g, p.SERVO_Y0 + p.SERVO_H + g, sz - p.SERVO_W / 2 - g, sz + p.SERVO_W / 2 + g)
    ty = p.SERVO_Y0 + p.SERVO_TAB_Z
    s += box(x0 - p.SERVO_TAB_L - g, x1 + p.SERVO_TAB_L + g, ty - p.SERVO_TAB_T - g, ty + g, sz - p.SERVO_W / 2 - g, sz + p.SERVO_W / 2 + g)
    s += ycyl(sx, p.SERVO_Y0 + p.SERVO_H, p.SERVO_Y0 + p.SERVO_H + p.SERVO_SPLINE, sz, 5 + 2 * g)
    return s


def horn_tip(phi_deg, tilt_deg=0.0):
    """Horn tip (x, z) for a horn angle phi (relative to the head) at a head tilt."""
    sx, sz = p.SERVO_SHAFT
    hx, hz = sx + p.HORN_R * math.cos(math.radians(phi_deg)), sz + p.HORN_R * math.sin(math.radians(phi_deg))
    return _rot((hx, hz), tilt_deg)


def _rot(pt, tilt_deg):
    t = math.radians(tilt_deg)
    dx, dz = pt[0] - p.PIVOT_X, pt[1] - p.PIVOT_Z
    return (p.PIVOT_X + dx * math.cos(t) - dz * math.sin(t), p.PIVOT_Z + dx * math.sin(t) + dz * math.cos(t))


LINK_L = math.dist(horn_tip(p.HORN_ANGLE0), p.NECK_PIN)


def horn_angle(tilt_deg):
    """The horn angle (deg, relative to the head) that holds the head at `tilt_deg`.

    The 4-bar is solved numerically, stepping from level so it stays on the assembled branch.
    """
    phi = p.HORN_ANGLE0
    n = max(1, int(abs(tilt_deg) * 2))
    for t in np.linspace(0, tilt_deg, n + 1)[1:]:
        cand = np.arange(phi - 6, phi + 6, 0.01)
        err = [abs(math.dist(horn_tip(c, t), p.NECK_PIN) - LINK_L) for c in cand]
        phi = float(cand[int(np.argmin(err))])
    return phi


def pi_stack(grow=0.0):
    """Pi 4 + Crickit standing across the head: board at PI_BOARD_X, parts behind it, ports at +Y."""
    g = grow
    stack = box(p.PI_BOARD_X - p.STACK_BACK - g, p.PI_BOARD_X + 4 + g, -p.PI_L / 2 - g, p.PI_L / 2 + 3 + g, p.PI_Z0 - g, p.PI_Z0 + p.PI_W + g)
    return stack


def pi_holes():
    """(y, z) of the four Pi mounting holes, counted from the board end away from the USB ports."""
    return [(-p.PI_L / 2 + hy, p.PI_Z0 + hz) for hy, hz in p.PI_HOLES]


def eyes(grow=0.0):
    out = bd.Part()
    for s in (1, -1):
        out += xcyl(p.EYE_FACE_X - p.EYE_T - grow, p.EYE_FACE_X + grow, s * p.EYE_Y, p.EYE_Z, p.EYE_D + 2 * grow)
    return out


def camera(grow=0.0):
    g = grow
    return box(p.CAM_FACE_X - 12 - g, p.CAM_FACE_X + g, -p.CAM_W / 2 - g, p.CAM_W / 2 + g,
               p.CAM_Z - 12 - g, p.CAM_Z + 12 + g)


def speaker(grow=0.0):
    x1 = -p.HEAD["a"] + p.HEAD_WALL + 9
    return xcyl(x1 - p.SPEAKER_T - grow, x1 + grow, 0, p.SPEAKER_Z, p.SPEAKER_D + 2 * grow)


def neck_sweep_in_head(grow=1.2, steps=24):
    """The neck (arms, pin post, saddle) as the head sees it over the whole tilt range, with clearance."""
    fixed = neck(grow)
    sweep = bd.Part()
    for t in np.linspace(-p.TILT_DOWN - 1, p.TILT_UP + 1, steps):
        sweep += rot_y(fixed, -t, p.PIVOT_X, p.PIVOT_Z)
    return sweep


def link_sweep_in_head(steps=12):
    """The link's positions over the tilt range, in the head's frame, as a slot to cut."""
    y0, y1 = link_y()
    out = bd.Part()
    for t in np.linspace(-p.TILT_DOWN, p.TILT_UP, steps):
        phi = horn_angle(t)
        h = horn_tip(phi, 0.0)                       # head frame
        n = _rot(p.NECK_PIN, -t)                     # the pin seen from the head
        out += _bar(h, n, y0 - 1, y1 + 1, 9)
    return out


def _bar(a, b, y0, y1, w):
    """A round-ended bar from a to b (x, z) across y0..y1."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dz)
    ang = math.degrees(math.atan2(dz, dx))
    bar = bd.Pos((a[0] + b[0]) / 2, (y0 + y1) / 2, (a[1] + b[1]) / 2) * bd.Rot(0, -ang, 0) * bd.Box(length, y1 - y0, w)
    bar += ycyl(a[0], y0, y1, a[1], w) + ycyl(b[0], y0, y1, b[1], w)
    return bar


def horn(phi_deg=None):
    """The servo horn arm (bought), from the shaft to the link hole, in the head frame."""
    phi = p.HORN_ANGLE0 if phi_deg is None else phi_deg
    y1 = link_y()[0]
    return _bar(p.SERVO_SHAFT, horn_tip(phi), y1 - 2, y1, 6)


def horn_sweep(steps=14):
    """The horn's positions over the tilt range (head frame), as a slot to cut."""
    y1 = link_y()[0]
    out = bd.Part()
    for t in np.linspace(-p.TILT_DOWN, p.TILT_UP, steps):
        out += _bar(p.SERVO_SHAFT, horn_tip(horn_angle(t)), y1 - 2.5, y1 + 0.5, 9)
    return out


def link():
    """Printed link from the horn's hole to the neck pin, M2 at both ends."""
    y0, y1 = link_y()
    h = horn_tip(p.HORN_ANGLE0)
    l = _bar(h, p.NECK_PIN, y0, y1, 6)
    for pt in (h, p.NECK_PIN):
        l -= ycyl(pt[0], y0 - 1, y1 + 1, pt[1], hole(2.2))
    return l


def head_shell():
    """The head in one piece: shell, windows, mounts and the slots the neck and link move through."""
    outer, inner = HEAD_OUT(), HEAD_IN()
    h = outer - inner
    keep = inner
    # eye windows and bezels
    for s in (1, -1):
        h -= xcyl(0, 60, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
        ring = xcyl(p.EYE_FACE_X - p.EYE_T - 1.5, 60, s * p.EYE_Y, p.EYE_Z, p.EYE_D + 4)
        ring -= xcyl(p.EYE_FACE_X - p.EYE_T - 2, p.EYE_FACE_X + 0.3, s * p.EYE_Y, p.EYE_Z, p.EYE_D + 0.6)
        ring -= xcyl(0, 60, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
        h += ring & keep
    # camera: lens hole and a pocket for the board
    h -= xcyl(0, 60, 0, p.CAM_Z, 9)
    cam = box(p.CAM_FACE_X - 3, 60, -p.CAM_W / 2 - 2, p.CAM_W / 2 + 2, p.CAM_Z - 14, p.CAM_Z + 14) - camera(0.2)
    cam -= xcyl(0, 60, 0, p.CAM_Z, 9)
    h += cam & keep
    # speaker grille and ring at the back
    # The ring is a cup open towards the inside of the head, so the speaker goes in from there; the grille
    # goes through the shell and the cup's back.
    grille = bd.Part()
    for dy in (-10, -5, 0, 5, 10):
        for dz in (-10, -5, 0, 5, 10):
            if dy * dy + dz * dz <= 120:
                grille += xcyl(-60, -20, dy, p.SPEAKER_Z + dz, 3)
    x1 = -p.HEAD["a"] + p.HEAD_WALL + 9
    ring = speaker(1.5) - speaker(0.2) - xcyl(x1 - 0.1, x1 + 2, 0, p.SPEAKER_Z, p.SPEAKER_D + 0.4)
    h += ring & keep
    h -= grille
    # Pi standoffs from the back wall to the Crickit's back face
    for y, z in pi_holes():
        post = xcyl(-60, p.PI_BOARD_X - p.STACK_BACK, y, z, 6.5) - xcyl(-60, p.PI_BOARD_X + 2, y, z, hole(2.2))
        h += post & keep
    # servo cradle: blocks under the tabs, M2 holes
    sx, sz = p.SERVO_SHAFT
    x0, x1 = servo_x()
    ty = p.SERVO_Y0 + p.SERVO_TAB_Z
    for x in (x0 - p.SERVO_TAB_L / 2, x1 + p.SERVO_TAB_L / 2):
        blk = box(x - 3, x + 3, ty, ty + 8, 50, sz + p.SERVO_W / 2 + p.SERVO_BLOCK_EXTRA) - servo(0.2) - pi_stack(0.5)
        blk -= ycyl(x, ty - 1, ty + 9, sz + p.SERVO_BLOCK_EXTRA, hole(1.8))     # the tab holes move with the tabs
        h += blk & keep
    h -= servo(0.3)                                   # relief where a tab corner meets the curved floor
    # pivot bosses on the inside of the walls, M3 shoulder screw from outside
    for s in (1, -1):
        y0, y1 = sorted((s * (p.ARM_Y1 + 0.5), s * 70))
        h += ycyl(p.PIVOT_X, y0, y1, p.PIVOT_Z, p.PIVOT_BOSS_D) & outer
        h -= ycyl(p.PIVOT_X, *sorted((s * 40, s * 70)), p.PIVOT_Z, hole(3.3))
    # joining bosses across the face/back split
    for y, z in ((40, 98), (-40, 98), (0, 158), (30, 84), (-30, 84)):
        b = xcyl(p.HEAD_SPLIT_X - 6, p.HEAD_SPLIT_X + 6, y, z, 7) - xcyl(p.HEAD_SPLIT_X - 7, p.HEAD_SPLIT_X + 7, y, z, hole(2.2))
        h += b & keep
    # slots for the neck arms, the link pin post and the dome top over the whole tilt range
    h -= neck_sweep_in_head()
    h -= link_sweep_in_head()
    h -= horn_sweep()
    # mic: the USB mic in the top USB port pokes out of the left side
    h -= ycyl(p.PI_BOARD_X - 8, 40, 70, p.PI_Z0 + p.PI_W - 9, 10)
    # (the skin detents are gone: they never clicked; the skins are screwed on, see SKIN_SCREWS_HEAD)
    # skin screws underneath, and the slots for the ears-cap tongues
    bosses, holes = head_skin_screws()
    h += bosses & keep
    cuts, backs = cap_tongue_slots()
    h += backs & keep
    h -= cuts
    h -= cap_recess()
    h -= holes
    return h


def split_head(h):
    cut = box(p.HEAD_SPLIT_X, 80, -80, 80, 0, 220)
    back = h - cut
    # the eye bezels start 3.5 mm behind the split, and the joining bosses at (+-40, 98) hang off them: on the
    # back they would be loose pieces, so the back ends at the split there (those two screws go into the face only)
    for s in (1, -1):
        back -= xcyl(p.HEAD_SPLIT_X - 6, p.HEAD_SPLIT_X + 1, s * p.EYE_Y, p.EYE_Z, p.EYE_D + 5)
        back -= xcyl(p.HEAD_SPLIT_X - 7, p.HEAD_SPLIT_X + 1, s * 40, 98, 8)
    return h & cut, back


def head_inside():
    """Bought parts that ride in the head (for the renders and the checks)."""
    return pi_stack() + eyes() + camera() + speaker() + servo()


def base_inside():
    """Bought parts in the base."""
    batt = box(-p.BATT_L / 2, p.BATT_L / 2, -p.BATT_W / 2, p.BATT_W / 2, p.SHELF_Z, p.SHELF_Z + p.BATT_H)
    buck = box(p.BUCK_X0, p.BUCK_X0 + p.BUCK_W, -p.BUCK_L / 2, p.BUCK_L / 2, FLOOR_TOP, FLOOR_TOP + p.BUCK_T)
    return batt + buck + n20(1) + n20(-1)


# ------------------------------------------------------------------ wheels (same as before)

HUB_D = 12.0


def wheel_rim():
    """PLA rim with a D bore for the N20 shaft, at the left wheel (mirror for the right)."""
    r_out = p.WHEEL_D / 2 - p.TIRE_T
    y0 = p.WHEEL_Y - p.WHEEL_W / 2
    rim = ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W, p.AXLE_Z, 2 * r_out)
    rim -= ycyl(p.AXLE_X, y0 + 2, y0 + p.WHEEL_W - 2, p.AXLE_Z, 2 * r_out - 6) - ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W, p.AXLE_Z, HUB_D)
    for k in range(6):
        a = math.radians(k * 60)
        rim += bd.Pos(p.AXLE_X + 9 * math.cos(a), y0 + p.WHEEL_W / 2, p.AXLE_Z + 9 * math.sin(a)) * bd.Rot(0, -math.degrees(a), 0) * bd.Box(10, p.WHEEL_W - 4, 2)
    rim -= ycyl(p.AXLE_X, y0 - 1, y0 + p.WHEEL_W + 1, p.AXLE_Z, hole(p.N20_SHAFT_D + 0.15)) - box(
        p.AXLE_X - 5, p.AXLE_X + 5, y0 - 2, y0 + p.WHEEL_W + 2, p.AXLE_Z + p.N20_SHAFT_FLAT - p.N20_SHAFT_D / 2 + 0.05 + p.HOLE_COMP / 2, p.AXLE_Z + 5)
    # ridge that keys the tire
    rim -= ycyl(p.AXLE_X, y0 + 3, y0 + p.WHEEL_W - 3, p.AXLE_Z, 2 * r_out + 1) - ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W, p.AXLE_Z, 2 * r_out - 1.2)
    return rim


def tire():
    r_out = p.WHEEL_D / 2
    y0 = p.WHEEL_Y - p.WHEEL_W / 2 + 0.8
    t = ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W - 1.6, p.AXLE_Z, 2 * r_out) - ycyl(p.AXLE_X, y0 - 1, y0 + p.WHEEL_W, p.AXLE_Z, 2 * (r_out - p.TIRE_T))
    t += ycyl(p.AXLE_X, y0 + 2.2, y0 + p.WHEEL_W - 3.8, p.AXLE_Z, 2 * (r_out - p.TIRE_T)) - ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W, p.AXLE_Z, 2 * (r_out - p.TIRE_T) - 1.2)
    return t

