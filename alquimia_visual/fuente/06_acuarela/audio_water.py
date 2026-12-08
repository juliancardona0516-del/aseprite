#!/usr/bin/env python3
"""Audio for alquimia_06 (Watercolor Brush): no voice, no music.
- running water all the time (circular noise beds + small bubbling gurgles, wrapped),
- a wet brush on paper for each of the 16 repaint strokes, at the exact frames they sweep,
  panned with the stroke (left->right or right->left),
- a very soft airy swell while the paper-coloured fog rolls in.
Everything lives in a circular 12 s buffer, so the end flows into the start.   usage: audio_water.py out.f32
"""
import sys, math
import numpy as np

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(66)
t = np.arange(N) / SR
# same timeline as render_water.py
FOG1, PAINT_B = (2.3, 4.0), 4.1
FOG2, PAINT_A = (8.3, 10.0), 10.1
N_STROKES, STROKE_GAP, STROKE_DUR = 8, 0.16, 0.22


def db(v):
    return 10 ** (v / 20)


def circ_noise(color, lo=None, hi=None):
    spec = rng.normal(size=N // 2 + 1) + 1j * rng.normal(size=N // 2 + 1)
    f = np.fft.rfftfreq(N, 1 / SR)
    f[0] = 1
    spec *= f ** (-color / 2)
    if lo:
        spec *= 1 / (1 + (lo / f) ** 4)
    if hi:
        spec *= 1 / (1 + (f / hi) ** 4)
    spec[0] = 0
    x = np.fft.irfft(spec, N)
    return x / np.sqrt(np.mean(x ** 2))


def wrap_add(buf, sig, start):
    idx = (np.arange(len(sig)) + int(round(start * SR))) % N
    np.add.at(buf, idx, sig)


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 2) / (1 + (f / hi) ** 2)
    return np.fft.irfft(X, len(x))


def river(seed_shift):
    bed = circ_noise(1.0, lo=250, hi=2600)
    rum = circ_noise(1.8, lo=50, hi=300)
    # slow whole-cycle swells so the water breathes but closes as it opens
    sw = 1 + 0.12 * np.sin(2 * math.pi * 3 * t / LOOP + seed_shift) + 0.08 * np.sin(2 * math.pi * 7 * t / LOOP)
    x = (bed * 0.8 + rum * 0.5) * sw
    x *= db(-33) / np.sqrt(np.mean(x ** 2))
    # gurgles: little bubbles with rising pitch, ~22 per second
    g = np.zeros(N)
    for _ in range(int(22 * LOOP)):
        n = int(SR * rng.uniform(0.015, 0.045))
        tt = np.arange(n) / SR
        f0 = rng.uniform(350, 1100)
        b = np.sin(2 * math.pi * (f0 * tt + 0.5 * f0 * 9 * tt * tt)) * np.sin(math.pi * tt / tt[-1]) ** 2
        wrap_add(g, b * rng.uniform(0.2, 1.0), rng.uniform(0, LOOP))
    g *= db(-40) / np.sqrt(np.mean(g ** 2))
    return x + g


def brush(dur, rng_):
    """Wet round brush dragged across cold-press paper: papery hiss + soft wet squelch + bristle grain."""
    n = int(SR * (dur + 0.12))
    tt = np.arange(n) / SR
    hiss = band(rng_.normal(size=n), 1400, 6500)
    wet = band(rng_.normal(size=n), 180, 900)
    grain = np.zeros(n)
    for _ in range(int(160 * dur) + 20):  # bristles catching the paper tooth
        i = int(rng_.uniform(0, dur) * SR)
        k = int(SR * 0.0012)
        if i + k < n:
            grain[i:i + k] += rng_.normal(size=k) * np.hanning(k)
    grain = band(grain, 2500, 9000)
    env = np.clip(tt / 0.025, 0, 1) * np.clip((dur + 0.08 - tt) / 0.1, 0, 1)
    env *= 0.7 + 0.3 * np.sin(math.pi * np.clip(tt / dur, 0, 1))
    x = (hiss / hiss.std() * 0.45 + wet / wet.std() * 0.55 + grain / (grain.std() + 1e-9) * 0.25) * env
    return x / np.max(np.abs(x)), tt


def main(out):
    L = river(0.0)
    R = river(1.7)
    # fog: a breath of air while the paper-coloured mist rolls over the river
    air = circ_noise(0.8, lo=300, hi=1800)
    for a0, a1 in (FOG1, FOG2):
        hump = np.clip((t - a0) / (a1 - a0), 0, 1)
        hump = np.sin(math.pi * hump) ** 2
        L += air * hump * db(-43)
        R += np.roll(air, 4000) * hump * db(-43)
    # 16 brush strokes at the exact sweep times, panned with the stroke direction
    for t0 in (PAINT_B, PAINT_A):
        for k in range(N_STROKES):
            ts = t0 + k * STROKE_GAP
            x, tt = brush(STROKE_DUR, rng)
            pos = np.clip(tt / STROKE_DUR, 0, 1)
            if k % 2:  # right -> left
                pos = 1 - pos
            gl, gr = np.cos(pos * math.pi / 2), np.sin(pos * math.pi / 2)
            lev = db(-24 + rng.uniform(-1.5, 1.0))
            wrap_add(L, x * gl * lev * 1.2, ts)
            wrap_add(R, x * gr * lev * 1.2, ts)
    st = np.stack([L, R], 1)
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(st))),
                                            20 * math.log10(np.sqrt(np.mean(st ** 2)))))
    st.astype(np.float32).tofile(out)


if __name__ == "__main__":
    main(sys.argv[1])
