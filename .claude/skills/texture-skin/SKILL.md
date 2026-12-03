---
name: texture-skin
description: Texture (paint) a Mochi skin for renders and the video, the way that works - clay screenshots of the skin's own mesh, painted by Codex, then Meshy retexture from those painted views. Use whenever a skin needs colours, a skin's texture is wrong (a missing scarf, visor, cheeks, a smudge), or a new skin is fitted. Not for changing a skin's shape.
---

# Texture a skin

Do not describe the colours to Meshy in words or draw a reference yourself: Meshy then paints by shape and
misses regions that have no shape of their own, and a generated reference adds geometry the mesh lacks.
Paint pictures of the real mesh instead.

1. **Fitted pieces.** The skin's STLs (robot frame, mm), from the project files `mochi/skins/<tema>/*.stl`
   (big files come in 11 MB parts: join them in order). Put one skin's pieces alone in a folder.
2. **Prompt.** Write `media/skins/paint/<name>/paint-prompt.md` from an existing one
   (`snowman`, `panda`, `pumpkin`): colour only, region by region in terms of what is visible
   (lower body shell, round caps, raised fringed piece...), never new shapes.
3. **Run** `skins/fit/texture_skin.sh STL_DIR <name> media/skins/paint/<name>/paint-prompt.md [WORK]`.
   It joins and decimates the pieces (`meshy_join.py`), renders four clay views (`clay_views.py`),
   has Codex paint them (`codex exec`, image generation), retextures with
   `meshy retexture --multiview-image-urls front,right,back,left --ai-model meshy-n1` (10 credits),
   puts Meshy's normalised output back in the robot frame (`meshy_combo.py`), writes
   `skins/textured/<name>.glb` and renders `media/skins/<name>_meshy.png`.
   Codex and Meshy send data out: the user approved this method (2026-12-03); still say how many credits
   it spends. `PAUSE=1` stops after Codex to show the painted views first; rerunning reuses them.
4. **Check** the painted views against the clay ones (same silhouette, colour only) and the render against
   the painted views. Report credits from `meshy.json` (`consumed_credits`).
5. Commit the GLB, renders and `media/skins/paint/<name>/` to main and note the task id in `skins/README.md`.
