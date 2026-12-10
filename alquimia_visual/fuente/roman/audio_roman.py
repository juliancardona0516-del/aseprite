#!/usr/bin/env python3
"""Audio for alquimia_roman (15 s loop). No music, no voice.
Deep space hum (low partials with whole cycles per loop + slow airy noise), and a soft flash of light at
each style change (2.5, 5, 7.5, 10, 12.5 s): a shimmer and a breath of air that follows the wave out.
Circular 15 s buffer: the end flows into the start.   usage: audio_roman.py out.f32
"""
import sys, math
import numpy as np

SR, LOOP = 48000, 15.0
N = int(SR * LOOP)
rng = np.random.default_rng(1215)
t = np.arange(N) / SR
T_TR = [2.5, 5.0, 7.5, 10.0, 12.5]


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


def hum():
    out = np.zeros((N, 2))
    # frequencies chosen so that f * 15 s is a whole number of cycles
    parts = [(41.0, 1.0, 1), (55.0, 0.55, 2), (61.6, 0.35, 3), (82.2, 0.30, 2), (123.2, 0.12, 4), (164.4, 0.06, 5)]
    for ch in range(2):
        x = np.zeros(N)
        for f, a, m in parts:
            am = 0.75 + 0.25 * np.sin(2 * np.pi * m * t / LOOP + ch * 0.9 + f)
            x += a * am * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))
        air = circ_noise(1.2, lo=90, hi=900)
        swell = 0.6 + 0.4 * np.sin(2 * np.pi * 2 * t / LOOP + 0.4 + ch * 0.5)
        out[:, ch] = x / np.max(np.abs(x)) * db(-24) + air * db(-40) * swell
    return out


def flash(k):
    n = int(SR * 2.4)
    tt = np.arange(n) / SR
    base = (1046.5, 1174.7, 1318.5, 1568.0, 1760.0)[k]
    y = np.zeros(n)
    for j, r in enumerate((1.0, 2.0, 3.01, 4.2, 5.4)):
        on = 0.03 * j
        e = np.clip((tt - on) / 0.04, 0, 1) * np.exp(-np.clip(tt - on, 0, None) / (0.9 - 0.12 * j))
        y += np.sin(2 * np.pi * base * r * tt + j) * e * (0.8 ** j)
    y /= np.max(np.abs(y))
    air = band(rng.normal(size=n), 1500, 9000)
    env = np.clip(tt / 0.08, 0, 1) * np.exp(-tt / 0.6) * (1 + 0.6 * np.sin(np.pi * np.clip(tt / 1.7, 0, 1)))
    air = air * env
    air /= np.max(np.abs(air))
    low = np.sin(2 * np.pi * 82.2 * tt) * np.clip(tt / 0.15, 0, 1) * np.exp(-tt / 0.9)
    return 0.55 * y + 0.35 * air + 0.35 * low


def main():
    out = hum()
    fx = np.zeros((N, 2))
    for k, a in enumerate(T_TR):
        ts = math.ceil(a * 449 / 15 - 1e-9) / 30.0           # first frame that shows the wave
        s = flash(k) * db(-21)
        # the shimmer opens slightly in stereo as the wave spreads out
        wrap_add(fx[:, 0], s, ts)
        wrap_add(fx[:, 1], np.concatenate([np.zeros(24), s[:-24]]), ts)
    ir_n = int(1.6 * SR)
    ir = rng.normal(size=ir_n) * np.exp(-np.arange(ir_n) / SR / 0.45)
    ir = band(ir, 300, 8000)
    ir /= np.sqrt(np.sum(ir ** 2))
    I = np.fft.rfft(np.concatenate([ir, np.zeros(N - ir_n)]))
    for ch in range(2):
        fx[:, ch] += db(-10) * np.fft.irfft(np.fft.rfft(fx[:, ch]) * I, N)
    mix = out + fx
    mix *= db(-6) / np.max(np.abs(mix))
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(mix))), 20 * math.log10(np.sqrt(np.mean(mix ** 2)))))
    mix.astype(np.float32).tofile(sys.argv[1])


if __name__ == "__main__":
    main()
