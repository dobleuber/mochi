"""Short test prints, before the big parts: skin fit, wing pins, servo cradle, N20 cradle, Pi posts.

Run from the repository root:  python3 src/coupons.py   (writes stl/test/)

- fit_ring_gap{20,30,40}: a 16 mm band of the head shell (z 96..112) with the mask and hood detents, at
  three skin gaps: the shell is grown so the skin, made for a 0.3 mm gap, sits 0.2, 0.3 or 0.4 mm off it.
  Notches on the back edge tell them apart (1 = 0.2, 2 = 0.3, 3 = 0.4). The matching skin bands are cut
  from the skin pieces by skins/fit (fit_ring_skin_*.stl).
- pin_holes / pins: the wing pins (3.5 mm) against 3.6, 3.7 and 3.8 mm holes, 4 mm deep.
- servo_cradle: the head's servo cradle and the floor under it.
- n20_cradle: one motor cradle, its well wall with the shaft hole and the floor under it (use a real
  motor_clamp on it).
- pi_posts: the four Pi standoffs (M2.5 self-tapping) on a thin plate, at the board's hole spacing.
"""
import pathlib
import build123d as bd
import params as p
import parts as P

OUT = pathlib.Path(__file__).resolve().parent.parent / "stl" / "test"


def export(part, name):
    bd.export_stl(part, str(OUT / f"{name}.stl"), tolerance=0.03, angular_tolerance=0.15)
    bb = part.bounding_box()
    print(name, round(part.volume / 1000, 2), "cm3", [round(v, 1) for v in (bb.size.X, bb.size.Y, bb.size.Z)])


def fit_ring(gap):
    g = 0.3 - gap                                    # skin inner surface is HEAD_OUT(0.3)
    shell = P.HEAD_OUT(g) - P.HEAD_IN()
    shell += P.detents(p.HEAD, p.DETENTS_HEAD) - P.HEAD_IN()
    for s in (1, -1):
        shell -= P.xcyl(0, 60, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)
    ring = shell & P.box(-80, 80, -80, 80, 96, 112)
    n = round(gap * 10) - 1                          # 1, 2, 3 notches
    for i in range(n):
        ring -= P.box(-60, -30, -9 + 6 * i, -6 + 6 * i, 95, 98)
    return ring


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for gap in (0.2, 0.3, 0.4):
        export(fit_ring(gap), f"fit_ring_gap{round(gap * 100)}")
    plate = P.box(0, 36, 0, 12, 0, 6)
    for i, d in enumerate((3.6, 3.7, 3.8)):
        plate -= P.zcyl(6 + 12 * i, 6, 2, 7, d)
        plate -= P.box(3 + 12 * i, 3 + 12 * i + 0.6 * (i + 1), 0, 0.6, 0, 6.1)  # 1-3 marks on the edge
    export(plate, "pin_holes")
    pins = P.box(0, 36, 0, 12, 0, 2)
    for i in range(3):
        pins += P.zcyl(6 + 12 * i, 6, 1.9, 6, 3.5)
    export(pins, "pins")
    head = P.head_shell()
    x0, x1 = P.servo_x()
    export(head & P.box(x0 - 11, x1 + 11, p.SERVO_Y0 - 3, p.SERVO_Y0 + p.SERVO_H + 6, 60, p.SERVO_SHAFT[1] + p.SERVO_W / 2 + 2), "servo_cradle")
    tub, _ = P.base_parts()
    export(tub & P.box(-16, 16, 0, p.WELL_Y + p.WALL + 1, 0, p.AXLE_Z + 4), "n20_cradle")
    posts = P.box(-p.PI_L / 2, p.PI_L / 2 - 20, p.PI_Z0 - 3, p.PI_Z0 + p.PI_W + 3, 0, 2)
    posts = bd.Part()
    base = P.box(-p.PI_L / 2, -p.PI_L / 2 + 66, p.PI_Z0 - 2, p.PI_Z0 + 58, 0, 2)
    for y, z in P.pi_holes():
        base += P.zcyl(y, z, 1.9, 10, 6.5) - P.zcyl(y, z, 2, 10.1, 2.2)
    base -= P.box(-p.PI_L / 2 + 10, -p.PI_L / 2 + 56, p.PI_Z0 + 8, p.PI_Z0 + 48, -1, 3)   # save plastic
    export(base, "pi_posts")


if __name__ == "__main__":
    main()
