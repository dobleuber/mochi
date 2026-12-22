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
9. `repair.py SRC DST` (needs `pymeshfix`): closes a finished piece for the slicer. The skirt booleans and the bat's
   ear cap leave a few edges shared by four faces; MeshFix removes them without moving the surface.

The skins hold onto the head shell and the base, which are the skeleton, with hidden magnets (being tested; the published skins still use screws): no separate frame.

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

## Panda, pumpkin, daifuku and snowman (one generic fit)

| Panda | Pumpkin | Daifuku | Snowman |
|---|---|---|---|
| ![Panda](../media/skins/panda.png) | ![Pumpkin](../media/skins/pumpkin.png) | ![Daifuku](../media/skins/daifuku.png) | ![Snowman](../media/skins/snowman.png) |

These four have no parts to transplant (the panda's ears are solid discs that the radial grid holds well),
so one set of scripts in `fit/gen/` fits them all. Arguments are paths, so the same script runs per skin:

- `build_head_gen.py WORK RAW.stl OUT`: the bat's head fit without the ear transplant. The large-scale
  shape is a superellipsoid fitted away from the face, plus a feature-skipping blur. The eyes are found as
  the deepest spot on each side of the face and moved onto our windows; the forehead ring is found and
  moved onto the camera. Caps over the tilt screws as on the bat.
  `CARROT="lat,lon"` (env) smooths Meshy's nose away at that spot and puts a carrot there instead: a
  24 mm tapered cone with three grooves and a round tip, 12 deg below horizontal (the snowman uses
  `CARROT="-15.6,0"`). The mask prints face up, so the carrot points up and needs no supports.
- `neck_clear.py WORK head_skin.stl`: cuts what the neck arms sweep (seen from the head, -9 to 36 deg,
  1 mm room) out of the head skin. The daifuku and pumpkin heads reached the arms without it; it does no
  harm on the others.
- `build_body_gen.py WORK RAW.stl head_outer.stl OUT`: `build_body.py` with paths. `REL_MAX` (env) clips
  the relief; the daifuku body needs `REL_MAX=1.12`, as its raw mesh throws a spike behind the backpack line.
- `split_gen.py WORK OUT NAME cap|two`: `cap` is the bat split (cap up, mask forward, nape back), for heads
  with something on top (panda ears, pumpkin stem, daifuku leaves). `two` is the astronaut split at x = -3
  (snowman). It also slides each piece out along its path and reports where it touches the core
  (only within the first 4 mm, where the detents and seam faces meet, as on the bat), checks the head at
  -8 to 35 deg against base, neck and body skin at full resolution, checks that both screws are covered and
  writes `<name>_report.json`.

Then `dimples.py` and `orient.py` as before (caps print as they sit, masks and chests seam down,
napes, hoods and backs front down).

| Piece | Panda | Pumpkin | Daifuku | Snowman |
|---|---|---|---|---|
| Cap | 40 g | 31 g | 31 g | - |
| Mask | 23 g | 23 g | 23 g | 35 g |
| Nape / hood | 16 g | 17 g | 16 g | 32 g |
| Body chest | 6 g | 7 g | 10 g | 6 g |
| Body back | 8 g | 9 g | 13 g | 8 g |

Printed masses at 2 perimeters and 15 % infill. No overlaps at any tilt; screws covered on all four. The
heaviest head skin is the panda's (78 g, centre of mass 20 mm above the axis): 0.1 kg cm at 35 deg, well
inside the TS90A's torque.

## Cat and dog (Meshy's own shape, deformed onto the skeleton)

| Cat | Dog |
|---|---|
| ![Cat](../media/skins/cat.png) | ![Dog](../media/skins/dog.png) |

Generated with the Meshy CLI (text-to-3D preview, untextured, prompts in `prompts/cat_dog.md`); the raw meshes are in
`raw/`. A first fit laid their relief on our head shape, as for the panda; that flattened them into a helmet (hollow
and floppy ears as streaky walls, a goggle round the eyes, flat cheeks). These two keep Meshy's shape instead:

- `build_head_meshy.py WORK RAW.stl OUT`: the whole Meshy head deformed onto ours. Its large-scale shape (a
  superellipsoid fitted over all of it, face included, times a wide blur with bumps clipped) is mapped onto the core
  grown by the wall, so ears, muzzle, cheeks and sockets keep their form; the face is turned so its eyes land on our
  windows and its forehead ring on the camera. Where Meshy goes inside, the core plus 1.3 mm fills in. The lower half
  is squashed (not cut) to 5 mm off the core, more on the front with `LOW_FRONT=lon,mm` (cat `50,30`, dog `40,30`):
  the front moves away from the body when the head tilts up, and the tilt check passes.
  The cat's eyes are holes in Meshy's mesh; with `EYE_HOLE=1` the face is only moved down (no sideways stretch) and
  each hole alone is moved and resized onto its screen window (33 mm), so the eyes are the screens' size and the
  muzzle, whisker pads and nose keep Meshy's shape. `LOW_SMOOTH=14` eases the lower-half limit over 14 mm instead of
  a step at z 100 (no ledge on the cheeks). Cat: `EYE_HOLE=1 LOW_FRONT=50,30 LOW_SMOOTH=14`; dog as before.
- `build_body_affine.py WORK RAW.stl head_outer.stl OUT`: the body is Meshy's body as it is, only scaled (no
  warping), turned so the side its opening leans to is the front. It is scaled along x, y and z so its bottom sits at
  z 10 (2 mm over the floor, so the paws are on the ground), its top at z 66, and it holds the base grown by the wall
  and the wheels with their room inside. The cat uses its second Meshy body (`raw/cat_body2.stl`, paws at the front;
  the first lay on its side): `FRONT=-y SX=72 SY=88 DX=8` (mm per Meshy unit, 137 x 108 mm);
  the dog is narrower than our base, so it is widened: `SX=70 SY=91 DX=3 COLLAR=1`. `COLLAR=1` adds a round collar
  round the neck saddle, up to its top, so the saddle does not show. The core plus the wall fills Meshy's cup; the
  wheel space, the neck opening, `base_openings.py` (VL53L0X field of view, power switch) and what the head sweeps
  are cut away. The tails stay whole (the head never comes that low behind).
  An earlier try, `build_body_meshy.py` (Meshy's latitudes spread over our dome), turned the bodies sideways and
  put the paws on a ledge half way up; it is kept for reference only.
- `neck_clear.py`, then `split_gen.py ... cap` (dog with `EARS=48,95,-20,40`: the floppy ears hang below the cap seam
  and go whole with the cap, which still lifts straight up), `dimples.py`. Caps print as they sit, masks face up,
  napes back up; the full chest and back print standing on their open bottom edge.

| Piece | Cat | Dog |
|---|---|---|
| Cap (with the ears) | 37 g | 48 g |
| Mask | 36 g | 25 g |
| Nape | 18 g | 18 g |
| Body chest | 37 g | 40 g |
| Body back | 34 g | 36 g |

No overlaps at any tilt (-8 to 35 deg) against base, neck and body skin; both screws covered. The chest and back
slide off forward and back past the wheels (touching only in the first 2 mm, at the detents, as before); nothing
comes within 1 mm of a wheel. Head skins 89 g (cat) and
88 g (dog): at most 0.1 kg cm of hold torque. Numbers in `cat_report.json` and `dog_report.json`.
`build_head_gen.py` and `split_gen.py` also gained options from the first try (`LOW_TREND`, `FACE_SY`, `LOW_FRONT`,
`EARS`); without them they behave as before.

## Body covers down to the floor (the first six skins)

![Full covers](../media/skins/full_covers.png)

The astronaut, bat, panda, pumpkin, daifuku and snowman covers started at the dome split (z 40), leaving the tub
bare. `full_skirt.py WORK CHEST.stl BACK.stl OUT_CHEST.stl OUT_BACK.stl` carries a finished chest and back down to
z 10: a skirt that follows the base grown by the wall, starts as thick as the cover's lower edge (so they meet
without a ledge) and eases to the plain wall by z 26, with the same fenders over the wheels, cut by
`base_openings.py`. Each half goes
onto its piece (seam at x = 0), so they still slide off forward and back; the dimples are untouched. Printed masses
(chest / back): astronaut 22 / 34 g, bat 20 / 22 g, panda 18 / 20 g, pumpkin 19 / 20 g, daifuku 22 / 25 g,
snowman 19 / 20 g. Nothing comes within 1 mm of a wheel, and the pieces slide off past the wheels.

## Print files (2026-12-08)

The printable set is the eight skins with the floor-length bodies, as fitted on 2026-12-06 (each piece matches
`fitted/<name>/skin.glb`). Checked on all eight from those GLBs: the head clears the body cover by at least 1.2 mm
(dog, at -8 deg) from -8 to 35 deg, the covers reach z 10 and stay 2.3 mm off the tires. Nine pieces were not closed
(astronaut, pumpkin, daifuku and panda chest and back, bat ear cap) and went through `repair.py`; all 40 are now
watertight, one body each, at most 150 mm long (the P1P bed is 256 mm). The dog's cap rests on its two ear tips:
print it with tree supports and a brim.

## Paint

Meshy's models came without textures, so the colours are rules on each skin's shape, in `paint.js`
(used by the skin viewer and the cover render): regions by direction from the head or body centre
(ears, eye patches, cheeks, visor, carrot, scarf) and by height above the bare skin surface (raised
buttons and coal smile, darker grooves and recesses). They are a guide for painting or for picking
filament colours, not a print file.

## Meshy texture (for the video)

The fitted pieces are joined into one GLB in metres, each piece decimated to 10 % (`fit/meshy_join.py W OUT 0.1`,
225 k triangles), and textured with `meshy retexture` (Meshy 7, 4k, 10 credits per run). Meshy centres and
rescales what it returns, so `fit/meshy_combo.py` puts it back in the robot frame and takes the head from one
run and the body from another (`blender -b --python fit/meshy_combo.py -- SRC.glb HEAD.glb BODY.glb OUT.glb`).

Panda (`textured/panda.glb`, ![render](../media/skins/panda_meshy.png)): the head from a run with
`--enable-pbr false` and a prompt stressing black eye patches (task 01a238e5-7d2f-7434-a6f2-18a6a4b19cc6),
the black body from the first run (01a238e3-9f70-76b8-8f15-adcb47e04e2f), which had washed-out eye patches.
No pink cheeks in either.

The other five, all with `--enable-pbr false` (10 credits per run), in `textured/`:

| Skin | Runs | Head from | Body from | Misses |
|---|---|---|---|---|
| Pumpkin | 01a239a1-f33f-7318-8511-8096ef846ff5 | same | same | a dark smudge on the body |
| Daifuku | 01a239a3-4329-757a-a9e3-f3b431b554f8 | same | same | body barely pink, no cheeks |
| Snowman | 01a239a3-eacd-7218-8aec-4e74fdc6c814, 01a239a7-e25a-7134-89da-b1c076b5d66a | first (orange carrot) | second | the scarf is only a red knot, not a band |
| Astronaut | 01a239a4-fbc3-70ca-803a-3441d216382a, 01a239a7-f0eb-743f-8c0e-23da4f34750d | second (grey ear pods) | second | no navy visor: Meshy paints by shape, and the visor is not a shape on our skin |
| Bat | 01a239a5-d8d7-72f0-b829-3fffd364e6b0 | same | same | - |

`meshy_join.py` now takes every STL in the folder (the bat has seven pieces, wings included).

Second round, guided by a picture instead of words: each skin's front is rendered (`fit/meshy_front.py`, run as
`blender -b --python fit/meshy_front.py -- SKIN.glb OUT`), `meshy image-to-image` (nano-banana-2-1, 4 credits) repaints
that render with the missing parts, and `meshy retexture --multiview-image-urls` paints the skin from it (10 credits).
The astronaut got its navy visor and the daifuku its pink body, cheeks and mouth (meshy-7); the snowman, on meshy-n1,
got a red collar and knot but still no scarf band round the outside. These replace the earlier snowman, astronaut and
daifuku in `textured/`.

Snowman, third round: clay screenshots of the real mesh from four sides (`fit/clay_views.py`), painted by
Codex with `media/skins/paint/snowman/paint-prompt.md` (colour only, no new shapes), then
`meshy retexture --multiview-image-urls front,right,back,left --ai-model meshy-n1` (task
01a23dcb-c161-7442-99cc-d06d5a996714, 10 credits). The scarf now sits on the outer top edge of the body,
joined to the fringed end, as in the painted views (a little thinner). This is the way to fix any skin.

Panda and pumpkin redone with `skins/fit/texture_skin.sh` (skill `texture-skin`): tasks
01a240f1-7572-75cc-8ad8-5051fcec7e1a (panda) and 01a240ee-c13a-7578-9bd7-06e4c82afdf1 (pumpkin), 10 credits each.
All six together: `blender -b --python skins/fit/lineup.py -- OUT.png panda pumpkin daifuku snowman astronaut bat`
(`media/skins/lineup_meshy.png`).

Cat, dog, panda and bat with the floor-length bodies and fenders (2026-12-07), `texture_skin.sh` on
`skins/fitted/<name>/skin.glb`, 10 credits each: cat 01a24ddf-cf80-769e-a3cb-6ad27ac6ed44, dog
01a24ddf-cf1d-725a-87b5-e12758ebd507, panda 01a24ddf-d2c9-74e0-adfe-9295256b1e3e, bat
01a24ddf-d137-7121-98f9-cee0c21efde2 (panda and bat replace the earlier textures).
