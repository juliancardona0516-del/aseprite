#!/usr/bin/env python3
"""Audio for alquimia_R01: the user's voice clips at each phase start (0/4/8/12 s) over a soft
neon hum and distant rain. No music, no TTS. Ambience is built in a circular 16 s buffer
(whole-Hz hum partials, FFT-periodic rain, wrapped events), so the end flows into the start.
"""
import sys, math, subprocess
import numpy as np

SR, LOOP = 48000, 16.0
N = int(SR * LOOP)
rng = np.random.default_rng(16)
t = np.arange(N) / SR


def db(v):
    return 10 ** (v / 20)


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def trim_voice(x):
    """Start the clip ~8 ms before the first word so it lands right on the phase change."""
    h = int(0.005 * SR)
    env = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    thr = np.max(env) * db(-30)
    on = int(np.argmax(env > thr)) * h
    s = max(0, on - int(0.008 * SR))
    y = x[s:].copy()
    fi = int(0.004 * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    fo = int(0.03 * SR)
    y[-fo:] *= np.linspace(1, 0, fo)
    # match loudness of the voiced part, then cap the peak
    v = y[np.abs(y) > np.max(np.abs(y)) * db(-30)]
    y *= db(-19) / np.sqrt(np.mean(v ** 2))
    if np.max(np.abs(y)) > db(-3):
        y *= db(-3) / np.max(np.abs(y))
    return y, (on - s) / SR, s / SR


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


def bandnoise(n, lo, hi):
    X = np.fft.rfft(rng.normal(size=n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= (f > lo) & (f < hi)
    y = np.fft.irfft(X, n)
    return y / (np.max(np.abs(y)) + 1e-9)


def wrap_add(buf, sig, start):
    idx = (np.arange(len(sig)) + int(round(start * SR))) % N
    np.add.at(buf, idx, sig)


def main(inhala, sosten, exhala, out):
    clips = {"inhala": trim_voice(load(inhala)), "sosten": trim_voice(load(sosten)), "exhala": trim_voice(load(exhala))}
    for k, (y, lead, cut) in clips.items():
        print(f"{k}: {len(y) / SR:.3f} s after trimming {cut * 1000:.0f} ms, word starts {lead * 1000:.0f} ms into clip")
    # ambience
    hum = np.zeros(N)
    for f, a in ((60, 0.2), (120, 1.0), (240, 0.5), (360, 0.25), (480, 0.14), (600, 0.07), (720, 0.04)):
        hum += a * np.sin(2 * math.pi * f * t + 0.013 * f)
    hum /= np.sqrt(np.mean(hum ** 2))
    breathe = 1 + 0.08 * np.sin(2 * math.pi * 2 * t / LOOP + 0.5)
    amb = hum * breathe * db(-43) + circ_noise(0.0, lo=5000, hi=10000) * db(-66)
    rain = circ_noise(1.4, lo=250, hi=3200) * db(-41) + circ_noise(2.0, lo=50, hi=300) * db(-50)
    for _ in range(900):
        g = int(SR * rng.uniform(0.001, 0.003))
        wrap_add(rain, bandnoise(g, 1500, 5000) * np.hanning(g) * db(rng.uniform(-60, -50)), rng.uniform(0, LOOP))
    amb = amb + rain
    # gently tuck the ambience under each voice clip (returns to full before the next phase)
    duck = np.ones(N)
    for p in range(4):
        s0 = p * 4.0
        m = np.clip(np.minimum((t - s0 + 0.03) / 0.03, (s0 + 1.6 - t) / 0.3), 0, 1)
        duck -= m * (1 - db(-3))
    mix = amb * duck
    seq = ["inhala", "sosten", "exhala", "sosten"]
    for p, name in enumerate(seq):
        y = clips[name][0]
        i0 = int(round(p * 4.0 * SR))
        mix[i0:i0 + len(y)] += y
    peak = np.max(np.abs(mix))
    if peak > db(-1):
        mix *= db(-1) / peak
    st = np.stack([mix, mix], 1)
    st[:, 0] += np.roll(rain, 173) * duck * 0.3
    st[:, 1] += np.roll(rain, -291) * duck * 0.3
    st.astype(np.float32).tofile(out)
    # stems for verification
    np.save(out + ".onsets.npy", np.array([p * 4.0 + clips[n][1] for p, n in enumerate(seq)]))
    print("peak %.1f dBFS" % (20 * math.log10(np.max(np.abs(st)))))


if __name__ == "__main__":
    main(*sys.argv[1:5])
