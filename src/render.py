"""Renders of the assembled robot from the MuJoCo model: media/*.png.

Run after mochi_mujoco.py:  MUJOCO_GL=egl python3 src/render.py
"""
import pathlib

import mujoco
from PIL import Image

from mochi_mujoco import servo_ctrl

ROOT = pathlib.Path(__file__).resolve().parent.parent


def settle(m, d, tilt=0.0, t=0.6):
    d.ctrl[:] = 0
    d.ctrl[m.actuator("servo").id] = servo_ctrl(tilt)
    while d.time < t:
        mujoco.mj_step(m, d)


def shot(m, d, name, azimuth, elevation, distance=0.42, lookat=(0.0, 0.0, 0.085), w=1200, h=900):
    r = mujoco.Renderer(m, h, w)
    cam = mujoco.MjvCamera()
    cam.azimuth, cam.elevation, cam.distance = azimuth, elevation, distance
    cam.lookat[:] = lookat
    opt = mujoco.MjvOption()
    r.update_scene(d, cam, opt)
    Image.fromarray(r.render()).save(ROOT / "media" / name)
    r.close()


def main():
    (ROOT / "media").mkdir(exist_ok=True)
    m = mujoco.MjModel.from_xml_path(str(ROOT / "sim" / "mochi.xml"))
    for tilt, tag in ((0, "level"), (30, "look_up")):
        d = mujoco.MjData(m)
        settle(m, d, tilt)
        shot(m, d, f"mochi_{tag}.png", azimuth=215, elevation=-18)
        shot(m, d, f"mochi_{tag}_side.png", azimuth=270, elevation=0, lookat=(0, 0, 0.085))
    d = mujoco.MjData(m)
    settle(m, d, 0)
    shot(m, d, "mochi_front.png", azimuth=180, elevation=-8)
    shot(m, d, "mochi_back.png", azimuth=35, elevation=-20)
    opt_xray(m, d)


def opt_xray(m, d):
    """Cutaway: the shells see-through, to show what is inside."""
    for name in ("base", "head", "neck"):
        gid = [i for i in range(m.ngeom) if m.geom_dataid[i] == m.mesh(name).id and m.geom_type[i] == mujoco.mjtGeom.mjGEOM_MESH]
        for i in gid:
            m.geom_rgba[i] = (0.95, 0.93, 0.89, 0.25)
            m.geom_matid[i] = -1
    shot(m, d, "mochi_xray.png", azimuth=230, elevation=-15)
    shot(m, d, "mochi_xray_side.png", azimuth=270, elevation=0, lookat=(0, 0, 0.085))


if __name__ == "__main__":
    main()
