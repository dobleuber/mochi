"""The Raspberry Pi Pico in Mochi's head: two eyes, the microphone and the distance sensor, on one USB cable to the Raspberry Pi.

Written for MicroPython 1.26.1. main.py, eyes.py and vl53l0x.py go on the Pico; it starts by itself. pico_link.py is the other end.

To the Pi, in frames:  A5 5A, type, counter, length (2 bytes, low first), sum of the payload & FF, payload
    A   320 samples of sound, 16 kHz, 16-bit, mono: one every 20 ms, only after "mic 1"
    D   distance in mm, 2 bytes, low first
    T   text: an answer or an error
From the Pi, lines of text:  hello | look X Y | lids L R | blink | iris R G B | turn L R | test | mic 0|1
"""
import select
import sys
import time

import machine
import micropython
import rp2
import uctypes

import eyes
import vl53l0x

PIN_MIC = 26                                         # GP numbers. The microphone needs GP26: input 0 of the ADC
PIN_SCK, PIN_DATA, PIN_DC, PIN_RESET, PIN_LEFT, PIN_RIGHT = 18, 19, 21, 22, 17, 20
PIN_SDA, PIN_SCL = 4, 5
SPI_BAUD = 24_000_000                               # the most MicroPython gives with its default clocks

RATE, OVER, N = 16000, 8, 320                        # samples a second, ADC readings in each, samples in a frame
RING = 8192                                          # readings the ADC's buffer holds: 64 ms
RP2350 = "RP2350" in sys.implementation._machine
ADC = 0x400A0000 if RP2350 else 0x4004C000
DREQ_ADC = 48 if RP2350 else 36


@micropython.viper
def to_pcm(ring, start: int, out_buf, dc: int) -> int:
    """N * 8 readings of the ring from start, into the samples of an A frame. dc: the running offset * 256; returns the new one."""
    raw = ptr16(ring)
    out = ptr8(out_buf)
    i = start
    n = 7
    check = 0
    while n < 647:
        s = 0
        end = i + 8
        while i < end:
            s += raw[i & 8191] & 0xFFF
            i += 1
        dc += s - (dc >> 8)                          # follows the offset below about 10 Hz
        v = (s - (dc >> 8)) * 3
        if v > 32767:
            v = 32767
        if v < -32768:
            v = -32768
        out[n] = v & 0xFF
        out[n + 1] = (v >> 8) & 0xFF
        check += (v & 0xFF) + ((v >> 8) & 0xFF)
        n += 2
    out[6] = check & 0xFF
    return dc


class Mic:
    """The ADC runs on its own at 128 kHz and one DMA channel writes round and round in a ring, so a late reader loses sound but
    nothing else."""

    def __init__(self):
        machine.ADC(PIN_MIC)
        if " W" not in sys.implementation._machine:
            machine.Pin(23, machine.Pin.OUT, value=1)                      # the regulator's quiet mode
        self.space = bytearray(RING * 4)
        at = uctypes.addressof(self.space)
        self.at = (at + RING * 2 - 1) & ~(RING * 2 - 1)                     # the ring has to start at a multiple of its size
        self.ring = uctypes.bytearray_at(self.at, RING * 2)
        self.frame = bytearray(7 + 2 * N)
        self.frame[0:6] = bytes((0xA5, 0x5A, 0x41, 0, 2 * N & 0xFF, 2 * N >> 8))
        self.dc = int(1.25 / 3.3 * 4095 * OVER) << 8
        self.dma = rp2.DMA()
        m = machine.mem32
        m[ADC] = 1                                                         # on, input 0, stopped
        m[ADC + 0x08] = 1 << 24 | 1 << 3 | 1                                # FIFO on, a DMA request for every reading
        m[ADC + 0x10] = (48_000_000 // (RATE * OVER) - 1) << 8
        self.on = False

    def start(self):
        m = machine.mem32
        m[ADC] = 1
        self.dma.active(0)
        time.sleep_us(20)
        while m[ADC + 0x08] & 0xF << 16:
            m[ADC + 0x0C]
        ctrl = self.dma.pack_ctrl(size=1, inc_read=False, inc_write=True, ring_sel=True, ring_size=14, treq_sel=DREQ_ADC)
        self.dma.config(read=ADC + 0x0C, write=self.at, count=0x0FFFFFFF, ctrl=ctrl, trigger=True)     # 35 minutes, then again
        m[ADC] = 1 | 1 << 3                                                # free running
        self.pos, self.seen, self.on = 0, time.ticks_ms(), True

    def stop(self):
        machine.mem32[ADC] = 1
        self.dma.active(0)
        self.on = False

    def poll(self, send):
        """Sends the frames that are ready."""
        now = time.ticks_ms()
        late = time.ticks_diff(now, self.seen)
        if late > 40 or not self.dma.active():                             # the ring went round: start over, count what was lost
            self.frame[3] = self.frame[3] + max(1, late // 20) & 0xFF
            self.start()
            return
        self.seen = now
        while ((self.dma.write - self.at) // 2 - self.pos) % RING >= N * OVER:
            self.dc = to_pcm(self.ring, self.pos, self.frame, self.dc)
            self.pos = (self.pos + N * OVER) % RING
            send(self.frame)
            self.frame[3] = self.frame[3] + 1 & 0xFF


class Head:
    def __init__(self):
        self.out = sys.stdout.buffer
        self.count = 0
        self.line = ""
        self.poller = select.poll()
        self.poller.register(sys.stdin, select.POLLIN)
        self.mic = Mic()
        spi = machine.SPI(0, baudrate=SPI_BAUD, sck=machine.Pin(PIN_SCK), mosi=machine.Pin(PIN_DATA), miso=None)
        pin = lambda n: machine.Pin(n, machine.Pin.OUT, value=1)
        self.eyes = eyes.Eyes(spi, pin(PIN_DC), pin(PIN_RESET), (pin(PIN_LEFT), pin(PIN_RIGHT)), self.service)
        self.testing = False
        self.distance, self.trouble = None, ""
        self.find_distance()

    def send(self, kind, payload):
        self.count = self.count + 1 & 0xFF
        self.out.write(bytes((0xA5, 0x5A, kind, self.count, len(payload) & 0xFF, len(payload) >> 8, sum(payload) & 0xFF)) + payload)

    def say(self, text):
        self.send(0x54, text.encode())

    def service(self):
        if self.mic.on:
            self.mic.poll(self.out.write)

    def find_distance(self):
        try:
            i2c = machine.I2C(0, sda=machine.Pin(PIN_SDA), scl=machine.Pin(PIN_SCL), freq=400_000)
            self.distance = vl53l0x.VL53L0X(i2c)
            self.distance.start()
            self.trouble = ""
        except OSError as e:
            self.distance, self.trouble = None, str(e)

    def poll_distance(self):
        if self.distance is None:
            return
        try:
            mm = self.distance.poll()
        except OSError as e:
            self.distance, self.trouble = None, str(e)
            self.say("distance sensor lost: " + self.trouble)
            return
        if mm is not None:
            self.send(0x44, bytes((mm & 0xFF, mm >> 8)))

    def hello(self):
        if self.distance is None:
            self.find_distance()
        self.say("mochi head 1, distance sensor " + ("ok" if self.distance else "missing (%s)" % self.trouble))

    def obey(self, line):
        word, *rest = line.split()
        n = [int(v) for v in rest]
        e = self.eyes
        clip = lambda v, low, high: max(low, min(high, v))
        if word == "look":
            e.goal[:] = [clip(v, -100, 100) for v in (n[0], n[1])]
        elif word == "lids":
            e.open[:] = [clip(v, 0, 100) for v in (n[0], n[1])]
        elif word == "blink":
            e.blink()
        elif word == "iris":
            e.iris = eyes.rgb(n[0], n[1], n[2])
        elif word == "turn":
            e.set_turn(n[0], n[1])
        elif word == "test":
            e.test()
        elif word == "mic":
            self.mic.start() if n[0] else self.mic.stop()
        elif word == "hello":
            self.hello()
        else:
            raise ValueError
        self.testing = word == "test" or self.testing and word in ("turn", "mic", "hello")

    def listen(self):
        for _ in range(64):
            if not self.poller.poll(0):
                return
            c = sys.stdin.read(1)
            if c != "\n":
                self.line = (self.line + c)[-80:]
                continue
            line, self.line = self.line.strip(), ""
            if line:
                try:
                    self.obey(line)
                except (ValueError, IndexError):
                    self.say("what? " + line)

    def run(self):
        tick = time.ticks_ms()
        while True:
            self.listen()
            self.service()
            if not self.testing:
                self.eyes.step()
            if time.ticks_diff(time.ticks_ms(), tick) >= 15:
                tick = time.ticks_ms()
                self.poll_distance()


if __name__ == "__main__":
    Head().run()
