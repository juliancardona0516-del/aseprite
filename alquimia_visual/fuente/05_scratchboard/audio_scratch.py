#!/usr/bin/env python3
"""Audio for alquimia_05 (Scratchboard Long Take): no voice, no music.
Snow footsteps exactly on every foot plant of the video (each 0.5 s), a softer stick plant each stride,
mountain wind driven by the same gust curve that moves the cape, and a faint cape flutter.
Everything lives in a circular 12 s buffer (FFT-periodic noise, whole-cycle envelopes, wrapped events),
so the end flows into the start.   usage: audio_scratch.py out.f32
"""
import sys, math
import numpy as np

SR, LOOP = 48000, 12.0
N = int(SR * LOOP)
T_STR = 1.0
rng = np.random.default_rng(55)
t = np.arange(N) / SR


def db(v):
    return 10 ** (v / 20)


def gust(a):  # identical to the video's gust()
    return 0.5 + 0.3 * np.sin(2 * np.pi * 2 * a / LOOP + 0.5) + 0.2 * np.sin(2 * np.pi * 3 * a / LOOP + 1.3)


def circ_noise(color, lo=None, hi=None, bp=None):
    spec = rng.normal(size=N // 2 + 1) + 1j * rng.normal(size=N // 2 + 1)
    f = np.fft.rfftfreq(N, 1 / SR)
    f[0] = 1
    spec *= f ** (-color / 2)
    if lo:
        spec *= 1 / (1 + (lo / f) ** 4)
    if hi:
        spec *= 1 / (1 + (f / hi) ** 4)
    if bp:
        fc, q = bp
        spec *= np.exp(-0.5 * ((f - fc) / (fc / q)) ** 2)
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


def crunch(weight=1.0, dur=0.17):
    """Boot into packed snow: a dense cluster of tiny squeaky grains plus a soft low thud."""
    n = int(SR * dur)
    out = np.zeros(n)
    k = int(70 * weight + 30)
    times = np.sort(rng.beta(1.4, 3.2, k)) * dur * 0.9
    for tt in times:
        g = int(SR * rng.uniform(0.0008, 0.0030))
        i = int(tt * SR)
        if i + g >= n:
            continue
        grain = rng.normal(size=g) * np.hanning(g) * rng.uniform(0.3, 1.0)
        out[i:i + g] += grain
    out = band(out, 900, 5200)
    env = np.minimum(1, np.arange(n) / (SR * 0.006)) * np.exp(-np.arange(n) / (SR * dur * 0.45))
    out *= env
    tt = np.arange(n) / SR
    thud = np.sin(2 * math.pi * (85 * tt + 40 * tt * tt)) * np.exp(-tt / 0.028) * 0.5
    out = out / (np.max(np.abs(out)) + 1e-9) + thud * weight
    return out / np.max(np.abs(out))


def main(out):
    gl = gust(t)
    # wind: broad rumble + airy hiss + a faint whistle, all riding the gust curve
    rumble = circ_noise(1.8, lo=40, hi=400)
    hiss = circ_noise(0.6, lo=600, hi=5000)
    whistle = circ_noise(0.0, bp=(780, 9.0))
    wl = 0.35 + 0.65 * gl
    windL = (rumble * 0.9 * wl + hiss * 0.45 * wl ** 1.6 + whistle * 0.16 * np.clip(gl - 0.35, 0, 1) * 1.6)
    rumble2 = circ_noise(1.8, lo=40, hi=400)
    hiss2 = circ_noise(0.6, lo=600, hi=5000)
    windR = (0.75 * rumble + 0.25 * rumble2) * 0.9 * wl + (0.6 * hiss + 0.4 * hiss2) * 0.45 * wl ** 1.6 \
        + whistle * 0.16 * np.clip(gl - 0.35, 0, 1) * 1.6
    windL *= db(-34) / np.sqrt(np.mean(windL ** 2))
    windR *= db(-34) / np.sqrt(np.mean(windR ** 2))
    # cape flutter: soft cloth hiss pulsing 2.5 times a second (30 per loop, as in the picture)
    cloth = circ_noise(0.3, lo=300, hi=2500)
    flap = (0.5 + 0.5 * np.sin(2 * math.pi * 30 / LOOP * t)) ** 3
    cape = cloth * flap * np.clip(gl - 0.2, 0, 1) * db(-46)
    L = windL + cape
    R = windR + cape * 0.8
    # footsteps on every foot plant (both legs: every 0.5 s); leg 0 slightly left, leg 1 slightly right
    for n in range(24):
        tp = n * 0.5
        leg = n % 2
        c = crunch(rng.uniform(0.85, 1.0)) * db(-22 + rng.uniform(-1.2, 1.2))
        pl, pr = (1.0, 0.8) if leg == 0 else (0.8, 1.0)
        wrap_add(L, c * pl, tp)
        wrap_add(R, c * pr, tp)
    # walking stick into the snow, once per stride
    for m in range(12):
        tp = (m + 0.42) * T_STR
        c = crunch(0.25, dur=0.08) * db(-33)
        wrap_add(L, c * 0.85, tp)
        wrap_add(R, c, tp)
    st = np.stack([L, R], 1)
    pk = np.max(np.abs(st))
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(pk), 20 * math.log10(np.sqrt(np.mean(st ** 2)))))
    st.astype(np.float32).tofile(out)


if __name__ == "__main__":
    main(sys.argv[1])
