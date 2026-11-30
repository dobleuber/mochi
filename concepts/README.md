# Body concepts

Three rounder bodies, each sized by `build_concepts.py` as the smallest rounded shell (a superellipsoid,
exponent 2.5) that holds the bought parts a 2.5 mm wall in. The parts are catalogue boxes placed by hand
in `layouts.py`. Renders in `../media/concept_*.png` (`render_concepts.py`).

| Concept | Insides | Length × width × height (mm) | Footprint (cm²) |
|---------|---------|------------------------------|-----------------|
| Today (box body, rounded head) | Pi flat on a deck in the body | 126 × 86 × 142 | 108 |
| A. Pebble | Same as today, rounded shell | 138 × 109 × 186 | 150 |
| B. Dango | Pi stands up in the head; base holds battery, buck and motors; axle in the middle | 111 × 117 × 161 (base 111 × 79 × 56) | 130 |
| C. Egg | B's insides in one egg; the top cap is the head | 91 × 113 × 165 | 103 |

What sets the size:

- A rounded shell around a rectangular brick (the 85 × 56 × 30 mm Pi 4 + Crickit stack) needs more room
  than a box, so rounding the current layout (A) makes it bigger.
- The width of the head is set by the two 38 mm eyes side by side, not by the Pi: with a Pi Zero 2 W
  under the Crickit instead, B's head only drops from 117 to 102 mm wide and C from 113 × 165 to
  103 × 153 mm.
- B and C put the axle in the middle with a caster front and back, so the robot spins in place inside
  its own outline.

Run from this folder: `python3 build_concepts.py` (several minutes; fits are cached in `out/`), then
`MUJOCO_GL=egl python3 render_concepts.py`.

## Can the TS90A tilt B's head?

`head_torque.py` (results in `head_torque.json`) adds up the head from the parts and a 2 mm PLA shell
(216 g; the shell alone is 85 g), finds its centre of mass from the tilt axis, and checks the servo
(TS90A catalogue: 1.5 kg·cm, 0.10 s/60°) statically over −8° to +35° and in a MuJoCo run of fast tilt
moves, with the motor's back-EMF as damping.

| Tilt axis | Centre of mass above the axis | Worst static torque | Margin | 35–43° move takes |
|-----------|------------------------------|---------------------|--------|-------------------|
| At the servo shaft, under the head | 34 mm | 0.42 kg·cm at +35° | 3.5× | 0.08–0.11 s |
| Raised 30 mm on cheek arms | 4 mm | 0.05 kg·cm | 28× | 0.07–0.09 s |

A hard stop of the robot (3 m/s²) adds m·a·h ≈ 0.23 kg·cm with the axis under the head, so the worst
case there is about 0.65 kg·cm, 2.3× under the catalogue torque. Cheap micro servos often deliver less
than their catalogue figure; with the axis near the centre of mass that no longer matters.
