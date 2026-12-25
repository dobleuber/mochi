# Proposal: Mochi for the Meshy Z-Axis Awards

**Track:** Robotics. Also aims at Best Use of Meshy and posts in Build in Public.
**Deadline:** entries close 24 Jan 2027 (UTC); planned submission Friday 22 Jan 2027.

## Concept

Mochi is a curious, slightly dramatic desk explorer, about 11 × 12 × 16.5 cm. It greets you by name,
follows you with its eyes, says what it sees in short lines, remembers what you tell it, plays hide
and seek, gets sleepy on low battery and complains when it gets close to the edge of the desk.

Body: concept B "Dango" (see `../concepts/README.md`): a round base on two N20 motors with printed
40 mm wheels (TPU tyre on a PLA rim) and two ball casters, and a big round head that holds the Pi and
that a TS90A servo tilts, about its centre of mass, so the camera finds your face from the desk.
Two round displays are the eyes; the camera sits above them on the forehead. About 11 × 12 × 16.5 cm.
`concepts/` here has the first three sketches, from before the Pi 4 and the dango shape.

## Architecture

- **On the robot (Raspberry Pi 4 + Adafruit Crickit HAT):** eyes, face tracking, wake word, edge
  sensors and motor control. The Pi stops at the desk edge on its own, even without Wi-Fi.
- **In the cloud:** an ElevenLabs voice agent (voice made with Voice Design) listens, sends the text
  to a fast vision-capable language model and answers in Mochi's voice. The model calls tools such
  as `look`, `move` and `remember`; the Pi runs them and returns the result (for example a photo).
- **Software:** Python on the Pi (picamera2, OpenCV, the agent's WebSocket client, Adafruit's
  Crickit library).

## Sponsors used

Only the ones that fit without buying anything:

| Sponsor | Use in Mochi |
|---------|--------------|
| Meshy | Character skin: head, body cover, toppers, bed (see `meshy-plan.md`) |
| ElevenLabs | Mochi's voice and real-time voice agent |
| CapCut | Editing and captions of the videos (free credits) |
| PixVerse | A couple of animated shots from the Meshy renders for the final video intro (free credits) |

## Parts to buy

| Part | Buy | In the robot | Purpose |
|------|-----|--------------|---------|
| N20 gear motor, 6 V, 100:1, 200 rpm | 2 | 2 | Drive, at 5 V from the Crickit |
| GC9A01 1.28" round SPI display on a 36 × 50 mm board (TFT-CIRC-1.28-GC9A01-SD) | 2 | 2 | Eyes |
| TCRT5000 IR sensor | 5 (1 pack) | 2 | Desk edge |
| 18650 cell, same brand | 2 | 2 | 2S battery, 7.4 V |
| 2 × 18650 holder + 2S BMS | 1 | 1 | Holds and protects the battery |
| 5 V buck regulator, Mini560 (5 V fixed, 4 A continuous) | 1 | 1 | Feeds the Crickit's jack, which feeds the Pi |
| VL53L0X distance sensor | 1 | 1 | Obstacles ahead |
| MAX9814 microphone board | 1 | 1 | Listening |
| Raspberry Pi Pico | already owned | 1 | Turns the microphone's analog signal into digital sound for the Pi |
| 8 Ω 0.5 W speaker, 28.4 mm across, 8.6 mm thick | 2 (1 spare) | 1 | Voice, from the Crickit's amplifier |
| Magnets, 7.8 × 2.8 mm / 4.8 × 1.5 mm | 20 / 10 | 12 / 4 | Hold the skins: 8 large in the robot, 4 large and 4 small in each skin |
| Ball caster, N20 / 3PI type (12 mm ball, 22 × 15 mm housing, with screws) | 2 | 2 | Front and back support |
| Screws, M3 / M2.5 / M2 | 1 lot | 46 | 16 M3, 14 M2.5, 12 M2 and the casters' own 4; sizes in [`assembly.md`](assembly.md#screws) |
| Switch (12 mm hole), 32 GB microSD, wires, connectors | 1 lot | 1 | Misc. |
| Raspberry Pi 4, Crickit HAT, Pi camera v1 (Rev 1.3), TS90A servo | already owned | 1 each | |

Printed parts are listed in the README, and the files to print are in [`../print/`](../print/README.md).

## Plan

1. **Week 1 (30 Nov):** claim sponsor perks, bench-test Pi, camera and audio, design Mochi's voice,
   first Meshy concepts. CAD and simulation while the parts arrive.
2. **Week 2 (7 Dec):** print the chassis, mount Pi, Crickit and battery, drive it from a phone.
3. **Week 3 (14 Dec):** ElevenLabs agent, wake word, basic tools.
4. **Weeks 4–6 (21 Dec – 10 Jan):** Meshy skin made printable, two print iterations; eyes, face
   tracking, "what do you see?", memory; battery life.
5. **Week 7 (11 Jan):** film and edit the final video.
6. **Week 8 (18 Jan):** margin, submission texts, submit on the 22nd.

## Build in Public videos

Ten vertical videos of 30–60 s, at least one a week from week 1: the idea and first Meshy designs;
choosing its voice; designing and printing the chassis, first drive; first real-time conversation;
from Meshy model to printable part; eyes and expressions; "what do you see?"; bloopers and
redesigns; a day with Mochi; the final video.

## Risks

- **Judging criteria unknown:** read the official rules before week 2 and adjust.
- **Voice latency:** over 2 s feels slow; streaming should cover it, plan B is a short local filler line.
- **Pi 4 power and pins:** about 2 h on two 18650s; check in week 1 that the Crickit leaves the SPI
  pins free for both eye displays, else use one.
- **Meshy skin that does not fit:** it is a skin over a measured core, cut by CAD keep-outs.
- **Holidays:** weeks 4 and 5; week 8 is margin.
