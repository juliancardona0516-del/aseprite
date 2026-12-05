#!/usr/bin/env python3
"""Audio for alquimia_04: voice (user recording) at 0.4 s over subtle SFX. No music.

Everything except the voice is built in a circular 12 s buffer (tails wrap around),
so the ambience at the end flows straight into the start: the loop never jumps.
Hammer strikes: 0 s (the loop point) and every 3 s of cyclic video time -> real times
k*3*359/360, all inside voice pauses (voice: 0.60-2.75 s and 3.50-5.65 s).
"""
import sys, math
import numpy as np

SR = 48000
LOOP = 12.0
N = int(SR * LOOP)
rng = np.random.default_rng(2024)


def wrap_add(buf, sig, start_s):
    i0 = int(round(start_s * SR)) % N
    n = len(sig)
    idx = (np.arange(n) + i0) % N
    np.add.at(buf, idx, sig)


def circ_noise(color=0.0, lo=None, hi=None):
    """Periodic (exactly N samples) noise via FFT shaping: circular by construction."""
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
    return x / np.max(np.abs(x))


def bandnoise(n, lo, hi):
    x = rng.normal(size=n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= (f > lo) & (f < hi)
    y = np.fft.irfft(X, n)
    return y / (np.max(np.abs(y)) + 1e-9)


def hammer():
    n = int(SR * 0.9)
    t = np.arange(n) / SR
    # struck steel: inharmonic partials, short decays (silent before next word)
    parts = [(612, 0.16, 0.55), (1127, 0.12, 0.40), (1873, 0.09, 0.32), (2764, 0.07, 0.22), (3905, 0.05, 0.16),
             (5130, 0.035, 0.10)]
    x = np.zeros(n)
    for f, tau, amp in parts:
        x += amp * np.sin(2 * math.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    # body thud
    x += 0.7 * np.sin(2 * math.pi * 95 * t) * np.exp(-t / 0.05)
    # strike transient
    click = bandnoise(n, 1500, 9000) * np.exp(-t / 0.006)
    x += 0.9 * click
    att = np.clip(t / 0.0015, 0, 1)
    x *= att
    return x / np.max(np.abs(x))


def spark_crackle(dur=0.42, count=26):
    n = int(SR * dur)
    x = np.zeros(n)
    for _ in range(count):
        p = rng.uniform(0, 1) ** 1.8 * dur  # dense right after the strike
        g = int(SR * rng.uniform(0.0015, 0.005))
        grain = bandnoise(g, 3000, 12000) * np.hanning(g) * rng.uniform(0.3, 1.0) * (1 - p / dur)
        i = int(p * SR)
        x[i:i + g] += grain[:max(0, min(g, n - i))]
    return x / (np.max(np.abs(x)) + 1e-9)


def gouge(dur=0.55):
    """Soft wood-carving scrape for the keyword (very quiet, under the voice)."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = bandnoise(n, 700, 3200)
    env = np.sin(np.pi * t / dur) ** 2
    rough = 0.6 + 0.4 * np.abs(np.sin(2 * math.pi * 23 * t))
    return x * env * rough


def db(v):
    return 10 ** (v / 20)


def main(voice_path, out_path):
    voice = np.fromfile(voice_path, np.float32).astype(np.float64)
    # gentle high-pass on voice (remove rumble)
    V = np.fft.rfft(voice)
    f = np.fft.rfftfreq(len(voice), 1 / SR)
    V *= 1 / (1 + (70 / np.maximum(f, 1)) ** 4)
    voice = np.fft.irfft(V, len(voice))
    voice *= db(-3.0) / np.max(np.abs(voice))  # voice peaks at -3 dBFS

    sfx = np.zeros(N)
    # ambience: forge roar (low brown noise) + air, slowly breathing with 12 s-periodic LFOs
    t = np.arange(N) / SR
    roar = circ_noise(2.0, lo=40, hi=500)
    air = circ_noise(0.5, lo=800, hi=6000)
    lfo = 1 + 0.25 * np.sin(2 * math.pi * 2 * t / LOOP + 0.4) + 0.15 * np.sin(2 * math.pi * 5 * t / LOOP + 1.3)
    amb = roar * db(-36) * lfo + air * db(-50)
    # sparse coal pops in the forge, wrapped
    for _ in range(22):
        g = int(SR * rng.uniform(0.002, 0.008))
        pop = bandnoise(g, 1200, 7000) * np.hanning(g) * db(rng.uniform(-44, -36))
        wrap_add(amb, pop, rng.uniform(0, LOOP))
    # duck ambience a little under the voice (smooth, back to full well before the loop end)
    duck = np.ones(N)
    v0, v1 = 0.5, 5.8
    ramp = 0.25
    m = np.clip(np.minimum((t - v0) / ramp, (v1 - t) / ramp), 0, 1)
    duck -= m * (1 - db(-4))
    sfx += amb * duck

    # hammer strikes (cyclic video time 0,3,6,9 -> real seconds), one exactly at the loop point 0
    hit = hammer()
    crackle = [spark_crackle() for _ in range(4)]
    for k in range(4):
        ts = k * 3.0 * 359 / 360
        wrap_add(sfx, hit * db(-11), ts)
        wrap_add(sfx, crackle[k] * db(-31), ts + 0.03)
    # keyword carve: soft scrape as "pensamos" deepens
    wrap_add(sfx, gouge() * db(-35), 3.98)

    mix = sfx.copy()
    i0 = int(0.4 * SR)
    mix[i0:i0 + len(voice)] += voice
    peak = np.max(np.abs(mix))
    if peak > db(-1):
        mix *= db(-1) / peak
    st = np.stack([mix, mix], axis=1).astype(np.float32)
    st.tofile(out_path)
    print("peak dBFS", 20 * math.log10(np.max(np.abs(mix))), "samples", N)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
