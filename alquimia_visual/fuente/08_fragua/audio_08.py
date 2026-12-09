#!/usr/bin/env python3
"""Audio for alquimia_08 (80s cel anime forge + VHS). No music, no voice.
Hammer blows on the anvil (the strongest one at 6 s, when the ingot turns to gold), the crackle of the
sparks after each blow, the forge fire, a soft CRT hum (60 Hz mains + faint 15.734 kHz line whine), a
soft shimmer when the light sweeps across the letters at the golden blow, tongs clink, the fire breathing
when the ingot goes back in, the new ingot set on the anvil.
All in a circular 12 s buffer, so the end flows into the start. Scene time a -> video time a * 359/360.
usage: audio_08.py out.f32
"""
import os, sys, math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_08 as R

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(808)
TS = 359 / 360
t = np.arange(N) / SR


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


def add_st(fx, sig, start, pan=0.0):
    th = (pan + 1) * np.pi / 4
    wrap_add(fx[:, 0], sig * np.cos(th), start)
    wrap_add(fx[:, 1], sig * np.sin(th), start)


def anvil(s):
    big = s > 1
    dur = 3.2 if big else 1.8
    n = int(SR * dur)
    tt = np.arange(n) / SR
    f0 = 498.0 * rng.uniform(0.995, 1.005)
    y = np.zeros(n)
    for ratio, amp, dec in ((1.0, 1.0, 0.75), (2.76, 0.75, 0.48), (5.40, 0.45, 0.26), (8.93, 0.22, 0.14), (12.1, 0.10, 0.08)):
        d = dec * (1.7 if big else 1.0)
        y += amp * np.sin(2 * np.pi * f0 * ratio * tt + rng.uniform(0, 6.28)) * np.exp(-tt / d)
    y *= 1 + 0.08 * np.sin(2 * np.pi * 5.5 * tt)                        # slight beating of the ring
    thud = np.sin(2 * np.pi * 150 * tt * (1 + 0.3 * np.exp(-tt / 0.02))) * np.exp(-tt / 0.05)
    click = band(rng.normal(size=n) * np.exp(-tt / 0.004), 1200, 9000)
    click /= np.max(np.abs(click)) + 1e-9
    out = 0.55 * y / np.max(np.abs(y)) + 0.55 * thud + 0.7 * click
    if big:
        boom = np.sin(2 * np.pi * 62 * tt) * np.exp(-tt / 0.32)
        out += 0.6 * boom
    out *= np.clip(tt / 0.0006, 0, 1)
    return out / np.max(np.abs(out))


def swish(dur):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    x = band(rng.normal(size=n), 400, 3000)
    env = (tt / dur) ** 2.2
    return x * env / np.max(np.abs(x * env))


def crackle(s, dur=0.9):
    n = int(SR * dur)
    y = np.zeros(n)
    cnt = int(40 * s)
    for _ in range(cnt):
        p = int(n * rng.uniform(0, 1) ** 2.2)
        g = int(SR * rng.uniform(0.0008, 0.003))
        if p + g >= n:
            continue
        y[p:p + g] += rng.normal(size=g) * np.hanning(g) * rng.uniform(0.3, 1.0) * (1 - p / n)
    y = band(y, 2500, 11000)
    return y / (np.max(np.abs(y)) + 1e-9)


def shimmer():
    n = int(SR * 1.5)
    tt = np.arange(n) / SR
    y = np.zeros(n)
    for k, f in enumerate((2637.0, 3136.0, 3951.0, 5274.0)):
        on = 0.07 * k
        e = np.clip((tt - on) / 0.05, 0, 1) * np.exp(-np.clip(tt - on, 0, None) / 0.45)
        y += np.sin(2 * np.pi * f * tt) * e * (1 - 0.15 * k)
    return y / np.max(np.abs(y))


def clink(pitch=1.0):
    n = int(SR * 0.4)
    tt = np.arange(n) / SR
    y = sum(a_ * np.sin(2 * np.pi * f * pitch * tt) * np.exp(-tt / d) for f, a_, d in ((2350, 1, 0.09), (3900, 0.6, 0.05), (6100, 0.3, 0.03)))
    y += 0.5 * band(rng.normal(size=n) * np.exp(-tt / 0.003), 2000, 9000)
    return y / np.max(np.abs(y))


def whoosh(dur=1.0):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    x = band(rng.normal(size=n), 120, 1400)
    env = np.sin(np.pi * tt / dur) ** 1.5
    return x * env / np.max(np.abs(x * env))


def main():
    amb = np.zeros((N, 2))
    # forge fire: low roar breathing with the flames + sparse crackle
    lvl = np.array([R.fire_level(a) for a in np.arange(0, LOOP, 0.01)])
    lvl_t = np.interp((t / TS) % LOOP, np.arange(0, LOOP, 0.01), lvl, period=LOOP)
    for ch in range(2):
        roar = circ_noise(1.6, lo=40, hi=420)
        hiss = circ_noise(0.8, lo=600, hi=3500)
        cr = np.zeros(N)
        for _ in range(260):
            g = int(SR * rng.uniform(0.0006, 0.002))
            ev = rng.normal(size=g) * np.hanning(g) * rng.uniform(0.2, 1.0)
            wrap_add(cr, ev, rng.uniform(0, LOOP))
        cr = band(cr, 1500, 8000)
        cr /= np.sqrt(np.mean(cr ** 2)) + 1e-9
        amb[:, ch] = roar * db(-37) * lvl_t + hiss * db(-47) * lvl_t + cr * db(-50)
    # CRT: mains hum (60 Hz, integer cycles per loop) + faint line whine
    hum = (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t + 0.3) + 0.25 * np.sin(2 * np.pi * 180 * t + 1.1))
    whine = np.sin(2 * np.pi * 15734 * t)
    amb += (hum * db(-47) + whine * db(-62))[:, None]
    fx = np.zeros((N, 2))
    for a, kind, s in R.events():
        ts = math.ceil(a * 359 / 12 - 1e-9) / 30.0          # time of the first frame that shows it
        if kind == "strike":
            sig = anvil(s) * (db(-8) if s > 1 else db(-19 + 9 * s))
            add_st(fx, sig, ts, -0.12)
            sw = swish(0.55 if s > 1 else 0.2) * db(-40 if s < 1 else -33)
            add_st(fx, sw, ts - len(sw) / SR, 0.25)
            cr = crackle(s, 1.2 if s > 1 else 0.8) * db(-30 + 3 * min(s, 1.5))
            add_st(fx, cr, ts + 0.01, -0.2)
        elif kind == "glint":
            add_st(fx, shimmer() * db(-33), ts + 0.05, 0.0)
        elif kind == "tongs":
            add_st(fx, clink(1.0) * db(-30), ts, -0.1)
        elif kind == "set":
            add_st(fx, clink(0.72) * db(-28), ts, -0.12)
        elif kind == "fire":
            add_st(fx, whoosh(1.0) * db(-30), ts - 0.1, -0.45)
    # a little shed reverb on the effects (circular)
    ir_n = int(0.5 * SR)
    ir = rng.normal(size=ir_n) * np.exp(-np.arange(ir_n) / SR / 0.11)
    ir = band(ir, 300, 7000)
    ir /= np.sqrt(np.sum(ir ** 2))
    I = np.fft.rfft(np.concatenate([ir, np.zeros(N - ir_n)]))
    for ch in range(2):
        fx[:, ch] += db(-15) * np.fft.irfft(np.fft.rfft(fx[:, ch]) * I, N)
    mix = amb + fx
    mix *= db(-3) / np.max(np.abs(mix))
    print("peak %.1f dBFS, ambience rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(mix))),
                                                      20 * math.log10(np.sqrt(np.mean((amb * db(-3) / np.max(np.abs(amb + fx))) ** 2)))))
    mix.astype(np.float32).tofile(sys.argv[1])


if __name__ == "__main__":
    main()
