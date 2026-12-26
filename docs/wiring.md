# Wiring

For the components bought on 2026-12-22. Pin numbers are BCM GPIO numbers; "Pi" is the Raspberry Pi 4.

The Crickit HAT covers the Pi's header but repeats its 40 pins as empty plated holes along its own edge. In the head they face the
back, with room: solder the wires to the Pi's pins (displays, Pico, distance sensor, 5 V) there. Check with a meter before powering up.

## Room for plugs in the head

The model holds the Pi and the Crickit as one block; plugs and the bend of the cables were not modelled. Measured in it afterwards
(2026-12-26; the Crickit's own connectors are placed from Adafruit's photos, so theirs are approximate):

| Connector | Used | Free in front of it |
|-----------|------|---------------------|
| USB-C, HDMI, audio (top edge) | no | about 2 mm, to the Pico's carrier |
| USB, Ethernet (robot's left) | no | 2 to 7 mm |
| microSD (robot's right) | yes | about 6 mm: write the card before the Pi goes in |
| Camera ribbon, over the top edge of the Pi | yes | 1 mm under the Pico's carrier: lay it flat before the Pico goes in, taped |
| Crickit's DC jack | soldered | 2 to 8 mm: no plug fits |
| Crickit's servo and signal headers | yes | 10 to 24 mm |
| Crickit's motor terminals | yes | over 20 mm |
| Crickit's speaker terminal | yes | from 1 mm upwards: thin wire, fitted before the Pico |

With the head closed the Pi is reached over Wi-Fi only (SSH): set both up when writing the card, and test everything on the table first.

## Used by the Crickit

| Pi GPIO | Use |
|---------|-----|
| 2, 3 | I2C, to the Crickit (0x49) and the VL53L0X |
| 16 | mutes the amplifier |
| 18, 19, 21 | I2S to the amplifier (`dtoverlay=max98357a`) |

The motors, the servo and the two TCRT5000 go to the Crickit's own terminals.

The distance sensor (VL53L0X) is on the same I2C pins: SDA to 2, SCL to 3, VIN to 3.3 V, GND to GND.

The circuit of the TCRT5000 (their resistors, if they come as bare sensors) is still to be written down.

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
  amplifier. One to the 5 V (pin 2 or 4) and GND (pin 6) holes, for the Pi. The Crickit's schematic feeds the Pi from the jack through a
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
