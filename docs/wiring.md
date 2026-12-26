# Wiring

> **On hold since 2026-12-26: do not solder from this page or its sheets.** Nothing will be soldered to the Raspberry Pi. The new plan, still to be
> agreed: motors, servo, speaker and edge sensors on the Crickit; displays, microphone and distance sensor on the Pico, joined to the Pi
> by one USB cable; the Pi fed through the Crickit.

**Drawn, sheet by sheet: [schematic/mochi_wiring.pdf](schematic/mochi_wiring.pdf)** (power, the Pi's pins from below, displays and camera, Pico
and microphone, motors and sensors, soldering order and checks). `python3 docs/schematic/build.py` draws it; change it together with this file.
Each sheet names the makers' documents it was checked against, and the parts that have none: for those, the label on the board wins.

![The Pi's pins, from below](schematic/mochi_wiring_2.png)

For the components bought on 2026-12-22. Pin numbers are BCM GPIO numbers; "Pi" is the Raspberry Pi 4.

The Crickit HAT covers the Pi's header, and **the 40 holes along its edge are where the Pi's pins plug in, not spare ones: never solder
there**, it would join the two boards for good. (Until 2026-12-26 this page said the opposite.) The wires to the Pi's pins (displays, Pico,
distance sensor, 5 V) go to the pins' solder joints on the **underside of the Pi**, with the Crickit off and before the Pi goes in the head.
Seen from below with those joints at the top edge, the USB ports are at the left and pins 1 and 2 at the right, 2 at the board's edge.
Find each pin by continuity, from its tip on the chip side to its joint.

In the model there are 11 to 18 mm between those joints and the shell. The wires lie flat behind the Pi and come out to the front under its
lower edge, beside the servo (8 mm or more free there): leave 25 cm, tape over the joints, and keep clear of the four posts and the microSD.
Not tried on the robot yet.

## How the Pi and the Crickit sit in the head

**The Crickit faces the open face, the row of 40 pins at the top, the USB ports at the robot's left.** The Pi's underside goes on the four posts of
`head_back`. Earlier versions of this page had the boards the other way round, facing the back: that way no terminal can be reached, and the
Crickit's jack meets a neck arm when the head tilts. The owner put them the right way round, and the posts fit both.

`python3 src/check_pi_fit.py` compares the two boards, connector by connector, with everything else in the head over the whole tilt (Crickit
placed from a photo, 11 mm between the boards assumed: Adafruit's guide only calls the header "extra long"; at 17 mm the boards still clear
everything but the audio jack below, with 6 mm less in front). Free space in front of each connector, face closed:

| Connector | Used | Free |
|-----------|------|------|
| Crickit's servo, signal and motor terminals | yes | 12 mm or more towards the displays; motor wires turn within 3 mm of the Pi's USB and network shells |
| Crickit's speaker terminal | yes | open to the front for the screwdriver; its wires go in from below, with 2.6 mm to the servo: bend them first |
| Camera ribbon | yes | straight out through the Crickit's slot, then folded towards the camera |
| Crickit's DC jack | soldered | 7 mm: no plug fits. It clears the neck arm by 2.4 mm |
| USB-C, HDMI (bottom) | no | 6 mm, 1 to 13 mm |
| Audio (bottom) | no | **the model has it 0.4 mm into the servo's case.** Try it with the servo in: if it touches, file 1 mm off the jack's plastic lip |
| USB, Ethernet (robot's left) | no | 1 to 2 mm |
| microSD (robot's right) | yes | 4 mm: write the card first; to change it, unscrew the Pi |
| Pico's carrier, above | | 0.5 mm from the Crickit's edge: insulating tape on that edge |

With the head closed the Pi is reached over Wi-Fi only (SSH): set both up when writing the card, and test everything on the table first.

## Used by the Crickit

| Pi GPIO | Use |
|---------|-----|
| 2, 3 | I2C, to the Crickit (0x49) and the VL53L0X |
| 16 | mutes the amplifier |
| 18, 19, 21 | I2S to the amplifier (`dtoverlay=max98357a,sdmode-pin=16`) |
| 14, 15 | serial line to the Crickit's microcontroller |

Checked against Adafruit's schematic of the Crickit HAT (rev B): the SPI pins (7 to 11), 5, 24 and 25 are free, so the displays and the Pico
do not clash with it. `sdmode-pin=16` matters: without it the sound driver takes GPIO 4, which `dtoverlay=uart3` also sets up as its TX.

The motors, the servo and the two TCRT5000 go to the Crickit's own terminals.

The distance sensor (VL53L0X) is on the same I2C pins: SDA to 2, SCL to 3, VIN to 3.3 V, GND to GND.

## Edge sensors (TCRT5000, two)

All at the Crickit's 3.3 V, never 5 V: the signal goes straight into its microcontroller. Pins as in Vishay's datasheet: with the lenses towards you
and the cut corners at the right, C and E are at the left (C on top), anode and cathode at the right (anode on top).

| Bare sensor | To |
|-------------|----|
| Anode | 3.3 V through 150 ohm (about 14 mA) |
| Cathode, E | GND |
| C | SIGNAL 1 (SIGNAL 2 for the other), and 3.3 V through 10 kohm |

A ready-made module needs no resistors: VCC to 3.3 V, GND to GND, AO to the signal. Table below reads low, an edge or a broken signal wire reads
near 3.3 V. The circuit has not been measured on the robot yet: set the threshold there.

## Battery and BMS

| From | To |
|------|----|
| Cell 1 − | BMS B− |
| Cell 1 + joined to cell 2 − | BMS BM (or MB) |
| Cell 2 + | BMS B+ |
| BMS P+ | switch, then Mini560 IN+ |
| BMS P− | Mini560 IN− |

- A 2S board of 5 A or more. It lies under the holder between the shelf's rails, taped: 45 x 34 x 5 mm free. A 47 x 23 mm board needs 1 mm
  trimmed off the inner end of each block.
- To charge, take the cells out, or put an 8.4 V charger for 2S lithium on P+ and P− with the switch off. A new board may give no output until
  it has been charged for a moment.

## Without the BMS, for now

Never run on bare 18650 cells without protection. Until there is a BMS (not tried on the robot yet):

- **On the table.** A 5 V wall adapter of 2 A or more (5.5 x 2.1 mm plug, centre positive) in the Crickit's jack, for the motors, servo and sound, and
  the Pi on its own USB-C supply. The Crickit's 1 A diode only lets current through towards the Pi, so the two supplies do not fight. Leave
  pair 2 unconnected, its ends insulated. Unplug both to switch off.
- **Moving about.** A 5 V USB power bank, 3 A or more in total, in place of the cells, BMS, switch and Mini560: one USB-A output to pair 1, the other to
  pair 2, with the USB-C unplugged. Cut the USB cables short and carry on in 20 AWG: 1 m of thin USB cable loses most of a volt at 2 A. The
  wires go in through the empty 12 mm switch hole. Only a bank of 77 x 40 x 20 mm, plug included, fits inside.
- Adafruit warns that some power banks cut out at the motors' peaks. Ramp the motors up, do not start them while the head moves, cap them at
  about half power and stop a stalled wheel at once.

## Displays (TFT-CIRC-1.28-GC9A01-SD, two)

Cut the pins to about 4.5 mm and solder the wires straight to them: a connector does not fit in the head. The board
stands upright with the pins at the top, so the picture is turned 90° in software. The SD pads stay unconnected.

| Display | Pi |
|---------|----|
| VCC, LED | 3.3 V |
| GND | GND |
| SDA (data in) | 10 (MOSI) |
| SCK | 11 |
| CS | 8 for one eye, 7 for the other |
| A0/DC | 25 |
| RESET | 24 |

## 5 V regulator (Mini560)

Battery (through its BMS) to the switch, switch to IN, OUT to the Crickit and to the Pi (below), with short thick wires (20 AWG or thicker) soldered to both holes of each pad. Snap off
the blank strip of panel along its scored line first: the seat is for the 18 mm board. Check for 5 V at OUT with a meter before
anything else is connected.

- **Two pairs of wires from OUT.** One to the solder tails of the DC jack, under the Crickit (centre positive), for the motors, servo and
  amplifier. One to pin 2 (5 V) and pin 6 (GND) on the underside of the Pi. The Crickit's schematic feeds the Pi from the jack through a
  1 A Schottky diode, too little for a Pi 4 and with a voltage drop. Leave the Crickit's switch on. Nothing protects the
  Pi's pins from reversed or high voltage: measure first, and never plug in the USB-C while the regulator is on.
- Sellers rate it 5 A at most and 4 A continuous with a heat sink. Estimated load: about 2.5 A driving and talking, up to about 5 A
  for an instant if both motors and the servo stall, so do not let the software hold a stall.
- The 5 V version needs at least 7 V in. A 2S pack falls to 7 V at 3.5 V per cell, well before a BMS cuts off: stop and charge there,
  or the Pi will brown out.
- It gives off about 1 W. It sits over the front caster with air under it and slots in the floor; do not wrap it in tape or foam.

## Microphone (MAX9814 and a Raspberry Pi Pico)

The MAX9814 is analog and the Pi has no analog input, so a Pico samples it and sends the sound over a serial line.

| From | To |
|------|----|
| MAX9814 VDD | Pico 3V3(OUT), pin 36 |
| MAX9814 GND | Pico AGND, pin 33 |
| MAX9814 OUT | Pico GP26, pin 31 |
| Pico VSYS, pin 39 | Pi 5 V |
| Pico GND, pin 38 | Pi GND |
| Pico GP0 (TX), pin 1 | Pi GPIO 5 (RX of UART3) |

The Pico lies above the Crickit with its header pins down, 1 mm from it: Dupont plugs do not fit. Solder the wires to the pins,
close to the black plastic, cover them with heat-shrink, trim those pins just past the solder, and put insulating tape on the
Crickit's top edge.

Leave the MAX9814's GAIN and A/R pins unconnected (60 dB, the most sensitive). Never power the Pico from USB and the Pi at
the same time: unplug one first.

1. Put MicroPython (1.22 or later) on the Pico and copy `firmware/mic_pico/main.py` to it, before it goes in the head.
2. On the Pi, add `dtoverlay=uart3` to `/boot/firmware/config.txt` and restart; `pip install pyserial`.
3. `python3 firmware/mic_pico/read_mic.py test.wav` records 5 s and prints the level and any lost frames. Do this, and
   listen to it, before closing the head.

## Speaker (8 ohm, 0.5 W)

One speaker, on the Crickit's speaker terminal. The amplifier can give about 1.4 W into 8 ohm at 5 V, more than the
speaker is rated for, so keep the volume at 60 % of full scale or less.

## Motors (N20 100:1, 200 rpm at 6 V)

On the Crickit's two motor terminals, at 5 V.
