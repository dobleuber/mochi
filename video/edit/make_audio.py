"""Synthesizes the intro's background music and the soft wheel-motor sound, so neither needs a licence.
python3 video/edit/make_audio.py
Writes media/video/keys/music/ambient.wav (a slow, warm pad with a few music-box notes, ~60 s) and
media/video/keys/sfx/soft_whirr.wav (a short, quiet, toy-like motor hum that fades in and out)."""
import pathlib, wave
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
K = ROOT / 'media' / 'video' / 'keys'
SR = 44100
rng = np.random.default_rng(7)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def write(path, x, stereo=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if stereo is None: stereo = np.stack([x, x], 1)
    y = (np.clip(stereo, -1, 1) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s = (1 - a) * v + a * s; y[i] = s
    return y


def reverb(x, secs=2.4, mix=0.35, seed=0):
    """Convolution with decaying noise: a soft room/hall tail (FFT, so it stays fast)."""
    r = np.random.default_rng(seed); n = int(secs * SR)
    ir = r.standard_normal(n) * np.exp(-np.arange(n) / (SR * secs / 6)); ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n; f = 1 << (m - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, f) * np.fft.rfft(ir, f), f)[:len(x)]
    return (1 - mix) * x + mix * wet * 0.5


def music(total=60.0):
    n = int(total * SR); t = np.arange(n) / SR
    L = np.zeros(n); R = np.zeros(n)
    # Fmaj7 - Am7 - Dm9 - Cmaj7(add G bass) ..., 5 s each, slow swells overlapping
    chords = [[41, 57, 60, 64, 69], [45, 57, 60, 64, 67], [38, 57, 62, 65, 64 + 12], [36, 55, 59, 64, 67]]
    step = 5.0
    for ci, start in enumerate(np.arange(0, total, step)):
        ch = chords[ci % 4]
        a, b = int(start * SR), min(n, int((start + step + 2.5) * SR))
        tt = np.arange(b - a) / SR; d = (b - a) / SR
        env = np.minimum(1, tt / 1.6) * np.minimum(1, np.maximum(0, (d - tt) / 2.2))
        for k, m in enumerate(ch):
            for det, side in ((-4, 0), (4, 1)):               # two voices a few cents apart, one per side
                f = hz(m) * 2 ** (det / 1200)
                v = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt) + 0.08 * np.sin(6 * np.pi * f * tt))
                g = (0.05 if k == 0 else 0.028) * env
                (L if side == 0 else R)[a:b] += v * g
    # sparse music-box notes over the pad (pentatonic, gentle)
    notes = [72, 76, 79, 81, 76, 74, 72, 79, 84, 81, 79, 76]
    for i, st in enumerate(np.arange(1.5, total - 3, 2.5)):
        if rng.random() < 0.35: continue
        m = notes[i % len(notes)]; a = int(st * SR); ln = int(2.2 * SR); tt = np.arange(ln) / SR
        v = (np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(2 * np.pi * hz(m + 12) * tt)) * np.exp(-tt * 2.2) * 0.05
        pan = 0.3 + 0.4 * rng.random(); seg = slice(a, min(n, a + ln)); v = v[:seg.stop - a]
        L[seg] += v * (1 - pan); R[seg] += v * pan
    L, R = lowpass(L, 3200), lowpass(R, 3200)
    L, R = reverb(L, seed=1), reverb(R, seed=2)
    fade = np.minimum(1, t / 2.0) * np.minimum(1, (total - t) / 3.0)
    st = np.stack([L * fade, R * fade], 1)
    return st / np.abs(st).max() * 0.6


def soft_whirr(secs=0.9):
    """A small geared motor heard from a metre away: a quiet, slightly rising hum with a soft edge."""
    n = int(secs * SR); t = np.arange(n) / SR
    f = 520 + 140 * t / secs                                   # spins up a little
    ph = 2 * np.pi * np.cumsum(f) / SR
    v = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    v *= 1 + 0.15 * np.sin(2 * np.pi * 38 * t)                 # gear flutter
    v += 0.05 * lowpass(rng.standard_normal(n), 2500)
    env = np.minimum(1, t / 0.12) * np.minimum(1, (secs - t) / 0.25)
    v = lowpass(v * env, 2200)
    return v / np.abs(v).max() * 0.5


if __name__ == '__main__':
    write(K / 'music' / 'ambient.wav', None, music())
    write(K / 'sfx' / 'soft_whirr.wav', soft_whirr())
    print('ok')


# --- Mochi's theme: small, bouncy and warm, a little robotic --------------------------------------
BPM = 104


def _pluck(f, secs, decay, partials=((1, 1.0), (4, 0.25), (10, 0.06))):
    t = np.arange(int(secs * SR)) / SR
    v = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * decay * (1 + m / 4)) for m, a in partials)
    return v * np.minimum(1, t / 0.004)


def _square(f, secs, decay):
    t = np.arange(int(secs * SR)) / SR
    v = sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 3, 5, 7))   # a rounded square: soft 8-bit
    return v * np.exp(-t * decay) * np.minimum(1, t / 0.003)


def _add(buf, x, at, gain, pan=0.5):
    a = int(at * SR); b = min(len(buf), a + len(x))
    if a >= len(buf): return
    buf[a:b, 0] += x[:b - a] * gain * (1 - pan) * 2; buf[a:b, 1] += x[:b - a] * gain * pan * 2


def theme(total=53.0, style='marimba'):
    """I-vi-IV-V in C at 104 bpm: a marimba (or soft 8-bit) melody, plucked bass, offbeat shaker,
    and now and then a little rising 'bloop' like Mochi's beeps. The last bars thin out for the night."""
    beat = 60 / BPM; bar = 4 * beat
    out = np.zeros((int(total * SR), 2))
    prog = [(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62])]
    mel = [[72, None, 76, 79, 76, None, 74, 72], [72, None, 69, 72, 76, None, 74, None],
           [77, None, 76, 74, 72, None, 69, 72], [74, None, 71, 74, 79, None, None, None]]
    mel2 = [[79, 76, None, 79, 81, None, 79, 76], [76, None, 72, 76, 74, None, 72, None],
            [77, 81, None, 77, 76, None, 74, 72], [71, None, 74, 77, 79, None, None, None]]
    lead = (lambda f: _pluck(f, 0.6, 7)) if style == 'marimba' else (lambda f: _square(f, 0.35, 9) * 0.5)
    nbars = int(total / bar)
    for b in range(nbars):
        t0 = b * bar; bass, ch = prog[b % 4]
        quiet = b >= nbars - 4                                    # the night: just the chords, softer
        for q in range(4):                                        # bass on 1 and 3, chord stabs on 2 and 4
            if q % 2 == 0: _add(out, _pluck(hz(bass), 0.5, 5, ((1, 1), (2, 0.3))), t0 + q * beat, 0.16)
            else:
                for m in ch: _add(out, _pluck(hz(m), 0.35, 9), t0 + q * beat, 0.035, 0.35)
        if not quiet:
            for e in range(8):                                    # shaker on the offbeats
                if e % 2: _add(out, lowpass(rng.standard_normal(int(0.05 * SR)), 6000) * np.exp(-np.arange(int(0.05 * SR)) / 300), t0 + e * beat / 2, 0.02, 0.7)
        if b >= 2 and not quiet:                                  # melody from bar 3
            ph = mel if (b // 8) % 2 == 0 else mel2
            for e, m in enumerate(ph[b % 4]):
                if m is not None: _add(out, lead(hz(m)), t0 + e * beat / 2, 0.11, 0.55)
        if b % 8 == 5 and not quiet:                              # a small rising bloop, Mochi-like
            n = int(0.18 * SR); tt = np.arange(n) / SR; f = 900 + 900 * tt / 0.18
            _add(out, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 10), t0 + 3.5 * beat, 0.05, 0.6)
    out[:, 0], out[:, 1] = reverb(out[:, 0], 1.2, 0.18, 3), reverb(out[:, 1], 1.2, 0.18, 4)
    t = np.arange(len(out)) / SR
    out *= (np.minimum(1, t / 0.5) * np.minimum(1, (total - t) / 3.0))[:, None]
    return out / np.abs(out).max() * 0.6


if __name__ == '__main__':
    write(K / 'music' / 'theme_marimba.wav', None, theme(style='marimba'))
    write(K / 'music' / 'theme_8bit.wav', None, theme(style='8bit'))
    print('themes ok')


def happy(total=53.0, bpm=128):
    """A brighter take: 128 bpm, bouncy staccato bass, ukulele-like strums on the offbeats, handclaps on
    2 and 4, a glockenspiel tune that jumps up, Mochi bloops. The last bars calm down for the night."""
    beat = 60 / bpm; bar = 4 * beat
    out = np.zeros((int(total * SR), 2))
    prog = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69]),
            (48, [60, 64, 67]), (43, [59, 62, 67]), (41, [60, 65, 69]), (43, [59, 62, 65])]
    tune = [[76, 79, 84, None, 83, 79, 76, None], [74, 79, 83, None, 81, 79, 74, None],
            [76, 81, 84, None, 86, 84, 81, None], [77, 81, 84, 86, 84, None, 81, None],
            [76, 79, 84, None, 88, 86, 84, None], [83, None, 79, 81, 83, None, 86, None],
            [84, 81, 77, None, 81, 84, 86, None], [84, None, None, None, 79, 83, 86, None]]
    def strum(ch, at, g):
        for i, m in enumerate(ch + [ch[0] + 12]):
            _add(out, _pluck(hz(m), 0.25, 14, ((1, 1), (2, 0.5), (3, 0.25))), at + i * 0.012, g, 0.3)
    def clap(at, g):
        n = int(0.08 * SR); x = rng.standard_normal(n) * np.exp(-np.arange(n) / 500)
        x = x - lowpass(x, 900)                                   # bright, hand-like
        for d in (0, 0.009, 0.018): _add(out, x, at + d, g, 0.5)
    nbars = int(total / bar)
    for b in range(nbars):
        t0 = b * bar; bass, ch = prog[b % 8]
        night = b >= nbars - 4
        for e in range(8):
            if not night or e % 4 == 0:
                bn = bass if e % 4 != 3 else bass + 7
                if e % 2 == 0 or e == 3: _add(out, _pluck(hz(bn), 0.22, 12, ((1, 1), (2, 0.4))), t0 + e * beat / 2, 0.2)
            if e % 2 == 1: strum(ch, t0 + e * beat / 2, 0.03 if not night else 0.015)
        if not night:
            clap(t0 + beat, 0.05); clap(t0 + 3 * beat, 0.05)
            if b >= 1:
                for e, m in enumerate(tune[b % 8]):
                    if m is not None:
                        _add(out, _pluck(hz(m), 0.9, 4, ((1, 1), (2.76, 0.35), (5.4, 0.12))), t0 + e * beat / 2, 0.1, 0.6)
            if b % 4 == 3:
                n = int(0.14 * SR); tt = np.arange(n) / SR; f = 1000 + 1400 * tt / 0.14
                _add(out, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 12), t0 + 3.5 * beat, 0.05, 0.65)
        else:
            m = tune[0][(b * 3) % 3 * 2]
            _add(out, _pluck(hz(m), 1.6, 2.5, ((1, 1), (2.76, 0.3))), t0, 0.07, 0.6)
    out[:, 0], out[:, 1] = reverb(out[:, 0], 1.0, 0.15, 5), reverb(out[:, 1], 1.0, 0.15, 6)
    t = np.arange(len(out)) / SR
    out *= (np.minimum(1, t / 0.3) * np.minimum(1, (total - t) / 3.0))[:, None]
    return out / np.abs(out).max() * 0.6


if __name__ == '__main__':
    write(K / 'music' / 'theme_happy.wav', None, happy())
    print('happy ok')
