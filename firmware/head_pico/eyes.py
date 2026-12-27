"""Mochi's two eyes: GC9A01A round displays, 240 x 240, sharing one SPI bus and every wire but CS.

The start-up sequence is Adafruit's (adafruit_gc9a01a 1.0.4, MIT). Only the rows that change are drawn, BAND rows at a time, and
service() runs between bands so the microphone is never kept waiting. While both eyes look the same they are written together.
"""
import time

import framebuf

SIZE, BAND = 240, 12
BALL, IRIS, PUPIL, GLINT = 116, 66, 36, 13          # radii
REACH = 40                                          # pixels the iris moves at look 100
INIT = (b"\xfe\x00\xef\x00\xb6\x02\x00\x00\x3a\x01\x05\xc3\x01\x13\xc4\x01\x13\xc9\x01\x22"
        b"\xf0\x06\x45\x09\x08\x08\x26\x2a\xf1\x06\x43\x70\x72\x36\x37\x6f\xf2\x06\x45\x09\x08\x08\x26\x2a\xf3\x06\x43\x70\x72\x36\x37\x6f"
        b"\x66\x0a\x3c\x00\xcd\x67\x45\x45\x10\x00\x00\x00\x67\x0a\x00\x3c\x00\x00\x00\x01\x54\x10\x32\x98"
        b"\x74\x07\x10\x85\x80\x00\x00\x4e\x00\x98\x02\x3e\x07\x35\x00\x21\x00")
TURNS = (0x48, 0x28, 0x88, 0xE8)                    # MADCTL for the picture turned 0, 90, 180, 270 degrees


def rgb(r, g, b):
    """16-bit colour, bytes swapped as the display wants them."""
    c = (r & 0xF8) << 8 | (g & 0xFC) << 3 | b >> 3
    return (c >> 8) | (c & 0xFF) << 8


class Eyes:
    def __init__(self, spi, dc, reset, cs, service=lambda: None):
        self.spi, self.dc, self.cs, self.service = spi, dc, cs, service
        self.buf = bytearray(SIZE * BAND * 2)
        self.view = memoryview(self.buf)
        self.fb = framebuf.FrameBuffer(self.buf, SIZE, BAND, framebuf.RGB565)
        self.iris = rgb(40, 110, 200)
        self.turn = [0, 0]                          # quarter turns of each picture
        self.goal, self.now = [0, 0], [0, 0]        # where to look, -100 .. 100: right and up are positive
        self.open = [100, 100]                      # lids, left and right: 0 closed .. 100 open
        self.blink_at = None
        self.shown = [None, None]
        self.frames = 0
        for c in cs:
            c(1)
        reset(1), time.sleep_ms(10), reset(0), time.sleep_ms(10), reset(1), time.sleep_ms(120)
        i = 0
        while i < len(INIT):
            n = INIT[i + 1]
            self.command((0, 1), INIT[i], INIT[i + 2:i + 2 + n])
            i += 2 + n
        self.set_turn(0, 0)
        self.command((0, 1), 0x11)
        time.sleep_ms(120)
        self.clear()
        self.command((0, 1), 0x29)

    def command(self, which, code, data=b""):
        for e in which:
            self.cs[e](0)
        self.dc(0)
        self.spi.write(bytes((code,)))
        self.dc(1)
        if data:
            self.spi.write(data)
        for e in which:
            self.cs[e](1)

    def set_turn(self, left, right):
        for e, t in enumerate((left, right)):
            self.turn[e] = t & 3
            self.command((e,), 0x36, bytes((TURNS[t & 3],)))
        self.shown = [None, None]

    def rows(self, which, y0, y1, paint):
        """Sends rows y0 .. y1; paint(first row) draws a band in self.fb."""
        self.command(which, 0x2A, b"\0\0\0\xef")
        self.command(which, 0x2B, bytes((0, y0, 0, y1 - 1)))
        self.command(which, 0x2C)
        for y in range(y0, y1, BAND):
            n = min(BAND, y1 - y)
            paint(y)
            for e in which:
                self.cs[e](0)
            self.spi.write(self.view[:n * SIZE * 2])
            for e in which:
                self.cs[e](1)
            self.service()

    def clear(self, colour=0):
        self.rows((0, 1), 0, SIZE, lambda y: self.fb.fill(colour))
        self.shown = [None, None]

    def paint_eye(self, state):
        x, y, lid, iris = state
        cx, cy = 120 + x * REACH // 100, 120 - y * REACH // 100
        top = 120 - BALL * lid // 100 if lid < 100 else 0
        bottom = 120 + BALL * lid // 100 if lid < 100 else SIZE
        fb, white = self.fb, 0xFFFF

        def paint(y):
            fb.fill(0)
            fb.ellipse(120, 120 - y, BALL, BALL, white, True)
            fb.ellipse(cx, cy - y, IRIS, IRIS, iris, True)
            fb.ellipse(cx, cy - y, PUPIL, PUPIL, 0, True)
            fb.ellipse(cx + 22, cy - 24 - y, GLINT, GLINT, white, True)
            if y < top:
                fb.fill_rect(0, 0, SIZE, top - y, 0)
            if y + BAND > bottom:
                fb.fill_rect(0, max(0, bottom - y), SIZE, BAND, 0)
        return paint

    def changed(self, old, new):
        """The rows that differ between two states."""
        if old is None or old[3] != new[3]:
            return 0, SIZE
        a, b = SIZE, 0
        if old[:2] != new[:2]:
            cy = [120 - s[1] * REACH // 100 for s in (old, new)]
            a, b = max(0, min(cy) - IRIS), min(SIZE, max(cy) + IRIS + 1)
        if old[2] != new[2]:
            r = BALL * max(old[2], new[2]) // 100 + 1
            a, b = min(a, max(0, 120 - r)), max(b, 120 + r + 1)
        return a, b

    def blink(self):
        self.blink_at = time.ticks_ms()

    def step(self):
        """One frame, if anything moved. Returns True if it drew."""
        for i in (0, 1):
            d = self.goal[i] - self.now[i]
            self.now[i] += d if -4 < d < 4 else d // 2 if d > 0 else -(-d // 2)
        lid = 100
        if self.blink_at is not None:
            t = time.ticks_diff(time.ticks_ms(), self.blink_at)          # 90 ms down, 130 ms up
            lid = 100 - t * 100 // 90 if t < 90 else (t - 90) * 100 // 130
            if t >= 220:
                self.blink_at, lid = None, 100
        new = [(self.now[0], self.now[1], self.open[e] * lid // 100, self.iris) for e in (0, 1)]
        if new == self.shown:
            return False
        if new[0] == new[1] and self.shown[0] == self.shown[1]:
            self.draw((0, 1), new[0])
        else:
            for e in (0, 1):
                if new[e] != self.shown[e]:
                    self.draw((e,), new[e])
        self.shown = new
        self.frames += 1
        return True

    def draw(self, which, state):
        a, b = self.changed(self.shown[which[0]], state)
        self.rows(which, a, b, self.paint_eye(state))

    def test(self):
        """To check the wiring: left eye red, right eye blue, each with a white bar at its top and a green dot at its right."""
        for e, colour in ((0, rgb(200, 0, 0)), (1, rgb(0, 0, 200))):
            def paint(y):
                self.fb.fill(colour)
                self.fb.fill_rect(70, 30 - y, 100, 20, 0xFFFF)
                self.fb.ellipse(200, 120 - y, GLINT, GLINT, rgb(0, 255, 0), True)
            self.rows((e,), 0, SIZE, paint)
        self.shown = [None, None]
