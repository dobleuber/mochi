# Z-Axis Awards entry: description (living draft)

The text for the entry form's "Description" fields. It describes the finished robot, as it will be on
submission day (planned 22 Jan 2027). Update it as the build goes on; the notes at the end say which
lines still depend on work that is not done yet.

---

## What it is

Mochi is a palm-sized desk companion robot that sees, listens and talks, and wears snap-on 3D-printed
skins you can swap in seconds. It exists as a working robot with eight AI-textured skins, an interactive
3D viewer and a short film.

## The idea

I wanted a robot that is easy to build and easy to make your own, and that is more than a toy: a
small companion on the desk that keeps you company and helps with simple things. So Mochi is made from
common parts (a Raspberry Pi, a Crickit HAT, small gear motors and a hobby servo), prints on a home
printer and goes together with a handful of screws. Mochi has no mouth: it shows how it feels with its
two round screen eyes, a head that tilts, its wheels and short beeps, and it speaks with a voice I
designed for it.

The shape is a "dango": a round base on two wheels and a big round head on top. The head tilts about its
own centre of mass, so a tiny servo can move it, and the linkage that tilts it sits behind the axis and
under the head, so nothing mechanical shows from the front. The camera sits on the forehead above the
eyes, so when Mochi looks at you, it really is looking at you.

Skins are how you make it yours. The robot inside is always the same skeleton; each skin is a character
made with Meshy that snaps onto it without glue or tools, so one robot can be a panda today and a bat
tonight, and anyone can add a new character without touching the robot.

## How you made it

1. **Concepts and CAD.** I sketched three body concepts (a pebble, a dango and an egg), chose the dango
   and designed the skeleton in code with build123d, around parts I already had: a Raspberry Pi 4 with an
   Adafruit Crickit HAT, a Pi camera and a TS90A servo. Every dimension lives in one parameter file, so
   the whole robot rebuilds from it.
2. **Simulation before printing.** I checked every part for collisions across the head's full travel
   (−8° to +35°) and simulated the robot in MuJoCo with the real motor and servo numbers: weight on each
   wheel, top speed, spinning in place, stopping, and how fast it can drive near a desk edge and still
   stop in time. The answer (0.15 m/s near an edge, braking by reversing the motors) became a rule in the
   software.
3. **Test prints.** Before the big parts I printed short test pieces on the P1P: a band of the head shell
   with the skin snaps at three different gaps, the wing pins in three hole sizes, the servo and motor
   cradles and the Pi posts, and kept the fits that worked.
4. **Printing.** The shells, neck and wheel rims are PLA; the tyres are TPU, printed on the same P1P, so
   the wheels grip the desk. The skins are PLA too, each one cut into a few pieces (mask, cap or hood,
   chest, back, and wings or ears where the character has them).
5. **Assembly.** The base holds the two N20 gear motors on a centre axle, two ball casters, a 2S 18650
   battery with its BMS on a shelf over the motors, and a 5 V buck regulator that feeds the Crickit,
   which feeds the Pi. Two TCRT5000 sensors look down through the floor for the edge of the desk and a
   VL53L0X looks ahead for obstacles. The head holds the Pi and Crickit standing upright, the two GC9A01
   round displays as eyes, the camera on the forehead, a small speaker at the back, a microphone on the
   side with a Raspberry Pi Pico that digitizes it, and the servo at the bottom, which tilts the head through a small printed link to a pin on the
   neck. The head turns on two M3 screws through the neck arms.
6. **Skins.** I generated each character in Meshy, then fitted it to the real skeleton with scripts: the
   mesh is wrapped onto the head and body with less than 5 mm of extra thickness where the head passes
   the body, so it still tilts without rubbing, with windows left open for the eyes, camera, speaker, mic,
   sensors and wheels. Every skin is checked against the robot at five tilt angles, then cut into
   pieces that hold onto the skeleton with small hidden magnets, so changing character takes no tools.
7. **Software and behaviour.** Python on the Pi runs the body: the two eyes, face tracking with the
   camera, the motors and the head servo through the Crickit, and the edge and distance sensors. The
   edge stop runs on the robot itself, so Mochi stops at the desk edge even without Wi-Fi. Mochi's mind
   has two speeds, like fast and slow thinking. GPT Terra is the slow, deep part: it reasons about what
   you said and what Mochi sees, writes every reply and decides what to do, calling tools that the Pi
   runs, such as looking through the camera, moving, and remembering what you told it. Jev is the fast
   part: a decision model that, in a fraction of a second, makes the small choices that keep Mochi alive
   between conversations, such as whether to react to a sound, where to look or when to get GPT Terra
   involved. ElevenLabs is Mochi's ears and voice: its voice agent turns what the microphone hears into
   text for GPT Terra and speaks GPT Terra's replies in the voice I designed for Mochi.
8. **Film.** I made the short film in Blender with Cycles, with the textured Meshy skins on the real CAD
   model, Mochi's ElevenLabs voice, and a theme I synthesized in code.

What went wrong and how I fixed it:

- My first head design put the tilt linkage in front, where it looked odd; I moved it behind the axis and
  under the head, and re-searched the linkage so it never jams over the whole travel.
- When a detail of a skin crossed a cut line (the bat's ears, an antenna), splitting it looked bad, so I
  moved the cut or gave the detail its own piece. The bat gets a cap with both ears that lifts straight
  up, and wings that pin into the body cover and also hold its two halves together.
- My first fitting method kept only the "relief" of each Meshy model on a standard head, and the cat and
  dog stopped looking like themselves, so I changed it to keep Meshy's models as they are and only adapt
  them to the skeleton.
- The first skins covered only the upper body; I rebuilt all eight to cover the whole robot down to the
  floor, with guards over the wheels.
- The first textures had missing or smeared details. I switched to taking screenshots of the real fitted
  mesh, painting them as a reference without inventing new geometry, and using those images to guide
  Meshy's texturing.
- AI video turned out to deform the robot, so the film uses real 3D renders instead.

## What AI made possible

**3D assets.** Meshy made all eight skins: their 3D shapes and their textures, generated and textured
from the command line straight into my fitting scripts, plus props for the film, like the jacket by the
door. Sculpting and painting eight characters by hand, each fitted to a moving robot, would have taken
me weeks; with Meshy I could try a new character in an afternoon and keep the ones that worked.

**Voice and mind.** ElevenLabs gives Mochi a voice I designed for it with Voice Design, and the voice
agent that hears you and speaks back in real time. GPT Terra thinks and writes everything Mochi says,
and Jev makes the quick decisions in between, so a desk robot with a Raspberry Pi can hold a real
conversation and still react in a fraction of a second.

**Claude.** Claude Code, Anthropic's coding agent, was my partner through the whole build. It wrote
the CAD of the skeleton, the collision checks and the MuJoCo simulation, the scripts that fit each Meshy
skin to the robot and cut it into snap-on pieces, the robot's software, and the Blender pipeline that
renders the film, down to its music, and it kept the project organized from one week to the next. That
is what made it possible for one person to take a character from an idea to a printed skin that fits a
moving robot.

**Codex.** OpenAI's Codex painted my screenshots of each fitted skin, without inventing new geometry,
and those painted views became the reference Meshy used to texture it.

## Workflow

Meshy came in wherever Mochi needed character. I designed the robot's skeleton in CAD, then used Meshy
to generate the shape of each skin (panda, bat, cat, dog, pumpkin, daifuku, snowman and astronaut) from
text and image prompts. From there I took over: scripts fit each generated shape around the real
skeleton, keep it within 5 mm where the head passes the body so the head still tilts freely, and cut it
into snap-on pieces, moving the cuts or giving a detail its own piece so ears or wings never get split.
For color, I took screenshots of each fitted skin, had them painted without changing the geometry, and
gave those back to Meshy as the reference to texture the final mesh. Meshy also made props for the
film, like the jacket by the door.

What it changed: skins stopped being the expensive part of the project. Instead of sculpting and
painting one character over several weeks, I could try a new idea in an afternoon, print it, and keep
only the ones that worked. That is what turned Mochi from one robot into a robot with eight
personalities.

## Anything else

I'm a technology enthusiast who loves 3D printing, robotics and AI, and Mochi was the perfect excuse to
bring all three together and put my skills to the test.

## Experience link

Interactive 3D viewer of Mochi and its skins: <!-- paste the shared artifact link here -->

---

## Update notes (not part of the form)

Lines written for the finished robot that still depend on work in progress (as of 25 Dec 2026):

- "What it is" and step 4-5: the fit tests are done and the final parts are being printed; nothing is assembled yet.
- Step 7 (software): not written yet. Decided (8 Dec): GPT Terra for thinking, Jev for fast decisions.
  GPT Terra thinks and writes the replies; ElevenLabs only listens and speaks (its agent with GPT Terra
  as the LLM); Jev is TypeSafe AI's hosted decision model. Check tool names (look, move, remember)
  and face tracking against the real code.
- Navigation: not decided yet. Add it to step 7 once it is.
- "What went wrong": add the real problems from printing, assembly and software as they happen.
- Film: if the final video uses real footage of the robot, say so in "What it is" and step 8.
- The experience link: the skins viewer artifact, once it is shared publicly.
