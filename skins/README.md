# Skins

Each skin theme is a Meshy model fitted onto the CAD core, so the robot works whatever Meshy returns.
The plan, the interface rules and the themes are in the skins document (Claude Doc "Mochi: skins
intercambiables"); this folder holds the fitting scripts and their results.

## How a Meshy model is fitted (`fit/`)

Run with Python 3.13 and `bpy`, `trimesh`, `manifold3d`, `rtree`, `embreex`, `scipy`,
`fast_simplification` (a virtualenv; `bpy` only reads the `.blend`). `WORK` is a scratch folder.

1. `export_blend.py <model.blend> WORK/skin/head_raw.stl` (and `body_raw.stl`): the Meshy mesh, as is.
2. `cad_keepouts.py WORK/skin/ko` (system Python with build123d, from `src/`): the volumes a skin must
   leave alone: the core grown 0.3 mm, the neck and linkage slots, eye and camera windows with the
   camera's field of view, speaker, mic, tilt screw heads; for the body the dome, wheel wells and the
   neck saddle.
3. `build_head.py WORK`: reads the Meshy head as a radius per direction, removes its large-scale shape
   and keeps the relief (visor rim, ear pods, panel lines, antenna), then lays that relief on the core
   grown by the 1.6 mm wall. The visor is moved so its eye recesses sit on our eye windows and the camera
   ring on our camera hole. In the lower half it stays within 5 mm of the core.
4. `build_body.py WORK`: the same for the body cover, from the dome split (z = 40) up. Only the backpack,
   behind x = -40 where the head never comes down, may stand out more than 5 mm; everything the head
   skin sweeps while tilting (plus 2 mm) is cut away.
5. `check.py WORK`: head skin against base, neck and body skin at -8, 0, 12, 24 and 35 degrees.
6. `split.py WORK OUT`: mask / hood and chest / back pieces, printed mass estimate. The head seam sits at x = -3 so the antenna (x -1 to 11) stays whole on the mask; the body seam is at x = 0.

7. `dimples.py detents.json PIECE.stl ...`: cuts the dimples for the skeleton's detents into finished
   pieces (the detent centres come from `parts.detent_centres`; sphere radius 1.75 mm).
8. `orient.py SRC DST ...`: picks a print orientation per piece (least overhang with a real bed contact);
   skin pieces are laid on their seam instead, so the edge that has to fit prints flat.

The skins snap onto the head shell and the dome, which are the skeleton: no separate frame.

## Astronaut (first fit, Meshy text-to-3D)

![Astronaut skin](../media/skins/astronaut.png)

| Piece | Printed mass (2 perimeters, 15 % infill) | Size (mm) |
|---|---|---|
| Head mask | 41 g | 48 x 136 x 112 |
| Head hood | 33 g | 39 x 135 x 96 |
| Body chest | 10 g | 61 x 86 x 25 |
| Body back (with backpack) | 23 g | 59 x 86 x 57 |

No overlaps at any tilt. The head skin's centre of mass is 3.3 mm ahead of the tilt axis: 0.024 kg cm
of extra hold torque, nothing for the TS90A. Numbers in `astronaut_report.json`.

## Bat (second fit: head, body and wings)

![Bat skin](../media/skins/bat.png)

Scripts in `fit/bat/` (run them as the astronaut's, with `bat/` in place of `skin/` under `WORK`):

- `build_head_bat.py`: Meshy's head is wider low down, so its large-scale shape is a superellipsoid fitted
  away from the face and ears, plus a blur that skips the features. The face relief goes on radially as
  before (eyes moved from +-32 deg to our windows, the forehead ring onto the camera). The ears are
  Meshy's own mesh, each vertex scaled along its direction by our radius over Meshy's, so they keep their
  inner hollow; the radial ears are smoothed away first. Two round caps (9.5 mm radius, out to |y| 66)
  cover the tilt screws, as the astronaut's ear pods do; the seam at x = -3 crosses them, as it crosses the pods.
- `build_body_bat.py`: `build_body.py` with the bat paths.
- `build_wings.py` (uses `wing_fit.py`): one Meshy wing, stretched 1.4x along its length and mirrored for
  the other side, standing 4 deg off vertical beside the cover, bottom at z 42.5 (tires end at 40),
  top at z 67 (the neck arms start at 69). Two 3.5 mm pins per wing go into 3.7 mm holes in the cover,
  one in each cover half, so the wings also hold the halves together.
- `split_bat.py`: the ears straddle the tilt axis, so a front/back seam would cut them. The head is three
  pieces: a cap with both ears that lifts straight up (its seam stays above the core's widest line,
  z 118: z = 121, rising 0.6 mm per mm towards the front to pass above the camera ring), and below it the
  mask (forward) and the nape (back), split at x = -3.
- `check_bat.py`: head skin against base, neck, body skin and wings at -8 to 35 degrees.

| Piece | Printed mass (2 perimeters, 15 % infill) | Size (mm) |
|---|---|---|
| Ears cap | 58 g | 81 x 149 x 92 |
| Mask | 23 g | 50 x 132 x 75 |
| Nape | 16 g | 40 x 131 x 52 |
| Body chest | 8 g | 58 x 84 x 25 |
| Body back | 10 g | 54 x 84 x 27 |
| Wing (each) | 3 g | 60 x 12 x 25 |

No overlaps at any tilt; wings clear the tires by 5 mm, the neck by 4 mm and the head sweep by 7 mm.
Sliding each head piece off along its direction, the cap and the nape never touch the core; the mask's
rear edge rubs about 7 mm3 (it straddles the widest section by 3 mm, as on the astronaut).
The ears put the head skin's centre of mass 38 mm above the axis and 4 mm behind it: hold torque
0.04 kg cm level and 0.24 kg cm at +35 degrees, still far below the TS90A's 1.5. Numbers in `bat_report.json`.
