"""Tests Mochi's electronics on the table, one part at a time: python3 bench_test.py eyes|distance|mic|speaker|servo|motors|edges

eyes, distance and mic are on the Pico. The rest is on the Crickit and needs its power supply plugged in and its switch on.
Wiring: docs/wiring.md, "Table test". Every test stops on Ctrl+C.
"""
import math
import re
import struct
import subprocess
import sys
import tempfile
import time
import wave

from pico_link import Head

VOLUME = 0.6                                                  # the speaker is a 0.5 W one: never more
THROTTLE = 0.5


def crickit():
    from adafruit_crickit import crickit as board             # pip install adafruit-circuitpython-crickit
    return board


def pico():
    head = Head()
    answer = head.hello()
    if not answer:
        raise SystemExit("The Pico does not answer. Are main.py, eyes.py and vl53l0x.py on it?")
    print(answer)
    return head


def eyes():
    head = pico()
    head.tell("test")
    print("Mochi's LEFT eye should be RED and the RIGHT one BLUE, each with a white bar at the top and a green dot at the right.")
    time.sleep(8)
    print("Now both should look around, wink and blink.")
    for line in ("look -100 0", "look 100 0", "look 0 -100", "look 0 100", "look 0 0", "lids 0 100", "lids 100 100", "blink"):
        head.tell(line)
        time.sleep(0.8)


def distance():
    head = pico()
    print("Move a hand in front of the sensor. 10 seconds.")
    shown = 0
    for kind, data in head.frames(10):
        if kind == "T":
            print(data)
        elif kind == "D" and time.monotonic() - shown > 0.25:
            shown = time.monotonic()
            print("nothing in range" if data > 2000 else f"{data} mm")


def mic():
    head = pico()
    print("Talk to it from a metre away. 5 seconds.")
    print(head.record("mic_test.wav"))


def speaker():
    cards = subprocess.run(["aplay", "-l"], capture_output=True, text=True).stdout
    card = re.search(r"^card (\d+):.*max98357", cards, re.I | re.M)
    if not card:
        raise SystemExit("The Crickit's amplifier is not listed: add dtoverlay=max98357a,sdmode-pin=16 to /boot/firmware/config.txt and restart.")
    rate = 48000
    tone = [math.sin(2 * math.pi * f * i / rate) * min(1, i / 480, (rate // 2 - i) / 480) for f in (440, 660, 880) for i in range(rate // 2)]
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        with wave.open(f.name, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(b"".join(struct.pack("<hh", *[int(v * VOLUME * 32767)] * 2) for v in tone))
        print("Three notes, going up.")
        subprocess.run(["aplay", "-q", "-D", f"plughw:{card[1]}", f.name], check=True)


def servo():
    head = crickit().servo_1
    print("The servo goes to its middle, then a little to each side. Its rod must not be connected yet.")
    try:
        for angle in (90, 75, 90, 105, 90):
            print(angle)
            head.angle = angle
            time.sleep(1)
    finally:
        head.angle = None                                     # stops holding


def motors():
    board = crickit()
    print("Wheels in the air.")
    for name, motor in (("LEFT", board.dc_motor_1), ("RIGHT", board.dc_motor_2)):
        try:
            for way, sign in (("forwards", 1), ("backwards", -1)):
                print(name, way)
                for k in range(1, 11):                        # up to speed in half a second
                    motor.throttle = sign * THROTTLE * k / 10
                    time.sleep(0.05)
                time.sleep(1)
                motor.throttle = 0
                time.sleep(0.5)
        finally:
            motor.throttle = 0


def edges():
    board = crickit()
    print("Move each sensor over the table and past its edge. 15 seconds. Low: table. High: edge.")
    end = time.monotonic() + 15
    while time.monotonic() < end:
        left, right = (board.seesaw.analog_read(pin) * 3.3 / 1023 for pin in (board.SIGNAL1, board.SIGNAL2))
        print(f"SIGNAL 1  {left:.2f} V    SIGNAL 2  {right:.2f} V")
        time.sleep(0.3)


TESTS = {f.__name__: f for f in (eyes, distance, mic, speaker, servo, motors, edges)}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TESTS:
        raise SystemExit(__doc__)
    try:
        TESTS[sys.argv[1]]()
    except KeyboardInterrupt:
        pass
