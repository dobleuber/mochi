#!/usr/bin/env bash
# Texture one fitted skin: clay screenshots of its own mesh -> Codex paints them -> Meshy retextures from them.
# Usage: skins/fit/texture_skin.sh STL_DIR NAME PROMPT.md [WORK]
#   STL_DIR  folder with the fitted pieces (*.stl, robot frame, mm)
#   NAME     output name: skins/textured/NAME.glb, media/skins/NAME_meshy*.png, media/skins/paint/NAME/
#   PROMPT.md  what to paint (see media/skins/paint/snowman/paint-prompt.md); colour only, no new shapes
# Needs: blender, codex (signed in), meshy CLI (signed in). Spends 10 Meshy credits. PAUSE=1 stops after Codex.
set -euo pipefail
STL=$(realpath "$1"); NAME=$2; PROMPT=$(realpath "$3")
ROOT=$(cd "$(dirname "$0")/../.." && pwd); FIT=$ROOT/skins/fit
WORK=$(realpath -m "${4:-${TMPDIR:-/tmp}/texture_$NAME}"); PAINT=$ROOT/media/skins/paint/$NAME
mkdir -p "$WORK" "$PAINT"
B() { blender -b --python "$@" > "$WORK/blender.log" 2>&1 || { tail -20 "$WORK/blender.log"; exit 1; }; }

[ -f "$WORK/skin.glb" ] || B "$FIT/meshy_join.py" -- "$STL" "$WORK/skin.glb" 0.1        # ~225k triangles, metres
B "$FIT/clay_views.py" -- "$WORK/skin.glb" "$PAINT/$NAME"                               # front, right, back, left
[ "$PROMPT" -ef "$PAINT/paint-prompt.md" ] || cp "$PROMPT" "$PAINT/paint-prompt.md"

V="front right back left"
if ! ls "$PAINT/${NAME}"_*_painted.png >/dev/null 2>&1; then
  ( cd "$PAINT" && echo "Follow the instructions in paint-prompt.md in this folder. Use your image generation tool to paint each of the four attached screenshots, and save them here as $(for v in $V; do printf '%s_%s_painted.png ' "$NAME" "$v"; done)." \
    | codex exec --skip-git-repo-check -s workspace-write -C "$PAINT" -i "$(for v in $V; do printf '%s_%s.png,' "$NAME" "$v"; done | sed 's/,$//')" - | tail -5 )
fi
for v in $V; do [ -f "$PAINT/${NAME}_${v}_painted.png" ] || { echo "Codex did not write ${NAME}_${v}_painted.png"; exit 1; }; done
[ "${PAUSE:-0}" = 1 ] && { echo "Painted views in $PAINT; rerun without PAUSE=1 to texture."; exit 0; }

REFS=$(for v in $V; do printf '%s,' "$PAINT/${NAME}_${v}_painted.png"; done | sed 's/,$//')
( cd "$WORK" && meshy retexture create --model-url skin.glb --multiview-image-urls "$REFS" --ai-model meshy-n1 \
    -o out --format json --no-update-check > meshy.json )
grep -E '"task_id"|"status"|consumed_credits' "$WORK/meshy.json" | sort -u
[ -f "$WORK/out/model.glb" ] || { echo "Meshy gave no model, see $WORK/meshy.json"; exit 1; }
B "$FIT/meshy_combo.py" -- "$WORK/skin.glb" "$WORK/out/model.glb" "$WORK/out/model.glb" "$ROOT/skins/textured/$NAME.glb"
B "$FIT/meshy_render.py" -- "$ROOT/skins/textured/$NAME.glb" "$WORK/render"
cp "$WORK/render_0.png" "$ROOT/media/skins/${NAME}_meshy.png"; cp "$WORK/render_1.png" "$ROOT/media/skins/${NAME}_meshy_side.png"
echo "done: skins/textured/$NAME.glb, media/skins/${NAME}_meshy.png"
