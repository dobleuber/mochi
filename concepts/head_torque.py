"""Can the TS90A tilt concept B's head? Mass, centre of mass and inertia from the parts and the shell,
then the static torque over the tilt range and a MuJoCo run of fast moves while the robot brakes.

Run from concepts/ after build_concepts.py:  python3 head_torque.py  ->  head_torque.json
"""
import json
import pathlib

import mujoco
import numpy as np
import trimesh

import layouts as L

HERE = pathlib.Path(__file__).resolve().parent
G = 9.81
SERVO_STALL = 1.5 * G / 100          # N*m, TS90A catalogue at 4.8-5 V (1.5 kg*cm); real ones are often lower
SERVO_SPEED = np.radians(60) / 0.10  # rad/s, catalogue 0.10 s/60 deg
SERVO_KP = SERVO_STALL / 0.07
# Back-EMF of the servo motor through its gearbox: the stall torque is gone at the no-load speed.
PLA_SHELL = 1.24e-3 * 1.0            # g/mm^3, thin walls print solid
SHELL_T = 2.0                        # mm, head wall

MASS_G = {"pi + crickit": 46 + 30, "eyes": 18, "camera": 4, "speaker": 12, "servo": 9}
MOUNTS_G = 12                        # standoffs, eye bezels, screws, cable slack


def head_parts(pivot_shift=0.0):
    """Point masses (kg, x m, z m from the pivot) and box inertias of the head, with its shell.
    pivot_shift: move the tilt axis up by this many mm (cheek arms) instead of at the servo shaft."""
    P = L.P + pivot_shift
    items = []
    for k, boxes in L.B["head"].items():
        x0, x1, y0, y1, z0, z1 = boxes[0]
        m = MASS_G[k] / 1000
        items.append((k, m, (x0 + x1) / 2e3, (z0 + z1) / 2e3 - P / 1e3, ((x1 - x0) / 1e3, (y1 - y0) / 1e3, (z1 - z0) / 1e3)))
    shell = trimesh.load(HERE / "out" / "B_dango_1.stl")   # metres, already lifted onto the base
    area = shell.area * 1e6                                   # mm^2
    m_shell = area * SHELL_T * PLA_SHELL / 1000
    c = shell.centroid
    # the shell was lifted onto the base with the pivot: its height above the pivot is the same lift
    items.append(("shell", m_shell, c[0], c[2] - (P + head_lift()) / 1e3, tuple(shell.extents * 0.7)))
    items.append(("mounts", MOUNTS_G / 1000, 0.0, 0.035 - pivot_shift / 1e3, (0.04, 0.08, 0.04)))
    return items


def head_lift():
    r = json.loads((HERE / "results.json").read_text())
    return r["B_dango"]["pivot_z"] - L.P


def static(items, deg):
    """Gravity torque about the tilt axis (N*m) at a tilt of `deg` (nose up positive)."""
    t = np.radians(deg)
    return G * sum(m * (x * np.cos(t) - z * np.sin(t)) for _, m, x, z, _ in items)


def sim(items, decel=3.0):
    """Head on a hinge on a cart. Fast tilt steps, then the cart brakes at `decel` m/s^2.
    Returns the peak servo torque and the worst tracking error."""
    geoms = "".join(
        f'<geom type="box" size="{sx / 2} {sy / 2} {sz / 2}" pos="{x} 0 {z}" mass="{m}"/>' for _, m, x, z, (sx, sy, sz) in items)
    xml = f"""<mujoco><option timestep="0.0005" gravity="0 0 -9.81"/>
      <worldbody><body name="cart"><joint name="slide" type="slide" axis="1 0 0"/><geom type="box" size=".05 .04 .02" mass="0.25"/>
        <body name="head" pos="0 0 0.08"><joint name="tilt" type="hinge" axis="0 -1 0" damping="{SERVO_STALL / SERVO_SPEED}" armature="0.00005" frictionloss="0.002"/>
          {geoms}</body></body></worldbody>
      <actuator><position name="tilt" joint="tilt" kp="{SERVO_KP}" forcerange="{-SERVO_STALL} {SERVO_STALL}"/>
        <motor name="push" joint="slide"/></actuator></mujoco>"""
    m = mujoco.MjModel.from_xml_string(xml)
    d = mujoco.MjData(m)
    total = sum(it[1] for it in items) + 0.25
    target = [(0.0, 0.0), (0.3, 35.0), (0.9, -8.0), (1.5, 35.0), (2.1, 0.0)]
    peak, worst_err, saturated, settle = 0.0, 0.0, 0.0, {}
    cmd = 0.0
    while d.time < 3.2:
        goal = [a for t, a in target if d.time >= t][-1]
        # the servo slews at its catalogue speed toward the goal
        step = SERVO_SPEED * m.opt.timestep
        cmd = min(max(np.radians(goal), cmd - step), cmd + step)
        d.ctrl[0] = cmd
        # the robot drives at 0.4 m/s, then brakes hard at 2.4 s
        d.ctrl[1] = -decel * total if 2.4 <= d.time < 2.4 + 0.4 / decel else 0.0
        mujoco.mj_step(m, d)
        tau = abs(d.actuator_force[0])
        peak = max(peak, tau)
        if tau >= SERVO_STALL * 0.999:
            saturated += m.opt.timestep
        if d.time > 0.3:
            worst_err = max(worst_err, abs(np.degrees(d.qpos[1] - cmd)))
        for t, a in target[1:]:
            if t <= d.time and t not in settle and abs(np.degrees(d.qpos[1]) - a) < 2:
                settle[t] = round(d.time - t, 3)
    return peak, worst_err, saturated, settle


def main():
    out = {}
    for label, shift in (("pivot at the servo shaft", 0.0), ("pivot raised 30 mm, near the centre of mass", 30.0)):
        items = head_parts(shift)
        M = sum(m for _, m, *_ in items)
        cx = sum(m * x for _, m, x, *_ in items) / M
        cz = sum(m * z for _, m, _, z, _ in items) / M
        torques = {d: static(items, d) for d in range(-8, 36)}
        worst = max(torques.items(), key=lambda kv: abs(kv[1]))
        peak, err, sat, settle = sim(items)
        out[label] = {
            "mass_g": round(M * 1000), "com_mm_from_pivot": [round(cx * 1000, 1), round(cz * 1000, 1)],
            "parts_g": {k: round(m * 1000, 1) for k, m, *_ in items},
            "static_worst": {"tilt_deg": worst[0], "torque_kgcm": round(abs(worst[1]) / G * 100, 2)},
            "servo_stall_kgcm": 1.5,
            "static_margin": round(SERVO_STALL / abs(worst[1]), 1),
            "dynamic_peak_kgcm": round(peak / G * 100, 2), "time_at_stall_s": round(sat, 3),
            "worst_lag_deg": round(err, 1), "settle_s": settle,
        }
    (HERE / "head_torque.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
