"""Dynamic checks in MuJoCo: how the weight sits on the wheels and casters, the tilt servo's torque,
starting and braking, stopping at a desk edge, and spinning in place.

Run after mochi_mujoco.py:  python3 src/check_dynamics.py  ->  results/dynamics.json
"""
import json
import math
import pathlib

import mujoco
import numpy as np

import mochi_mujoco as M
import params as p

ROOT = pathlib.Path(__file__).resolve().parent.parent
LATENCY = 0.05          # s, from a TCRT seeing the edge to the motors braking (loop + I2C, an estimate)
G = 9.81


def load(table_edge_x=None):
    m = mujoco.MjModel.from_xml_string(M.model(table_edge_x), assets=assets())
    return m, mujoco.MjData(m)


def assets():
    return {f.name: f.read_bytes() for f in (ROOT / "sim" / "meshes").glob("*.stl")}


def gid(m, name):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, name)


def contact_loads(m, d):
    """Normal force (N) on each collision geom of the robot."""
    names = ["caster_front", "caster_back", "tire_l", "tire_r", "belly"]
    ids = {gid(m, n): n for n in names}
    out = {n: 0.0 for n in names}
    f = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]
        for g_ in (c.geom1, c.geom2):
            if g_ in ids:
                mujoco.mj_contactForce(m, d, i, f)
                out[ids[g_]] += abs(f[0])
    return out


class Servo:
    """Slews the servo command at the servo's no-load speed, as the real one moves."""

    def __init__(self, m, d):
        self.m, self.d, self.cmd = m, d, M.servo_ctrl(0)
        self.i = m.actuator("servo").id

    def step(self, tilt):
        tgt = M.servo_ctrl(tilt)
        s = M.SERVO_SPEED * self.m.opt.timestep
        self.cmd = min(max(tgt, self.cmd - s), self.cmd + s)
        self.d.ctrl[self.i] = self.cmd


def run(m, d, seconds, tilt=0.0, wheels=(0.0, 0.0), servo=None, each=None):
    servo = servo or Servo(m, d)
    end = d.time + seconds
    while d.time < end:
        servo.step(tilt)
        d.ctrl[m.actuator("wheel_l").id], d.ctrl[m.actuator("wheel_r").id] = wheels
        mujoco.mj_step(m, d)
        if each:
            each()
    return servo


def pitch_deg(d):
    w, x, y, z = d.qpos[3:7]
    return math.degrees(math.asin(max(-1, min(1, 2 * (w * y - z * x)))))


def check_static():
    out = {}
    for t in (-p.TILT_DOWN, 0.0, p.TILT_UP):
        m, d = load()
        sv = run(m, d, 0.4)
        run(m, d, 1.2, tilt=t, servo=sv)
        loads = contact_loads(m, d)
        total = sum(loads.values())
        out[f"{t:+.0f} deg"] = {
            "share_%": {k: round(100 * v / total, 1) for k, v in loads.items()},
            "com_mm": [round(1000 * c, 1) for c in (d.subtree_com[1][0] - d.qpos[0], d.subtree_com[1][2])],
            "servo_hold_kgcm": round(abs(d.sensor("servo_torque").data[0]) / G * 100, 3),
        }
    m, _ = load()
    out["mass_g"] = round(1000 * sum(m.body_mass), 0)
    return out


def check_tilt_moves():
    m, d = load()
    sv = run(m, d, 0.4)
    out = {}
    for a, b in ((0, p.TILT_UP), (p.TILT_UP, -p.TILT_DOWN), (-p.TILT_DOWN, 0)):
        t0, peak, reached = d.time, 0.0, None

        def each():
            nonlocal peak, reached
            peak = max(peak, abs(d.sensor("servo_torque").data[0]))
            if reached is None and abs(math.degrees(d.sensor("tilt").data[0]) - b) < 1.5:
                reached = d.time - t0
        run(m, d, 0.8, tilt=b, servo=sv, each=each)
        out[f"{a:+.0f} -> {b:+.0f} deg"] = {"time_s": round(reached, 3) if reached else None,
                                           "peak_kgcm": round(peak / G * 100, 2)}
    return out


def check_drive_brake():
    out = {}
    for tilt in (0.0, p.TILT_UP):
        m, d = load()
        sv = run(m, d, 0.3)
        run(m, d, 0.6, tilt=tilt, servo=sv)
        rec = {"pitch": [], "front": [], "back": [], "servo": [], "tilt": []}

        def each():
            loads = contact_loads(m, d)
            rec["pitch"].append(pitch_deg(d))
            rec["front"].append(loads["caster_front"])
            rec["back"].append(loads["caster_back"])
            rec["servo"].append(abs(d.sensor("servo_torque").data[0]))
            rec["tilt"].append(math.degrees(d.sensor("tilt").data[0]))
        top = M.N20_NOLOAD
        run(m, d, 1.0, tilt=tilt, wheels=(top, top), servo=sv, each=each)
        speed = float(np.linalg.norm(d.qvel[:2]))
        n_go = len(rec["pitch"])
        x0 = d.qpos[0]
        run(m, d, 0.8, tilt=tilt, wheels=(0, 0), servo=sv, each=each)
        stop = d.qpos[0] - x0
        go, brake = slice(0, n_go), slice(n_go, None)
        out[f"head {tilt:+.0f} deg"] = {
            "top_speed_m_s": round(speed, 3),
            "start_pitch_deg": [round(min(rec["pitch"][go]), 2), round(max(rec["pitch"][go]), 2)],
            "brake_pitch_deg": [round(min(rec["pitch"][brake]), 2), round(max(rec["pitch"][brake]), 2)],
            "stop_distance_mm": round(1000 * stop, 1),
            "min_front_caster_N": round(min(rec["front"]), 3), "min_back_caster_N": round(min(rec["back"]), 3),
            "head_swing_deg": round(max(rec["tilt"]) - min(rec["tilt"]), 2),
            "servo_peak_kgcm": round(max(rec["servo"]) / G * 100, 2),
        }
    return out


def check_edge():
    """Drive at a desk edge at several speeds; brake LATENCY after a TCRT is past the edge.

    Two ways to brake: "coast" sets the motors to 0 (the velocity servo brakes on back-EMF), "reverse"
    drives them backwards at full power until the robot stops. Reports how far the front caster stops
    from the edge (negative: it went over) and whether the robot fell off.
    """
    edge = 0.25
    out = {}
    for mode in ("coast", "reverse"):
        rows = {}
        for v_target in (0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.51):
            m, d = load(edge)
            sv = run(m, d, 0.3)
            w = min(M.N20_NOLOAD, v_target / (p.WHEEL_D / 2000))
            seen = None
            sites = [m.site("tcrt_l").id, m.site("tcrt_r").id]
            caster_max = -1.0
            while d.time < 6.0:
                if seen is None and max(d.site_xpos[s][0] for s in sites) > edge:
                    seen = d.time
                braking = seen is not None and d.time >= seen + LATENCY
                if not braking:
                    wheels = (w, w)
                elif mode == "reverse" and d.qvel[0] > 0.005:
                    wheels = (-M.N20_NOLOAD, -M.N20_NOLOAD)
                else:
                    wheels = (0, 0)
                run(m, d, m.opt.timestep, wheels=wheels, servo=sv)
                caster_max = max(caster_max, d.qpos[0] + p.CASTER_X[0] / 1000)
                if braking and d.time > seen + 0.8:
                    break
            rows[f"{v_target:.2f} m/s"] = {"front_caster_to_edge_mm": round(1000 * (edge - caster_max), 1),
                                          "fell_off": bool(d.qpos[2] < -0.05)}
        out[mode] = rows
    return out


def check_spin():
    m, d = load()
    sv = run(m, d, 0.3)
    top = M.N20_NOLOAD
    run(m, d, 1.0, wheels=(-top, top), servo=sv)
    yaw_rate = d.qvel[5]
    drift = 1000 * np.linalg.norm(d.qpos[:2])
    return {"yaw_rate_deg_s": round(math.degrees(yaw_rate), 0), "turn_time_s": round(2 * math.pi / abs(yaw_rate), 2),
            "centre_drift_mm": round(drift, 1)}


def main():
    import sys
    if "edge" in sys.argv:
        res = json.loads((ROOT / "results" / "dynamics.json").read_text())
        res["desk_edge"] = {"latency_s": LATENCY, **check_edge()}
        (ROOT / "results" / "dynamics.json").write_text(json.dumps(res, indent=2))
        print(json.dumps(res["desk_edge"], indent=2))
        return
    res = {"static": check_static(), "tilt_moves": check_tilt_moves(), "drive_brake": check_drive_brake(),
           "desk_edge": {"latency_s": LATENCY, **check_edge()}, "spin": check_spin()}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "dynamics.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
