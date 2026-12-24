# Wiring

For the components bought on 2026-12-22. Pin numbers are BCM GPIO numbers; "Pi" is the Raspberry Pi 4.

The Crickit HAT covers the Pi's header, so wires to the Pi's own pins (displays, Pico) are soldered to the header's
pads on the underside of the Pi, or go through a stacking header if it fits. Check with a meter before powering up.

## Used by the Crickit

| Pi GPIO | Use |
|---------|-----|
| 2, 3 | I2C, to the Crickit (0x49) and the VL53L0X |
| 16 | mutes the amplifier |
| 18, 19, 21 | I2S to the amplifier (`dtoverlay=max98357a`) |

The motors, the servo and the two TCRT5000 go to the Crickit's own terminals.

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
