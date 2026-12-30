# Wiring

For the components bought on 2026-12-22. **Nothing is soldered to the Raspberry Pi, nor in the 40 holes of the Crickit where the Pi's pins plug in.**
Everything goes to the Crickit's own terminals, to the Pi's ports or to the Pico:

| Part | Goes to |
|------|---------|
| Motors, servo, speaker | Crickit: MOTOR 1 and 2, SERVO 1, SPEAKER |
| Edge sensors (TCRT5000, two), **not bought yet** | Crickit: SIGNAL 1 and 2 |
| 5 V, first regulator | Crickit's DC jack |
| 5 V, second regulator | the Pi's USB-C port |
| Camera | the Pi's CAMERA connector |
| Displays (two), microphone, distance sensor | Pico |
| Pico | a USB port of the Pi |

## Every cable, end to end

**No breadboard is needed.** The Pico has a ground pin of its own for each part, and its header pins take two wires where the displays share a signal. The only joint of
several wires is the 3.3 V one: one wire from pin 36 to four (left display, right display, microphone, distance sensor), soldered and covered with
heat-shrink. "Soldered" is always at the part or on the Pico's pins, never on the Raspberry Pi.

| # | From | To | Wires | How |
|---|------|----|-------|-----|
| 1 | Left motor, two terminals | Crickit MOTOR 1 | 2 | soldered at the motor, screw terminal |
| 2 | Right motor, two terminals | Crickit MOTOR 2 | 2 | soldered at the motor, screw terminal |
| 3 | Speaker, + and - | Crickit SPEAKER | 2 | soldered at the speaker, screw terminal |
| 4 | Servo | Crickit SERVO 1, signal next to the "1" | 3 | its own plug |
| 5 | Left TCRT5000 (150 Ω and 10 kΩ soldered at the sensor) | Crickit SIGNAL 1 with its 3 V and GND | 3 | soldered at the sensor, wire pushed into the socket |
| 6 | Right TCRT5000 (same) | Crickit SIGNAL 2 with its 3 V and GND | 3 | same |
| 7 | Front regulator, + and - | Crickit's DC jack (2.1 mm, centre positive) | 2 | soldered at the regulator, bare plug |
| 7b | Back regulator, + and - | the Pi's USB-C port | 2 | soldered at the regulator, USB-C cable cut short, bare plug (red +, black -) |
| 8 | Camera | Pi CAMERA | ribbon | its connectors |
| 9 | Pico micro-USB | a USB port of the Pi | 4 | USB cable, cut short and joined again |
| 10 | Left display VCC + LED, GND | Pico 36 (joint), 23 | 2 | soldered at both ends |
| 11 | Left display SCK, SDA, DC, RESET, CS | Pico 24, 25, 27, 29, 22 | 5 | same |
| 12 | Right display VCC + LED, GND | Pico 36 (joint), 28 | 2 | same |
| 13 | Right display SCK, SDA, DC, RESET, CS | Pico 24, 25, 27, 29, 26 | 5 | same; the first four share the left display's pins |
| 14 | MAX9814 VDD, GND, OUT | Pico 36 (joint), 33 (AGND), 31 | 3 | same |
| 15 | VL53L0X VIN, GND, SDA, SCL | Pico 36 (joint), 8, 6, 7 | 4 | same |
| 16 | Cells, switch, 2S BMS | both regulators' inputs, in parallel | | [below](#battery-and-bms) |

**`python3 src/wires.py` routes these cables in the model**, bundle by bundle, around the real parts with the head closed: `results/wires.json` has each one's length,
tightest bend and free space. It takes 1.3 mm wire (1.8 mm for the power wires), which is an assumption.

Makers' documents: Crickit [tour](https://learn.adafruit.com/adafruit-crickit-creative-robotic-interactive-construction-kit/crickit-tour) (terminal block for the motors, sockets for SIGNAL,
"Each signal has matching 3V and Ground power pins", centre-positive jack), [power](https://learn.adafruit.com/adafruit-crickit-creative-robotic-interactive-construction-kit/powering-crickit) (it also powers the Pi)
and [HAT guide](https://learn.adafruit.com/adafruit-crickit-hat-for-raspberry-pi-linux-computers) (4 to 8 Ω speaker); Pico
[datasheet](https://pip-assets.raspberrypi.com/categories/610-raspberry-pi-pico/documents/RP-008307-DS-3-pico-datasheet.pdf) (less than 300 mA from pin 36, AGND on pin 33). The displays, the MAX9814 board, the
VL53L0X board (the shop gives its size), the Mini560 and the BMS have none: go by the label on the board.

**Wire it on the table first.**

## Table test

**[schematic/mochi_table_test.pdf](schematic/mochi_table_test.pdf)**: the Pico, the Crickit, and the steps with what to expect. `python3 docs/schematic/build.py`
draws it; change it together with this file. Each sheet names the makers' documents behind it and the parts that have none: for those, the label on
the board wins.

![The Pico's wiring](schematic/mochi_table_test_1.png)

| Pico pin | To |
|----------|----|
| 36, 3V3(OUT) | displays VCC and LED, MAX9814 VDD, VL53L0X VIN |
| 38, 8, GND | displays GND, VL53L0X GND (in the head: 23 and 28 for the displays) |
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
`head_tray`, which is wired on the table and then slides into `head_back`.

`python3 src/check_pi_fit.py` compares the two boards, connector by connector, with everything else in the head over the whole tilt. These
are the figures for the second size (2026-12-29). Assumed, not measured: 11 mm between the boards (Adafruit's guide only calls the
header "extra long"), the Crickit's connectors placed from a photo, the plugs out of their plastic covers, and the bends of the cables.

| Connector | Used | Free, face closed |
|-----------|------|------|
| Crickit's servo, signal, motor and speaker terminals | yes | more than 5 mm, wires included |
| Camera ribbon | yes | straight out through the Crickit's slot, then folded towards the camera |
| Crickit's DC jack | yes, bare plug | more than 5 mm; its cable passes 2.3 mm from the wall |
| USB, middle pair, port next to the board | yes, bare plug, for the Pico | the tightest: plug 1.2 mm from the microphone's board and 2.7 mm from the neck arm, cable 0.9 mm from the wall |
| USB-C (bottom) | yes, bare plug, for the Pi's 5 V | plug and first bend 2.3 mm from the tray, 20 mm of reach before the head's floor |
| HDMI, audio (bottom) | no | 1.8 to 5 mm |
| microSD (robot's right) | yes | 3.7 mm: write the card first; to change it, take the tray out |
| Pico's carrier, above | | 2 mm from the Crickit's edge: insulating tape on that edge |

With the head closed the Pi is reached over Wi-Fi only (SSH): set both up when writing the card, and test everything on the table first.

## Used by the Crickit

GPIO 2 and 3 (I2C, 0x49), 16 (mutes the amplifier), 18, 19 and 21 (sound), 14 and 15 (its microcontroller's serial line), from Adafruit's schematic of the HAT.
Sound needs `dtoverlay=max98357a,sdmode-pin=16`.

## Edge sensors (TCRT5000, two): still to be bought

**Without them Mochi does not see the edge of the table.** The base is closed where they go and works without them. To add one later, cut the 0.4 mm
skin out of its pocket under the base and push the bare sensor in from above, lenses down.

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
| BMS P+ | switch, then IN+ of both Mini560 |
| BMS P− | IN− of both Mini560 |

- A 2S board of 5 A or more. It lies under the holder between the shelf's rails, taped: 45 x 34 x 5 mm free. A 47 x 23 mm board needs 1 mm
  trimmed off the inner end of each block.
- To charge, take the cells out, or put an 8.4 V charger for 2S lithium on P+ and P− with the switch off. A new board may give no output until
  it has been charged for a moment.

## Without the BMS, for now

Never run on bare 18650 cells without protection. On the table, use the wall adapter. To move about, a 5 V USB power bank of 3 A or more can take the place
of cells, BMS, switch and both Mini560, one output to the Crickit's jack and the other to the Pi's USB-C; only one of 77 x 40 x 20 mm, plug included, fits inside. Adafruit warns that some power banks cut out at the motors'
peaks: ramp the motors up, cap them at about half power and stop a stalled wheel at once. Not tried yet.

## 5 V regulators (two Mini560)

Battery (through its BMS) to the switch, switch to the IN of both. The front one's OUT goes to the Crickit, the back one's to the Pi. Never join the two
outputs' +. Use short thick wires (20 AWG or thicker) soldered to both holes of each pad. Snap off
the blank strip of panel along its scored line first: the seat is for the 18 mm board. Check for 5 V at OUT with a meter before
anything else is connected.

- **Why two.** The Pi 4 asks for a supply of [3 A, or 2.5 A when its USB devices take less than 500 mA](https://pip-assets.raspberrypi.com/categories/545-raspberry-pi-4-model-b/documents/RP-008341-DS-1-raspberry-pi-4-datasheet.pdf),
  and Adafruit asks for [2 A or more](https://learn.adafruit.com/adafruit-crickit-creative-robotic-interactive-construction-kit/powering-crickit) for the Crickit. That is 4.5 to 5 A, over what sellers give for one Mini560: 4 A continuous
  with a heat sink, 5 A at most. Through the Crickit the Pi would also hang from the 1 A diode on its schematic, which lowers its voltage. With one regulator each,
  a stalled motor does not pull the Pi's 5 V down.
- Measured consumption is lower (a bare Pi 4 takes about [600 mA](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply)); the motors' and the servo's stall currents are estimates. Do not let the software hold a stall.
- The 5 V version needs at least 7 V in. A 2S pack falls to 7 V at 3.5 V per cell, well before a BMS cuts off: stop and charge there,
  or the Pi will brown out.
- They give off about 1 W in all. They sit over the casters with air around them and slots in the floor; do not wrap them in tape or foam.

## Speaker (8 ohm, 0.5 W)

One speaker, on the Crickit's speaker terminal. The amplifier can give about 1.4 W into 8 ohm at 5 V, more than the
speaker is rated for, so keep the volume at 60 % of full scale or less.

## Motors (N20 100:1, 200 rpm at 6 V)

On the Crickit's two motor terminals, at 5 V.
