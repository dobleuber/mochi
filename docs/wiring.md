# Wiring

For the components bought on 2026-12-22. **Nothing is soldered to the Raspberry Pi, nor in the 40 holes of the Crickit where the Pi's pins plug in.**
Everything goes to the Crickit's own terminals, to the Pi's ports or to the Pico:

| Part | Goes to |
|------|---------|
| Motors, servo, speaker | Crickit: MOTOR 1 and 2, SERVO 1, SPEAKER |
| Edge sensors (TCRT5000, two) | Crickit: SIGNAL 1 and 2 |
| 5 V | Crickit's DC jack |
| Camera | the Pi's CAMERA connector |
| Displays (two), microphone, distance sensor | Pico |
| Pico | a USB port of the Pi |

**This is wired and tried on the table first.** How it goes into the head is not settled: which Raspberry Pi (4 or Zero 2 W), the USB plug's room, and the
way in for the 5 V.

## Table test

**[schematic/mochi_table_test.pdf](schematic/mochi_table_test.pdf)**: the Pico, the Crickit, and the steps with what to expect. `python3 docs/schematic/build.py`
draws it; change it together with this file. Each sheet names the makers' documents behind it and the parts that have none: for those, the label on
the board wins.

![The Pico's wiring](schematic/mochi_table_test_1.png)

| Pico pin | To |
|----------|----|
| 36, 3V3(OUT) | displays VCC and LED, MAX9814 VDD, VL53L0X VIN |
| 38, 8, GND | displays GND, VL53L0X GND |
| 33, AGND | MAX9814 GND |
| 31, GP26 | MAX9814 OUT |
| 24, GP18 | SCK of both displays |
| 25, GP19 | SDA of both displays |
| 27, GP21 | A0/DC of both displays |
| 29, GP22 | RESET of both displays |
| 22, GP17 / 26, GP20 | CS of the left eye / of the right eye |
| 6, GP4 / 7, GP5 | VL53L0X SDA / SCL |

- 3V3(OUT) gives at most 300 mA (Pico datasheet). What the displays draw is not published and has not been measured.
- Two supplies at once: a 5 V wall adapter of 2 A or more (5.5 x 2.1 mm plug, centre positive) in the Crickit's jack, and the Pi's own on its USB-C.
  The Crickit's diode only lets current through towards the Pi. Unplug both to switch off.
- With a Zero 2 W the wiring is the same, with an OTG adapter on its micro-USB port for the Pico.
- MAX9814: leave GAIN and A/R unconnected (60 dB, the most sensitive). Displays: the SD pins stay unconnected.

The programs are in `firmware/`: `head_pico/` goes on the Pico, `pico_link.py` is the Pi's end of the cable, `bench_test.py` tries one part at a time. The Pico's
part ran on real MicroPython 1.26.1 in an RP2040 emulator, with models of the displays, the microphone and the distance sensor: 16 kHz sound with no
frames lost while the eyes moved. It has not run on the real boards yet, and neither has the Crickit's part.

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
| Crickit's DC jack | yes | 7 mm: no plug fits. It clears the neck arm by 2.4 mm |
| USB-C, HDMI (bottom) | no | 6 mm, 1 to 13 mm |
| Audio (bottom) | no | **the model has it 0.4 mm into the servo's case.** Try it with the servo in: if it touches, file 1 mm off the jack's plastic lip |
| USB, Ethernet (robot's left) | one USB, for the Pico | 1 to 2 mm; about 9 mm at the middle pair, port next to the board: not settled |
| microSD (robot's right) | yes | 4 mm: write the card first; to change it, unscrew the Pi |
| Pico's carrier, above | | 0.5 mm from the Crickit's edge: insulating tape on that edge |

With the head closed the Pi is reached over Wi-Fi only (SSH): set both up when writing the card, and test everything on the table first.

## Used by the Crickit

GPIO 2 and 3 (I2C, 0x49), 16 (mutes the amplifier), 18, 19 and 21 (sound), 14 and 15 (its microcontroller's serial line), from Adafruit's schematic of the HAT.
Sound needs `dtoverlay=max98357a,sdmode-pin=16`.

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

Never run on bare 18650 cells without protection. On the table, use the wall adapter. To move about, a 5 V USB power bank of 3 A or more can take the place
of cells, BMS, switch and Mini560; only one of 77 x 40 x 20 mm, plug included, fits inside. Adafruit warns that some power banks cut out at the motors'
peaks: ramp the motors up, cap them at about half power and stop a stalled wheel at once. Not tried yet.

## 5 V regulator (Mini560)

Battery (through its BMS) to the switch, switch to IN, OUT to the Crickit, with short thick wires (20 AWG or thicker) soldered to both holes of each pad. Snap off
the blank strip of panel along its scored line first: the seat is for the 18 mm board. Check for 5 V at OUT with a meter before
anything else is connected.

- One pair of wires goes to the Crickit's DC jack, centre positive; the Crickit feeds the Pi, through a 1 A diode on its schematic. How it reaches the jack
  inside the head is not settled. Measure the voltage first.
- Sellers rate it 5 A at most and 4 A continuous with a heat sink. Estimated load: about 2.5 A driving and talking, up to about 5 A
  for an instant if both motors and the servo stall, so do not let the software hold a stall.
- The 5 V version needs at least 7 V in. A 2S pack falls to 7 V at 3.5 V per cell, well before a BMS cuts off: stop and charge there,
  or the Pi will brown out.
- It gives off about 1 W. It sits over the front caster with air under it and slots in the floor; do not wrap it in tape or foam.

## Speaker (8 ohm, 0.5 W)

One speaker, on the Crickit's speaker terminal. The amplifier can give about 1.4 W into 8 ohm at 5 V, more than the
speaker is rated for, so keep the volume at 60 % of full scale or less.

## Motors (N20 100:1, 200 rpm at 6 V)

On the Crickit's two motor terminals, at 5 V.
