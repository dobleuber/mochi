# "Keys": PixVerse shots (image to video, v6, 720p, 5 s each)

Start image: the Blender frame named in each row (`media/video/keys/`, or the last frame of a Blender
clip). Paste the shared rules at the end of every prompt. Try one shot at 5 s first; about 50 credits
each, about 200 for the four that are still needed.

Shared rules (append to every prompt):
"Static camera unless stated. Keep the small robot exactly as in the image: same shape, colours and
position. The robot has no mouth and does not speak with its face; it does not move unless stated.
No new robots, no text, no extra objects. The person's face is never shown."

| Shot | Start image | Prompt |
|---|---|---|
| P1 | `start_1.png` | Shallow depth of field. In the out-of-focus background, a person in a grey hoodie walks from left to right behind the desk, patting their pockets, lifts a sofa cushion, then walks out of frame to the right. Calm, natural pace. The robot in the foreground stays completely still with its eyes closed. |
| P3 | last frame of `turn` | A person's hand reaches in from the lower right, picks up the keys lying beside the mug and pulls back out of frame with them. Quick, casual motion. The robot stays still. |
| P4 | `start_4.png` | Seen from behind, a person in a grey hoodie walks from the right edge of the frame toward the door at the back, takes the blue jacket off the hook and puts it on, then turns their head slightly over their shoulder toward the desk. The face stays turned away. The robot stays still. |
| ~~P5a~~ (not needed: the swap is the Blender clip `swap`) | `start_5a.png` | Two hands come in from the bottom of the frame and gently hold the robot's head from both sides with the fingertips, as if about to lift something off it. They stop holding it. Slow, careful motion. |
| ~~P5b~~ (not needed) | `start_5b.png` | The same prompt as P5a. In the edit this clip is played backwards, so the hands seem to let go of the new skin and pull away. |
| P6 | `start_6.png` | Seen from behind, a person wearing a blue jacket walks from the right edge of the frame to the door at the back, opens it, steps out and closes it behind them. The robot stays still. |

Edit order: P1, Blender `wake`, Blender `pov`, Blender `turn`, P3, P4, Blender `swap` (a click per piece),
Blender `wings`, P6, Blender `watch`, title card.
