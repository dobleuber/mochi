# Fitted skins, joined for texturing

`<name>/skin.glb`: every fitted piece of one skin (robot frame), decimated to 10 % and joined
(`fit/meshy_join.py PIECES OUT 0.1`), in metres. `fit/texture_skin.sh` takes this folder as its WORK folder and
reuses the GLB: `skins/fit/texture_skin.sh skins/fitted/<name> <name> media/skins/paint/<name>/paint-prompt.md skins/fitted/<name>`.
Cat, dog, panda and bat with the floor-length bodies and fenders (2026-12-06).
Pumpkin, daifuku, snowman and astronaut with the floor-length bodies and fenders (joined 2026-12-08 from the 2026-12-06 pieces).
