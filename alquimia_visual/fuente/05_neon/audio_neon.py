#!/usr/bin/env python3
"""SFX for alquimia_05 (no voice, no music): neon hum, flicker zaps, soft ignition, gentle rain.

Everything lives in a circular 12 s buffer: hum partials are whole-number Hz (whole cycles in 12 s),
rain is FFT-periodic noise, short events wrap around, so the end flows into the start.
Event times follow the video: cyclic time a -> real seconds a*359/360.
"""
import sys, math
import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from render_neon import kw_intensity, FLASHES, OUT_T, IGN_T  # noqa: E402

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(77)
t = np.arange(N) / SR
R = 359 / 360  # cyclic -> real time


def db(v):
    return 10 ** (v / 20)


def wrap_add(buf, sig, start_s):
    idx = (np.arange(len(sig)) + int(round(start_s * SR))) % N
    np.add.at(buf, idx, sig)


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
    return x / np.sqrt(np.mean(x ** 2))  # unit RMS


def bandnoise(n, lo, hi):
    X = np.fft.rfft(rng.normal(size=n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= (f > lo) & (f < hi)
    y = np.fft.irfft(X, n)
    return y / (np.max(np.abs(y)) + 1e-9)


def main(out):
    # keyword intensity envelope sampled at audio rate (cyclic time = real / R)
    kw = np.array([kw_intensity(x / R) for x in np.arange(0, LOOP, 1 / 1000)])
    kw = np.interp(t, np.arange(len(kw)) / 1000, kw, period=LOOP)
    lit = 0.75 + 0.25 * np.minimum(kw, 1.3)  # whole sign hums; keyword part follows its tube

    # neon hum: 120 Hz family (+ faint 60 Hz), all whole Hz -> exactly periodic in 12 s
    hum = np.zeros(N)
    for f, amp in ((60, 0.25), (120, 1.0), (240, 0.55), (360, 0.30), (480, 0.18), (600, 0.10), (720, 0.06), (960, 0.03)):
        hum += amp * np.sin(2 * math.pi * f * t + f * 0.01)
    hum /= np.sqrt(np.mean(hum ** 2))
    # slow breathing of the hum (whole cycles over the loop)
    breathe = 1 + 0.10 * np.sin(2 * math.pi * 3 * t / LOOP) + 0.05 * np.sin(2 * math.pi * 7 * t / LOOP + 0.8)
    sfx = hum * lit * breathe * db(-40)
    # transformer sizzle (very faint, high)
    sfx += circ_noise(0.0, lo=5000, hi=11000) * lit * db(-62)

    # flicker zaps: raspy 120 Hz buzz bursts + crackle where the keyword sputters
    def zap(dur, lvl):
        n = int(SR * dur)
        tt = np.arange(n) / SR
        buzz = np.sign(np.sin(2 * math.pi * 120 * tt)) * 0.6 + np.sin(2 * math.pi * 240 * tt) * 0.4
        crackle = bandnoise(n, 2000, 9000) * (rng.random(n) > 0.92)
        env = np.minimum(1, tt / 0.004) * np.minimum(1, (dur - tt) / 0.012)
        return (buzz * 0.7 + crackle * 0.8) * env * lvl

    wrap_add(sfx, zap(0.05, db(-30)), OUT_T * R)  # sputters out
    for s, e, lv in FLASHES:
        wrap_add(sfx, zap(max(0.03, e - s), db(-33) * (0.5 + 0.5 * lv)), s * R)

    # soft ignition when the word lights back up: electrode tink + gentle "fwump" swell
    n = int(SR * 0.6)
    tt = np.arange(n) / SR
    tink = (np.sin(2 * math.pi * 3150 * tt) + 0.5 * np.sin(2 * math.pi * 4710 * tt)) * np.exp(-tt / 0.035)
    fw = bandnoise(n, 80, 900) * np.sin(np.pi * np.clip(tt / 0.45, 0, 1)) ** 2
    wrap_add(sfx, tink * db(-34) + fw * db(-36), IGN_T * R)

    # rain: soft, mid-high hiss + dense tiny droplet ticks + faint low patter, all circular
    rain = circ_noise(1.0, lo=350, hi=7000) * db(-37)
    rain += circ_noise(2.0, lo=60, hi=400) * db(-46)
    for _ in range(1400):
        g = int(SR * rng.uniform(0.0008, 0.003))
        tick = bandnoise(g, 2500, 9000) * np.hanning(g) * db(rng.uniform(-52, -40))
        wrap_add(rain, tick, rng.uniform(0, LOOP))
    for _ in range(60):  # a few heavier drops on the puddle
        g = int(SR * 0.05)
        tg = np.arange(g) / SR
        fdrop = rng.uniform(900, 1700)
        plip = np.sin(2 * math.pi * (fdrop + 9000 * tg) * tg) * np.exp(-tg / 0.012)
        wrap_add(rain, plip * db(rng.uniform(-50, -43)), rng.uniform(0, LOOP))
    mix = sfx + rain
    peak = np.max(np.abs(mix))
    if peak > db(-3):
        mix *= db(-3) / peak
    st = np.stack([mix, mix], 1)
    # tiny stereo width on rain only (decorrelated, still circular)
    st[:, 0] += np.roll(rain, 211) * 0.25
    st[:, 1] += np.roll(rain, -337) * 0.25
    st.astype(np.float32).tofile(out)
    print("peak dBFS %.1f  rms dBFS %.1f" % (20 * math.log10(np.max(np.abs(st))), 10 * math.log10(np.mean(st ** 2))))


if __name__ == "__main__":
    main(sys.argv[1])
