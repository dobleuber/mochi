"""Mochi's printed parts and the bought parts they hold, in build123d.

Chassis parts are modelled in the robot frame (X forward, Y left, Z up, floor at z = 0).
The wheel is modelled on its own axis (Y), centred. The head is modelled in the pivot frame: origin on
the tilt axis, the head looking along +X when the tilt is 0.
"""
import build123d as bd

import params as p


def box(x0, x1, y0, y1, z0, z1):
    """An axis-aligned box from its corners."""
    lo = (min(x0, x1), min(y0, y1), min(z0, z1))
    size = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    return bd.Pos(lo[0] + size[0] / 2, lo[1] + size[1] / 2, lo[2] + size[2] / 2) * bd.Box(*size)


def zcyl(x, y, z0, z1, d):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(d / 2, abs(z1 - z0))


def ycyl(x, y0, y1, z, d):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, abs(y1 - y0))


def xcyl(x0, x1, y, z, d):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(d / 2, abs(x1 - x0))


def rounded_block(length, width, z0, z1, r):
    """A box rounded on its vertical edges, centred in X and Y."""
    sk = bd.RectangleRounded(length, width, r)
    return bd.Pos(0, 0, z0) * bd.extrude(sk, z1 - z0)


# ----------------------------------------------------------------------------- chassis

INNER_X = p.BODY_L / 2 - p.WALL
INNER_Y = p.BODY_W / 2 - p.WALL
FLOOR_TOP = p.FLOOR_Z + p.FLOOR_T
TRAY_TOP = p.BODY_TOP - p.LID_T
MOTOR_Y0 = 4.0                                   # inner end of each motor
MOTOR_Y1 = MOTOR_Y0 + p.N20_LEN                  # gearbox face, against the side wall
POST_XY = [(sx * (INNER_X - 4), sy * (INNER_Y - 4)) for sx in (1, -1) for sy in (1, -1)]


def n20(side=1, grow=0.0):
    """An N20 motor on the axle, gearbox outward. side = +1 left, -1 right."""
    g = grow
    y0, y1 = sorted((side * (MOTOR_Y0 - g), side * (MOTOR_Y1 + g)))
    can = box(p.AXLE_X - p.N20_W / 2 - g, p.AXLE_X + p.N20_W / 2 + g, y0, y1,
              p.AXLE_Z - p.N20_H / 2 - g, p.AXLE_Z + p.N20_H / 2 + g)
    ys = sorted((side * MOTOR_Y1, side * (MOTOR_Y1 + p.N20_SHAFT_L)))
    return can + ycyl(p.AXLE_X, ys[0], ys[1], p.AXLE_Z, p.N20_SHAFT_D + 2 * g)


def tray():
    """The chassis tub: floor, walls, motor cradles, caster socket, battery and buck bays, deck ledges."""
    outer = rounded_block(p.BODY_L, p.BODY_W, p.FLOOR_Z, TRAY_TOP, p.CORNER_R)
    inner = rounded_block(p.BODY_L - 2 * p.WALL, p.BODY_W - 2 * p.WALL, FLOOR_TOP, TRAY_TOP + 1,
                          p.CORNER_R - p.WALL)
    body = outer - inner

    # Motor cradles: a block under and beside each motor, its top at the axle; a clamp closes it.
    for s in (1, -1):
        y0, y1 = sorted((s * (MOTOR_Y0 - 1), s * INNER_Y))
        cradle = box(p.AXLE_X - p.N20_W / 2 - 3, p.AXLE_X + p.N20_W / 2 + 3, y0, y1, FLOOR_TOP, p.AXLE_Z)
        body += cradle
        body -= n20(s, grow=0.2)
        # shaft hole through the wall, with room for the wheel hub's chamfer
        body -= ycyl(p.AXLE_X, s * (INNER_Y - 1), s * (p.BODY_W / 2 + 1), p.AXLE_Z, p.N20_SHAFT_D + 1.5)
        # clamp screw holes (M2, self-tapping)
        for dx in (-(p.N20_W / 2 + 1.5), p.N20_W / 2 + 1.5):
            body -= zcyl(p.AXLE_X + dx, s * (MOTOR_Y0 + p.N20_LEN / 2), p.AXLE_Z - 8, p.AXLE_Z + 1, 1.6)

    # Caster: a socket under the floor holding a 9.5 mm steel ball, snapped in from below.
    ball_r = p.CASTER_BALL_D / 2
    socket = zcyl(p.CASTER_X, 0, ball_r - 1.5, p.FLOOR_Z + 0.01, p.CASTER_BALL_D + 4)
    body += socket
    body -= bd.Pos(p.CASTER_X, 0, ball_r) * bd.Sphere(ball_r + 0.25)
    body -= zcyl(p.CASTER_X, 0, ball_r - 2, ball_r + 0.01, p.CASTER_BALL_D - 1.0)

    # Battery bay: four corner stops on the floor.
    bx0, bx1 = p.BATT_X0, p.BATT_X0 + p.BATT_L
    for x in (bx0 - 1.5, bx1 + 1.5):
        for y in (p.BATT_W / 2 - 4, -p.BATT_W / 2 + 4):
            body += box(x - 1, x + 1, y - 3, y + 3, FLOOR_TOP, FLOOR_TOP + 6)

    # Buck converter slot across the front: two rails it stands between.
    fx0 = INNER_X - p.BUCK_T - 0.5
    for x in (fx0 - 1.6, INNER_X):
        body += box(x, x + 1.6, -p.BUCK_L / 2 + 6, p.BUCK_L / 2 - 6, FLOOR_TOP, FLOOR_TOP + 5) if x < INNER_X else bd.Part()

    # Edge sensors: two TCRT5000 windows through the floor at the front corners.
    for s in (1, -1):
        body -= box(INNER_X - 12, INNER_X - 2, s * (INNER_Y - 6.5) - 3.2, s * (INNER_Y - 6.5) + 3.2,
                    p.FLOOR_Z - 1, FLOOR_TOP + 1)

    # Deck ledges along the side walls, and four corner posts for the lid screws (M2.5).
    for s in (1, -1):
        y0, y1 = sorted((s * (INNER_Y - 3), s * INNER_Y))
        body += box(-INNER_X + 8, INNER_X - 8, y0, y1, p.DECK_Z - 3, p.DECK_Z)
    for x, y in POST_XY:
        body += zcyl(x, y, FLOOR_TOP, TRAY_TOP, 7)
        body -= zcyl(x, y, TRAY_TOP - 10, TRAY_TOP + 1, 2.1)

    # Front wall: VL53L0X window above the deck, and the mic / USB opening in front of the Pi's ports.
    body -= xcyl(INNER_X - 1, p.BODY_L / 2 + 1, 0, 66, 7)
    body -= box(INNER_X - 1, p.BODY_L / 2 + 1, -10, 10, p.DECK_Z + 9, p.DECK_Z + 24)
    # Rear wall: power switch and the DC lead to the Crickit stay inside; a slot for the charging lead.
    body -= box(-p.BODY_L / 2 - 1, -INNER_X + 1, -6, 6, FLOOR_TOP + 2, FLOOR_TOP + 9)
    # Speaker grille in the left wall, behind the wheel? No: the speaker lives in the head.
    return body


def motor_clamp():
    """A bridge over one motor, screwed to the cradle. Modelled in place on the left motor."""
    w = p.N20_W + 6
    c = box(p.AXLE_X - w / 2, p.AXLE_X + w / 2, MOTOR_Y0 + 4, MOTOR_Y0 + p.N20_LEN - 4,
            p.AXLE_Z, p.AXLE_Z + p.N20_H / 2 + 2)
    c -= n20(1, grow=0.2)
    for dx in (-(p.N20_W / 2 + 1.5), p.N20_W / 2 + 1.5):
        c -= zcyl(p.AXLE_X + dx, MOTOR_Y0 + p.N20_LEN / 2, p.AXLE_Z - 1, p.AXLE_Z + 10, 2.2)
    return c


def deck():
    """The plate the Pi 4 + Crickit stack stands on, resting on the ledges."""
    d = rounded_block(p.BODY_L - 2 * p.WALL - 0.6, p.BODY_W - 2 * p.WALL - 0.6, p.DECK_Z, p.DECK_Z + p.DECK_T,
                      p.CORNER_R - p.WALL)
    # notches for the lid posts, and a front cut so the buck can stand up through it
    for x, y in POST_XY:
        d -= zcyl(x, y, p.DECK_Z - 1, p.DECK_Z + 5, 8)
    d -= box(INNER_X - p.BUCK_T - 3, INNER_X + 1, -INNER_Y - 1, INNER_Y + 1, p.DECK_Z - 1, p.DECK_Z + 5)
    # wiring holes down to the battery and motors
    d -= box(-30, -10, -8, 8, p.DECK_Z - 1, p.DECK_Z + 5)
    for hx, hy in p.PI_HOLES:
        x, y = p.PI_X0 + hx, -p.PI_W / 2 + hy
        d += zcyl(x, y, p.DECK_Z + p.DECK_T, p.DECK_Z + p.DECK_T + p.PI_STANDOFF, 6)
        d -= zcyl(x, y, p.DECK_Z - 1, p.DECK_Z + p.DECK_T + p.PI_STANDOFF + 1, 2.2)
    return d


def lid():
    """The top plate, with the neck tower holding the tilt servo on its side, shaft along +Y."""
    l = rounded_block(p.BODY_L, p.BODY_W, TRAY_TOP, p.BODY_TOP, p.CORNER_R)
    for x, y in POST_XY:
        l -= zcyl(x, y, TRAY_TOP - 1, p.BODY_TOP + 1, 2.8)
    l += tower()
    l -= servo(grow=0.25)
    # cable passage from the head down into the body
    l -= box(p.PIVOT_X + 4, p.PIVOT_X + 14, -16, -6, TRAY_TOP - 1, p.PIVOT_Z - 6)
    return l


SERVO_Y0 = -14.0                  # servo case bottom (the side away from the shaft)
TOWER_Y0 = SERVO_Y0 - 3.0
TAB_Y = SERVO_Y0 + p.SERVO_TAB_Z  # face the servo tabs rest on


def tower():
    """Neck tower on the lid: a block up to the tabs' face, rounded on top around the tilt axis."""
    x0 = p.PIVOT_X - p.SERVO_SHAFT_X - p.SERVO_TAB_L - 2
    x1 = p.PIVOT_X + p.SERVO_L - p.SERVO_SHAFT_X + p.SERVO_TAB_L + 2
    t = box(x0, x1, TOWER_Y0, TAB_Y, p.BODY_TOP - 0.5, p.PIVOT_Z)
    t += ycyl(p.PIVOT_X, TOWER_Y0, TAB_Y, p.PIVOT_Z, 2 * (p.SERVO_W / 2 + 3))
    t += box(p.PIVOT_X - p.SERVO_SHAFT_X - 2, x1 - p.SERVO_TAB_L, TOWER_Y0, TAB_Y,
             p.PIVOT_Z, p.PIVOT_Z + p.SERVO_W / 2 + 2)
    # pivot hole for the left cheek's M3 screw, opposite the shaft
    t -= ycyl(p.PIVOT_X, TOWER_Y0 - 1, TOWER_Y0 + 8, p.PIVOT_Z, 2.5)
    # tab screw holes
    for x in (p.PIVOT_X - p.SERVO_SHAFT_X - p.SERVO_TAB_L / 2,
              p.PIVOT_X + p.SERVO_L - p.SERVO_SHAFT_X + p.SERVO_TAB_L / 2):
        t -= ycyl(x, TAB_Y - 8, TAB_Y + 1, p.PIVOT_Z, 1.6)
    return t


def servo(grow=0.0):
    """TS90A lying on its side in the tower: shaft on the tilt axis, along +Y."""
    g = grow
    x0 = p.PIVOT_X - p.SERVO_SHAFT_X
    x1 = x0 + p.SERVO_L
    zc = p.PIVOT_Z
    case = box(x0 - g, x1 + g, SERVO_Y0 - g, SERVO_Y0 + p.SERVO_H + g, zc - p.SERVO_W / 2 - g, zc + p.SERVO_W / 2 + g)
    tabs = box(x0 - p.SERVO_TAB_L - g, x1 + p.SERVO_TAB_L + g, TAB_Y - g, TAB_Y + p.SERVO_TAB_T + g,
               zc - p.SERVO_W / 2 - g, zc + p.SERVO_W / 2 + g)
    s = case + tabs
    if not grow:
        s += ycyl(p.PIVOT_X, SERVO_Y0 + p.SERVO_H, SERVO_Y0 + p.SERVO_H + p.SERVO_SPLINE, zc, 5)
    return s


HORN_Y = SERVO_Y0 + p.SERVO_H + p.SERVO_SPLINE   # outer face of the horn: the right cheek's face


# ----------------------------------------------------------------------------- wheel

HUB_D = 12.0


def wheel_rim():
    """PLA rim, axis along Y, centred. A D-bore for the N20 shaft, a keyed rim for the TPU tire."""
    rim_d = p.WHEEL_D - 2 * p.TIRE_T
    r = ycyl(0, -p.WHEEL_W / 2, p.WHEEL_W / 2, 0, rim_d)
    # side flanges keep the tire on
    for s in (1, -1):
        r += ycyl(0, s * p.WHEEL_W / 2 - (0.8 if s > 0 else 0), s * p.WHEEL_W / 2 + (0 if s > 0 else 0.8), 0,
                  rim_d + 2.4)
    r -= ycyl(0, -p.WHEEL_W / 2 + 1.5, p.WHEEL_W / 2 + 1, 0, rim_d - 6)     # dish, outer side
    r += ycyl(0, -p.WHEEL_W / 2, p.WHEEL_W / 2, 0, HUB_D)
    bore = ycyl(0, -p.WHEEL_W / 2 - 1, p.WHEEL_W / 2 - 1.5, 0, p.N20_SHAFT_D + 0.15)
    flat = box(p.N20_SHAFT_FLAT - p.N20_SHAFT_D / 2, 5, -p.WHEEL_W, p.WHEEL_W, -5, 5)
    r -= bore - flat
    r -= ycyl(0, p.WHEEL_W / 2 - 4, p.WHEEL_W / 2 + 1, 0, 6)              # screw head (M2 into the shaft? no: press fit + glue)
    return r


def tire():
    """TPU tire: a ring that stretches over the rim between the flanges."""
    rim_d = p.WHEEL_D - 2 * p.TIRE_T
    w = p.WHEEL_W - 1.6
    t = ycyl(0, -w / 2, w / 2, 0, p.WHEEL_D) - ycyl(0, -w, w, 0, rim_d - 0.4)
    # tread: shallow grooves across the tire
    return t


# ----------------------------------------------------------------------------- head (pivot frame)

HEAD_X0 = -12.0                         # head back, from the pivot
HEAD_Z0 = -p.PIVOT_BELOW_HEAD           # head underside, from the pivot
HEAD_XC = HEAD_X0 + p.HEAD_D / 2
HEAD_ZC = HEAD_Z0 + p.HEAD_H / 2
CHEEK_T = 3.0
CHEEK_GAP = 0.5


def head_solid(grow=0.0):
    """The head's outer shape, rounded all round."""
    b = box(HEAD_X0 - grow, HEAD_X0 + p.HEAD_D + grow, -p.HEAD_W / 2 - grow, p.HEAD_W / 2 + grow,
            HEAD_Z0 - grow, HEAD_Z0 + p.HEAD_H + grow)
    return bd.fillet(b.edges(), p.HEAD_R + grow)


def head_shell():
    """The head: a rounded box, open at the bottom over the neck, split later into face and back."""
    outer = head_solid()
    inner = bd.Pos(0, 0, 0) * head_solid(-p.HEAD_WALL)
    h = outer - inner
    # opening in the underside for the neck: wide enough for the tower over the whole tilt range
    h -= box(HEAD_X0 - 1, HEAD_X0 + p.HEAD_D - 6, TOWER_Y0 - CHEEK_GAP - CHEEK_T - 1,
             HORN_Y + CHEEK_GAP + CHEEK_T + 1, HEAD_Z0 - 1, HEAD_Z0 + p.HEAD_WALL + 1)
    # back wall notch so the tower's foot clears it when looking up
    h -= box(HEAD_X0 - 1, HEAD_X0 + p.HEAD_WALL + 1, TOWER_Y0 - 1, TAB_Y + 1, HEAD_Z0 - 1, 0)
    # face: eye windows and the camera
    face_x = HEAD_X0 + p.HEAD_D
    for s in (1, -1):
        h -= xcyl(face_x - p.HEAD_WALL - 1, face_x + 1, s * p.EYE_Y, HEAD_ZC + p.EYE_Z, p.EYE_WINDOW_D)
    h -= xcyl(face_x - p.HEAD_WALL - 1, face_x + 1, 0, HEAD_ZC + p.CAM_Z, 9)
    # speaker grille on the back
    for dy in (-12, -6, 0, 6, 12):
        h -= box(HEAD_X0 - 1, HEAD_X0 + p.HEAD_WALL + 1, dy - 1.5, dy + 1.5, HEAD_ZC + 4, HEAD_ZC + 26)
    # cheeks: two plates inside the head, either side of the tower; the right one bolts to the horn
    for y0, y1 in ((HORN_Y + CHEEK_GAP, HORN_Y + CHEEK_GAP + CHEEK_T),
                   (TOWER_Y0 - CHEEK_GAP - CHEEK_T, TOWER_Y0 - CHEEK_GAP)):
        cheek = box(-9, 14, y0, y1, -9, HEAD_Z0 + p.HEAD_H - p.HEAD_WALL)
        cheek -= ycyl(0, y0 - 1, y1 + 1, 0, 3.3)
        h += cheek
    for x in (6.0, -6.0):                  # horn screws on the right cheek
        h -= ycyl(x, HORN_Y, HORN_Y + CHEEK_GAP + CHEEK_T + 1, 0, 1.2)
    # eye and camera mounting bosses behind the face
    for s in (1, -1):
        for dz in (-17, 17):
            h += xcyl(face_x - p.HEAD_WALL - 4, face_x - p.HEAD_WALL + 0.01, s * p.EYE_Y + (8 if s > 0 else -8),
                      HEAD_ZC + p.EYE_Z + dz * 0.0 + (dz / 17) * 15, 4) - xcyl(face_x - 8, face_x, s * p.EYE_Y + (8 if s > 0 else -8), HEAD_ZC + p.EYE_Z + (dz / 17) * 15, 1.6)
    return h


def split_head(h):
    """Face and back halves, split by a vertical plane 12 mm behind the face."""
    face_x = HEAD_X0 + p.HEAD_D
    cut = box(face_x - 12, face_x + 5, -p.HEAD_W, p.HEAD_W, HEAD_Z0 - 5, HEAD_Z0 + p.HEAD_H + 5)
    return h & cut, h - cut


def eyes_and_camera():
    """Bought parts on the face, for the renders: two round displays and the camera board."""
    face_x = HEAD_X0 + p.HEAD_D - p.HEAD_WALL
    e = bd.Part()
    for s in (1, -1):
        e += xcyl(face_x - 3.5, face_x - 0.2, s * p.EYE_Y, HEAD_ZC + p.EYE_Z, p.EYE_D)
    e += box(face_x - 12, face_x - 1, -p.CAM_W / 2, p.CAM_W / 2, HEAD_ZC + p.CAM_Z - 9, HEAD_ZC + p.CAM_Z + 15)
    return e


def boards():
    """Bought boards in the chassis, as boxes for the renders and the mass layout."""
    b = box(p.BATT_X0, p.BATT_X0 + p.BATT_L, -p.BATT_W / 2, p.BATT_W / 2, FLOOR_TOP, FLOOR_TOP + p.BATT_H)
    fx0 = INNER_X - p.BUCK_T - 0.5
    b += box(fx0, fx0 + p.BUCK_T, -p.BUCK_L / 2, p.BUCK_L / 2, FLOOR_TOP, FLOOR_TOP + p.BUCK_W)
    z = p.DECK_Z + p.DECK_T + p.PI_STANDOFF
    b += box(p.PI_X0, p.PI_X0 + p.PI_L, -p.PI_W / 2, p.PI_W / 2, z, z + p.PI_T)
    # USB / Ethernet block at the front end, and the Crickit HAT on its header
    b += box(p.PI_X0 + p.PI_L - 21, p.PI_X0 + p.PI_L + 2, -p.PI_W / 2 + 1, p.PI_W / 2 - 1, z + p.PI_T, z + 16)
    hz = z + p.PI_T + p.HAT_GAP
    b += box(p.PI_X0, p.PI_X0 + 65, -p.PI_W / 2, p.PI_W / 2, hz, hz + 1.6)
    b += box(p.PI_X0 + 5, p.PI_X0 + 40, -p.PI_W / 2 + 4, p.PI_W / 2 - 4, hz + 1.6, hz + 10)
    return b
