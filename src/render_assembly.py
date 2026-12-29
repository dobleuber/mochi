"""Exploded views for docs/assembly.md: media/assembly/*.png.

The printed parts come from stl/ (run build.py first), the bought ones from the simple solids in parts.py.
Run from the repository root:  pip install pyvista && python3 src/render_assembly.py
"""
import pathlib

import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

import build123d as bd
import params as p
import parts as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "assembly"
PRINTED, TPU, METAL, BOARD, BLACK, CELL = "#f0a04b", "#4a4a4a", "#b8bcc4", "#2f8f5b", "#33363d", "#5b8def"


def solid(part):
    """A build123d part as a mesh."""
    v, t = part.tessellate(0.1, 0.3)
    faces = np.hstack([np.full((len(t), 1), 3), np.array(t)])
    return pv.PolyData(np.array([(q.X, q.Y, q.Z) for q in v]), faces)


def printed(name):
    return pv.read(ROOT / "stl" / f"{name}.stl")


def mirrored(mesh):
    """The same part on the other side of the robot (the parts it is used for are symmetric front to back)."""
    return mesh.reflect((0, 1, 0), point=(0, 0, 0))


def on_screen(pl, point):
    """Pixel of a point of the scene."""
    r = pl.renderer
    r.SetWorldPoint(*point, 1.0)
    r.WorldToDisplay()
    x, y, _ = r.GetDisplayPoint()
    return x, pl.window_size[1] - y


def picture(name, items, direction, size):
    """items: (label or None, mesh, colour, shift). The labels stand in a column on each side, with a line to their part."""
    pl = pv.Plotter(off_screen=True, window_size=size, lighting="light kit")
    pl.set_background("white")
    marks = []
    for label, mesh, colour, shift in items:
        m = mesh.translate(shift, inplace=False)
        pl.add_mesh(m, color=colour, smooth_shading=True, split_sharp_edges=True, feature_angle=35)
        if label:
            marks.append((label, m.center))
    pl.enable_parallel_projection()
    pl.view_vector(direction, viewup=(0, 0, 1))
    pl.reset_camera()
    pl.enable_anti_aliasing("ssaa")
    image = Image.fromarray(pl.screenshot(None, return_img=True)).convert("RGB")
    marks = [(label, on_screen(pl, c)) for label, c in marks]
    pl.close()

    draw, font, gap = ImageDraw.Draw(image), ImageFont.load_default(size=30), 46
    for right in (False, True):
        y_free = 0
        for label, (x, y) in sorted((m for m in marks if (m[1][0] > size[0] / 2) == right), key=lambda m: m[1][1]):
            ty = max(y, y_free + gap)
            y_free = ty
            w = draw.textlength(label, font=font)
            tx = size[0] - 20 - w if right else 20
            draw.line([(tx - 10 if right else tx + w + 10, ty), (x, y)], fill="#222222", width=3)
            draw.ellipse([x - 6, y - 6, x + 6, y + 6], fill="#222222")
            draw.text((tx, ty), label, fill="#222222", font=font, anchor="lm")
    image.save(OUT / f"{name}.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clamp, rim, tire = printed("motor_clamp"), printed("wheel_rim"), printed("tire")
    tub = printed("base_tub")
    front, back = (solid(bd.Pos(x, 0, 0) * P.caster()) for x in p.CASTER_X)
    picture("1_base", [
        ("battery", solid(P.battery()), CELL, (0, 0, 135)),
        ("battery_shelf", printed("battery_shelf"), PRINTED, (0, 0, 105)),
        ("motor_clamp", clamp, PRINTED, (0, 0, 72)), (None, mirrored(clamp), PRINTED, (0, 0, 72)),
        ("N20 motor", solid(P.n20(1)), METAL, (0, 0, 48)), (None, solid(P.n20(-1)), METAL, (0, 0, 48)),
        ("regulator", solid(P.buck()), BOARD, (0, 0, 40)),
        ("base_tub", tub, PRINTED, (0, 0, 0)),
        ("ball caster", front, METAL, (0, 0, -32)), (None, back, METAL, (0, 0, -32)),
    ], (1.0, 0.75, 0.75), (1300, 1400))
    picture("2_body", [
        ("neck", printed("neck"), PRINTED, (0, 0, 60)),
        ("base_dome", printed("base_dome"), PRINTED, (0, 0, 32)),
        ("base_tub", tub, PRINTED, (0, 0, 0)),
        ("wheel_rim", rim, PRINTED, (0, 35, 0)), (None, mirrored(rim), PRINTED, (0, -35, 0)),
        ("tire", tire, TPU, (0, 62, 0)), (None, mirrored(tire), TPU, (0, -62, 0)),
    ], (1.0, 0.75, 0.55), (1500, 1300))
    picture("3_head", [
        ("head_face", printed("head_face"), PRINTED, (125, 0, 0)),
        ("camera", solid(P.camera()), BOARD, (85, 0, 35)),
        ("displays", solid(P.eyes()), BLACK, (78, 0, 0)),
        ("Pi + Crickit", solid(P.pi_stack()), BOARD, (30, 0, 0)),
        ("head_tray", printed("head_tray"), PRINTED, (-8, 0, 0)),
        ("Pico", solid(P.pico()), BOARD, (-58, 0, 0)),
        ("pico_clip", printed("pico_clip"), PRINTED, (-32, 0, 0)),
        ("breadboards", solid(P.breadboards()), CELL, (-40, 0, 0)),
        ("microphone", solid(P.mic()), BOARD, (30, 45, 0)),
        ("servo", solid(P.servo()), CELL, (30, 0, -42)),
        ("speaker", solid(P.speaker()), METAL, (0, 0, 40)),
        ("head_back", printed("head_back"), PRINTED, (-115, 0, 0)),
    ], (0.75, 1.0, 0.45), (1700, 1150))


if __name__ == "__main__":
    main()
