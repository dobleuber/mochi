# Fitted skins, joined

Each skin's fitted pieces joined into one untextured GLB, in metres, robot frame, each piece decimated to 10 %
(`fit/meshy_join.py PIECES OUT.glb 0.1`). This is what `fit/texture_skin.sh` sends to Meshy retexture; with these in
the repo the texturing can run on a machine that does not have the full-resolution pieces (copy one to `WORK/skin.glb`).
The printable pieces themselves stay out of git (project files `mochi/imprimir/skin_<theme>/`).
