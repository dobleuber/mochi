"""VL53L0X distance sensor on MicroPython's I2C, at its 0x29 address, measuring by itself about 30 times a second.

A port of Adafruit's CircuitPython driver (adafruit_vl53l0x 3.6.19, MIT, (c) 2017 Tony DiCola for Adafruit Industries; itself based on
Pololu's), with its registers and its default 33 ms timing, without the settings Mochi does not use.
"""
import time

# register, value: ST's default tuning, as in Adafruit's driver
TUNING = bytes.fromhex(
    "ff010000ff00090010001100240125ff7500ff014e2c48003020ff0030095400310432034083462560002700500651005296560857306100"
    "62006400650066a0ff012232471449ff4a00ff007a0a7b007821ff012334420044ff4526460540400e06201a4340ff0034033544ff013104"
    "4b094c054d04ff00440045204708482867007004710172fe76007700ff010d01ff00800101f8ff018e010001ff008000")


class VL53L0X:
    def __init__(self, i2c, address=0x29, timeout_ms=500):
        self.i2c, self.address, self.timeout = i2c, address, timeout_ms
        if (self.read(0xC0), self.read(0xC1), self.read(0xC2)) != (0xEE, 0xAA, 0x10):
            raise OSError("not a VL53L0X")
        self.write(0x88, 0, 0x80, 1, 0xFF, 1, 0x00, 0)
        self.stop = self.read(0x91)
        self.write(0x00, 1, 0xFF, 0, 0x80, 0)
        self.write(0x60, self.read(0x60) | 0x12)              # no signal rate check before the final range
        self.write(0x44, 0, 0x45, 32)                         # final signal rate limit, 0.25 Mcps in 9.7 fixed point
        self.write(0x01, 0xFF)
        self.reference_spads()
        self.write(*TUNING)
        self.write(0x0A, 4)                                   # interrupt when a new sample is ready, active low
        self.write(0x84, self.read(0x84) & ~0x10)
        self.write(0x0B, 1)
        budget = self.budget()
        self.write(0x01, 0xE8)
        self.set_budget(budget)
        for step, start in ((1, 0x41), (2, 0x01)):            # reference calibration: VHV, then phase
            self.write(0x01, step, 0x00, start)
            self.wait(lambda: self.read(0x13) & 7)
            self.write(0x0B, 1, 0x00, 0)
        self.write(0x01, 0xE8)

    def read(self, register):
        return self.i2c.readfrom_mem(self.address, register, 1)[0]

    def read16(self, register):
        b = self.i2c.readfrom_mem(self.address, register, 2)
        return b[0] << 8 | b[1]

    def write(self, *pairs):
        """register, value, register, value ..."""
        for i in range(0, len(pairs), 2):
            self.i2c.writeto_mem(self.address, pairs[i], bytes((pairs[i + 1],)))

    def wait(self, ready):
        start = time.ticks_ms()
        while not ready():
            if time.ticks_diff(time.ticks_ms(), start) > self.timeout:
                raise OSError("VL53L0X does not answer")

    def reference_spads(self):
        self.write(0x80, 1, 0xFF, 1, 0x00, 0, 0xFF, 6)
        self.write(0x83, self.read(0x83) | 4)
        self.write(0xFF, 7, 0x81, 1, 0x80, 1, 0x94, 0x6B, 0x83, 0)
        self.wait(lambda: self.read(0x83))
        self.write(0x83, 1)
        info = self.read(0x92)
        self.write(0x81, 0, 0xFF, 6)
        self.write(0x83, self.read(0x83) & ~4)
        self.write(0xFF, 1, 0x00, 1, 0xFF, 0, 0x80, 0)
        spads = bytearray(self.i2c.readfrom_mem(self.address, 0xB0, 6))
        self.write(0xFF, 1, 0x4F, 0, 0x4E, 0x2C, 0xFF, 0, 0xB6, 0xB4)
        count, first, on = info & 0x7F, 12 if info & 0x80 else 0, 0
        for i in range(48):
            if i < first or on == count:
                spads[i // 8] &= ~(1 << i % 8)
            elif spads[i // 8] >> i % 8 & 1:
                on += 1
        self.i2c.writeto_mem(self.address, 0xB0, spads)

    def steps(self):
        """Enabled steps, and the time of each: (tcc, dss, msrc, pre, final), msrc us, pre us, final us, final clock, pre clocks."""
        c = self.read(0x01)
        on = c >> 4 & 1, c >> 3 & 1, c >> 2 & 1, c >> 6 & 1, c >> 7 & 1
        pre_clock, final_clock = (self.read(0x50) + 1) << 1, (self.read(0x70) + 1) << 1
        pre, final = decode(self.read16(0x51)), decode(self.read16(0x71))
        if on[3]:
            final -= pre
        return on, to_us(self.read(0x46) + 1, pre_clock), to_us(pre, pre_clock), to_us(final, final_clock), final_clock, pre

    def used(self, start, on, msrc, pre):
        us = start + 960
        if on[0]:
            us += msrc + 590
        if on[1]:
            us += 2 * (msrc + 690)
        elif on[2]:
            us += msrc + 660
        return us + (pre + 660 if on[3] else 0) + (550 if on[4] else 0)

    def budget(self):
        on, msrc, pre, final, _, _ = self.steps()
        return self.used(1910, on, msrc, pre) + (final if on[4] else 0)

    def set_budget(self, us):
        on, msrc, pre, _, clock, pre_clocks = self.steps()
        if on[4]:
            left = us - self.used(1320, on, msrc, pre)
            ns = macro_ns(clock)
            v = encode((left * 1000 + ns // 2) // ns + (pre_clocks if on[3] else 0))
            self.i2c.writeto_mem(self.address, 0x71, bytes((v >> 8, v & 0xFF)))

    def start(self):
        self.write(0x80, 1, 0xFF, 1, 0x00, 0, 0x91, self.stop, 0x00, 1, 0xFF, 0, 0x80, 0, 0x00, 2)
        self.wait(lambda: not self.read(0x00) & 1)

    def poll(self):
        """The new distance in mm, or None if there is not one yet. About 8190 when nothing is in reach."""
        if not self.read(0x13) & 7:
            return None
        mm = self.read16(0x1E)
        self.write(0x0B, 1)
        return mm


def decode(v):
    return ((v & 0xFF) << (v >> 8)) + 1


def encode(clocks):
    low, high = max(clocks - 1, 0), 0
    while low > 255:
        low, high = low >> 1, high + 1
    return high << 8 | low


def macro_ns(clock):
    return (2304 * clock * 1655 + 500) // 1000


def to_us(clocks, clock):
    ns = macro_ns(clock)
    return (clocks * ns + ns // 2) // 1000
