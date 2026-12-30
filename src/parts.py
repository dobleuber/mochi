"""Mochi's parts in build123d, all in the assembled frame (see params.py).

Printed: base_tub, battery_shelf, base_dome, neck, motor_clamp (x2), wheel_rim (x2), tire (x2, TPU), head_face, head_back,
pico_carrier, link. Bought parts are drawn as simple blocks for the renders, the checks and the simulation.
"""
import math

import build123d as bd
import numpy as np

import params as p

# ------------------------------------------------------------------ helpers

FAR = 120.0        # past the outside of every part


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


def magnet_pocket(p0, n, length, d):
    """Pocket for a mask magnet in the head. It prints lying down, +x up, with its mouth leaning down, so it gets a
    roof that needs no support: 45 deg sides up to a short flat, MAG_ROOF over the round. The first one, a plain round
    of 8.4, did not take the magnet; the mask's own pocket, mouth leaning up, did."""
    u = np.array([1.0, 0, 0]) - n * n[0]
    u /= np.linalg.norm(u)
    r, h = d / 2, d / 2 + p.MAG_ROOF
    k, f = r / 2 ** 0.5, r * 2 ** 0.5 - h
    plane = bd.Plane(origin=tuple(map(float, p0)), x_dir=tuple(map(float, u)), z_dir=tuple(map(float, n)))
    outline = plane * bd.make_face(bd.Polyline((0, 0), (k, -k), (h, -f), (h, f), (k, k), (0, 0)))
    return axis_cyl(p0, n, length, d) + bd.extrude(outline, amount=length, dir=tuple(map(float, n)))


def head_skin_magnets():
    """(boss solids, pocket cuts) for the skin magnets under the head, along the surface normal: the pockets open
    inwards, MAG_HEAD_COVER of the wall stays over them."""
    bosses, cuts = bd.Part(), bd.Part()
    for (x, y), cover in zip(p.SKIN_MAGNETS_HEAD, p.MAG_HEAD_COVER):
        depth = cover + p.MAG_L_T + p.MAG_FIT_T
        for s in (1, -1):
            q, n = underside_point(p.HEAD, x, s * y)
            bosses += axis_cyl(q - n * 1.0, -n, depth - 1.0, p.MAG_BOSS_D)
            if x > 0:
                cuts += magnet_pocket(q - n * cover, -n, depth + 3, hole(p.MAG_L_D + p.MAG_HEAD_FIT_D))
            else:
                cuts += axis_cyl(q - n * cover, -n, depth + 3, hole(p.MAG_L_D + p.MAG_FIT_D))
    return bosses, cuts


def cap_tongue_slots():
    """(slot cuts, backing plates) in the head wall for the ears-cap tongues: vertical, open upwards."""
    cuts, backs = bd.Part(), bd.Part()
    w = p.CAP_TONGUE_W
    face_in = -p.CAP_TONGUE_Y_OUT - p.CAP_TONGUE_T - p.CAP_SLOT_IN   # the slot's inner face, from the surface
    for x, z0 in p.CAP_TONGUES:
        for s in (1, -1):
            y0, y1 = sorted((s * 20, s * FAR))
            c = p.CAP_SLOT_SIDE
            cuts += box(x - w / 2 - c, x + w / 2 + c, y0, y1, z0 - 0.5, 150 * p.S) - head_prism(face_in, z0 - 1, 150 * p.S + 1)
            backs += (box(x - w / 2 - c - 2.2, x + w / 2 + c + 2.2, y0, y1, z0 - 3, z0 + 26)
                      & head_prism(face_in + 0.5, z0 - 3, z0 + 26)) - head_prism(face_in - 2.4, z0 - 4, z0 + 27)
    return cuts, backs



CSK_D, CSK_HOLE = 5.4, 3.4            # M2.5 countersunk head seat (head 5.0) and the clearance hole, drawn


def _countersink(p0, n, depth):
    """Cut for an M2.5 countersunk screw going in along -n: seat at p0 + n * depth (the outer face of the pad),
    90 deg cone down to the clearance hole, the hole on through the pad."""
    top = p0 + n * depth
    cone = bd.Solid.make_cone(CSK_D / 2, CSK_HOLE / 2 - 0.01, (CSK_D - CSK_HOLE) / 2,
                              bd.Plane(origin=tuple(map(float, top)), z_dir=tuple(map(float, -n))))
    return cone + axis_cyl(top + n * 0.01, -n, depth + 2.0, CSK_HOLE)


# --- the skin side of the skin magnets (skins/fit/screws.py adds these to the printed skin pieces) ---


def skin_head_pads(x):
    """(add, cut) for a head skin piece whose magnets are at x (p.SKIN_MAGNETS_HEAD): a pad under the head, 0.3 off
    the shell, with a pocket for a large magnet, open downwards; where the skin is thicker the pocket's well goes on
    to the outside."""
    add, cut = bd.Part(), bd.Part()
    for xx, y in p.SKIN_MAGNETS_HEAD:
        if xx != x:
            continue
        for s in (1, -1):
            q, n = underside_point(p.HEAD, xx, s * y)
            base = q + n * 0.3
            add += axis_cyl(base, n, p.MAG_SKIN_COVER + p.MAG_L_T, p.MAG_BOSS_D)
            cut += axis_cyl(base + n * p.MAG_SKIN_COVER, n, 30, hole(p.MAG_L_D + p.MAG_FIT_D))
    return add, cut


def skin_base_tabs(x):
    """(add, cut) for a body skin piece whose magnets are at x (p.SKIN_MAGNETS_BASE): a tab from the skin's lower
    edge in under the floor, into the tub's recess, and a pocket for a small magnet in it, open downwards."""
    add, cut = bd.Part(), bd.Part()
    out = 1 if x > 0 else -1
    skin = superellipsoid(**p.BASE, grow=1.5, floor=p.FLOOR_Z - 1) - superellipsoid(**p.BASE, grow=0.3, floor=p.FLOOR_Z - 1.5)
    for xx, y in p.SKIN_MAGNETS_BASE:
        if xx != x:
            continue
        for s in (1, -1):
            x0, x1 = sorted((x - out * (p.SKIN_BASE_TAB_IN - 0.3), out * FAR))
            y0, y1 = s * y - p.SKIN_BASE_TAB_W / 2, s * y + p.SKIN_BASE_TAB_W / 2
            low = box(x0, x1, y0, y1, p.FLOOR_Z, p.FLOOR_Z + p.SKIN_BASE_TAB_T)
            low &= superellipsoid(**p.BASE, grow=1.5, floor=p.FLOOR_Z - 1)
            high = box(x0, x1, y0, y1, p.FLOOR_Z + p.SKIN_BASE_TAB_T - 0.4, p.FLOOR_Z + 5) & skin
            top = p.FLOOR_Z + p.SKIN_BASE_TAB_T - p.MAG_SKIN_COVER
            add += low + high
            cut += zcyl(x, s * y, p.FLOOR_Z - 1, top, hole(p.MAG_S_D + p.MAG_FIT_D))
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
            y0, y1 = sorted((s * 20, s * FAR))
            plate = box(x - w / 2, x + w / 2, y0, y1, z0 + 0.3, 145 * p.S) & head_prism(out, z0, 146 * p.S)
            plate -= head_prism(inn, z0, 146 * p.S)
            block = box(x - w / 2, x + w / 2, y0, y1, max(zs, z0) + 1.0, 145 * p.S) - head_prism(inn, z0, 146 * p.S)
            lip = box(x - w / 2, x + w / 2, y0, y1, z0 + 0.3, z0 + 0.3 + p.CAP_LIP_H) - head_prism(inn, z0, 146 * p.S)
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
            y0, y1 = sorted((s * 20, s * FAR))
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
            y0, y1 = sorted((s * 20, s * FAR))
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
            y0, y1 = sorted((s * 20, s * FAR))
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
        y0, y1 = sorted((s * (p.WELL_Y + p.WALL - grow), s * FAR))
        out += box(-p.WELL_X - grow, p.WELL_X + grow, y0, y1, 0, p.AXLE_Z + p.WHEEL_D / 2 + 4 + grow)
    return out


def _base_body(stop_l=p.MOTOR_STOP_L):
    """The base as one part, before it is split into tub and dome."""
    outer, inner = BASE_OUT(), BASE_IN()
    body = outer - inner + keel()
    body -= wells()
    # well walls, with the motor shaft hole
    for s in (1, -1):
        y0, y1 = sorted((s * p.WELL_Y, s * (p.WELL_Y + p.WALL)))
        wall = box(-p.WELL_X - p.WALL, p.WELL_X + p.WALL, y0, y1, FLOOR_TOP - 1, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        wall += box(-p.WELL_X - p.WALL, -p.WELL_X, *sorted((s * p.WELL_Y, s * FAR)), FLOOR_TOP - 1, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        wall += box(p.WELL_X, p.WELL_X + p.WALL, *sorted((s * p.WELL_Y, s * FAR)), FLOOR_TOP - 1, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        wall += box(-p.WELL_X - p.WALL, p.WELL_X + p.WALL, *sorted((s * p.WELL_Y, s * FAR)),
                    p.AXLE_Z + p.WHEEL_D / 2 + 4, p.AXLE_Z + p.WHEEL_D / 2 + 4 + p.WALL)
        body += (wall & outer)
        body -= ycyl(p.AXLE_X, *sorted((s * (p.WELL_Y - 1), s * (p.WELL_Y + p.WALL + 1))), p.AXLE_Z, hole(p.N20_SHAFT_D + 2.5))
        # open upwards in the tub: with a fixed step behind it the motor cannot slide its 10 mm shaft out through a closed hole
        body -= box(p.AXLE_X - p.SHAFT_SLOT_W / 2, p.AXLE_X + p.SHAFT_SLOT_W / 2, *sorted((s * (p.WELL_Y - 1), s * (p.WELL_Y + p.WALL + 1))), p.AXLE_Z, p.SPLIT_Z)
    keep_in = inner - wells(p.WALL)
    outer_keel = outer + keel()
    # motor cradles: the lower half of each N20 sits in a block on the floor; a clamp holds the top
    for s in (1, -1):
        y0, y1 = sorted((s * (p.MOTOR_Y1 - stop_l), s * p.MOTOR_Y1))
        cradle = box(p.AXLE_X - 11, p.AXLE_X + 11, y0, y1, FLOOR_TOP - 0.5, p.AXLE_Z)
        cradle -= n20(s, 0.15)
        for dx in (-8.5, 8.5):
            cradle -= zcyl(p.AXLE_X + dx, s * (MOTOR_Y0 + p.MOTOR_Y1) / 2, p.AXLE_Z - 8, p.AXLE_Z + 0.1, hole(1.8))
        y0, y1 = sorted((s * (p.MOTOR_Y1 - stop_l - p.MOTOR_STOP_T), s * (p.MOTOR_Y1 - stop_l)))
        body += box(p.AXLE_X - 9, p.AXLE_X + 9, y0, y1, FLOOR_TOP - 0.5, p.AXLE_Z - p.N20_BOSS_D / 2 - p.MOTOR_STOP_UNDER)
        body += cradle & keep_in
    # caster pockets
    for cx in p.CASTER_X:
        body += bd.Pos(cx, 0, 0) * caster_pocket(root=-1 if cx > 0 else 1)[0]
    # posts for the battery shelf (screwed on after the motors and the buck) and for the dome, against the walls
    posts = bd.Part()
    for x, y in p.SHELF_POSTS:
        for s in (1, -1):
            posts += zcyl(x, s * y, FLOOR_TOP - 0.5, p.SHELF_Z - p.SHELF_T, 6.5)
    for x, y in p.DOME_POSTS:
        posts += zcyl(x, y, FLOOR_TOP - 0.5, p.SPLIT_Z, p.DOME_BORE + 3.0) + zcyl(x, y, p.SPLIT_Z, FAR, 7.5)
    for x in p.BUCK_XS:
        posts += buck_seat(x)
    posts += vl53_bosses()
    body += posts & keep_in
    for x, y in p.SHELF_POSTS:
        for s in (1, -1):
            body -= zcyl(x, s * y, p.SHELF_Z - p.SHELF_T - 6, p.SHELF_Z, hole(p.SCREW_TAP_M25))
    for x, y in p.DOME_POSTS:
        seat = p.SPLIT_Z - p.DOME_SEAT
        body -= zcyl(x, y, seat, p.SPLIT_Z + 5, hole(p.M3_TAP)) + zcyl(x, y, seat, p.SPLIT_Z, p.M3_CLEAR)
        body -= bd.Pos(x, y, seat + 0.9) * bd.Cone(p.DOME_BORE / 2, p.M3_CLEAR / 2, 1.8) + zcyl(x, y, -1, seat, p.DOME_BORE)
    # pads inside the dome for the neck screws, their heads flush with the pad
    for x, y in p.NECK_SCREWS:
        zs = dome_z(x, y)
        body += zcyl(x, y, zs - p.WALL - 1.6, zs, p.M3_HEAD_D + 3.0) & outer
        body -= csk_from_below(x, y, zs - p.NECK_SCREW_GRIP, zs + 5)
    # air for the regulator
    for x, y in p.VENTS:
        for s in (1, -1):
            body -= box(x - 1, x + 1, s * y - 4, s * y + 4, 0, FLOOR_TOP + 0.5)
    # places for the edge sensors, window and screw holes of the distance sensor, cable hole at the top
    for s in (1, -1):
        add, cut = tcrt_place(s)
        body = body + (add & outer_keel) - cut
        body -= xcyl(p.VL53_X - 1, p.VL53_X + 5.2, s * p.VL53_HOLES / 2, p.VL53_Z + p.VL53_HOLE_UP, hole(p.SCREW_TAP_M25))
    w, h = p.VL53_WIN
    body -= box(p.VL53_X - 1, FAR, -w / 2, w / 2, p.VL53_Z - h / 2, p.VL53_Z + h / 2)
    body -= zcyl(p.CABLE_X, p.CABLE_Y, 70, FAR, p.CABLE_D)
    # place for a switch at the back: from inside, up to a skin that is drilled out when there is a switch
    body -= xcyl(-FAR, -40 * p.S, 0, p.VL53_Z, p.SWITCH_D) & superellipsoid(**p.BASE, grow=-p.SWITCH_SKIN)
    # skin magnets in the floor: under it a recess for each skin tab, on it a boss with the pocket, open upwards
    for x, y in p.SKIN_MAGNETS_BASE:
        out = 1 if x > 0 else -1                      # the tab runs from the skin's edge (outwards) to past the magnet
        for s in (1, -1):
            x0, x1 = sorted((x - out * p.SKIN_BASE_TAB_IN, out * FAR))
            top = p.FLOOR_Z + p.SKIN_BASE_TAB_T + 0.2
            z0 = top + p.MAG_BASE_COVER
            z1 = z0 + p.MAG_L_T + p.MAG_FIT_T
            w = p.SKIN_BASE_TAB_W / 2 + 0.3
            r0, r1 = sorted((x - out * (p.SKIN_BASE_TAB_IN + p.SKIN_BASE_ROOF_T), out * FAR))
            body += box(r0, r1, s * y - w - 0.4, s * y + w + 0.4, FLOOR_TOP - 0.5, top + p.SKIN_BASE_ROOF_T) & keep_in
            body += zcyl(x, s * y, FLOOR_TOP - 0.5, z1, p.MAG_BOSS_D) & keep_in
            body -= box(x0, x1, s * y - w, s * y + w, -1, top)
            body -= zcyl(x, s * y, z0, z1 + 3, hole(p.MAG_L_D + p.MAG_FIT_D))
    for cx in p.CASTER_X:                             # last: the magnets' roofs come up to the back caster
        body -= bd.Pos(cx, 0, 0) * caster_pocket(root=-1 if cx > 0 else 1)[1]
    return body


def dome_z(x, y):
    """Height of the dome's outer surface at (x, y)."""
    b = p.BASE
    return b["cz"] + b["ctop"] * (1 - abs((x - b["cx"]) / b["a"]) ** p.E - abs(y / b["b"]) ** p.E) ** (1 / p.E)


def csk_from_top(x, y, z0, seat, z1):
    """Cut for an M3 countersunk screw from above: clearance hole from z0, head flush at `seat`, bore up to z1."""
    cone = bd.Pos(x, y, seat - 0.75) * bd.Cone(p.M3_CLEAR / 2 + 0.0, p.M3_HEAD_D / 2, 1.5)
    return cone + zcyl(x, y, z0 - 0.01, seat, p.M3_CLEAR) + zcyl(x, y, seat, z1, p.M3_HEAD_D)


def csk_from_below(x, y, seat, z1):
    """The same from below: head flush at `seat`, the bore under it open downwards."""
    cone = bd.Pos(x, y, seat + 0.75) * bd.Cone(p.M3_HEAD_D / 2, p.M3_CLEAR / 2, 1.5)
    return cone + zcyl(x, y, seat, z1, p.M3_CLEAR) + zcyl(x, y, seat - 4, seat, p.M3_HEAD_D)


def buck(x, grow=0.0):
    g = grow
    return box(x - p.BUCK_W / 2 - g, x + p.BUCK_W / 2 + g, -p.BUCK_L / 2 - g, p.BUCK_L / 2 + g, p.BUCK_Z - g, p.BUCK_Z + p.BUCK_T + g)


def buck_seat(x):
    """Four posts under the regulator's long edges and a stop at each end, between its wire pads. The shelf is closer than
    the stops are high, so the board stays in."""
    out = bd.Part()
    w, l, z = p.BUCK_W / 2, p.BUCK_L / 2, p.BUCK_Z
    for sx in (1, -1):
        for sy in (1, -1):
            y0, y1 = sorted((sy * 5.5, sy * 9.5))
            out += box(*sorted((x + sx * (w - 1.2), x + sx * (w + 3.5))), y0, y1, FLOOR_TOP - 0.5, z)
            out += box(*sorted((x + sx * (w + 0.25), x + sx * (w + 3.5))), y0, y1, z - 0.1, z + 3.5)
    for sy in (1, -1):
        out += box(x - 3, x + 3, *sorted((sy * (l + 0.25), sy * (l + 4.0))), FLOOR_TOP - 0.5, z + 3)
    return out


def tcrt_place(s, sensor=False):
    """(add, cut) of the floor for a bare TCRT5000 pushed in from above, lenses down on a ledge; or the sensor itself."""
    l, w, z = p.TCRT_L / 2, p.TCRT_W / 2, p.KEEL_Z + p.KNOCKOUT_T
    y, f, e, zs = s * p.TCRT_Y, p.TCRT_FIT / 2, p.TCRT_LEDGE, p.KEEL_Z + p.KNOCKOUT_T + p.TCRT_LEDGE_T

    def at(g, z0, z1):
        return box(p.TCRT_X - l - g, p.TCRT_X + l + g, y - w - g, y + w + g, z0, z1)
    if sensor:
        return at(0, zs, zs + p.TCRT_H)
    return at(f + 1.4, p.KEEL_Z, zs + p.TCRT_H - 0.5), at(-e, z, zs + 0.1) + at(f, zs, 60)


def vl53(grow=0.0):
    g, x, z = grow, p.VL53_X, p.VL53_Z + p.VL53_HOLE_UP
    board = box(x - p.VL53_T - g, x + g, -7.7 - g, 7.7 + g, z - p.VL53_H / 2 - g, z + p.VL53_H / 2 + g)
    board += box(x - p.VL53_T - g, x + g, -p.VL53_L / 2 - g, p.VL53_L / 2 + g, z - 2.75 - g, z + 2.75 + g)
    return board + box(x - 0.1, x + 1.0 + g, -2.2 - g, 2.2 + g, p.VL53_Z - 1.2 - g, p.VL53_Z + 1.2 + g)


def vl53_bosses():
    """Two bosses on the front wall, growing out of it at 45 deg."""
    z, out = p.VL53_Z + p.VL53_HOLE_UP, bd.Part()
    pts = [(p.VL53_X, z - 2.8), (p.VL53_X, z + 2.8), (p.VL53_X + 10, z + 2.8), (p.VL53_X + 10, z - 12.8)]
    for s in (1, -1):
        prof = bd.make_face(bd.Polyline(*[(x, s * p.VL53_HOLES / 2, zz) for x, zz in pts], close=True))
        out += bd.extrude(prof, amount=2.9, both=True, dir=(0, 1, 0))
    return out


def _caster_ears(z0, z1, length, width):
    r, y = width / 2, (length - width) / 2
    return box(-r, r, -y, y, z0, z1) + zcyl(0, y, z0, z1, 2 * r) + zcyl(0, -y, z0, z1, 2 * r)


def caster():
    """A bought ball caster at x = 0, standing on the ground."""
    h = p.CASTER_H
    c = zcyl(0, 0, h - p.CASTER_HOUSING_H, h, p.CASTER_D) + _caster_ears(h - p.CASTER_EAR_H, h, p.CASTER_L, p.CASTER_EAR_W)
    return c + bd.Pos(0, 0, p.CASTER_BALL_D / 2) * bd.Rot(90, 0, 0) * bd.Sphere(p.CASTER_BALL_D / 2)


def caster_pocket(h=p.CASTER_H + p.CASTER_LIFT, root=1):
    """(add, cut) of the floor for a caster at x = 0: a pocket open downwards, its roof (at z = h) on the caster's
    mounting face, its mouth flared for the first layer's squash, and a click finger behind each ear, rooted at the
    `root` side in x."""
    z, t = p.KEEL_Z, 2 * p.CASTER_WALL
    d, l, w = p.CASTER_POCKET_D, p.CASTER_POCKET_L, p.CASTER_POCKET_EAR
    add = zcyl(0, 0, z, h + p.CASTER_ROOF, d + t) + _caster_ears(z, h + p.CASTER_ROOF, l + t, w + t)
    cut = zcyl(0, 0, 0, h, d) + _caster_ears(0, h, l, w)
    for k, g in ((1, 0.8), (2, 0.4)):
        cut += zcyl(0, 0, 0, z + 0.2 * k, d + g) + _caster_ears(0, z + 0.2 * k, l + g, w + g)
    r, top = p.CASTER_HEAD_W / 2, h + p.CASTER_ROOF + 0.2
    keep = bd.Part()
    y0, y1, end = l / 2, l / 2 + p.CLICK_T, w / 2 + 0.6            # the finger's faces and its free end
    tip = p.CASTER_L / 2 - p.CLICK_BITE
    a = y0 - tip
    for s in (1, -1):
        cut += box(-r, r, *sorted((s * (p.CASTER_HOLES[0] / 2 - r), s * (p.CASTER_HOLES[1] / 2 + r))), h - 1, top)
        cut += box(*sorted((-root * (end + 0.8), root * p.CLICK_L)), *sorted((s * (y0 - p.CLICK_SLIT), s * (y1 + p.CLICK_ROOM))), 0, p.CLICK_TOP + 0.6)
        cut += box(-w / 2 - 1.7, w / 2 + 1.7, *sorted((s * (y0 - 0.45), s * (y1 + 0.1))), p.CLICK_TOP + 0.3, top)     # no end wall over the finger: nothing to support there
        keep += box(*sorted((-root * end, root * (p.CLICK_L + 1))), *sorted((s * y0, s * y1)), z, p.CLICK_TOP)
        # the nub: 45 deg below, to push the caster in, and 45 deg above, so that it holds ears of any height and still lets go
        lead = p.CLICK_TIP_Z - z
        pts = [(s * (y0 + 0.5), z), (s * (tip + lead), z), (s * tip, p.CLICK_TIP_Z), (s * y0, p.CLICK_TIP_Z + a), (s * (y0 + 0.5), p.CLICK_TIP_Z + a)]
        prof = bd.make_face(bd.Polyline(*[(0, y, zz) for y, zz in pts], close=True))
        keep += bd.extrude(prof, amount=2.5, both=True, dir=(1, 0, 0))
    return add, cut - keep


def battery():
    """The holder with its two cells and its solder tabs, at both ends."""
    x0, x1, z = p.BATT_X - p.BATT_L / 2, p.BATT_X + p.BATT_L / 2, p.BATT_Z
    b = box(x0, x1, -p.BATT_W / 2, p.BATT_W / 2, z, z + p.BATT_RIM_H)
    c = (p.BATT_TAB_GAP + p.BATT_TAB_W) / 2
    for s in (1, -1):
        b += xcyl(p.BATT_X - 33, p.BATT_X + 33, s * c, z + p.BATT_H - 9.25, 18.5)
        b += box(x0 - p.BATT_TAB_L, x1 + p.BATT_TAB_L, *sorted((s * (c - p.BATT_TAB_W / 2), s * (c + p.BATT_TAB_W / 2))), z, z + 1)
    return b


def battery_shelf():
    """Plate over the motors and the buck, screwed to four posts in the tub. The battery holder lies on two ledges and two
    blocks, between low rails that leave its tabs free at both ends. Each block has a tunnel for a battery_nut, laid in the open
    groove beside it and slid in under the holder's hole, for an M2 x 6 or x 8 from above."""
    z0, z1, zb = p.SHELF_Z - p.SHELF_T, p.SHELF_Z, p.BATT_Z
    s = box(-56, 61, -41, 41, z0, z1)
    for y in (1, -1):
        s -= box(-12, 12, *sorted((y * 4, y * 40)), z0 - 1, z1 + 1)
    w, x0, x1 = p.BATT_W / 2 + 0.4, p.BATT_X - 33, p.BATT_X + 33          # some holders have a peg below, 36 mm from the middle
    for y in (1, -1):
        s += box(x0, x1, *sorted((y * (w - 3), y * (w + 1.6))), z0 + 1.6, zb)
        s += box(x0, x1, *sorted((y * w, y * (w + 1.6))), z0 + 1.6, zb + 3)
    for y in (1, -1):                                                      # they cross the windows as bridges, clear of the clamps
        s -= box(-12, 12, *sorted((y * 10, y * 30)), z0 - 1, z1 + 1.2)
    for e in (1, -1):
        def span(a, b):                                                    # distances from the holder's end, inwards
            return sorted((p.BATT_X + e * (p.BATT_L / 2 - a), p.BATT_X + e * (p.BATT_L / 2 - b)))
        (near, far), (_, nw, nh) = p.BATT_HOLE, p.BATT_NUT
        s += box(*span(-2.0, far + 4), -4.5, 4.5, z0, zb) + box(*span(-2.0, -0.4), -4.5, 4.5, z0, zb + 3)
        s -= box(*span(near, far), -1.5, 1.5, z0 - 1, zb + 1)
        for a in (near, far):
            s -= zcyl(span(a, a)[0], 0, z0 - 1, zb + 1, 3.0)
        s -= box(*span(near - p.BATT_NUT[0] / 2, far + 12.5), -nw / 2 - 0.2, nw / 2 + 0.2, zb - 6.2, zb - 6.2 + nh + 0.3)
        s -= box(*span(far + 4, far + 12.5), -nw / 2 - 0.2, nw / 2 + 0.2, zb - 6.2, zb + 1)
    # it goes down past the tub's lip
    s &= bd.extrude(_outline(-p.WALL - p.LIP - 0.6, p.SPLIT_Z + 3), amount=30, dir=(0, 0, -1))
    for y in (1, -1):
        s -= box(-p.WELL_X - p.WALL - 0.5, p.WELL_X + p.WALL + 0.5, *sorted((y * (p.WELL_Y - 0.5), y * 60)), z0 - 1, z1 + 5)
        for x, yy in p.SHELF_POSTS:
            top = np.array([x, y * yy, z1])
            s -= _countersink(top, np.array([0, 0, 1.0]), 0.0)
    for x, y in p.DOME_POSTS:
        s -= zcyl(x, y, z0 - 1, z1 + 5, p.DOME_BORE + 4.0)
    s -= box(p.VL53_X - p.VL53_T - 4, FAR, -p.VL53_L / 2 - 1, p.VL53_L / 2 + 1, z0 - 10, z1 + 20)     # it goes down past the distance sensor
    return max(s.solids(), key=lambda q: q.volume)           # without the crumbs the cuts leave


def battery_nut():
    """Sliding nut for an M2 screw, with a wide mouth on top to guide it."""
    l, w, h = p.BATT_NUT
    n = box(-l / 2, l / 2, -w / 2, w / 2, 0, h) - zcyl(0, 0, -1, h + 1, hole(1.8))
    return n - bd.Pos(0, 0, h - 0.5) * bd.Cone(hole(1.8) / 2, hole(1.8) / 2 + 1.0, 1.0)


def _outline(grow, z, npts=144):
    """The base's horizontal section at height z, grown by `grow`, as a face."""
    b = p.BASE
    k = (1 - (abs(z - b["cz"]) / ((b["ctop"] if z > b["cz"] else b["cbot"]) + grow)) ** p.E) ** (1 / p.E)
    u = np.linspace(0, 2 * math.pi, npts, endpoint=False)
    pts = [bd.Vector(b["cx"] + (b["a"] + grow) * k * _sp(math.cos(t), 2 / p.E), (b["b"] + grow) * k * _sp(math.sin(t), 2 / p.E), z) for t in u]
    return bd.Face(bd.Wire([bd.Edge.make_spline(pts, periodic=True)]))


def _facets(grow, z, inset=0.0, at=None):
    """The same section as a 96-sided polygon, each side moved in by `inset`, drawn at height `at`: lofts between these
    are safer than between splines."""
    q = np.array([(v.X, v.Y) for v in _outline(grow, z).edge().positions([k / 96 for k in range(96)])])
    t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    n = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]
    if ((q - q.mean(0)) * n).sum() < 0:
        n = -n
    q = q - inset * n
    return bd.make_face(bd.Polyline(*[(x, y, z if at is None else at) for x, y in q], close=True))


def keel():
    """The thicker floor under the base, its sides leaning in at 45 deg so that it needs no supports, open where the
    skins' tabs go."""
    d = p.FLOOR_Z - p.KEEL_Z
    out = bd.loft([_facets(0, p.FLOOR_Z, 0.05, p.FLOOR_Z + 0.3), _facets(0, p.FLOOR_Z, d + 0.05, p.KEEL_Z)], ruled=True)
    g = p.KEEL_TAB_GAP
    for x, y in p.SKIN_MAGNETS_BASE:
        o = 1 if x > 0 else -1
        for s in (1, -1):
            out -= box(*sorted((x - o * (p.SKIN_BASE_TAB_IN + g), o * FAR)), s * y - p.SKIN_BASE_TAB_W / 2 - g, s * y + p.SKIN_BASE_TAB_W / 2 + g, 0, p.FLOOR_Z)
    return out


def base_parts():
    """(tub, dome): the base split at SPLIT_Z, with a lip on the tub that the dome sits over."""
    body = _base_body()
    below = box(-FAR, FAR, -FAR, FAR, -1, p.SPLIT_Z)
    tub = body & below
    dome = body - below
    lip = (superellipsoid(**p.BASE, grow=-p.WALL + 0.01, floor=p.FLOOR_Z) - superellipsoid(**p.BASE, grow=-p.WALL - p.LIP, floor=p.FLOOR_Z))
    lip = lip & box(-FAR, FAR, -FAR, FAR, p.SPLIT_Z - 1, p.SPLIT_Z + 3) - wells(p.WALL)
    tub += lip
    # under it the wall thickens at 45 deg, so that the lip prints without supports
    a, b, e = p.SPLIT_Z - 1 - p.LIP, p.SPLIT_Z - 1, 0.15         # e: the pieces overlap, they do not just touch
    ring = bd.extrude(_facets(-p.WALL + 0.6, a - e), amount=p.LIP + 2 * e, dir=(0, 0, 1))
    tub += ring - bd.loft([_facets(-p.WALL + e, a - e), _facets(-p.WALL - p.LIP - e, b + e)]) - wells(p.WALL)
    # room for the lip only: the posts and the well walls run on down to the split
    room = superellipsoid(**p.BASE, grow=-p.WALL + 0.25, floor=p.FLOOR_Z) - superellipsoid(**p.BASE, grow=-p.WALL - p.LIP - 0.3, floor=p.FLOOR_Z)
    dome -= room & box(-FAR, FAR, -FAR, FAR, p.SPLIT_Z - 1, p.SPLIT_Z + 3.2) - wells(p.WALL - 0.3)
    return tub, dome


def motor_clamp():
    """Strap over the left N20's top half, two M2 screws into the cradle (mirror for the right)."""
    y0, y1 = MOTOR_Y0 + 1, p.MOTOR_Y1
    c = box(p.AXLE_X - 11, p.AXLE_X + 11, y0 + 6, y1 - 4, p.AXLE_Z + 0.2, p.AXLE_Z + p.N20_H / 2 + 0.15 + p.CLAMP_T)
    c -= n20(1, 0.15)
    for dx in (-8.5, 8.5):
        c -= zcyl(p.AXLE_X + dx, (y0 + y1) / 2, p.AXLE_Z - 1, p.AXLE_Z + 10, hole(2.3))
    return c


def n20_back(side=1):
    """An N20 as it really ends at the back: body, bearing boss and terminals (n20() is the room left for it)."""
    y = p.MOTOR_Y1 - p.N20_BODY_L
    m = box(p.AXLE_X - p.N20_W / 2, p.AXLE_X + p.N20_W / 2, *sorted((side * y, side * p.MOTOR_Y1)), p.AXLE_Z - p.N20_H / 2, p.AXLE_Z + p.N20_H / 2)
    m += ycyl(p.AXLE_X, *sorted((side * (y - p.N20_BOSS_L), side * y)), p.AXLE_Z, p.N20_BOSS_D)
    for x in (-p.N20_TERM_X, p.N20_TERM_X):
        m += box(x - 0.3, x + 0.3, *sorted((side * (y - p.N20_TERM_L), side * y)), p.AXLE_Z - 1, p.AXLE_Z + 1)
    return m


# ------------------------------------------------------------------ neck


def collar():
    """The cup on top of the saddle that hides the cables (see COLLAR_OUT in params.py)."""
    def ell(d, z):
        return bd.Pos(8 * p.S, 0, z) * bd.Ellipse(28 * p.S + d, 34 * p.S + d)
    z1 = p.NECK_TOP - p.COLLAR_T
    zf = z1 + p.COLLAR_OUT                                   # end of the flare
    d, t = p.COLLAR_OUT, p.COLLAR_T
    cup = bd.loft([ell(-0.5, z1 - 0.5), ell(d, zf)], ruled=True) + bd.extrude(ell(d, zf), amount=p.COLLAR_TOP - zf)
    cup -= bd.loft([ell(-1.0, p.NECK_TOP), ell(d - t, p.NECK_TOP + d - t + 1.0)], ruled=True)
    cup -= bd.extrude(ell(d - t, p.NECK_TOP + d - t + 1.0), amount=30)
    head = HEAD_OUT(p.COLLAR_GAP)
    for k in range(9):
        cup -= rot_y(head, -p.TILT_DOWN + k * (p.TILT_UP + p.TILT_DOWN) / 8, p.PIVOT_X, p.PIVOT_Z)
    return cup


def neck(grow=0.0, cup=True):
    """Saddle on the dome, held by the dome screws, with two arms up to the tilt axis and the link pin.
    grow: a fattened copy, to cut the head's slots with clearance."""
    g = grow
    out = BASE_OUT()
    saddle = bd.Pos(8 * p.S, 0, 48 * p.S) * bd.extrude(bd.Ellipse(28 * p.S + g, 34 * p.S + g), amount=p.NECK_TOP + g - 48 * p.S)
    saddle = saddle - out
    saddle = saddle - wells(p.WALL)
    arms = bd.Part()
    for s in (1, -1):
        # diagonal from the saddle out to the arm slab, then straight up to the axis
        foot_y, top_z = s * 22 * p.S, 76 * p.S
        pts = [(foot_y - s * (2 + g), p.NECK_TOP - 4), (foot_y + s * (2 + g), p.NECK_TOP - 4),
               (s * (p.ARM_Y1 + g), top_z), (s * (p.ARM_Y1 + g), p.PIVOT_Z + 7 + g),
               (s * (p.ARM_Y0 - g), p.PIVOT_Z + 7 + g), (s * (p.ARM_Y0 - g), top_z + 4)]
        prof = bd.Polyline(*[(y, z) for y, z in pts], close=True)
        face = bd.make_face(bd.Plane.YZ * prof)
        arm = bd.extrude(face, amount=p.ARM_W / 2 + g, both=True)
        arm += ycyl(p.PIVOT_X, s * (p.ARM_Y0 - g), s * (p.ARM_Y1 + g), p.PIVOT_Z, p.ARM_W + 4 + 2 * g)
        arm -= ycyl(p.PIVOT_X, s * (p.ARM_Y0 - 1), s * (p.ARM_Y1 + 1), p.PIVOT_Z, hole(2.6))  # M3 into the arm
        arms += arm
    if g == 0 and cup:
        arms += collar()
    nx, nz = p.NECK_PIN
    y0 = link_y()[1]
    post = box(nx - 4 - g, nx + 4 + g, y0 + 0.3 - g, y0 + 5 + g, 52 * p.S, nz + 4 + g) - out
    post += ycyl(nx, y0 + 0.3 - g, y0 + 5 + g, nz, 8 + 2 * g)
    post -= ycyl(nx, y0 - 1, y0 + 6, nz, hole(1.8))                                          # M2 pin
    part = saddle + arms + post
    if g == 0:
        for x, y in p.NECK_SCREWS:                    # M3 from inside the dome; blind, 1 mm short of the top
            part -= zcyl(x, y, 50, p.NECK_TOP - 1.0, hole(p.M3_TAP))
        part -= zcyl(p.CABLE_X, p.CABLE_Y, 50, FAR, p.CABLE_D)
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
    """Room for the Pi 4 + Crickit standing across the head, USB ports at +Y. The Pi's underside sits on the posts at the back of this
    box and the Crickit faces the front, its 40-pin header at the top (src/check_pi_fit.py has the two boards in detail)."""
    g = grow
    stack = box(p.PI_BOARD_X - p.STACK_BACK - g, p.PI_BOARD_X + 4 + g, p.PI_Y0 - p.PI_L / 2 - g, p.PI_Y0 + p.PI_L / 2 + 3 + g, p.PI_Z0 - g, p.PI_Z0 + p.PI_W + g)
    return stack


def pi_holes():
    """(y, z) of the four Pi mounting holes, counted from the board end away from the USB ports."""
    return [(p.PI_Y0 - p.PI_L / 2 + hy, p.PI_Z0 + hz) for hy, hz in p.PI_HOLES]


def eye_board(s, grow=0.0, x0=None, x1=None):
    """Outline of an eye's board (side s), from x0 to x1 (default: its own thickness)."""
    x0 = p.EYE_BOARD_X - p.EYE_BOARD_T - grow if x0 is None else x0
    x1 = p.EYE_BOARD_X + grow if x1 is None else x1
    z0 = p.EYE_Z + p.EYE_CENTRE_L - p.EYE_BOARD_L
    y0, y1 = s * p.EYE_Y - p.EYE_BOARD_W / 2, s * p.EYE_Y + p.EYE_BOARD_W / 2
    b = box(x0, x1, y0 - grow, y1 + grow, z0 - grow, z0 + p.EYE_BOARD_L + grow)
    return bd.fillet(b.edges().filter_by(bd.Axis.X), p.EYE_BOARD_R + grow)


def eyes(grow=0.0):
    """The two displays: board, glass with its flex tab in front, microSD socket and (cut) pins behind."""
    g, bx, bk = grow, p.EYE_BOARD_X, p.EYE_BOARD_X - p.EYE_BOARD_T
    top = p.EYE_Z + p.EYE_CENTRE_L
    out = bd.Part()
    for s in (1, -1):
        y = s * p.EYE_Y
        out += eye_board(s, g)
        out += xcyl(bx, bx + p.EYE_GLASS_T + g, y, p.EYE_Z, p.EYE_GLASS_D + 2 * g)
        out += box(bx, bx + p.EYE_GLASS_T + g, y - p.EYE_TAB_W / 2 - g, y + p.EYE_TAB_W / 2 + g, p.EYE_Z - p.EYE_TAB_L - g, p.EYE_Z)
        a, b, w, t = p.EYE_SD
        # with the pins up, the socket opens on the robot's left
        out += box(bk - t - g, bk, y + p.EYE_BOARD_W / 2 - 15 - g, y + p.EYE_BOARD_W / 2 + g, top - b - g, top - a + g)
        out += box(bk - p.EYE_PIN_X - g, bk, y - 10.2 - g, y + 10.2 + g, top - p.EYE_PIN_L - 1.3 - g, top - p.EYE_PIN_L + 1.3 + g)
    return out


def eye_screws():
    """(y, z) of the display screws: three a side."""
    top = p.EYE_Z + p.EYE_CENTRE_L
    return [(s * (p.EYE_Y + side * w), top - l) for s in (1, -1) for l, w, side in p.EYE_HOLES]


def mic(grow=0.0):
    """MAX9814 board: capsule towards the left wall, the board and its parts behind it."""
    g, y = grow, p.MIC_CAP_Y - p.MIC_CAP_L
    out = ycyl(p.MIC_X, y, p.MIC_CAP_Y + g, p.MIC_CAP_Z, p.MIC_CAP_D + 2 * g)
    return out + box(p.MIC_X + p.MIC_IN - p.MIC_L - g, p.MIC_X + p.MIC_IN + g, y - p.MIC_BACK_T - g, y + g,
                     p.MIC_CAP_Z - p.MIC_W / 2 - g, p.MIC_CAP_Z + p.MIC_W / 2 + g)


def pico(grow=0.0):
    """Raspberry Pi Pico with its headers soldered, under the top of the head: parts up, pins down, USB at +Y."""
    g, x, z, end = grow, p.PICO_X, p.PICO_Z, p.PICO_L / 2
    top = z + p.PICO_T
    out = box(x - p.PICO_W / 2 - g, x + p.PICO_W / 2 + g, -end - g, end + g, z - g, top + g)
    out += box(x - 6.5 - g, x + 6.5 + g, -end + 4 - g, end - 7 + g, top, top + p.PICO_PARTS + g)
    out += box(x - p.PICO_USB_W / 2 - g, x + p.PICO_USB_W / 2 + g, end - 7, end + p.PICO_USB_OUT + g, top, top + p.PICO_PARTS + g)
    for s in (1, -1):
        r = x + s * p.PICO_ROW
        out += box(r - 1.0 - g, r + 1.0 + g, -end + 0.4, end - 0.4, top, top + p.PICO_SOLDER + g)
        out += box(r - 1.27 - g, r + 1.27 + g, -end + 0.1, end - 0.1, z - p.PICO_HEADER_T - g, z)
        out += box(r - 0.35 - g, r + 0.35 + g, -end + 1, end - 1, z - p.PICO_PIN_L - g, z)
    return out


def pico_carrier():
    """What holds the Pico: a bar between its header rows, with two lips at the USB end and a hook that bends at the other.

    It prints standing on the side that meets the bosses (-X down), so the hook bends along its layers.
    """
    w, z, end = p.CARRIER_W / 2, p.PICO_Z, p.PICO_L / 2
    x0, x1 = p.PICO_X - w, p.PICO_X + w
    z0, top = z - 8.5, z + p.PICO_T + 0.25            # its underside; the underside of the lips
    ys, zs = p.CARRIER_SCREW
    c = box(x0, x1, -ys - 4, ys + 4, z0, z0 + p.CARRIER_FLOOR)
    c += box(x0, x1, -end + 1.3, -end + 4.5, z0, z) + box(x0, x1, end - 3.5, end + 0.3, z0, z)      # the board rests here
    c += box(x0, x1, end + 0.3, end + 2.3, z0, top + 1.3) + box(x0, x1, end - 0.8, end + 2.3, top, top + 1.3)
    # the hook: an arm 0.9 mm thick (about 12 N to click in, 1.4 % strain) and a nose with a ramp the board pushes it back with
    nose = bd.Plane.YZ * bd.Polygon((-end - 0.3, top), (-end + 0.9, top), (-end - 0.3, top + 1.8), align=None)
    c += box(x0, x1, -end - 1.2, -end - 0.3, z0, top + 1.8) + bd.Pos(x0, 0, 0) * bd.extrude(nose, x1 - x0, dir=(1, 0, 0))
    # room for the USB shell and the pads at the other end; the sides slope so nothing prints over air
    g, zt = p.PICO_USB_W / 2 + 0.4, z + p.PICO_T
    gap = bd.Plane.XZ * bd.Polygon((p.PICO_X - g, zt - 0.3), (p.PICO_X + g, zt - 0.3), (p.PICO_X + g + 2.3, zt + 2.9), (p.PICO_X - g, zt + 2.9), align=None)
    c -= bd.extrude(gap, 40, both=True)
    for s in (1, -1):
        y0, y1 = sorted((s * (end + (2.2 if s > 0 else 2.9)), s * (ys + 4)))     # the hook keeps room to bend
        c -= box(x0 + p.CARRIER_TAB_T, x1 + 1, y0, y1, z0 - 1, z0 + 9)
        c += box(x0, x0 + p.CARRIER_TAB_T, y0, y1, z0, zs + 3.5)
        c -= xcyl(x0 - 1, x1, s * ys, zs, hole(2.5))
        cone = bd.Plane(origin=(x0 + p.CARRIER_TAB_T, s * ys, zs), z_dir=(-1, 0, 0)) * bd.Cone(2.7, 1.2, 1.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        c -= cone
    return c


def camera(grow=0.0):
    """Pi camera v1 (Rev 1.3): board, connector behind its lower edge, flex plug, sensor module and lens in front."""
    g, x = grow, p.CAM_FACE_X
    c = box(x - p.CAM_PCB_T - g, x + g, -p.CAM_W / 2 - g, p.CAM_W / 2 + g, p.CAM_Z - p.CAM_BELOW - g, p.CAM_Z + p.CAM_ABOVE + g)
    c += box(x - p.CAM_PCB_T - p.CAM_CONN_T - g, x, -10.5 - g, 10.5 + g, p.CAM_Z - p.CAM_BELOW - g, p.CAM_Z - p.CAM_BELOW + p.CAM_CONN_H + g)
    h = p.CAM_HOUSING / 2 + g
    c += box(x - 0.5, x + p.CAM_HOUSING_L + g, -h, h, p.CAM_Z - h, p.CAM_Z + h)
    c += box(x - 0.5, x + 1 + g, -4 - g, 4 + g, p.CAM_Z + 7.9 - g, p.CAM_Z + 12.9 + g)      # the module's flex plug
    return c + xcyl(x, x + p.CAM_LENS_L + g, 0, p.CAM_Z, p.CAM_LENS_D + 2 * g)


def camera_front():
    """The small parts on the front of the camera's board: all of it but a pad around each screw hole."""
    w = p.CAM_W / 2 + 0.3
    out = box(p.CAM_FACE_X - 0.5, p.CAM_FACE_X + p.CAM_PARTS_T, -w, w, p.CAM_Z - p.CAM_BELOW - 0.3, p.CAM_Z + p.CAM_ABOVE + 0.3)
    for y, z in p.CAM_HOLES:
        for s in (1, -1):
            out -= box(0, 60, *sorted((s * (y - p.CAM_PAD / 2), s * 20)), p.CAM_Z + z - p.CAM_PAD / 2, p.CAM_Z + z + p.CAM_PAD / 2)
    return out


def camera_room():
    """What the camera's mount leaves free: the camera, and everything behind the board so it goes in from there."""
    return camera(0.3) + box(0, p.CAM_FACE_X, -p.CAM_W / 2 - 0.3, p.CAM_W / 2 + 0.3, p.CAM_Z - p.CAM_BELOW - 0.3, p.CAM_Z + p.CAM_ABOVE + 0.3)


SPEAKER_X0 = -p.HEAD["a"] + p.HEAD_WALL + 1.2      # the speaker's front, against the back of its cup


def speaker(grow=0.0):
    return (xcyl(SPEAKER_X0 - grow, SPEAKER_X0 + p.SPEAKER_RIM_T + grow, 0, p.SPEAKER_Z, p.SPEAKER_D + 2 * grow)
            + xcyl(SPEAKER_X0, SPEAKER_X0 + p.SPEAKER_T + grow, 0, p.SPEAKER_Z, p.SPEAKER_BACK_D + 2 * grow))


def neck_sweep_in_head(grow=1.2, steps=24):
    """The neck (arms, pin post, saddle) as the head sees it over the whole tilt range, with clearance."""
    fixed = neck(grow, cup=False)                    # the cup stays outside the head: see check_clearance.py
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


def head_cable_hole(grow=0.0):
    """Cut under the head for the cables that come up through the neck."""
    x = p.HEAD_CABLE_X - p.HEAD_CABLE_BACK - grow              # its back is straight: behind it the wires would show over the collar
    return zcyl(p.HEAD_CABLE_X, p.HEAD_CABLE_Y, 60 * p.S, 86 * p.S, p.CABLE_D + 2 * grow) & box(x, x + 40, -FAR, FAR, 0, 120)


def gusset(face, towards, length=26.0):
    """Material under an inside feature of the head, so that it grows out of the wall at 45 deg as the back prints (+x
    up) and does not start in mid-air: `face` (its underside, or the end disc of a boss lying on its side) swept down
    and towards the wall, `towards` being the (y, z) direction of that wall. Clip it to the inside of the shell."""
    u = np.array(towards, float)
    u /= np.linalg.norm(u)
    d = np.array([-1.0, *u]) / 2 ** 0.5
    return bd.extrude(face, amount=length, dir=tuple(map(float, d)))


def undersides(part):
    """The flat faces of `part` that look down as the back of the head prints."""
    return [f for f in part.faces() if f.geom_type == bd.GeomType.PLANE and f.normal_at().X < -0.99]


def head_break_away():
    """Break-away support for the one inside feature with no room for a gusset: the servo's front block, 21 mm over the
    rear one with the servo's own place in between. Two walls and a tie, 0.2 mm off both blocks; it snaps out sideways
    through the open back before the servo goes in."""
    x0, x1 = servo_x()
    lo, hi = x0 - p.SERVO_TAB_L / 2 + 3 + 0.2, x1 + p.SERVO_TAB_L / 2 - 3 - 0.2
    ty, t = p.SERVO_Y0 + p.SERVO_TAB_Z, 0.8
    top = p.SERVO_SHAFT[1] + p.SERVO_W / 2 + p.SERVO_BLOCK_EXTRA
    out = bd.Part()
    for z in (top - 1.0, top - 7.0):
        out += box(lo, hi + 1.0, ty + 0.2, ty + 7.8, z - t / 2, z + t / 2)
    out += box(lo, hi + 1.0, ty + 3.6, ty + 3.6 + t, top - 7.0, top - 1.0)
    # its top follows the block's stepped underside, one layer below it
    blk = box(hi + 0.2, hi + 6.2, ty, ty + 8, 60 * p.S, top) - servo(0.2)
    return out - blk - bd.Pos(-0.2, 0, 0) * blk


def head_shell():
    """The head in one piece: shell, windows, mounts and the slots the neck and link move through."""
    outer, inner = HEAD_OUT(), HEAD_IN()
    h = outer - inner
    keep = inner
    moving = neck_sweep_in_head() + link_sweep_in_head() + horn_sweep()
    # eye windows and bezels
    for s in (1, -1):
        h -= xcyl(0, FAR, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
        # a short bezel from the shell back to just ahead of the glass
        ring = xcyl(p.EYE_BOARD_X + p.EYE_GLASS_T + 0.4, FAR, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D + 4)
        ring -= xcyl(0, FAR, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
        h += (ring & keep) - camera_room()
    # the displays are screwed from behind (M3 x 6) to posts that stand on the inside of the face
    for y, z in eye_screws():
        post = xcyl(p.EYE_BOARD_X, FAR, y, z, p.EYE_BOSS_D) & outer
        h += post - camera_room() - camera_front() - eyes(0.3)
    # camera: lens hole and a mount the board is screwed to from behind (M2)
    h -= xcyl(0, FAR, 0, p.CAM_Z, 9)
    cam = box(p.CAM_FACE_X - p.CAM_PCB_T, FAR, -p.CAM_W / 2 - 2, p.CAM_W / 2 + 2, p.CAM_Z - p.CAM_BELOW - 1, p.CAM_Z + p.CAM_ABOVE + 2)
    cam -= camera_room() + camera_front() + eyes(0.3)
    cam -= xcyl(0, FAR, 0, p.CAM_Z, 9)
    for s in (1, -1):
        cam -= xcyl(0, FAR, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
    h += cam & keep
    h -= camera(0.3) + (camera_front() & keep)
    for y, z in p.CAM_HOLES:
        for s in (1, -1):
            h -= xcyl(p.CAM_FACE_X - 1, p.CAM_FACE_X + 3, s * y, p.CAM_Z + z, hole(1.6))
    # behind the displays the way in stays open: they go in from the back of the face
    for s in (1, -1):
        h -= eye_board(s, 0.3, p.EYE_BOARD_X - p.EYE_BOARD_T - 0.5, p.EYE_BOARD_X)
    for y, z in eye_screws():                            # blind: at least 0.8 mm of the face stays over the tip
        h -= xcyl(p.EYE_BOARD_X - 1, p.EYE_BOARD_X + 5.0, y, z, hole(p.M3_TAP))
    # speaker grille and ring at the back
    # The ring is a cup open towards the inside of the head, so the speaker goes in from there; the grille
    # goes through the shell and the cup's back.
    grille = bd.Part()
    for dy in (-10, -5, 0, 5, 10):
        for dz in (-10, -5, 0, 5, 10):
            if dy * dy + dz * dz <= 120:
                grille += xcyl(-FAR, -20 * p.S, dy, p.SPEAKER_Z + dz, 3)
    x0 = SPEAKER_X0
    bore = hole(p.SPEAKER_D + 0.2)
    ring = xcyl(x0 - 3, x0 + p.SPEAKER_CUP, 0, p.SPEAKER_Z, bore + 3.2) - xcyl(x0, x0 + 9, 0, p.SPEAKER_Z, bore)
    # its solder pads are at the frame's edge, behind: that side of the cup is low, for the solder and the wires
    ring -= box(x0 + p.SPEAKER_RIM_T, x0 + 9, -p.SPEAKER_NOTCH / 2, p.SPEAKER_NOTCH / 2, p.SPEAKER_Z - 40, p.SPEAKER_Z)
    h += ring & keep
    h -= grille
    # bosses for the tray that carries the boards
    for y, z in p.TRAY_SCREWS:
        h += xcyl(-FAR, p.TRAY_X, y, z, 8.0) & keep
        h -= xcyl(p.TRAY_X - 6, p.TRAY_X + 1, y, z, hole(p.SCREW_TAP_M25))
    # servo cradle: blocks under the tabs, M2 holes
    sx, sz = p.SERVO_SHAFT
    x0, x1 = servo_x()
    ty = p.SERVO_Y0 + p.SERVO_TAB_Z
    for x in (x0 - p.SERVO_TAB_L / 2, x1 + p.SERVO_TAB_L / 2):
        blk = box(x - 3, x + 3, ty, ty + 8, 60 * p.S, sz + p.SERVO_W / 2 + p.SERVO_BLOCK_EXTRA) - servo(0.2) - pi_stack(0.5)
        blk -= ycyl(x, ty - 1, ty + 9, sz + p.SERVO_BLOCK_EXTRA, hole(1.8))     # the tab holes move with the tabs
        h += blk & keep
        if x < 0:                                     # the front block has the servo below it: head_break_away
            for f in undersides(blk):
                h += gusset(f, (0, -1)) & keep
        else:                                         # up to the servo it leans on the floor of the head
            floor = p.HEAD['cz'] - p.HEAD['cbot'] + 2.6
            f = bd.Plane(origin=(x - 3, ty + 4, floor), z_dir=(-1, 0, 0)) * bd.Rectangle(2 * (sz - p.SERVO_W / 2 - 0.8 - floor), 8)
            h += gusset(f.faces()[0], (0, -1)) & keep
    h -= servo(0.3)                                   # relief where a tab corner meets the curved floor
    # pivot bosses on the inside of the walls, M3 shoulder screw from outside
    for s in (1, -1):
        y0, y1 = sorted((s * (p.ARM_Y1 + 0.5), s * FAR))
        boss = ycyl(p.PIVOT_X, y0, y1, p.PIVOT_Z, p.PIVOT_BOSS_D)
        h += boss & outer
        h += gusset(boss.faces().sort_by(bd.Axis.Y)[0 if s > 0 else -1], (s, 0)) & outer
        h -= ycyl(p.PIVOT_X, *sorted((s * 40, s * FAR)), p.PIVOT_Z, hole(3.3))
    # joining bosses across the face/back split: screwed from the front, under the mask
    for y, z in p.JOINTS:
        b = xcyl(p.HEAD_SPLIT_X - 6, p.HEAD_SPLIT_X + 6, y, z, 7.5)
        if z < 90 * p.S:                                    # it stands clear of the shell: a web down to it
            b += box(p.HEAD_SPLIT_X - 6, p.HEAD_SPLIT_X + 6, y - 3.75, y + 3.75, 70 * p.S, z)
        if z > 150 * p.S:                                   # the Pico passes under the top one as the tray goes in
            b -= box(p.HEAD_SPLIT_X - 7, p.HEAD_SPLIT_X, y - 5, y + 5, 0, z - 2.4)
        elif y:                                             # and the Pi's USB plug past the left one
            b -= box(p.HEAD_SPLIT_X - 7, p.HEAD_SPLIT_X, *sorted((y - math.copysign(2.9, y), 0)), z - 5, z + 5)
        h += (b & keep) - eyes(0.3)
        for f in [q for q in undersides(b) if q.center().X < p.HEAD_SPLIT_X - 1]:
            h += gusset(f, (0, -1) if z < 90 * p.S else (y, 0) if y else (0, 1), 26.0) & keep
        h -= xcyl(p.HEAD_SPLIT_X - 5, p.HEAD_SPLIT_X, y, z, hole(p.SCREW_TAP_M25))
        h -= _countersink(np.array([p.JOIN_SEAT_X, y, z]), np.array([1.0, 0, 0]), 0.0)
        h -= xcyl(p.JOIN_SEAT_X, FAR, y, z, 6.0)
    # slots for the neck arms, the link pin post and the dome top over the whole tilt range
    h -= moving
    # cables from the base, beside the servo; the nape / hood has the same hole
    h -= head_cable_hole()
    # mic: a sleeve for the capsule behind the hole in the left side (a drop of hot glue on the board)
    y = p.MIC_CAP_Y - p.MIC_CAP_L
    sleeve = ycyl(p.MIC_X, y + 1.5, FAR, p.MIC_CAP_Z, p.MIC_CAP_D + 4)
    h += (sleeve + gusset(sleeve.faces().sort_by(bd.Axis.Y)[0], (1, 0))) & keep
    h -= mic(0.3) + ycyl(p.MIC_X, p.MIC_CAP_Y - 1, FAR, p.MIC_CAP_Z, p.MIC_HOLE_D)
    # skin magnets underneath, and the slots for the ears-cap tongues
    bosses, pockets = head_skin_magnets()
    h += bosses & keep
    for x, y in p.SKIN_MAGNETS_HEAD[:1]:              # the front pair; the rear one sits low on the nape
        for s in (1, -1):
            q, n = underside_point(p.HEAD, x, s * y)
            end = q - n * (p.MAG_HEAD_COVER[0] + p.MAG_L_T + p.MAG_FIT_T)
            disc = bd.Plane(origin=tuple(map(float, end)), z_dir=tuple(map(float, n))) * bd.make_face(bd.Edge.make_circle(p.MAG_BOSS_D / 2))
            h += (gusset(disc, n[1:]) & keep) - moving
    cuts, backs = cap_tongue_slots()
    h += backs & keep
    for f in undersides(backs):
        h += (gusset(f, (f.center().Y, 0)) & keep) - moving
    h -= cuts
    h -= cap_recess()
    h -= pockets
    return h


def head_tray():
    """The plate that carries the boards (see TRAY_X in params.py). It prints on its back, without supports."""
    x0, x1 = p.TRAY_X, p.TRAY_X + p.TRAY_T
    z0, z1 = p.TRAY_Z
    t = box(x0, x1, -50, 50, z0 + 8, 176) + box(x0, x1, -44, 44, z0 + 8, z1)
    for s in (1, -1):                                           # ears for the low screws, past the nape's magnets
        t += box(x0, x1, *sorted((s * 41, s * 50)), z0, z0 + 10)
    t &= superellipsoid(**p.HEAD, grow=-p.HEAD_WALL - 1.0)
    t -= box(x0 - 1, x1 + 1, -60, 60, 0, 125) - superellipsoid(**p.HEAD, grow=-p.HEAD_WALL - 2.6)      # to pass low through the opening
    for s in (1, -1):                                           # their outer corners pass over the mask's magnets
        c = bd.Plane.YZ * bd.Polygon((s * 45.5, z0 - 0.5), (s * 52, z0 + 6), (s * 52, z0 - 0.5), align=None)
        t -= bd.Pos(x0 - 1, 0, 0) * bd.extrude(c, p.TRAY_T + 2, dir=(1, 0, 0))
    t = bd.fillet(t.edges().filter_by(bd.Axis.X), 1.0)
    t -= box(x0 - 1, x1 + 1, -21, 18, 126, 171)                 # air for the Pi, and a way through for wires
    t -= box(x0 - 1, x1 + 1, -6, 22, 176.5, z1 + 1)                 # the wires on the Pico's back row (the distance sensor) leave here
    for y, z in pi_holes():
        t += xcyl(x0, p.PI_BOARD_X - p.STACK_BACK, y, z, 6.5)
        t -= xcyl(x0 - 1, p.PI_BOARD_X + 2, y, z, hole(2.2))
    ys, zs = p.CARRIER_SCREW
    xb = p.PICO_X - p.CARRIER_W / 2
    for s in (1, -1):
        t += xcyl(x0, xb, s * ys, zs, 7)
        t -= xcyl(xb - 7, xb + 1, s * ys, zs, hole(p.SCREW_TAP_M25))
        for z in (128, 140, 152):                               # pairs of slots for cable ties
            for y in (43.0, 47.0):
                t -= box(x0 - 1, x1 + 1, s * y - 0.9, s * y + 0.9, z - 2, z + 2)
    for y, z in p.TRAY_SCREWS:
        t -= _countersink(np.array([x1, y, z]), np.array([1.0, 0, 0]), 0.0)
    return t


def split_head(h):
    cut = box(p.HEAD_SPLIT_X, FAR, -FAR, FAR, 0, 300)
    back = h - cut
    return h & cut, back


def head_inside():
    """Bought parts that ride in the head (for the renders and the checks)."""
    return pi_stack() + eyes() + camera() + speaker() + servo() + mic() + pico()


def base_inside():
    """Bought parts in the base."""
    return battery() + buck(p.BUCK_XS[0]) + buck(p.BUCK_XS[1]) + vl53() + tcrt_place(1, True) + tcrt_place(-1, True) + n20(1) + n20(-1) + bd.Pos(p.CASTER_X[0], 0, 0) * caster() + bd.Pos(p.CASTER_X[1], 0, 0) * caster()


# ------------------------------------------------------------------ wheels (same as before)

HUB_D = 12.0


def wheel_rim():
    """PLA rim with a D bore for the N20 shaft, at the left wheel (mirror for the right)."""
    r_out = p.WHEEL_D / 2 - p.TIRE_T
    y0 = p.WHEEL_Y - p.WHEEL_W / 2
    rim = ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W, p.AXLE_Z, 2 * r_out)
    rim -= ycyl(p.AXLE_X, y0 + 2, y0 + p.WHEEL_W - 2, p.AXLE_Z, 2 * r_out - 6) - ycyl(p.AXLE_X, y0, y0 + p.WHEEL_W, p.AXLE_Z, HUB_D)
    mid = (HUB_D / 2 + r_out - 3) / 2
    for k in range(6):
        a = math.radians(k * 60)
        rim += bd.Pos(p.AXLE_X + mid * math.cos(a), y0 + p.WHEEL_W / 2, p.AXLE_Z + mid * math.sin(a)) * bd.Rot(0, -math.degrees(a), 0) * bd.Box(r_out - 7, p.WHEEL_W - 4, 2.4)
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

