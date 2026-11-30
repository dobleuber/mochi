"""Mochi as a MuJoCo model: chassis on a free joint, two driven wheels, a ball caster and the tilting head.

Run after build.py:  python3 src/mochi_mujoco.py  ->  sim/mochi.xml
"""
import pathlib

import params as p
import parts as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
MM = 0.001

# N20 6 V 300 rpm (1:100) run at 5 V by the Crickit: no-load speed and stall torque scale with voltage.
N20_NOLOAD = 300 * 5 / 6 * 2 * 3.14159 / 60          # rad/s
N20_STALL = 0.39 * 9.81 / 100 * 5 / 6                # N*m (0.39 kg*cm at 6 V, seller figure)
# TS90A at 5 V: about 1.5 kg*cm, full torque at ~4 degrees of error.
SERVO_STALL = 1.5 * 9.81 / 100
SERVO_KP = SERVO_STALL / 0.07

g = {k: v / 1000 for k, v in p.MASS.items()}        # kg


def v(*xs):
    return " ".join(f"{x:.5g}" for x in xs)


def model(table_edge_x=None):
    """The MJCF text. table_edge_x (m): put the robot on a table that ends at that x, else on a floor."""
    wheel_y = p.BODY_W / 2 + 1 + p.WHEEL_W / 2
    fx0 = P.INNER_X - p.BUCK_T - 0.5
    pi_z = p.DECK_Z + p.DECK_T + p.PI_STANDOFF
    head_xc, head_zc = P.HEAD_XC, P.HEAD_ZC
    ground = (f'<geom name="floor" type="plane" size="1 1 0.01" material="grid" contype="1" conaffinity="1" group="0"/>' if table_edge_x is None else
              f'<geom name="table" type="box" pos="{v(table_edge_x - 0.5, 0, -0.01)}" size="0.5 0.5 0.01" material="wood" contype="1" conaffinity="1" group="0"/>'
              f'<geom name="floor" type="plane" pos="0 0 -0.75" size="2 2 0.01" material="grid" contype="1" conaffinity="1" group="0"/>')
    return f"""<mujoco model="mochi">
  <compiler angle="radian" meshdir="meshes"/>
  <option timestep="0.0005" integrator="implicitfast"/>
  <visual><global offwidth="1600" offheight="1200"/><quality shadowsize="4096"/></visual>
  <asset>
    <texture name="grid" type="2d" builtin="checker" rgb1=".92 .92 .9" rgb2=".84 .84 .82" width="512" height="512"/>
    <material name="grid" texture="grid" texrepeat="20 20"/>
    <material name="wood" rgba=".72 .56 .40 1"/>
    <material name="shell" rgba=".93 .91 .87 1"/>
    <material name="dark" rgba=".16 .17 .19 1"/>
    <material name="board" rgba=".18 .45 .30 1"/>
    <material name="tpu" rgba=".12 .12 .13 1"/>
    <material name="eye" rgba=".35 .80 1 1"/>
    <mesh name="chassis" file="chassis.stl" scale="{v(MM, MM, MM)}"/>
    <mesh name="chassis_bought" file="chassis_bought.stl" scale="{v(MM, MM, MM)}"/>
    <mesh name="boards" file="boards.stl" scale="{v(MM, MM, MM)}"/>
    <mesh name="rim" file="rim.stl" scale="{v(MM, MM, MM)}"/>
    <mesh name="tire" file="tire.stl" scale="{v(MM, MM, MM)}"/>
    <mesh name="head" file="head.stl" scale="{v(MM, MM, MM)}"/>
    <mesh name="eyes" file="eyes.stl" scale="{v(MM, MM, MM)}"/>
  </asset>
  <default>
    <geom contype="0" conaffinity="0" group="1"/>
    <default class="col"><geom contype="1" conaffinity="1" group="3" rgba="1 0 0 .3"/></default>
  </default>
  <worldbody>
    <light pos="0.3 -0.4 1.2" dir="-0.25 0.35 -1" diffuse=".8 .8 .8" castshadow="true"/>
    <light pos="-0.5 0.5 1" dir="0.5 -0.5 -1" diffuse=".35 .35 .35" castshadow="false"/>
    {ground}
    <body name="chassis" pos="0 0 0.0003">
      <freejoint name="root"/>
      <geom type="mesh" mesh="chassis" material="shell" mass="{(66.4 + 8.9 + 21.0 + 1.6) / 1000:.4f}"/>
      <geom type="mesh" mesh="chassis_bought" material="dark" mass="0"/>
      <geom type="mesh" mesh="boards" material="board" mass="0"/>
      <!-- bought parts' masses where they sit -->
      <geom type="box" size="{v(p.BATT_L / 2 * MM, p.BATT_W / 2 * MM, p.BATT_H / 2 * MM)}" pos="{v((p.BATT_X0 + p.BATT_L / 2) * MM, 0, (P.FLOOR_TOP + p.BATT_H / 2) * MM)}" mass="{g['battery']}" rgba="0 0 0 0"/>
      <geom type="box" size="{v(p.BUCK_T / 2 * MM, p.BUCK_L / 2 * MM, p.BUCK_W / 2 * MM)}" pos="{v((fx0 + p.BUCK_T / 2) * MM, 0, (P.FLOOR_TOP + p.BUCK_W / 2) * MM)}" mass="{g['buck']}" rgba="0 0 0 0"/>
      <geom type="box" size="{v(p.PI_L / 2 * MM, p.PI_W / 2 * MM, 0.008)}" pos="{v((p.PI_X0 + p.PI_L / 2) * MM, 0, (pi_z + 8) * MM)}" mass="{g['pi4'] + g['crickit'] + g['wiring'] + g['mic']}" rgba="0 0 0 0"/>
      <geom type="box" size=".006 .013 .005" pos="{v(p.AXLE_X * MM, 0, p.AXLE_Z * MM)}" mass="{g['n20']}" rgba="0 0 0 0"/>
      <geom type="box" size=".011 .011 .006" pos="{v((p.PIVOT_X + 5) * MM, 0, p.PIVOT_Z * MM)}" mass="{g['servo']}" rgba="0 0 0 0"/>
      <!-- collisions: the caster ball, and the tub for anything that scrapes -->
      <geom name="caster" class="col" type="sphere" size="{p.CASTER_BALL_D / 2 * MM}" pos="{v(p.CASTER_X * MM, 0, p.CASTER_BALL_D / 2 * MM)}" friction="0.02 0.005 0.0001" condim="1" mass="0.0035"/>
      <geom name="tub" class="col" type="box" size="{v(p.BODY_L / 2 * MM, p.BODY_W / 2 * MM, (p.BODY_TOP - p.FLOOR_Z) / 2 * MM)}" pos="{v(0, 0, (p.BODY_TOP + p.FLOOR_Z) / 2 * MM)}" mass="0"/>
      <site name="tcrt_l" pos="{v((P.INNER_X - 7) * MM, (P.INNER_Y - 6.5) * MM, p.FLOOR_Z * MM)}" size=".002"/>
      <site name="tcrt_r" pos="{v((P.INNER_X - 7) * MM, -(P.INNER_Y - 6.5) * MM, p.FLOOR_Z * MM)}" size=".002"/>
      <site name="com_probe" pos="0 0 0" size=".001"/>
      <body name="wheel_l" pos="{v(p.AXLE_X * MM, wheel_y * MM, p.AXLE_Z * MM)}">
        <joint name="wheel_l" type="hinge" axis="0 1 0" damping="0.00002" armature="0.00001"/>
        <geom type="mesh" mesh="rim" material="shell" mass="0.0036"/>
        <geom type="mesh" mesh="tire" material="tpu" mass="0.0038"/>
        <geom name="tire_l" class="col" type="cylinder" size="{v(p.WHEEL_D / 2 * MM, (p.WHEEL_W - 1.6) / 2 * MM)}" euler="1.5708 0 0" friction="0.9 0.005 0.0001" condim="4" mass="0"/>
      </body>
      <body name="wheel_r" pos="{v(p.AXLE_X * MM, -wheel_y * MM, p.AXLE_Z * MM)}">
        <joint name="wheel_r" type="hinge" axis="0 1 0" damping="0.00002" armature="0.00001"/>
        <geom type="mesh" mesh="rim" material="shell" euler="0 0 3.14159" mass="0.0036"/>
        <geom type="mesh" mesh="tire" material="tpu" mass="0.0038"/>
        <geom name="tire_r" class="col" type="cylinder" size="{v(p.WHEEL_D / 2 * MM, (p.WHEEL_W - 1.6) / 2 * MM)}" euler="1.5708 0 0" friction="0.9 0.005 0.0001" condim="4" mass="0"/>
      </body>
      <body name="head" pos="{v(p.PIVOT_X * MM, 0, p.PIVOT_Z * MM)}">
        <joint name="tilt" type="hinge" axis="0 -1 0" range="{v(-p.TILT_DOWN * 3.14159 / 180, p.TILT_UP * 3.14159 / 180)}" damping="0.002" armature="0.00005" frictionloss="0.002"/>
        <geom type="mesh" mesh="head" material="shell" mass="0.0326"/>
        <geom type="mesh" mesh="eyes" material="eye" mass="{g['eyes'] + g['camera']}"/>
        <geom type="box" size=".004 .02 .02" pos="{v((P.HEAD_X0 + 4) * MM, 0, (head_zc + 15) * MM)}" mass="{g['speaker']}" material="dark"/>
        <camera name="eye_cam" pos="{v((P.HEAD_X0 + p.HEAD_D) * MM, 0, (head_zc + p.CAM_Z) * MM)}" xyaxes="0 -1 0 0 0 1" fovy="41"/>
      </body>
    </body>
  </worldbody>
  <actuator>
    <velocity name="wheel_l" joint="wheel_l" kv="{N20_STALL / N20_NOLOAD:.6g}" forcerange="{v(-N20_STALL, N20_STALL)}" ctrlrange="{v(-N20_NOLOAD, N20_NOLOAD)}"/>
    <velocity name="wheel_r" joint="wheel_r" kv="{N20_STALL / N20_NOLOAD:.6g}" forcerange="{v(-N20_STALL, N20_STALL)}" ctrlrange="{v(-N20_NOLOAD, N20_NOLOAD)}"/>
    <position name="tilt" joint="tilt" kp="{SERVO_KP:.5g}" forcerange="{v(-SERVO_STALL, SERVO_STALL)}" ctrlrange="{v(-p.TILT_DOWN * 3.14159 / 180, p.TILT_UP * 3.14159 / 180)}"/>
  </actuator>
  <sensor>
    <actuatorfrc name="tilt_torque" actuator="tilt"/>
    <subtreecom name="com" body="chassis"/>
  </sensor>
</mujoco>
"""


if __name__ == "__main__":
    (ROOT / "sim").mkdir(exist_ok=True)
    (ROOT / "sim" / "mochi.xml").write_text(model())
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(ROOT / "sim" / "mochi.xml"))
    print("bodies", m.nbody, "mass kg", round(sum(m.body_mass), 4))
