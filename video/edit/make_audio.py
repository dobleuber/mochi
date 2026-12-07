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
