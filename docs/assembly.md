# Assembly guide

How to put Mochi's skeleton together. **Draft, for the second size (2026-12-29, 20 % larger):** the
first size was printed and assembled, and was too tight to wire. This one comes from the CAD model and has not been printed yet. Points still open are listed at the end: read them first.

- Files to print: [`print/`](../print/README.md)
- What to buy: [parts list](proposal.md#parts-to-buy) and [screws](#screws)
- Connections: [`wiring.md`](wiring.md)

You also need a soldering iron, thin wire, 20 AWG wire for the battery and regulator, heat-shrink, insulating tape, glue for the
magnets, a little silicone and hot glue, a multimeter, and small hex and Phillips drivers.

## Screws

They all cut their own thread in the plastic: stop as soon as they are snug.

| Screw | Qty | Where |
|-------|-----|-------|
| M3 x 6 countersunk | 8 | 4 neck to dome from inside it, 4 tub to dome from under the base |
| M3 x 6 | 6 | 3 for each display |
| M3 x 12 | 2 | Tilt axis, through the head into the neck arms (length from the model) |
| M2.5 x 6 countersunk | 20 | 4 battery shelf, 2 distance sensor, 4 face to back, 4 `head_tray` to `head_back`, 4 Pi to `head_tray`, 2 `pico_carrier` to `head_tray` |
| M2 x 12 (x 10 also works) | 4 | 2 for each motor clamp |
| M2 x 8 | 5 | 2 servo, 1 link to neck (lengths from the model), 2 battery holder (x 6 also works, x 12 would touch the regulator) |
| M2 x 6 | 1 | Link to servo horn; a longer one would touch the servo's case |
| M2 x 4 | 4 | Camera |
| The casters' own | 4 | They stay in the casters: they hold their caps on, not the casters to the base |

## 1. Before you start

1. Remove the supports and brims. In `head_back`, take out the support between the servo blocks first.
2. Glue the eight 7.8 x 2.8 mm magnets into their pockets, four in the floor of `base_tub` and four in the bottom of `head_back`.
   Mark their poles first: all eight go in with the same face towards the outside of the robot. The skins' magnets then go the
   opposite way round.
3. Test the electronics on the table before anything goes inside: the camera and the
   microphone, displays and distance sensor with the Pico, then the rest on the Crickit: [table test](wiring.md#table-test).
4. Set the servo to the middle of its travel and work out which spline position its horn needs: at mid-travel the horn points almost
   straight down, 72 degrees below forward. It swings from 2 degrees below forward (head fully down) to 142 (head fully up); with the
   head level it is at 10. Fit the horn once the servo is in the head.

## 2. Base

![Exploded view of the base](../media/assembly/1_base.png)

1. Leave the casters' own two screws in them. Push each ball caster straight up into its pocket until it clicks: the screw heads go in the
   two windows of the roof. To take one out, pull it straight down.
2. Fit the two edge sensors in the front floor windows and the distance sensor in the front window, looking out.
3. Lower each motor straight down with its shaft in the slot of the wall, gearbox against the wall. Put on
   the clamp with two M2 x 12. Solder the motor wires before this if you can. The step behind each motor, part of the tub, keeps it from
   sliding in when its wheel goes on.
4. Snap the blank strips off the two Mini560, solder their wires, and set each on its four posts: the Crickit's over the front caster, the Pi's over
   the back one. Screw the distance sensor to its two bosses at the front, pins up, chip forward, with M2.5 x 6.
5. On the table: lay a `battery_nut` in each groove of `battery_shelf`, wide mouth up, and slide it into the tunnel until it shows through
   the slot. Solder the wires to the holder's tabs with no cells in it, set it between the rails and screw it to the nuts with two M2 x 8.
6. Bring all the wires up beside the motors and screw down the shelf with four M2.5 x 6. The motors and the regulator
   cannot come out once it is on.
7. Drill out the round place at the back (12 mm), put the switch in it and leave it off. With the cells in, check with the multimeter for 7 to 8.4 V and the
   right polarity before the regulator is connected.

## 3. Dome, neck and wheels

![Exploded view of the dome, neck and wheels](../media/assembly/2_body.png)

1. Put the neck on the dome and screw it from inside the dome with four M3 x 6.
2. Pass the wires for the head up through the 17 mm hole in the dome and neck: 5 V and ground, both motors, both edge sensors and
   the distance sensor.
3. Close the dome over the tub's lip, turn the base over and put four M3 x 6 up the four bores under it, with a long hex key.
4. Stretch a tyre over each rim until its rib sits in the groove, and press the rims onto the shafts, flat side to flat side.

## 4. Head

![Exploded view of the head](../media/assembly/3_head.png)

In `head_face`, from behind:

1. The camera, connector down, with four M2 x 4. Plug its ribbon in first.
2. The displays, pins up and cut to 4.5 mm with the wires already soldered, with three M3 x 6 each. The fourth hole stays empty.

In `head_back`:

3. The speaker in its cup, facing the grille, solder pads down, held with a bead of silicone.
4. The servo in the bottom: lower it to the right of its two blocks and slide it left, shaft first, until its tabs meet them.
   Two M2 x 8 from the right. Then its horn, at the angle from part 1.
5. The microphone, capsule in the sleeve on the left side, with a drop of hot glue on the board.

On the table, on `head_tray`:

6. The Pi alone, card in and camera ribbon plugged, nothing soldered to it, on the four posts with M2.5 x 6: chips towards the open face,
   USB ports towards the robot's left. Pass the ribbon through the Crickit's slot and press the Crickit onto the Pi's header, at the
   top. Nothing is soldered to its 40 holes: the Pi's pins go in them.
7. The Pico, programmed and wired: slide its USB end under the lips of `pico_carrier`, press the other end down until the hook
   clicks, and screw the carrier to the top of the tray with M2.5 x 6. Put insulating tape on the Crickit's top edge.
8. Plug in the Pico's USB cable and the 5 V. Both plugs need their plastic covers off to fit in the head: insulate them with heat-shrink.
   Tie the cables to the slots at the tray's sides, and test everything before the tray goes in.

## 5. Head onto the body

1. Lower `head_back` over the neck arms, with the wires from the base going in through the hole beside the servo.
2. Put in the two M3 tilt screws from the sides. The head must turn freely by hand.
3. Screw the link to the servo horn (M2 x 6) and to the pin on the neck (M2 x 8).
4. Tilt the head by hand over its whole travel, from 8 degrees down to 35 degrees up. Nothing should rub or pull on a wire.
5. Slide the wired `head_tray` in from the open face, about 3 mm low until the Pico is past the post at the top, then up into place. Screw it to `head_back` with four M2.5 x 6 from the front.
6. Make the last connections, check them with the meter, and only then switch on.
7. Tilt the head fully up, so that the face clears the neck's cup, and close the face onto the back with four M2.5 x 6 from the front.

## First power-up

- Charge the battery first, and stop using it at 7 V: under that the regulator cannot hold 5 V.
- Keep the speaker at 60 % volume or less.
- Lift the wheels off the table the first time the motors run. Near a desk edge, drive at 0.10 m/s, never over 0.15 m/s.

## Still open

- **Pi and Crickit.** The Crickit is held by the header only. 11 mm between the two boards, the length of the bare plugs and the bends of
  the cables are assumed, not measured.
- **Ball casters.** The click held in a test print, a little loose; the fingers were adjusted after it and not printed again.
- **Edge sensors.** Not bought yet: Mochi does not see the edge of the table without them. Their pockets in the floor are closed; their circuit
  ([wiring](wiring.md#edge-sensors-tcrt5000-two-still-to-be-bought)) has not been tried.
- **Every part's mount and where its size comes from:** [components.md](components.md).
- **Charging.** There is no charging port. The cells come out, or a 2S charger goes on the BMS ([wiring](wiring.md#battery-and-bms)).
- **Display pins.** By its schematic the Crickit leaves the displays' SPI pins free. Both running at once has not been tested.
- **Software.** Only the microphone's code is in the repository.
