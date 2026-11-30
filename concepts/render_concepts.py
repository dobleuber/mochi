"""Renders of the body concepts: media/concept_*.png (solid and see-through), from out/concepts.xml."""
import pathlib

import mujoco
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
MEDIA = HERE.parent / "media"
NAMES = ["A_pebble", "B_dango", "C_egg"]

# Today's robot (from ../sim/meshes), placed left of the concepts for the line-up.
SC = 'scale=".001 .001 .001"'
CURRENT_ASSETS = "".join(f'<mesh name="cur_{n}" file="../../sim/meshes/{n}.stl" {SC}/>'
                         for n in ("chassis", "chassis_bought", "rim", "tire", "head", "eyes"))
CURRENT_BODY = (
    '<body name="current" pos="0 -0.4 0.0003">'
    '<geom type="mesh" mesh="cur_chassis" rgba=".93 .91 .87 1"/><geom type="mesh" mesh="cur_chassis_bought" rgba=".16 .17 .19 1"/>'
    + "".join(f'<geom type="mesh" mesh="cur_rim" pos="-.04 {s * .039} .02" {"euler=\"0 0 3.14159\"" if s < 0 else ""} rgba=".93 .91 .87 1"/>'
              f'<geom type="mesh" mesh="cur_tire" pos="-.04 {s * .039} .02" rgba=".12 .12 .13 1"/>' for s in (1, -1))
    + '<geom type="mesh" mesh="cur_head" pos="-.006 0 .086" rgba=".93 .91 .87 1"/>'
      '<geom type="mesh" mesh="cur_eyes" pos="-.006 0 .086" rgba=".35 .8 1 1"/></body>')


def shot(m, d, path, lookat, azimuth, elevation, distance, w=1000, h=900):
    r = mujoco.Renderer(m, h, w)
    cam = mujoco.MjvCamera()
    cam.azimuth, cam.elevation, cam.distance = azimuth, elevation, distance
    cam.lookat[:] = lookat
    r.update_scene(d, cam)
    Image.fromarray(r.render()).save(path)
    r.close()


def main():
    xml = (HERE / "out" / "concepts.xml").read_text()
    xml = xml.replace("</asset>", CURRENT_ASSETS + "</asset>").replace("</worldbody>", CURRENT_BODY + "</worldbody>")
    (HERE / "out" / "lineup.xml").write_text(xml)
    m = mujoco.MjModel.from_xml_path(str(HERE / "out" / "lineup.xml"))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    for i, n in enumerate(NAMES):
        y = (i - 1) * 0.2
        shot(m, d, MEDIA / f"concept_{n}.png", (0, y, 0.085), 215, -15, 0.42)
        shot(m, d, MEDIA / f"concept_{n}_xray.png", (0, y + 1.0, 0.085), 240, -20, 0.42)
    shot(m, d, MEDIA / "concepts_lineup.png", (0, -0.1, 0.08), 180, -8, 0.95, 1600, 700)


if __name__ == "__main__":
    main()
