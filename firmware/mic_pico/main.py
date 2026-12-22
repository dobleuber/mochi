"""Mochi's microphone: a Raspberry Pi Pico reads the MAX9814's analog output and sends it to the Pi over a serial line.

MicroPython 1.22 or later, saved on the Pico as main.py so it starts by itself. 16 kHz, 16-bit mono.

The ADC runs on its own at 128 kHz; two DMA channels take turns filling two 20 ms buffers, so no sample is lost while
Python works. Every 8 samples are added into one (less noise), the microphone's 1.25 V offset is taken off, and the 320
results go out as one frame: A5 5A, a counter, a checksum, 640 bytes of samples (little-endian).
"""
import sys
import machine
import micropython
import rp2

RATE, OVER, N = 16000, 8, 320            # samples per second sent, ADC samples in each, samples per frame
BAUD = 921600                            # a frame every 20 ms takes 7 ms
RP2350 = "RP2350" in sys.implementation._machine
ADC = 0x400A0000 if RP2350 else 0x4004C000
DREQ_ADC = 48 if RP2350 else 36


@micropython.viper
def to_pcm(raw_buf, out_buf, dc: int) -> int:
    """raw_buf: N * 8 ADC readings; out_buf: a frame, samples from byte 4. dc: the running offset * 256.
    Returns the new offset."""
    raw = ptr16(raw_buf)
    out = ptr8(out_buf)
    i = 0
    n = 0
    check = 0
    while n < 320:
        s = 0
        end = i + 8
        while i < end:
            s += raw[i] & 0xFFF
            i += 1
        dc += s - (dc >> 8)              # follows the offset below about 10 Hz
        v = (s - (dc >> 8)) * 3
        if v > 32767:
            v = 32767
        if v < -32768:
            v = -32768
        lo = v & 0xFF
        hi = (v >> 8) & 0xFF
        out[4 + 2 * n] = lo
        out[5 + 2 * n] = hi
        check += lo + hi
        n += 1
    out[3] = check & 0xFF
    return dc


def start_adc():
    machine.ADC(26)                                           # GP26 as an analog input
    if "Pico W" not in sys.implementation._machine and "Pico 2 W" not in sys.implementation._machine:
        machine.Pin(23, machine.Pin.OUT, value=1)             # the regulator's quiet mode
    m = machine.mem32
    m[ADC + 0x00] = 1                                         # on, input 0, stopped
    m[ADC + 0x08] = (1 << 24) | (1 << 3) | 1                  # FIFO on, a DMA request for every reading
    while m[ADC + 0x08] & (0xF << 16):
        m[ADC + 0x0C]                                         # empty it
    m[ADC + 0x10] = (48_000_000 // (RATE * OVER) - 1) << 8


def main():
    uart = machine.UART(0, BAUD, tx=machine.Pin(0), rx=machine.Pin(1), txbuf=2048)
    start_adc()
    bufs = [bytearray(N * OVER * 2), bytearray(N * OVER * 2)]
    dma = [rp2.DMA(), rp2.DMA()]
    for i in (0, 1):
        ctrl = dma[i].pack_ctrl(size=1, inc_read=False, inc_write=True, treq_sel=DREQ_ADC, chain_to=dma[1 - i].channel)
        dma[i].config(read=ADC + 0x0C, write=bufs[i], count=N * OVER, ctrl=ctrl, trigger=False)
    frame = bytearray(4 + 2 * N)
    frame[0], frame[1] = 0xA5, 0x5A
    dc = int(1.25 / 3.3 * 4095 * OVER) << 8
    dma[0].active(1)
    machine.mem32[ADC] = 1 | (1 << 3)                         # free running
    seq = i = 0
    while True:
        while dma[i].active():
            pass
        dma[i].config(write=bufs[i], trigger=False)           # ready for when the other one chains back to it
        dc = to_pcm(bufs[i], frame, dc)
        frame[2] = seq = (seq + 1) & 0xFF
        uart.write(frame)
        i = 1 - i


if __name__ == "__main__":
    main()
