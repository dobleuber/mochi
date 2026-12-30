# Files to print

Made for a Bambu Lab P1P with a 0.4 mm nozzle. In Bambu Studio use File > Open Project, so that the plates and settings load too.

| File | What | Material |
|------|------|----------|
| `mochi_skeleton.3mf` | plate 1: head_face, with its own supports; plate 2: head_back; plate 3: base_tub; plate 4: base_dome and neck; plate 5: battery_shelf, head_tray, 2 wheel_rim, pico_carrier, 2 motor_clamp, 2 battery_nut, link | PLA |
| `tire.stl` | 2, as they lie, no supports | TPU |

Every part that goes into the robot is in it, also the ones that were printed as tests. The order of assembly is checked in the model
(`../src/check_assembly.py`): each part gets to its place and a screwdriver reaches its screws.

This is the second size, 20 % larger (2026-12-29; this project, 2026-12-30). Do not mix it with parts of the first one: only pico_carrier, motor_clamp, battery_nut
and link are the same in both.

- Supports are already set on each piece: do not turn them on for the whole plate, and do not rotate the pieces.
- 0.2 mm layers, Arachne walls, 5 mm brim, 3 walls. The neck, clamps, nuts and rims carry 4 walls and 60 % infill, which is what the
  neck's strength estimate in the main README assumes.
- `head_back` has one support inside, between the two servo blocks. Take it out first, with pliers, through the open side.
- For another printer, take the parts from `../stl/`. They are in the robot's own position, so lay them flat yourself, and check the
  hole sizes first: small holes are drawn 0.4 mm wide for the P1P (`HOLE_COMP` in `../src/params.py`).
- The projects were sliced in OrcaSlicer without errors. They have not been opened in Bambu Studio itself.

The skins at this size come from `../skins/fit/screws.py` and are not in this folder.

Made with `src/print_project.py`; the pieces are the same as in `stl/`, turned to print.
