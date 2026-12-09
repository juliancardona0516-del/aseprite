#!/usr/bin/env python3
"""Audio for alquimia_07 (low-poly isometric island). No music, no voice.
Calm sea far below + little wooden knocks when each tile lands (and a softer one on its bounce), the
door latch, a very soft airy sigh as the tiles sink, a soft thump when the new traveller lands.
Everything is written into a circular 12 s buffer, so the end flows into the start.
Scene time a maps to video time a * 359/360 (frame i shows a = i*12/359).
usage: audio_07.py out.f32
"""
import os, sys, math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_07 as R

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(707)
TS = 359 / 360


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


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))


def wrap_add(buf, sig, start):
    idx = (np.arange(len(sig)) + int(round(start * SR))) % N
    np.add.at(buf, idx, sig)


t = np.arange(N) / SR


def sea():
    out = np.zeros((N, 2))
    # slow swells, integer cycles per loop
    sw = 0.5 + 0.25 * np.sin(2 * np.pi * 3 * t / LOOP + 0.7) + 0.15 * np.sin(2 * np.pi * 5 * t / LOOP + 2.1)
    for ch in range(2):
        rum = circ_noise(1.8, lo=35, hi=300)
        wash = circ_noise(1.0, lo=220, hi=2200)
        hiss = circ_noise(0.4, lo=2200, hi=7000)
        sw_c = np.roll(sw, ch * int(0.35 * SR))
        out[:, ch] = rum * db(-40) * (0.7 + 0.3 * sw_c) + wash * db(-41) * (0.25 + 0.75 * sw_c ** 1.5) + hiss * db(-52) * sw_c ** 3
    return out


def knock(strength, pitch):
    """Small wooden block landing: a few damped modes + a short filtered click."""
    n = int(SR * 0.35)
    tt = np.arange(n) / SR
    y = np.zeros(n)
    for f, a, d in ((540, 1.0, 0.045), (1230, 0.55, 0.028), (2080, 0.35, 0.018), (3350, 0.18, 0.010), (260, 0.35, 0.06)):
        ff = f * pitch * rng.uniform(0.985, 1.015)
        y += a * np.sin(2 * np.pi * ff * tt + rng.uniform(0, 6.28)) * np.exp(-tt / d)
    c = rng.normal(size=int(SR * 0.006)) * np.hanning(int(SR * 0.006))
    c = band(np.concatenate([c, np.zeros(n - len(c))]), 900, 5000)
    y = y + 1.2 * c / (np.max(np.abs(c)) + 1e-9)
    y *= np.clip(tt / 0.0008, 0, 1)
    y /= np.max(np.abs(y))
    return y * strength


def latch():
    y = knock(1.0, 1.9)
    n = len(y)
    y2 = knock(0.5, 1.4)
    k = int(0.05 * SR)
    y[k:] += y2[:n - k]
    return y / np.max(np.abs(y))


def sigh(dur=0.9):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    x = band(rng.normal(size=n), 250, 1600)
    env = np.sin(np.pi * tt / dur) ** 2
    return x * env / np.sqrt(np.mean((x * env) ** 2))


def thump():
    n = int(SR * 0.3)
    tt = np.arange(n) / SR
    f = 95 * (1 + 0.4 * np.exp(-tt / 0.02))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.07)
    c = band(rng.normal(size=n), 300, 2500) * np.exp(-tt / 0.012)
    y = y + 0.25 * c / np.max(np.abs(c))
    return y / np.max(np.abs(y))


def pan(sig, p):
    p = max(-1, min(1, p))
    th = (p + 1) * np.pi / 4
    return np.stack([sig * np.cos(th), sig * np.sin(th)], -1)


def main():
    out = sea()
    fx = np.zeros((N, 2))
    k_land = {}
    for k in range(R.NT):
        k_land[round(R.LAND1[k], 4)] = k
        k_land[round(R.LAND2[k], 4)] = k
    for a, kind, s in R.events():
        ts = a * TS
        if kind == "knock":
            k = k_land[round(a, 4)]
            x = float(R.proj(np.array((R.TILES[k][0], R.TILES[k][1], 0.0)))[0])
            p = (x - 540) / 540 * 0.6
            sig = knock(1.0, 1.0 + 0.035 * k) * db(-17) * (s ** 1.1)
            for ch, v in enumerate(pan(sig, p).T):
                wrap_add(fx[:, ch], v, ts)
        elif kind == "door":
            sig = latch() * db(-26) * s
            for ch, v in enumerate(pan(sig, -0.05).T):
                wrap_add(fx[:, ch], v, ts)
        elif kind == "sink":
            sig = sigh() * db(-47)
            for ch, v in enumerate(pan(sig, 0.0).T):
                wrap_add(fx[:, ch], v, ts)
        elif kind == "thump":
            sig = thump() * db(-24)
            for ch, v in enumerate(pan(sig, 0.05).T):
                wrap_add(fx[:, ch], v, ts)
    # a touch of room on the effects (circular, short)
    ir_n = int(0.25 * SR)
    ir = rng.normal(size=ir_n) * np.exp(-np.arange(ir_n) / SR / 0.06)
    ir = band(ir, 400, 6000)
    ir /= np.sqrt(np.sum(ir ** 2))
    for ch in range(2):
        F = np.fft.rfft(fx[:, ch])
        I = np.fft.rfft(np.concatenate([ir, np.zeros(N - ir_n)]))
        fx[:, ch] = fx[:, ch] + db(-14) * np.fft.irfft(F * I, N)
    mix = out + fx
    mix *= db(-9) / np.max(np.abs(mix))          # knocks peak at -9 dBFS, sea sits ~9 dB lower than before
    print("peak dBFS %.1f  sea rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(mix))), 20 * math.log10(np.sqrt(np.mean(out ** 2)) * db(-9) / 10 ** (-18.3 / 20))))
    mix.astype(np.float32).tofile(sys.argv[1])


if __name__ == "__main__":
    main()
