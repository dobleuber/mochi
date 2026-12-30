"""Distances from the Pi 4 and the Crickit HAT, connector by connector, to everything else in the head (mm; negative: overlap).

    python3 src/check_pi_fit.py [mm between the boards, 11]

The Pi's underside sits on the four posts of head_tray, chips towards the face, USB at the robot's left; the Crickit plugs on in front, the
40-pin header at the top. Pi: from its mechanical drawing. Crickit: positions read off the owner's photo (2026-12-26), heights of standard
connectors. The gap between the boards is assumed. The neck and the link are swept over the whole tilt range."""
import pathlib, sys, tempfile

import build123d as bd
import numpy as np
import trimesh

import params as p
import parts as P

STL = pathlib.Path(__file__).resolve().parent.parent / "stl"
PI_FACE = p.PI_BOARD_X - p.STACK_BACK + 1.5       # chip side of the Pi's board
GAP = float(sys.argv[1]) if len(sys.argv) > 1 else 11.0     # between the boards: assumed, Adafruit gives no figure
CRICKIT_FACE = PI_FACE + GAP + 1.5
# name: from the end away from the USB ports, from the edge with the USB-C, height over the board's face
PI = {"Pi board": (0, 85, 0, 56, -1.5, 0), "microSD card": (-2.5, 12, 21, 35, -3, -1.5), "USB and Ethernet": (66, 87.5, 2, 54, 0, 16),
      "USB-C": (6.7, 15.7, -1.3, 6, 0, 3.2), "HDMI": (22.5, 43.5, -1.2, 7, 0, 3.5), "audio jack": (50.5, 57.5, -2.5, 12, 0, 6),
      "camera connector": (43, 47.5, 1, 23, 0, 5.5)}
CRICKIT = {"Crickit board": (0, 65, 0, 56.5, -1.6, 0), "DC jack": (-3, 14, 37, 46.4, 0, 11), "Crickit micro-USB": (-0.6, 6, 7, 14.5, 0, 3),
           "SIGNAL": (24, 33.5, 8.8, 31.4, 0, 8.5), "SERVO": (24, 33, 37, 48, 0, 8.5), "SPEAKER": (36.5, 44, 0.6, 8.4, 0, 8.7),
           "NEOPIXEL": (47.5, 58.5, 0.6, 8.4, 0, 8.7), "MOTOR": (55, 62.5, 7, 26.7, 0, 8.7), "DRIVE": (55, 62.5, 28.4, 47.7, 0, 8.7)}


# Plugs without their plastic, and the start of their cables' bend: estimates. USB in the middle pair, the port next to the board.
PLUGS = {"USB plug": (87.5, 96.5, 21, 33, 1, 6), "USB cable": (96.5, 103.5, 23, 31, 1.5, 5.5),
         "USB-C plug": (6.2, 16.2, -13.3, -1.3, -0.9, 4.1), "USB-C cable": (9.2, 13.2, -21.3, -13.3, -0.4, 3.6)}
CRICKIT_PLUGS = {"5 V plug": (-17, -3, 37.7, 45.7, 1.5, 9.5), "5 V cable": (-23, -17, 39.7, 43.7, 3.5, 7.5),
                 "wires on the terminals": (24, 62.5, 0.6, 47.7, 8.7, 18.7)}


def boards():
    y0, z0 = p.PI_Y0 - p.PI_L / 2, p.PI_Z0
    return {n: P.box(face + c, face + d, y0 + u0, y0 + u1, z0 + v0, z0 + v1)
            for face, group in ((PI_FACE, PI), (CRICKIT_FACE, CRICKIT), (PI_FACE, PLUGS), (CRICKIT_FACE, CRICKIT_PLUGS)) for n, (u0, u1, v0, v1, c, d) in group.items()}


def mesh(shape):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        bd.export_stl(shape, f.name)
        return trimesh.load(f.name)


def main():
    around = {"head_back": trimesh.load(STL / "head_back.stl"), "head_face": trimesh.load(STL / "head_face.stl")}
    around |= {n: mesh(s) for n, s in {"pico": P.pico(), "pico_carrier": P.pico_carrier(), "tray": P.head_tray(), "speaker": P.speaker(), "servo": P.servo(), "displays": P.eyes(),
                                       "camera": P.camera(), "microphone": P.mic(), "neck arms": P.neck_sweep_in_head(grow=0),
                                       "link": P.link_sweep_in_head(), "horn": P.horn_sweep()}.items()}
    for name, shape in boards().items():
        m, near = mesh(shape), []
        pts = np.vstack([m.vertices, trimesh.sample.sample_surface(m, 1200, seed=1)[0]])
        for other, q in around.items():
            if np.maximum(q.bounds[0] - m.bounds[1], m.bounds[0] - q.bounds[1]).max() > 5:
                continue
            d = min(-trimesh.proximity.signed_distance(q, pts).max(),
                    -trimesh.proximity.signed_distance(m, trimesh.sample.sample_surface(q, 3000, seed=2)[0]).max())
            if d < 5:
                near.append(f"{other} {d:.1f}")
        print(f"{name:20s}", ", ".join(near) or "more than 5 from everything")


if __name__ == "__main__":
    main()
