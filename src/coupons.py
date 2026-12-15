"""Short test prints, before the big parts: skin fit, wing pins, servo cradle, N20 cradle, Pi posts.

Run from the repository root:  python3 src/coupons.py [NAME ...]   (writes stl/test/; names pick coupons)

- fit_ring_gap{10,20,30}: a 24 mm band of the head shell (z 88..112, from below the eye windows) with bigger
  mask and hood detents (DETENT_TEST), at three skin gaps: the shell is grown so the skin, made for a 0.3 mm gap,
  sits 0.1, 0.2 or 0.3 mm off it. Notches on the back edge tell them apart (1 = 0.1, 2 = 0.2, 3 = 0.3). The first
  set (0.2 / 0.3 / 0.4 with the small detents) gave no click. detents_test.json has the matching dimples. The matching skin bands are cut
  from the skin pieces by skins/fit (fit_ring_skin_*.stl).
- pin_holes / pins: the wing pins (3.5 mm) against holes drawn 4.3 down to 3.6 mm, 4.5 mm deep, with a 0.3 mm chamfer
  at the mouth and the drawn diameter engraved beside each hole. The first set (3.6 / 3.7 / 3.8 mm)
  printed 2.6 / 2.8 / 2.9 mm on the P1P, about 0.9 mm under, while the pins came out exact: small vertical
  holes print much smaller than drawn. Then 4.3 to 4.8 mm and 4.3 down to 3.8 mm were loose on every hole, so this
  set goes on down to 3.6 mm in 0.1 mm (engraved in tenths: 39 = 3.9 mm).
- servo_cradle_20: the head's servo cradle and the floor under it, with the tab blocks 2 mm taller than the
  modelled servo face and the M2 holes 2 mm along with them (the first, flush with the face, left the real tabs
  standing past the blocks; 2 mm covers them).
- n20_cradle: one motor cradle, its well wall with the shaft hole and the floor under it (use a real
  motor_clamp on it).
- snap_wall / snap_slider: the snap hook for the skins, three hook heights (see SNAP).
- magnet_pockets: 6 x 2 mm magnets in pockets drawn 6.2, 6.4 and 6.6 mm, for the magnet option of the skins.
- pi_posts: the four Pi standoffs (M2.5 self-tapping) on a thin plate, at the board's hole spacing.
"""
import math
import pathlib
import sys
import build123d as bd
import params as p
import parts as P

OUT = pathlib.Path(__file__).resolve().parent.parent / "stl" / "test"


def export(part, name):
    bd.export_stl(part, str(OUT / f"{name}.stl"), tolerance=0.03, angular_tolerance=0.15)
    bb = part.bounding_box()
    print(name, round(part.volume / 1000, 2), "cm3", [round(v, 1) for v in (bb.size.X, bb.size.Y, bb.size.Z)])


# Second detent try: the first bumps (sphere 1.6 mm standing 0.6 mm out, 2.5 mm across, 0.3 mm interference)
# gave no click at any gap. These stand 1.0 mm out on a 2.5 mm sphere: 4 mm across, 0.7 mm interference.
DETENT_TEST = (2.5, 1.0)
RING_GAPS = (0.1, 0.2, 0.3)


def fit_ring(gap, detent=DETENT_TEST):
    """A band of the head shell with the detents, grown so a skin made for a 0.3 mm gap sits `gap` off it.
    1-3 notches on the back edge tell them apart (1 = 0.1 mm, 2 = 0.2, 3 = 0.3)."""
    old = p.DETENT_R, p.DETENT_H
    p.DETENT_R, p.DETENT_H = detent
    try:
        g = 0.3 - gap                                    # skin inner surface is HEAD_OUT(0.3)
        shell = (P.HEAD_OUT(g) + P.detents(p.HEAD, p.DETENTS_HEAD)) - P.HEAD_IN()
    finally:
        p.DETENT_R, p.DETENT_H = old
    for s in (1, -1):
        shell -= P.xcyl(0, 60, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
    ring = shell & P.box(-80, 80, -80, 80, 88, 112)     # from below the eye windows, so it stays one piece
    for i in range(round(gap * 10)):
        ring -= P.box(-60, -30, -9 + 6 * i, -6 + 6 * i, 87, 90)
    return ring


def detents_json(path, detent=DETENT_TEST):
    """Sphere centres and dimple radius for skins/fit/dimples.py, for a detent (R, H)."""
    import json
    old = p.DETENT_R, p.DETENT_H
    p.DETENT_R, p.DETENT_H = detent
    try:
        head = [list(map(float, c)) for c in P.detent_centres(p.HEAD, p.DETENTS_HEAD)]
        dome = [list(map(float, c)) for c in P.detent_centres(p.BASE, p.DETENTS_DOME)]
    finally:
        p.DETENT_R, p.DETENT_H = old
    pathlib.Path(path).write_text(json.dumps({"head": head, "dome": dome, "r": detent[0] + p.DIMPLE_CLEAR}, indent=1))



# 7-segment digits engraved on the top face: segments a-g of a 2.4 x 4 mm cell, 0.5 mm strokes
SEGS = {'a': (0, 1, 1, 1), 'b': (1, 0.5, 1, 1), 'c': (1, 0, 1, 0.5), 'd': (0, 0, 1, 0), 'e': (0, 0, 0, 0.5),
        'f': (0, 0.5, 0, 1), 'g': (0, 0.5, 1, 0.5)}
DIGITS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc',
          '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}


def digits(text, x, y, ztop, w=2.4, h=4.0, t=0.5, depth=0.4):
    cut = bd.Part()
    for i, ch in enumerate(text):
        x0 = x + i * (w + 1.0)
        for sname in DIGITS[ch]:
            u0, v0, u1, v1 = SEGS[sname]
            cut += P.box(x0 + u0 * w - t / 2, x0 + u1 * w + t / 2, y + v0 * h - t / 2, y + v1 * h + t / 2,
                         ztop - depth, ztop + 0.1)
    return cut


def pin_holes(ds=(4.3, 4.2, 4.1, 4.0, 3.9, 3.8, 3.7, 3.6), pitch=10.0, depth=4.5, th=6.0, chamfer=0.3):
    n = len(ds)
    plate = P.box(0, pitch * n, 0, 17, 0, th)
    for i, d in enumerate(ds):
        x = pitch / 2 + pitch * i
        plate -= P.zcyl(x, 5.5, th - depth, th + 1, d)
        plate -= bd.Pos(x, 5.5, th - chamfer) * bd.Cone(d / 2, d / 2 + chamfer + 0.1, chamfer + 0.1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        label = f"{round(d * 10)}"
        plate -= digits(label, x - (3.4 * len(label) - 1.0) / 2, 10.8, th)
    return plate


# The first cradle's tab blocks ended flush with the servo's face, and the tabs stood 2 to 3 mm past them.
SERVO_EXTRAS = (2.0,)   # 2 mm was enough (3 mm also printed); the screw holes move with the tabs


def servo_cradle(extra=0.0):
    """The head's servo cradle and the floor under it, with the tab blocks `extra` mm taller."""
    old = p.SERVO_BLOCK_EXTRA
    p.SERVO_BLOCK_EXTRA = extra
    try:
        head = P.head_shell()
        x0, x1 = P.servo_x()
        return head & P.box(x0 - 11, x1 + 11, p.SERVO_Y0 - 3, p.SERVO_Y0 + p.SERVO_H + 6, 60,
                            p.SERVO_SHAFT[1] + p.SERVO_W / 2 + extra + 2)
    finally:
        p.SERVO_BLOCK_EXTRA = old


def magnet_pockets(ds=(6.2, 6.4, 6.6), pitch=12.0, depth=2.3, th=4.0):
    """Pockets for 6 x 2 mm disc magnets, drawn 6.2 / 6.4 / 6.6 mm (engraved 62 / 64 / 66), 2.3 mm deep:
    the one that holds a magnet pressed in without glue is the size for the skins and the skeleton."""
    plate = P.box(0, pitch * len(ds), 0, 17, 0, th)
    for i, d in enumerate(ds):
        x = pitch / 2 + pitch * i
        plate -= P.zcyl(x, 6.0, th - depth, th + 1, d)
        label = f"{round(d * 10)}"
        plate -= digits(label, x - (3.4 * len(label) - 1.0) / 2, 11.5, th)
    return plate


# Snap hooks for the skins (the detents gave no click): a tongue cut free in the skin (1.6 mm, like the skin wall)
# with a hook at its tip, that drops into a window in the 2 mm skeleton wall. The ramp leads (30 deg) so it slides
# on; the catch is 50 deg so a firm pull takes the piece off again.
SNAP_HOOKS = (0.8, 1.0, 1.2)       # hook heights to try, one per tongue
SNAP = dict(L=12.0, W=5.0, slit=0.8, t=1.6, wall=2.0, ramp=30.0, catch=50.0, top=0.6)


def _hook(x_tip, y0, y1, z0, h, up=1):
    """Hook profile in XZ on a face at z0 (growing towards +z if up), tip at x_tip, ramp towards +x."""
    s = SNAP
    xr = x_tip - h / math.tan(math.radians(s["ramp"]))
    xc = xr - s["top"]
    xb = xc - h / math.tan(math.radians(s["catch"]))
    pts = [(xb, z0), (x_tip, z0), (xr, z0 + up * h), (xc, z0 + up * h)]
    face = bd.make_face(bd.Plane.XZ * bd.Polyline(*[(x, z) for x, z in pts], close=True))
    return bd.Pos(0, y1, 0) * bd.extrude(face, amount=y1 - y0), xb


def snap_slider():
    """The skin side, printed hooks up (flip it onto the wall): a 50 x 22 x 1.6 plate with three tongues, hooks
    0.8 / 1.0 / 1.2 mm high, engraved 08 / 10 / 12 beside them. It slides into snap_wall's channel, tongue tips first."""
    s = SNAP
    plate = P.box(0, 50, 0, 22, 0, s["t"])
    x_root, x_tip = 30.0, 30.0 + s["L"]
    for i, h in enumerate(SNAP_HOOKS):
        yc = 4 + 7 * i
        y0, y1 = yc - s["W"] / 2, yc + s["W"] / 2
        plate -= P.box(x_root, x_tip + s["slit"], y0 - s["slit"], y0, -1, s["t"] + 1)
        plate -= P.box(x_root, x_tip + s["slit"], y1, y1 + s["slit"], -1, s["t"] + 1)
        plate -= P.box(x_tip, x_tip + s["slit"], y0, y1, -1, s["t"] + 1)
        hook, _ = _hook(x_tip, y0, y1, s["t"] - 0.01, h)
        plate += hook
        plate -= digits(f"{round(h * 10):02d}", 4, yc - 2, s["t"], w=1.6, h=3.0, t=0.4, depth=0.4)
    return plate


def snap_wall():
    """The skeleton side: a 2 mm wall with a channel (rails with lips over the slider's edges, a stop at the end)
    and a window under each hook where it drops in when the slider is all the way in."""
    s = SNAP
    gap = 0.4                                         # slider in the channel, each side and over it
    off = 4.0                                         # slider x = 0 sits at wall x = off when it is all the way in
    y_in0, y_in1 = 3.0, 3.0 + 22 + 2 * gap
    wall = P.box(0, off + 50 + 2, 0, y_in1 + 3, 0, s["wall"])
    z_top = s["wall"] + s["t"] + gap
    for ya, yb, lip0, lip1 in ((0, y_in0, y_in0, y_in0 + 1.2), (y_in1, y_in1 + 3, y_in1 - 1.2, y_in1)):
        wall += P.box(0, off + 52, ya, yb, 0, z_top + 1.2)
        wall += P.box(0, off + 52, lip0, lip1, z_top, z_top + 1.2)
    wall += P.box(off + 50, off + 52, 0, y_in1 + 3, 0, z_top + 1.2)        # stop
    x_tip = 30.0 + s["L"]
    for i, h in enumerate(SNAP_HOOKS):
        yc = y_in0 + gap + 4 + 7 * i
        _, xb = _hook(x_tip, 0, 1, 0, h)
        wall -= P.box(off + xb - 0.2, off + x_tip + 0.6, yc - s["W"] / 2 - 0.4, yc + s["W"] / 2 + 0.4, -1, s["wall"] + 1)
    return wall


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    if only:
        for name in only:
            export(globals()[name](), name)
        return
    for gap in RING_GAPS:
        export(fit_ring(gap), f"fit_ring_gap{round(gap * 100):02d}")
    detents_json(OUT / "detents_test.json")
    export(pin_holes(), "pin_holes")
    pins = P.box(0, 36, 0, 12, 0, 2)
    for i in range(3):
        pins += P.zcyl(6 + 12 * i, 6, 1.9, 6, 3.5)
    export(pins, "pins")
    for extra in SERVO_EXTRAS:
        export(servo_cradle(extra), f"servo_cradle_{round(extra * 10):02d}")
    tub, _ = P.base_parts()
    export(tub & P.box(-16, 16, 0, p.WELL_Y + p.WALL + 1, 0, p.AXLE_Z + 4), "n20_cradle")
    posts = P.box(-p.PI_L / 2, p.PI_L / 2 - 20, p.PI_Z0 - 3, p.PI_Z0 + p.PI_W + 3, 0, 2)
    posts = bd.Part()
    base = P.box(-p.PI_L / 2, -p.PI_L / 2 + 66, p.PI_Z0 - 2, p.PI_Z0 + 58, 0, 2)
    for y, z in P.pi_holes():
        base += P.zcyl(y, z, 1.9, 10, 6.5) - P.zcyl(y, z, 2, 10.1, P.hole(2.2))
    base -= P.box(-p.PI_L / 2 + 10, -p.PI_L / 2 + 56, p.PI_Z0 + 8, p.PI_Z0 + 48, -1, 3)   # save plastic
    export(base, "pi_posts")


if __name__ == "__main__":
    main()
