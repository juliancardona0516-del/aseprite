#!/usr/bin/env python3
"""Audio for alquimia_02: narration (user's recording, from 0.4 s) over soft waves, light wind and
drops where the sand clumps hit the water. No music, no TTS.
Ambience lives in a circular 12 s buffer (FFT-periodic noise, whole-cycle swells, wrapped events).
usage: audio_dock.py out.f32 clump_hits.txt [voice.mp3]
"""
import sys, math, subprocess
import numpy as np

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(202)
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


def wrap_add(buf, sig, start):
    idx = (np.arange(len(sig)) + int(round(start * SR))) % N
    np.add.at(buf, idx, sig)


def drop():
    n = int(SR * 0.35)
    tt = np.arange(n) / SR
    f0 = rng.uniform(700, 1100)
    plink = np.sin(2 * math.pi * (f0 * tt + 0.5 * 2600 * tt * tt)) * np.exp(-tt / 0.03)  # rising "bloop"
    X = np.fft.rfft(rng.normal(size=n))
    fr = np.fft.rfftfreq(n, 1 / SR)
    X *= (fr > 2000) & (fr < 8000)
    spl = np.fft.irfft(X, n)
    spl = spl / np.max(np.abs(spl)) * np.exp(-tt / 0.012)
    return plink * 0.8 + spl * 0.35


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def main(out, hits_path, voice=None):
    # waves: low wash whose level swells three times per loop (one wave every 4 s)
    wash = circ_noise(1.6, lo=120, hi=1600)
    swell = 0.55 + 0.45 * (0.5 - 0.5 * np.cos(2 * math.pi * 3 * t / LOOP)) ** 1.5
    lap = circ_noise(0.8, lo=900, hi=5000) * (0.5 - 0.5 * np.cos(2 * math.pi * 3 * t / LOOP - 0.9)) ** 3
    waves = wash * swell * db(-37) + lap * db(-45)
    # light wind: band noise with slow gusts (whole cycles)
    gust = 0.7 + 0.2 * np.sin(2 * math.pi * 2 * t / LOOP + 1.2) + 0.1 * np.sin(2 * math.pi * 5 * t / LOOP)
    wind = circ_noise(1.0, lo=300, hi=2500) * gust * db(-44)
    amb = waves + wind
    # drops where the sand clumps hit the water (times from the video)
    hits = [float(x) for x in open(hits_path).read().split()]
    for h in hits:
        wrap_add(amb, drop() * db(rng.uniform(-36, -32)), h)
    mix = amb.copy()
    if voice:
        v = load(voice)
        v *= db(-3) / np.max(np.abs(v))
        # trim leading silence so the first word lands on 0.40 s (keep 10 ms pre-roll, 5 ms fade-in)
        k = max(0, int(np.argmax(np.abs(v) > 0.05)) - int(0.010 * SR))
        v = v[k:].copy()
        f = int(0.005 * SR); v[:f] *= np.linspace(0, 1, f)
        print("trimmed %.3f s of leading silence" % (k / SR))
        i0 = int(0.4 * SR)
        if i0 + len(v) > N:
            raise SystemExit("voice longer than the loop: %.2f s" % (len(v) / SR))
        # tuck ambience a little under the voice, smooth, back to full before the loop ends
        v1 = 0.4 + len(v) / SR
        duck = 1 - (1 - db(-4)) * np.clip(np.minimum((t - 0.3) / 0.2, (v1 + 0.3 - t) / 0.4), 0, 1)
        mix = amb * duck
        mix[i0:i0 + len(v)] += v
        print("voice: %.2f s, from 0.40 to %.2f s" % (len(v) / SR, v1))
    peak = np.max(np.abs(mix))
    if peak > db(-1):
        mix *= db(-1) / peak
    st = np.stack([mix, mix], 1)
    st[:, 0] += np.roll(wind, 401) * 0.35
    st[:, 1] += np.roll(wind, -577) * 0.35
    st.astype(np.float32).tofile(out)
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(st))), 10 * math.log10(np.mean(st ** 2))))


if __name__ == "__main__":
    main(*sys.argv[1:])
