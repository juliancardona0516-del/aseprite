#!/usr/bin/env python3
"""Audio for alquimia_R02 (respiracion coherente 5-5, ola Ukiyo-e): the user's voice clips at each phase
start (inhala 0 s, exhala 5 s, inhala 10 s, exhala 15 s). No music, no TTS.
Sea: the swell swells with the inhale and drags back over the shingle with the exhale; a very distant
gull. All ambience lives in a circular 20 s buffer driven by the same breath curve as the video, so the
end flows into the start.   usage: audio_r02.py inhala.mp3 exhala.mp3 out.f32
"""
import sys, math, subprocess
import numpy as np

SR, LOOP, PH = 48000, 20.0, 5.0
N = int(SR * LOOP)
rng = np.random.default_rng(202)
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


def wrap_add(buf, sig, start):
    idx = (np.arange(len(sig)) + int(round(start * SR))) % N
    np.add.at(buf, idx, sig)


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))


def breath_curve():
    k = (t // PH).astype(int)
    u = (t - k * PH) / PH
    b = np.where(k % 2 == 0, 0.5 - 0.5 * np.cos(np.pi * u), 0.5 + 0.5 * np.cos(np.pi * u))
    v = np.where(k % 2 == 0, 1.0, -1.0) * np.sin(np.pi * u)      # signed speed of the water
    return b, v


def sea(seed_roll):
    b, v = breath_curve()
    rum = circ_noise(1.8, lo=40, hi=350)
    wash = circ_noise(1.0, lo=250, hi=2400)
    fizz = circ_noise(0.3, lo=2500, hi=9000)
    drag = circ_noise(0.6, lo=1500, hi=6500)
    # shingle drag: little stones rolling back with the water (grains, wrapped)
    grains = np.zeros(N)
    for _ in range(2600):
        g = int(SR * rng.uniform(0.001, 0.004))
        grains_ev = rng.normal(size=g) * np.hanning(g)
        wrap_add(grains, grains_ev * rng.uniform(0.3, 1.0), rng.uniform(0, LOOP))
    grains = band(grains, 1800, 7000)
    grains /= np.sqrt(np.mean(grains ** 2))
    up = np.clip(v, 0, None)
    down = np.clip(-v, 0, None)
    x = (rum * db(-38) * (0.55 + 0.45 * b)
         + wash * db(-37) * (0.25 + 0.75 * b ** 1.4) * (0.6 + 0.4 * up)
         + fizz * db(-44) * b ** 4
         + drag * db(-42) * down ** 1.3
         + grains * db(-45) * down ** 1.5)
    return np.roll(x, seed_roll)


def gull(f0=1750.0):
    """A very distant herring-gull 'kee-ow': falling harmonic glide, lowpassed and smeared by distance."""
    out = np.zeros(int(SR * 1.6))
    t0 = 0.0
    for k in range(3):
        d = rng.uniform(0.22, 0.32)
        n = int(SR * d)
        tt = np.arange(n) / SR
        f = f0 * (1 - 0.32 * (tt / d) ** 0.7) * (1 + 0.02 * np.sin(2 * np.pi * 28 * tt))
        ph = 2 * np.pi * np.cumsum(f) / SR
        y = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph) + 0.08 * rng.normal(size=n)
        env = np.clip(tt / 0.03, 0, 1) * np.clip((d - tt) / 0.08, 0, 1)
        i0 = int(SR * t0)
        out[i0:i0 + n] += y * env * (1 - 0.25 * k)
        t0 += d + rng.uniform(0.08, 0.16)
    out = band(out, 700, 2600)
    n_ir = int(SR * 0.9)
    ir = rng.normal(size=n_ir) * np.exp(-np.arange(n_ir) / SR / 0.22)
    wet = np.convolve(out, ir)[: len(out) + n_ir]
    wet = band(wet, 600, 2200)
    res = np.zeros(len(wet))
    res[: len(out)] += out / np.max(np.abs(out)) * 0.5
    res += wet / np.max(np.abs(wet)) * 0.6
    return res / np.max(np.abs(res))


def main(inhala, exhala, out):
    clips = {"inhala": trim_voice(load(inhala)), "exhala": trim_voice(load(exhala))}
    for k, (y, lead, cut) in clips.items():
        print(f"{k}: {len(y) / SR:.3f} s after trimming {cut * 1000:.0f} ms, word starts {lead * 1000:.0f} ms into clip")
    L = sea(0)
    R = sea(0) * 0.0 + np.roll(L, 211) * 0.6 + sea(4800) * 0.4
    wind = circ_noise(1.2, lo=150, hi=1500)
    wind *= 1 + 0.15 * np.sin(2 * np.pi * 2 * t / LOOP)
    L += wind * db(-55)
    R += np.roll(wind, N // 2) * db(-55)
    for (ts, pan, lev, f0) in ((3.4, 0.25, -45, 1750.0), (13.1, 0.7, -47, 1650.0)):
        g = gull(f0) * db(lev)
        wrap_add(L, g * math.cos(pan * math.pi / 2), ts)
        wrap_add(R, g * math.sin(pan * math.pi / 2), ts)
    # tuck the ambience slightly under each voice clip (back to full long before the next phase)
    duck = np.ones(N)
    for p in range(4):
        s0 = p * PH
        dt = (t - s0 + LOOP / 2) % LOOP - LOOP / 2          # circular: the ramp before 0 s sits at the end
        m = np.clip(np.minimum((dt + 0.03) / 0.03, (1.6 - dt) / 0.3), 0, 1)
        duck -= m * (1 - db(-3))
    L *= duck
    R *= duck
    np.stack([L, R], 1).astype(np.float32).tofile(out + ".amb")
    seq = ["inhala", "exhala", "inhala", "exhala"]
    for p, name in enumerate(seq):
        y = clips[name][0]
        i0 = int(round(p * PH * SR))
        L[i0:i0 + len(y)] += y
        R[i0:i0 + len(y)] += y
    st = np.stack([L, R], 1)
    pk = np.max(np.abs(st))
    if pk > db(-1):
        st *= db(-1) / pk
    st.astype(np.float32).tofile(out)
    np.save(out + ".onsets.npy", np.array([p * PH + clips[n][1] for p, n in enumerate(seq)]))
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(st))), 20 * math.log10(np.sqrt(np.mean(st ** 2)))))


if __name__ == "__main__":
    main(*sys.argv[1:4])
