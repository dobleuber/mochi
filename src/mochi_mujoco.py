"""Mochi as a MuJoCo model: the base on a free joint, two driven wheels, two ball casters, and the head
on its tilt axis, moved by the servo through the horn and the link to the neck pin (a closed 4-bar).

Run after build.py:  python3 src/mochi_mujoco.py  ->  sim/mochi.xml
"""
import json
import math
import pathlib

import params as p
import parts as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
MM = 0.001

# N20 6 V 200 rpm (1:100, Didacticas Electronicas N20-100:1-200RPM) run at 5 V by the Crickit: no-load speed and stall torque scale with voltage.
N20_NOLOAD = 200 * 5 / 6 * 2 * math.pi / 60          # rad/s
N20_STALL = 1.8 * 9.81 / 100 * 5 / 6                 # N*m (1.8 kg*cm at 6 V, seller figure)
# TS90A at 5 V: 1.5 kg*cm, 0.10 s/60 deg (catalogue). Full torque at ~4 deg of error; the motor's back-EMF
# through the gearbox is the damping (all torque is gone at the no-load speed).
SERVO_STALL = 1.5 * 9.81 / 100
SERVO_SPEED = math.radians(60) / 0.10
SERVO_KP = SERVO_STALL / 0.07
SERVO_DAMP = SERVO_STALL / SERVO_SPEED

g = {k: v / 1000 for k, v in p.MASS.items()}        # kg


def v(*xs):
    return " ".join(f"{x:.5g}" for x in xs)


def sim_numbers():
    return json.loads((ROOT / "results" / "parts.json").read_text())["_sim"]


def model(table_edge_x=None):
    """The MJCF text. table_edge_x (m): put the robot on a table that ends at that x, else on a floor."""
    s = sim_numbers()
    px, pz = p.PIVOT_X, p.PIVOT_Z
    rel = lambda c: v((c[0] - px) * MM, c[1] * MM, (c[2] - pz) * MM)          # head-frame position
    sx, sz = p.SERVO_SHAFT
    phi0 = math.radians(p.HORN_ANGLE0)
    y_horn = P.link_y()[0] - 1
    y_link = sum(P.link_y()) / 2
    hx, hz = P.horn_tip(p.HORN_ANGLE0)
    nx, nz = p.NECK_PIN
    # Contacts take the larger friction and condim of the two geoms: the ground is slippery and frictionless
    # (condim 1) so the casters roll freely, and the tires bring their own grip.
    ground = (f'<geom name="floor" type="plane" size="1 1 0.01" material="grid" contype="1" conaffinity="1" friction="0.02 0.005 0.0001" condim="1"/>'
              if table_edge_x is None else
              f'<geom name="table" type="box" pos="{v(table_edge_x - 0.5, 0, -0.01)}" size="0.5 0.5 0.01" material="wood" contype="1" conaffinity="1" friction="0.02 0.005 0.0001" condim="1"/>'
              f'<geom name="floor" type="plane" pos="0 0 -0.75" size="2 2 0.01" material="grid" contype="1" conaffinity="1" friction="0.02 0.005 0.0001" condim="1"/>')
    b = p.BASE
    return f"""<mujoco model="mochi">
  <compiler angle="radian" meshdir="meshes"/>
  <option timestep="0.0005" integrator="implicitfast"/>
  <visual><global offwidth="1600" offheight="1200"/><quality shadowsize="4096"/></visual>
  <asset>
    <texture name="grid" type="2d" builtin="checker" rgb1=".92 .92 .9" rgb2=".84 .84 .82" width="512" height="512"/>
    <material name="grid" texture="grid" texrepeat="20 20"/>
    <material name="wood" rgba=".72 .56 .40 1"/>
    <material name="shell" rgba=".95 .93 .89 1"/>
    <material name="dark" rgba=".16 .17 .19 1"/>
    <material name="board" rgba=".18 .45 .30 1"/>
    <material name="tpu" rgba=".12 .12 .13 1"/>
    <material name="eye" rgba=".08 .1 .14 1"/>
    {"".join(f'<mesh name="{n}" file="{n}.stl" scale="{v(MM, MM, MM)}"/>' for n in ("base", "neck", "base_parts", "rim", "tire", "head", "head_pi", "head_eyes", "head_parts"))}
  </asset>
  <default>
    <geom contype="0" conaffinity="0" group="1"/>
    <default class="col"><geom contype="1" conaffinity="1" group="3" rgba="1 0 0 .3"/></default>
  </default>
  <worldbody>
    <light pos="0.3 -0.4 1.2" dir="-0.25 0.35 -1" diffuse=".8 .8 .8" castshadow="true"/>
    <light pos="-0.5 0.5 1" dir="0.5 -0.5 -1" diffuse=".35 .35 .35" castshadow="false"/>
    {ground}
    <body name="chassis" pos="0 0 0.0005">
      <freejoint name="root"/>
      <geom type="mesh" mesh="base" material="shell" mass="0"/>
      <geom type="mesh" mesh="neck" material="shell" mass="0"/>
      <geom type="mesh" mesh="base_parts" material="dark" mass="0"/>
      <!-- masses where they sit -->
      <geom type="sphere" size=".005" pos="{v(*(c * MM for c in s['base_com']))}" mass="{s['base_g'] / 1000:.4f}" rgba="0 0 0 0"/>
      <geom type="box" size="{v(p.BATT_L / 2 * MM, p.BATT_W / 2 * MM, p.BATT_H / 2 * MM)}" pos="{v(p.BATT_X * MM, 0, (p.BATT_Z + p.BATT_H / 2) * MM)}" mass="{g['battery']}" rgba="0 0 0 0"/>
      <geom type="box" size="{v(p.BUCK_W / 2 * MM, p.BUCK_L / 2 * MM, p.BUCK_T / 2 * MM)}" pos="{v(p.BUCK_XS[0] * MM, 0, (p.BUCK_Z + p.BUCK_T / 2) * MM)}" mass="{g['buck']}" rgba="0 0 0 0"/>
      <geom type="box" size="{v(p.BUCK_W / 2 * MM, p.BUCK_L / 2 * MM, p.BUCK_T / 2 * MM)}" pos="{v(p.BUCK_XS[1] * MM, 0, (p.BUCK_Z + p.BUCK_T / 2) * MM)}" mass="{g['buck']}" rgba="0 0 0 0"/>
      <geom type="box" size=".006 .025 .005" pos="{v(p.AXLE_X * MM, 0, p.AXLE_Z * MM)}" mass="{g['n20']}" rgba="0 0 0 0"/>
      <geom type="box" size=".02 .02 .01" pos="0 0 .045" mass="{g['wiring'] * 0.6:.4f}" rgba="0 0 0 0"/>
      <!-- collisions: the two caster balls, and the base for anything that scrapes -->
      {"".join(f'<geom name="caster_{i}" class="col" type="sphere" size="{p.CASTER_BALL_D / 2 * MM}" pos="{v(cx * MM, 0, p.CASTER_BALL_D / 2 * MM)}" friction="0.02 0.005 0.0001" condim="1" mass="0.0097"/>' for i, cx in zip(("front", "back"), p.CASTER_X))}
      <geom name="belly" class="col" type="ellipsoid" friction="0.4 0.005 0.0001" condim="3" size="{v(b['a'] * 0.95 * MM, b['b'] * 0.95 * MM, 0.022)}" pos="{v(b['cx'] * MM, 0, 0.035)}" mass="0"/>
      <site name="tcrt_l" pos="{v(p.TCRT_X * MM, p.TCRT_Y * MM, p.FLOOR_Z * MM)}" size=".002"/>
      <site name="tcrt_r" pos="{v(p.TCRT_X * MM, -p.TCRT_Y * MM, p.FLOOR_Z * MM)}" size=".002"/>
      <site name="neck_pin" pos="{v(nx * MM, y_link * MM, nz * MM)}" size=".0015"/>
      {"".join(f'''<body name="wheel_{n}" pos="{v(p.AXLE_X * MM, sy * p.WHEEL_Y * MM, p.AXLE_Z * MM)}">
        <joint name="wheel_{n}" type="hinge" axis="0 1 0" damping="0.00002" armature="0.00001"/>
        <geom type="mesh" mesh="rim" material="shell" {'euler="0 0 3.14159"' if sy < 0 else ''} mass="{s['rim_g'] / 1000:.4f}"/>
        <geom type="mesh" mesh="tire" material="tpu" {'euler="0 0 3.14159"' if sy < 0 else ''} mass="{s['tire_g'] / 1000:.4f}"/>
        <geom name="tire_{n}" class="col" type="cylinder" size="{v(p.WHEEL_D / 2 * MM, (p.WHEEL_W - 1.6) / 2 * MM)}" euler="1.5708 0 0" friction="0.9 0.005 0.0001" condim="4" mass="0"/>
      </body>''' for n, sy in (("l", 1), ("r", -1)))}
      <body name="head" pos="{v(px * MM, 0, pz * MM)}">
        <joint name="tilt" type="hinge" axis="0 -1 0" range="{v(-math.radians(p.TILT_DOWN + 1), math.radians(p.TILT_UP + 1))}" limited="true" damping="0.0005" frictionloss="0.001"/>
        <geom type="mesh" mesh="head" material="shell" mass="0"/>
        <geom type="mesh" mesh="head_pi" material="board" mass="0"/>
        <geom type="mesh" mesh="head_eyes" material="eye" mass="0"/>
        <geom type="mesh" mesh="head_parts" material="dark" mass="0"/>
        <geom type="sphere" size=".004" pos="{rel(s['head_shell_com'])}" mass="{s['head_shell_g'] / 1000:.4f}" rgba="0 0 0 0"/>
        <geom type="box" size=".013 .042 .028" pos="{rel(s['pi_com'])}" mass="{g['pi4'] + g['crickit']}" rgba="0 0 0 0"/>
        <geom type="box" size=".004 .04 .019" pos="{rel(s['eyes_com'])}" mass="{g['eyes']}" rgba="0 0 0 0"/>
        <geom type="box" size=".006 .012 .012" pos="{rel(s['camera_com'])}" mass="{g['camera']}" rgba="0 0 0 0"/>
        <geom type="box" size=".003 .02 .02" pos="{rel(s['speaker_com'])}" mass="{g['speaker']}" rgba="0 0 0 0"/>
        <geom type="box" size=".011 .011 .006" pos="{rel(s['servo_com'])}" mass="{g['servo']}" rgba="0 0 0 0"/>
        <geom type="sphere" size=".004" pos="{rel((p.MIC_X, p.MIC_CAP_Y - 8, p.MIC_CAP_Z))}" mass="{g['mic']}" rgba="0 0 0 0"/>
        <geom type="box" size=".0105 .0255 .002" pos="{rel((p.PICO_X, 0, p.PICO_Z))}" mass="{g['pico']}" rgba="0 0 0 0"/>
        <geom type="box" size=".01 .01 .01" pos="0 0 -.016" mass="{g['wiring'] * 0.4:.4f}" rgba="0 0 0 0"/>
        <camera name="eye_cam" pos="{v((p.CAM_FACE_X + 3 - px) * MM, 0, (p.CAM_Z - pz) * MM)}" xyaxes="0 -1 0 0 0 1" fovy="41"/>
        <body name="horn" pos="{v((sx - px) * MM, y_horn * MM, (sz - pz) * MM)}">
          <joint name="servo" type="hinge" axis="0 -1 0" damping="{SERVO_DAMP:.5g}" armature="0.000002"/>
          <geom type="capsule" fromto="0 0 0 {v(p.HORN_R * math.cos(phi0) * MM, 0, p.HORN_R * math.sin(phi0) * MM)}" size=".0025" rgba=".95 .95 .95 1" mass="0.0008"/>
          <body name="link" pos="{v(p.HORN_R * math.cos(phi0) * MM, (y_link - y_horn) * MM, p.HORN_R * math.sin(phi0) * MM)}">
            <joint name="link" type="hinge" axis="0 -1 0"/>
            <geom type="capsule" fromto="0 0 0 {v((nx - hx) * MM, 0, (nz - hz) * MM)}" size=".003" material="shell" mass="{s['link_g'] / 1000:.4f}"/>
          </body>
        </body>
      </body>
    </body>
  </worldbody>
  <equality>
    <connect name="link_to_pin" body1="link" body2="chassis" anchor="{v((nx - hx) * MM, 0, (nz - hz) * MM)}" solref="0.002 1"/>
  </equality>
  <contact><exclude body1="chassis" body2="head"/></contact>
  <actuator>
    <velocity name="wheel_l" joint="wheel_l" kv="{N20_STALL / N20_NOLOAD:.6g}" forcerange="{v(-N20_STALL, N20_STALL)}" ctrlrange="{v(-N20_NOLOAD, N20_NOLOAD)}"/>
    <velocity name="wheel_r" joint="wheel_r" kv="{N20_STALL / N20_NOLOAD:.6g}" forcerange="{v(-N20_STALL, N20_STALL)}" ctrlrange="{v(-N20_NOLOAD, N20_NOLOAD)}"/>
    <position name="servo" joint="servo" kp="{SERVO_KP:.5g}" forcerange="{v(-SERVO_STALL, SERVO_STALL)}" ctrlrange="-3 3"/>
  </actuator>
  <sensor>
    <actuatorfrc name="servo_torque" actuator="servo"/>
    <jointpos name="tilt" joint="tilt"/>
    <subtreecom name="com" body="chassis"/>
  </sensor>
</mujoco>
"""


def servo_ctrl(tilt_deg):
    """Servo command (rad, relative to the assembled horn angle) that holds the head at `tilt_deg`."""
    return math.radians(P.horn_angle(tilt_deg) - p.HORN_ANGLE0)


if __name__ == "__main__":
    (ROOT / "sim").mkdir(exist_ok=True)
    (ROOT / "sim" / "mochi.xml").write_text(model())
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(ROOT / "sim" / "mochi.xml"))
    print("bodies", m.nbody, "mass kg", round(sum(m.body_mass), 4))
