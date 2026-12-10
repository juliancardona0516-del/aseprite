#!/usr/bin/env python3
"""Audio for alquimia_09 (Firefly Pointillism). No music, no voice.
Distant night crickets and soft night air (both periodic in 12 s), a tiny soft glint as fireflies rise
from the crack, a soft swell of light when the path reaches the crown at 6.00 s together with a glassy
shimmer as the light runs across the letters, faint sparkles while the leaves sprout, and an airy breath
upward when fireflies and leaves drift away into the sky.
All in a circular 12 s buffer, so the end flows into the start. An event at scene time a is placed at the
first frame that shows it: ceil(a * 359 / 12) / 30.
usage: audio_09.py out.f32
"""
import os, sys, math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_09 as R

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(909)
t = np.arange(N) / SR


def db(v):
    return 10 ** (v / 20)


def vt(a):
    return math.ceil(a * (R.NF - 1) / LOOP - 1e-9) / R.FPS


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


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))


def wrap_add(buf, sig, start):
    idx = (np.arange(len(sig)) + int(round(start * SR))) % N
    np.add.at(buf, idx, sig)


def add_st(buf, sig, start, pan=0.0, spread=0):
    th = (pan + 1) * np.pi / 4
    wrap_add(buf[:, 0], sig * np.cos(th), start)
    wrap_add(buf[:, 1], sig * np.sin(th), start + spread / SR)


def chirp(f0, pulses, pw=0.011, gap=0.024):
    n = int(SR * (pulses * gap + pw + 0.01))
    tt = np.arange(n) / SR
    y = np.zeros(n)
    for k in range(pulses):
        t0 = k * gap
        env = np.clip((tt - t0) / pw, 0, 1)
        env = np.sin(np.pi * env) ** 2 * ((tt >= t0) & (tt <= t0 + pw))
        y += env * np.sin(2 * np.pi * f0 * tt + 0.7 * np.sin(2 * np.pi * f0 * 2.01 * tt)) * (1 - 0.15 * k / pulses)
    return y


def glint(f0, dur=0.35):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    env = np.clip(tt / 0.008, 0, 1) * np.exp(-tt / (dur / 3.2))
    y = (np.sin(2 * np.pi * f0 * tt) + 0.35 * np.sin(2 * np.pi * f0 * 2.0 * tt + 1) + 0.15 * np.sin(2 * np.pi * f0 * 3.01 * tt)) * env
    return y / np.max(np.abs(y))


def swell():
    """the light reaching the crown: soft bell chord over a breath of air"""
    pre, dur = 0.45, 3.2
    n = int(SR * (pre + dur))
    tt = np.arange(n) / SR - pre
    y = np.zeros(n)
    for f, a, d in ((523.25, 0.55, 2.2), (659.25, 0.45, 1.9), (783.99, 0.42, 1.7), (1046.5, 0.32, 1.3), (1318.5, 0.2, 1.0),
                    (1567.98, 0.14, 0.8), (2093.0, 0.08, 0.6)):
        env = np.where(tt < 0, 0, np.clip(tt / 0.03, 0, 1) * np.exp(-np.maximum(tt, 0) / d))
        y += a * env * np.sin(2 * np.pi * f * (1 + 0.0015 * np.sin(2 * np.pi * 4.5 * tt)) * tt + rng.uniform(0, 6.28))
    air = band(rng.normal(size=n), 900, 7000)
    aenv = np.where(tt < 0, (1 + tt / pre) ** 2.5, np.exp(-np.maximum(tt, 0) / 0.5))
    y += 0.35 * air / np.max(np.abs(air)) * aenv
    return y / np.max(np.abs(y)), pre


def letters_shimmer(dur=1.2):
    """glassy sparkles running across the letters"""
    n = int(SR * (dur + 0.6))
    y = np.zeros(n)
    for k in range(46):
        st = rng.uniform(0, dur) ** 1.1
        f = rng.choice([2349.3, 2637.0, 3136.0, 3520.0, 4186.0, 4698.6])
        g = glint(f * rng.uniform(0.997, 1.003), 0.28) * rng.uniform(0.3, 1.0) * math.sin(math.pi * min(1, st / dur)) ** 0.5
        p = int(st * SR)
        y[p:p + len(g)] += g[:n - p]
    return y / np.max(np.abs(y))


def breath_up(dur=2.4):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    x = rng.normal(size=n)
    out = np.zeros(n)
    blk = 2400
    for b0 in range(0, n, blk):
        u = b0 / n
        fc = 500 * (6.0 ** u)
        seg = band(x[max(0, b0 - 4800):b0 + blk + 4800], fc * 0.6, fc * 1.6)
        off = b0 - max(0, b0 - 4800)
        out[b0:b0 + blk] = seg[off:off + blk][:len(out[b0:b0 + blk])]
    env = np.sin(np.pi * tt / dur) ** 2
    return out * env / (np.max(np.abs(out * env)) + 1e-9)


def main():
    R.plan()
    amb = np.zeros((N, 2))
    fx = np.zeros((N, 2))
    # ---- night air: soft, wide, with one slow swell per loop
    for c in range(2):
        air = circ_noise(1.0, 120, 1800)
        amb[:, c] += db(-42) * air * (1 + 0.25 * np.sin(2 * np.pi * t / LOOP + c))
    # ---- distant crickets: each chirps on a period that divides the loop
    crickets = [(4350, 3, 12 / 13, -0.65, -33), (4620, 4, 12 / 11, 0.55, -35), (4120, 3, 12 / 16, 0.15, -38),
                (4880, 2, 12 / 9, -0.25, -39), (3980, 4, 12 / 14, 0.85, -41)]
    for f0, pulses, per, pan, lv in crickets:
        ch = band(chirp(f0, pulses), 2600, 6500 if lv < -37 else 9000)
        ch /= np.max(np.abs(ch))
        ph = rng.uniform(0, per)
        m = int(round(LOOP / per))
        for k in range(m):
            g = db(lv) * (0.75 + 0.25 * math.sin(2 * math.pi * k / m * 2 + f0))
            add_st(amb, ch * g, ph + k * per, pan, spread=int(abs(pan) * 20))
    # a farther trilling cricket in long, periodic bursts
    trill = np.sin(2 * np.pi * 5200 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 45 * t))) * (np.sin(2 * np.pi * 45 * t) ** 2)
    gate = np.clip(np.sin(2 * np.pi * 3 * t / LOOP + 0.4) * 3 - 1.2, 0, 1)
    tr = band(trill * gate, 3000, 6000)
    amb[:, 0] += db(-49) * tr / np.max(np.abs(tr)) * 0.8
    amb[:, 1] += db(-49) * tr / np.max(np.abs(tr))
    # ---- fireflies rising from the crack: tiny soft glints
    notes = [1568.0, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0]
    for j, f in enumerate(R.ST.ff):
        if j % 3:
            continue
        g = glint(notes[int(rng.integers(0, len(notes)))] * rng.uniform(0.996, 1.004), 0.30)
        pan = float(np.clip((f["c0"][0] - 540) / 540, -1, 1)) * 0.7
        add_st(fx, g * db(-37) * f["b"], vt(f["te"]), pan)
    # ---- the path reaches the crown (6.00 s) + the letters light up
    sw, pre = swell()
    add_st(fx, sw * db(-19), vt(R.T_CROWN) - pre, 0.12, spread=18)
    ls = letters_shimmer()
    add_st(fx, ls * db(-29), vt(R.T_CROWN) + 0.03, -0.25, spread=30)
    # ---- leaves sprouting: faint sparkles that follow the wave
    for k, ts in enumerate(np.sort(R.ST.leaf_ts)[::10]):
        g = glint(rng.choice([2637.0, 3136.0, 3520.0, 3951.1, 4186.0]), 0.22)
        add_st(fx, g * db(-41) * rng.uniform(0.6, 1.0), vt(float(ts)), rng.uniform(-0.5, 0.6))
    # ---- fireflies and leaves drift away into the sky: an airy breath upward + a few fading glints
    td0 = float(np.percentile([f["td"] for f in R.ST.ff], 15))
    add_st(fx, breath_up(2.6) * db(-31), vt(td0), 0.1, spread=40)
    for k, tdv in enumerate(np.sort(R.ST.leaf_td)[::40]):
        g = glint(rng.choice([2093.0, 2349.3, 2637.0, 3136.0]), 0.5)
        add_st(fx, g * db(-42) * (1 - k / 30), vt(float(tdv)) + 0.2, rng.uniform(-0.6, 0.6))
    # ---- a little open-night reverb on the effects (circular)
    ir_n = int(SR * 1.6)
    ir = rng.normal(size=ir_n) * np.exp(-np.arange(ir_n) / SR / 0.38)
    ir = band(ir, 300, 7000)
    ir /= np.sqrt(np.sum(ir ** 2))
    for c in range(2):
        irc = np.roll(ir, c * 37)
        wet = np.fft.irfft(np.fft.rfft(fx[:, c]) * np.fft.rfft(np.pad(irc, (0, N - ir_n))), N)
        fx[:, c] = fx[:, c] + 0.35 * wet
    mix = amb + fx
    mix *= db(-6) / np.max(np.abs(mix))
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * np.log10(np.max(np.abs(mix))), 20 * np.log10(np.sqrt(np.mean(mix ** 2)))))
    mix.astype("<f4").tofile(sys.argv[1])


if __name__ == "__main__":
    main()
