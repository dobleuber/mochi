# What Meshy designs, and how it fits the CAD

Mochi is built in two layers:

- **Parametric core (build123d, `src/`)**: everything that has to fit a bought part or a tolerance.
  Base tub and dome inside, neck, motor clamps, wheels, link, and inside the head the eye bezels,
  camera pocket, Pi standoffs, servo cradle, tilt bosses and the slots the neck moves through. These never come from Meshy.
- **Character skin (Meshy)**: the parts people look at. Meshy generates their outer shape; a script
  hollows them, cuts them to fit the core, and adds the screw and clip features from CAD.

That split keeps the robot working whatever Meshy returns, and makes Meshy the author of the look,
which is what "Best Use of Meshy" is about.

## The parts Meshy makes

| # | Part | Printed in | Fits onto | Must leave free |
|---|------|------------|-----------|-----------------|
| 1 | Head skin (face and back of the head) | PLA, 2 halves | Replaces the outside of the round head shell; mounts stay | Two 33 mm eye windows, camera hole, speaker grille, mic hole, tilt screws, neck slots, tilt sweep −8° to +35° |
| 2 | Base skin | PLA | Replaces the outside of the base dome and tub | Neck saddle, wheel wells, VL53L0X and TCRT windows, switch hole |
| 3 | Swappable toppers (ears, antenna, leaf sprout, beanie) | PLA or TPU | Dovetail socket on top of the head frame | Camera field of view (41° vertical) |
| 4 | Bed / charging dock (optional) | PLA | Free-standing; Mochi drives in | 2 mm clearance around the wheels |

Accessories 3 and 4 give more video material: "Mochi changes mood" and "Mochi goes to bed".

## How a Meshy model becomes a printable part

1. **Reference.** Render the CAD envelope of the part (from `media/`) and draw the character over it,
   front, side and back, at the same scale. Use those as Meshy's image-to-3D input (multi-view), so
   the proportions already match the core.
2. **Generate.** Several variants per part; keep the one that reads best at desk size (about 9 cm head).
   Remesh in Meshy to a few thousand quads, export STL (and a textured GLB for renders and video).
3. **Fit** (script, to write: `src/skin.py`):
   - scale and place the mesh into the part's envelope from `params.py`;
   - hollow to a 2 mm wall (signed distance field);
   - subtract the keep-out volumes from CAD (eye bezels, camera, servo tower, wheel arches, sweep of
     the head) with 0.3 mm clearance for sliding fits, 0.15 mm for press fits;
   - union the CAD interface features (bosses, clips, dovetail);
   - check it is watertight and the minimum wall is at least 1.2 mm.
4. **Print and iterate.** One test print per part; tune the clearances in `params.py`, not in the mesh.

## Prompts

Text-to-3D, used to explore the style before the image-to-3D pass:

- **Head skin**: "Cute desk robot head, soft rounded rectangular shape like a mochi rice cake,
  smooth matte surface, two large round eye sockets side by side, small round camera hole above them
  on the forehead, tiny cheek bumps, short neck slot underneath, minimal, toy-like, no text, no logos."
- **Body cover**: "Small rounded body shell for a two-wheeled desk robot, soft pillow-like edges,
  low and wide, gentle front slope, subtle seam lines, smooth matte surface, cute and minimal,
  matching a mochi-shaped head."
- **Toppers**: "Pair of small soft cat-like ears for a cute robot head, rounded tips, simple shape,
  flat base"; "Short springy antenna with a round ball tip"; "Tiny leaf sprout with two leaves";
  "Small knitted beanie for a robot head, flat bottom".
- **Bed**: "Small cozy bed for a desk robot, shaped like a half-open bao bun, low ramp at the front,
  smooth matte surface."

Style words to keep across all of them: soft, rounded, matte, minimal, toy-like, mochi.

## What we show for Best Use of Meshy

- The reference sheets, the Meshy variants and the one chosen.
- The fit step: raw Meshy mesh, hollowed, cut by the CAD keep-outs, printed.
- The textured GLB in the renders and the video intro.
- The toppers as interchangeable moods.
