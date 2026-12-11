#!/usr/bin/env python3
"""Audio for alquimia_R03 (suspiro doble 2-1-6, Chinese Ink Wash): the user's voice clips at each phase start
(inhala 0 s, un poco más 2 s, exhala lento 3 s, inhala 9 s, un poco más 11 s, exhala lento 12 s). No music, no TTS.
"un poco más" (1.32 s of speech) is longer than its 1 s phase, so it is time-compressed with rubberband
(pitch and formants kept) to end before "exhala lento" starts.
Effects from the video: the drop of ink falling into the pond (0 s and 9 s), a brush flick on paper with the
second push of the bloom (2 s, 11 s), a long soft brush sweep while the ink dissolves, and a quiet pond and
air bed that brightens with the inhale. All ambience lives in a circular 18 s buffer, so the end flows into the start.
usage: audio_r03.py inhala.mp3 un_poco_mas.mp3 exhala_lento.mp3 out.f32
"""
import sys, math, subprocess
import numpy as np

SR, LOOP, CYC = 48000, 18.0, 9.0
N = int(SR * LOOP)
rng = np.random.default_rng(303)
t = np.arange(N) / SR
STARTS = [(0.0, "inhala"), (2.0, "un_poco_mas"), (3.0, "exhala_lento"),
          (9.0, "inhala"), (11.0, "un_poco_mas"), (12.0, "exhala_lento")]
UPM_TEMPO = 1.45


def db(v):
    return 10 ** (v / 20)


def load(path, tempo=None):
    af = ["-af", f"rubberband=tempo={tempo}:pitch=1:formant=preserved:transients=smooth:window=standard"] if tempo else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path] + af + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def speech_span(x, thr_db=-30):
    h = int(0.005 * SR)
    env = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    thr = np.max(env) * db(thr_db)
    on = int(np.argmax(env > thr)) * h
    off = (len(env) - int(np.argmax(env[::-1] > thr))) * h
    return on, off


def trim_voice(x):
    """Start the clip ~8 ms before the first word so it lands right on the phase change."""
    on, off = speech_span(x)
    s = max(0, on - int(0.008 * SR))
    e = min(len(x), off + int(0.04 * SR))
    y = x[s:e].copy()
    fi = int(0.004 * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    fo = int(0.05 * SR)
    y[-fo:] *= np.linspace(1, 0, fo)
    v = y[np.abs(y) > np.max(np.abs(y)) * db(-30)]
    y *= db(-19) / np.sqrt(np.mean(v ** 2))
    if np.max(np.abs(y)) > db(-3):
        y *= db(-3) / np.max(np.abs(y))
    return y, (on - s) / SR, (off - s) / SR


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


def breath_curve():
    u = t % CYC
    b = np.where(u < 2, 0.7 * (0.5 - 0.5 * np.cos(np.pi * u / 2)),
                 np.where(u < 3, 0.7 + 0.3 * (0.5 - 0.5 * np.cos(np.pi * (u - 2))), 0.5 + 0.5 * np.cos(np.pi * (u - 3) / 6)))
    return b


def drop_plip():
    """a drop into still water: a quick rising bubble tone, a soft click, and the crown falling back"""
    n = int(SR * 0.9)
    tt = np.arange(n) / SR
    f = 950 + 900 * (1 - np.exp(-tt / 0.018))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-tt / 0.045) * np.clip(tt / 0.0015, 0, 1)
    click = band(rng.normal(size=n) * np.exp(-tt / 0.0025), 1500, 9000)
    y += 0.35 * click / np.max(np.abs(click))
    thump = np.sin(2 * np.pi * 180 * tt) * np.exp(-tt / 0.03) * 0.35
    y += thump
    for k in range(4):                              # droplets of the crown falling back
        t0 = 0.17 + 0.06 * k + rng.uniform(0, 0.03)
        i0 = int(t0 * SR)
        m = n - i0
        tk = np.arange(m) / SR
        fk = rng.uniform(1900, 3000) * (1 + 0.5 * (1 - np.exp(-tk / 0.008)))
        pk = 2 * np.pi * np.cumsum(fk) / SR
        y[i0:] += 0.16 * np.sin(pk) * np.exp(-tk / 0.014) * np.clip(tk / 0.001, 0, 1)
    return y / np.max(np.abs(y))


def brush(dur, flick=False):
    """bristles dragging over paper: band noise with a grainy fibre texture"""
    n = int(SR * dur)
    tt = np.arange(n) / SR
    x = band(rng.normal(size=n), 900, 7000)
    grain = band(rng.normal(size=n), 20, 160)
    grain = 0.65 + 0.35 * grain / np.max(np.abs(grain))
    if flick:
        env = np.clip(tt / 0.04, 0, 1) * np.exp(-tt / (dur / 3.0))
    else:
        env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.6
    y = x * grain * env
    return y / np.max(np.abs(y))


def main(p_inh, p_upm, p_exh, out):
    clips = {"inhala": trim_voice(load(p_inh)), "un_poco_mas": trim_voice(load(p_upm, UPM_TEMPO)),
             "exhala_lento": trim_voice(load(p_exh))}
    for k, (y, lead, end) in clips.items():
        print(f"{k:13s}: clip {len(y) / SR:.3f} s, word starts {lead * 1000:.0f} ms in, speech ends {end:.3f} s after the phase start")
    b = breath_curve()
    amb = np.zeros((N, 2))
    for c in range(2):
        water = circ_noise(1.6, 120, 900)
        air = circ_noise(0.8, 700, 5000)
        amb[:, c] = water * db(-45) * (0.8 + 0.2 * np.sin(2 * np.pi * t / LOOP + c)) + air * db(-52) * (0.35 + 0.65 * b)
    # gentle lapping at the bank (periodic, 6 per loop)
    lap = np.zeros(N)
    for k in range(6):
        g = band(rng.normal(size=int(SR * 1.2)), 200, 1500) * np.hanning(int(SR * 1.2))
        wrap_add(lap, g / np.max(np.abs(g)) * db(-46), k * LOOP / 6 + 0.9)
    amb[:, 0] += lap
    amb[:, 1] += np.roll(lap, 300)
    fx = np.zeros((N, 2))
    for t0 in (0.0, 9.0):
        y = drop_plip() * db(-22)
        wrap_add(fx[:, 0], y * 0.9, t0)
        wrap_add(fx[:, 1], y * 1.0, t0)
        f = brush(0.55, flick=True) * db(-34)
        wrap_add(fx[:, 0], f, t0 + 2.0)
        wrap_add(fx[:, 1], f * 0.8, t0 + 2.0 + 0.0004)
        s = brush(2.6) * db(-39)
        wrap_add(fx[:, 0], s * 0.8, t0 + 3.05)
        wrap_add(fx[:, 1], s, t0 + 3.05 + 0.0006)
    # the drop's ring in the open air: a little circular reverb on the effects
    ir_n = int(SR * 1.2)
    ir = rng.normal(size=ir_n) * np.exp(-np.arange(ir_n) / SR / 0.25)
    ir = band(ir, 300, 6000)
    ir /= np.sqrt(np.sum(ir ** 2))
    for c in range(2):
        wet = np.fft.irfft(np.fft.rfft(fx[:, c]) * np.fft.rfft(np.pad(np.roll(ir, 29 * c), (0, N - ir_n))), N)
        fx[:, c] += 0.3 * wet
    # tuck the ambience under each voice clip
    duck = np.ones(N)
    for t0, name in STARTS:
        dur = len(clips[name][0]) / SR
        dt = (t - t0 + LOOP / 2) % LOOP - LOOP / 2
        m = np.clip(np.minimum((dt + 0.03) / 0.03, (dur + 0.25 - dt) / 0.25), 0, 1)
        duck = np.minimum(duck, 1 - m * (1 - db(-4)))
    mix = amb * duck[:, None] + fx
    for t0, name in STARTS:
        y = clips[name][0]
        i0 = int(round(t0 * SR))
        mix[i0:i0 + len(y), 0] += y
        mix[i0:i0 + len(y), 1] += y
    pk = np.max(np.abs(mix))
    if pk > db(-1):
        mix *= db(-1) / pk
    mix.astype(np.float32).tofile(out)
    np.save(out + ".onsets.npy", np.array([t0 + clips[n][1] for t0, n in STARTS]))
    for t0, name in STARTS:
        y = clips[name][0]
        np.save(out + f".clip_{name}.npy", y)
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(mix))), 20 * math.log10(np.sqrt(np.mean(mix ** 2)))))


if __name__ == "__main__":
    main(*sys.argv[1:5])
