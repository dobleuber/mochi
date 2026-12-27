"""The Raspberry Pi's end of the USB cable to the Pico in Mochi's head (head_pico/main.py has the frames).

    python3 pico_link.py                    says hello and prints what the Pico answers and the distances it measures
    python3 pico_link.py mic test.wav [S]   records S seconds (5) and prints the level and any lost sound

In a program:   head = Head();  head.tell("look 50 0");  head.tell("mic 1");  for kind, data in head.frames(): ...
    kind "A": 640 bytes, 20 ms of 16 kHz 16-bit mono sound.  "D": distance in mm.  "T": text.
"""
import array
import glob
import math
import sys
import time
import wave

RATE = 16000


class Parser:
    """Bytes in, frames out. lost counts the sound frames missing between the first and the last."""

    def __init__(self):
        self.buf, self.last, self.lost = bytearray(), None, 0

    def feed(self, data):
        self.buf += data
        buf = self.buf
        while True:
            k = buf.find(b"\xa5\x5a")
            if k < 0:
                del buf[:max(0, len(buf) - 1)]
                return
            del buf[:k]
            if len(buf) < 7:
                return
            kind, count, size = buf[2], buf[3], buf[4] | buf[5] << 8
            if kind not in b"ADT" or size > 1024:
                del buf[:2]
                continue
            if len(buf) < 7 + size:
                return
            data = bytes(buf[7:7 + size])
            if sum(data) & 0xFF != buf[6]:
                del buf[:2]
                continue
            del buf[:7 + size]
            if kind == 0x41:
                if self.last is not None:
                    self.lost += (count - self.last - 1) & 0xFF
                self.last = count
                yield "A", data
            elif kind == 0x44:
                yield "D", data[0] | data[1] << 8
            else:
                yield "T", data.decode(errors="replace")


class Head:
    def __init__(self, port=None):
        import serial                                         # sudo apt install python3-serial
        if port is None:
            found = sorted(glob.glob("/dev/serial/by-id/usb-MicroPython*"))
            if not found:
                raise SystemExit("No Pico found: check its USB cable (some only charge) and that it has MicroPython.")
            port = found[0]
        self.port = serial.Serial(port, 115200, timeout=0.05, write_timeout=2)
        self.parser = Parser()

    def tell(self, line):
        self.port.write(line.encode() + b"\n")

    def frames(self, seconds=None):
        """Yields (kind, data) as they arrive, for that many seconds, or for ever."""
        end = None if seconds is None else time.monotonic() + seconds
        while end is None or time.monotonic() < end:
            yield from self.parser.feed(self.port.read(max(1, self.port.in_waiting)))

    def hello(self):
        """The Pico's answer, or None."""
        self.tell("mic 0")
        self.tell("hello")
        for kind, data in self.frames(3):
            if kind == "T" and data.startswith("mochi"):
                return data

    def record(self, path, seconds=5):
        """Records a WAV. Returns a line about it."""
        self.tell("mic 1")
        sound, lost = bytearray(), self.parser.lost
        self.parser.last = None
        for kind, data in self.frames(seconds + 2):
            if kind == "A":
                sound += data
            if len(sound) >= seconds * RATE * 2:
                break
        self.tell("mic 0")
        if not sound:
            return "no sound arrived from the Pico"
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(bytes(sound))
        s = array.array("h", bytes(sound))
        rms = math.sqrt(sum(v * v for v in s) / len(s))
        return (f"{path}: {len(s) / RATE:.1f} s, peak {max(map(abs, s)) / 327.68:.0f} %, "
                f"level {20 * math.log10(max(rms, 1) / 32768):.0f} dBFS, frames lost {self.parser.lost - lost}")


def main():
    head = Head()
    print(head.hello() or "The Pico does not answer. Is main.py on it?")
    if sys.argv[1:2] == ["mic"]:
        print(head.record(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 5))
        return
    for kind, data in head.frames(5):
        if kind != "A":
            print(data, "mm" if kind == "D" else "")


if __name__ == "__main__":
    main()
