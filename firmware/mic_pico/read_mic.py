"""Reads Mochi's microphone on the Raspberry Pi (see main.py for the frames).

    python3 read_mic.py test.wav [SECONDS] [PORT]      records a WAV and reports its level and any lost frames

In a program:  for pcm in frames(open_port()): ...     640 bytes, 20 ms, of 16 kHz 16-bit mono at a time
"""
import array
import glob
import math
import sys
import wave

RATE, N, BAUD = 16000, 320, 921600
SIZE = 4 + 2 * N


def open_port(port=None):
    import serial                                             # pip install pyserial
    port = port or next(p for pat in ("/dev/ttyAMA3", "/dev/ttyAMA1") for p in glob.glob(pat))
    return serial.Serial(port, BAUD, timeout=1)


def frames(port, lost=None):
    """Yields each good frame's samples as bytes. lost: a list that gets the number of frames missed at each gap."""
    buf, last = bytearray(), None
    while True:
        chunk = port.read(SIZE)
        if not chunk:
            raise TimeoutError("nothing from the Pico: check its power, the wire to GPIO 5 and dtoverlay=uart3")
        buf += chunk
        while len(buf) >= SIZE:
            if buf[0] != 0xA5 or buf[1] != 0x5A or sum(buf[4:SIZE]) & 0xFF != buf[3]:
                k = buf.find(b"\xa5\x5a", 1)                  # not a frame's start: look for the next one
                del buf[:k if k > 0 else len(buf) - 1]
                continue
            seq, pcm = buf[2], bytes(buf[4:SIZE])
            del buf[:SIZE]
            if last is not None and lost is not None and (seq - last - 1) & 0xFF:
                lost.append((seq - last - 1) & 0xFF)
            last = seq
            yield pcm


def main():
    out = sys.argv[1]
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 5
    port = open_port(sys.argv[3] if len(sys.argv) > 3 else None)
    lost, data = [], bytearray()
    for pcm in frames(port, lost):
        data += pcm
        if len(data) >= seconds * RATE * 2:
            break
    with wave.open(out, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes(bytes(data))
    s = array.array("h", bytes(data))
    rms = math.sqrt(sum(x * x for x in s) / len(s))
    print(f"{out}: {len(s) / RATE:.1f} s, peak {max(map(abs, s)) / 327.68:.0f} %, "
          f"level {20 * math.log10(max(rms, 1) / 32768):.0f} dBFS, frames lost {sum(lost)}")


if __name__ == "__main__":
    main()
