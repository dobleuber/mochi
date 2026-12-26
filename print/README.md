# Files to print

Made for a Bambu Lab P1P with a 0.4 mm nozzle. In Bambu Studio use File > Open Project, so that the plates and settings load too.

| File | What | Material |
|------|------|----------|
| `mochi_head.3mf` | plate 1: head_face, with its own supports; plate 2: head_back | PLA |
| `mochi_base.3mf` | plate 1: base_tub; plate 2: base_dome and neck; plate 3: battery_shelf, 2 wheel_rim, 2 motor_clamp, link | PLA |
| `mochi_battery_shelf.3mf` | battery_shelf and 2 battery_nut; use it instead of the shelf in `mochi_base.3mf`, which is the old one | PLA |
| `mochi_motor_stops.3mf` | six widths of `motor_stop`, numbered from the narrowest; the robot uses one, the widest that goes in | PLA |
| `pico_carrier.stl` | 1, as it lies, no supports | PLA |
| `tire.stl` | 2, as they lie, no supports | TPU |

- Supports are already set on each piece: do not turn them on for the whole plate, and do not rotate the pieces.
- 0.2 mm layers, Arachne walls, 5 mm brim, 3 walls. The neck, clamps and rims carry 4 walls and 60 % infill, which is what the
  neck's strength estimate in the main README assumes.
- `head_back` has one support inside, between the two servo blocks. Take it out first, with pliers, through the open side.
- For another printer, take the parts from `../stl/`. They are in the robot's own position, so lay them flat yourself, and check the
  hole sizes first: small holes are drawn 0.4 mm wide for the P1P (`HOLE_COMP` in `../src/params.py`).
- The projects were checked against Bambu Studio's source and sliced in OrcaSlicer 2.5.3 before the walls and infill of the neck,
  clamps and rims were raised. Nobody has confirmed yet that they open in Bambu Studio itself.

The skins are not here yet: the panda's magnet version still has to be tried on the printed robot, and the other seven still use screws.

Made with `src/print_project.py`; the pieces are the same as in `stl/`, turned to print.
