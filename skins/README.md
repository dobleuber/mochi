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

Not done yet: the snap hooks, which need the head skeleton that will replace today's full head shell.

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
