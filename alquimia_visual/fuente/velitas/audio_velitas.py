#!/usr/bin/env python3
"""Audio for the Noche de Velitas special: no voice, no music.
- crickets all around (periodic chirp trains),
- a distant neighbourhood party: murmur of voices and laughter, far away, low-passed and reverberant,
- soft candle crackle and flame flutter,
- the match: scratch at 0.72 s, flare at 0.85 s, burning hiss, shaken out at 2.0 s,
- the paper lantern catching fire at 1.6 s (soft fwump).
Everything ambient lives in a circular 15 s buffer, so the end flows into the start.  usage: audio_velitas.py out.f32
"""
import sys, math
import numpy as np

SR, LOOP = 48000, 15.0
N = int(SR * LOOP)
rng = np.random.default_rng(1207)
t = np.arange(N) / SR
T_SCRATCH, T_STRIKE, T_LIGHT, T_SHAKE, T_OUT = 0.72, 0.85, 1.60, 1.95, 2.15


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


def band(x, lo, hi, order=2):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** order) / (1 + (f / hi) ** order)
    return np.fft.irfft(X, len(x))


def peak(x, lev):
    return x * db(lev) / (np.max(np.abs(x)) + 1e-20)


def norm(x, lev):
    return x * db(lev) / np.sqrt(np.mean(x ** 2) + 1e-20)


# ------------------------------------------------------------------ crickets
def crickets():
    L, R = np.zeros(N), np.zeros(N)
    specs = [(4650, 0.55, -29, 0.2), (4350, 0.71, -32, 0.85), (4900, 0.43, -35, 0.5), (4150, 0.83, -37, 0.65)]
    for f0, period, lev, pan in specs:
        # chirp period chosen so an integer number of chirps fits the loop
        nchirp = int(round(LOOP / period))
        per = LOOP / nchirp
        syl = int(SR * 0.014)
        tt = np.arange(syl) / SR
        one = np.sin(2 * math.pi * f0 * tt) * np.sin(math.pi * tt / tt[-1]) ** 2
        chirp = np.zeros(int(SR * 0.09))
        for k in range(rng.integers(3, 5)):
            s0 = int(SR * k * 0.021)
            chirp[s0:s0 + syl] += one * (0.8 + 0.2 * rng.random())
        x = np.zeros(N)
        off = rng.uniform(0, per)
        for c in range(nchirp):
            # pauses: a few chirps are skipped, the same every loop
            if rng.random() < 0.12:
                continue
            wrap_add(x, chirp * rng.uniform(0.75, 1.0), off + c * per + rng.normal(0, 0.004))
        x = peak(x, lev)
        L += x * math.cos(pan * math.pi / 2)
        R += x * math.sin(pan * math.pi / 2)
    return L, R


# ------------------------------------------------------------------ distant party
VOWELS = [(800, 1200, 2500), (500, 1800, 2500), (300, 2300, 3000), (500, 900, 2400), (320, 800, 2300)]


def syllable(f0, dur, vowel, breath=0.08):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    F1, F2, F3 = vowel
    f = f0 * (1 + 0.04 * np.sin(2 * math.pi * 5 * tt)) * (1 + rng.normal(0, 0.006))
    ph = 2 * math.pi * np.cumsum(f) / SR
    x = np.zeros(n)
    for h in range(1, int(3500 / f0)):
        fh = h * f0
        amp = (np.exp(-((fh - F1) / 130) ** 2) + 0.6 * np.exp(-((fh - F2) / 180) ** 2) + 0.25 * np.exp(-((fh - F3) / 250) ** 2)
               + 0.04) / h ** 0.3
        x += amp * np.sin(h * ph)
    env = np.sin(math.pi * np.clip(tt / dur, 0, 1)) ** 0.8
    x = x * env + breath * band(rng.normal(size=n), 800, 3000) * env
    return x


def party():
    dry = np.zeros(N)
    # people talking: phrases of syllables
    for spk in range(9):
        f0b = rng.choice([rng.uniform(100, 140), rng.uniform(180, 250)])
        tcur = rng.uniform(0, LOOP)
        talked = 0.0
        while talked < LOOP * 0.55:
            nsyl = rng.integers(3, 11)
            for s in range(nsyl):
                d = rng.uniform(0.09, 0.22)
                f0 = f0b * (1 + 0.15 * math.sin(math.pi * s / nsyl) - 0.1 * s / nsyl)
                wrap_add(dry, syllable(f0, d, VOWELS[rng.integers(5)]) * rng.uniform(0.5, 1.0), tcur)
                tcur += d + rng.uniform(0.0, 0.05)
                talked += d
            tcur += rng.uniform(0.4, 2.0)
    # laughter: "ja-ja-ja" bursts
    for _ in range(6):
        f0 = rng.uniform(190, 300)
        t0 = rng.uniform(0, LOOP)
        for k in range(rng.integers(3, 7)):
            wrap_add(dry, syllable(f0 * (1 - 0.03 * k), 0.09, VOWELS[0], breath=0.4) * (1 - 0.1 * k) * 1.3, t0 + k * 0.16)
    # a couple of glasses clinking far away
    for _ in range(3):
        n = int(SR * 0.4)
        tt = np.arange(n) / SR
        ping = sum(np.sin(2 * math.pi * fq * tt) * np.exp(-tt / 0.12) for fq in (rng.uniform(2800, 3400), rng.uniform(4100, 5200)))
        wrap_add(dry, ping * 0.25, rng.uniform(0, LOOP))
    dry = band(dry, 150, 1800, 4)       # far away: walls and distance eat the highs
    # reverb: circular convolution with a decaying noise tail (street echoes)
    n_ir = int(SR * 1.4)
    ir = np.zeros(N)
    ir[:n_ir] = rng.normal(size=n_ir) * np.exp(-np.arange(n_ir) / SR / 0.35)
    ir = band(ir, 200, 2500)
    wet = np.fft.irfft(np.fft.rfft(dry) * np.fft.rfft(ir), N)
    murmur = circ_noise(1.0, lo=200, hi=1200)
    x = norm(dry, -47) + norm(wet, -42) + norm(murmur, -51)
    x2 = np.roll(x, int(SR * 0.013))
    return x * 0.9 + 0.1 * x2, x * 0.1 + 0.9 * x2


# ------------------------------------------------------------------ candles
def candles():
    flutter = circ_noise(1.5, lo=40, hi=400)
    flutter *= 1 + 0.3 * np.sin(2 * math.pi * 23 * t / LOOP)
    L = norm(flutter, -52)
    R = norm(np.roll(flutter, N // 3), -52)
    cr = np.zeros(N)
    crR = np.zeros(N)
    for _ in range(int(4.5 * LOOP)):
        n = int(SR * rng.uniform(0.002, 0.008))
        click = rng.normal(size=n) * np.exp(-np.arange(n) / (n / 4))
        click = band(np.pad(click, (0, 200)), 1500, 7000)
        p = rng.random()
        lv = rng.uniform(0.3, 1.0)
        start = rng.uniform(0, LOOP)
        wrap_add(cr, click * lv * math.cos(p * math.pi / 2), start)
        wrap_add(crR, click * lv * math.sin(p * math.pi / 2), start)
    lev = db(-33) / (max(np.max(np.abs(cr)), np.max(np.abs(crR))) + 1e-20)
    return L + cr * lev, R + crR * lev


# ------------------------------------------------------------------ match + lantern
def match_and_lantern():
    x = np.zeros(N)
    # scratch: friction grains on the striker strip, getting denser
    n = int(SR * (T_STRIKE - T_SCRATCH + 0.02))
    tt = np.arange(n) / SR
    grains = np.zeros(n)
    k = 0
    while k < n - 200:
        g = int(SR * rng.uniform(0.0006, 0.002))
        grains[k:k + g] += rng.normal(size=g) * rng.uniform(0.4, 1.0)
        k += int(SR * rng.uniform(0.0015, 0.006) * (1 - 0.6 * k / n))
    scratch = band(grains, 1800, 9000) * np.clip(tt / 0.02, 0, 1) * (0.5 + 0.5 * tt / tt[-1])
    scratch = norm(scratch, -27)
    wrap_add(x, scratch, T_SCRATCH)
    # flare: sulphur ignition puff
    n = int(SR * 0.9)
    tt = np.arange(n) / SR
    puff = band(rng.normal(size=n), 300, 6000) * (np.clip(tt / 0.004, 0, 1) * np.exp(-tt / 0.09))
    roar = band(rng.normal(size=n), 120, 1500) * np.clip(tt / 0.01, 0, 1) * np.exp(-tt / 0.28)
    flare = norm(puff, -22) * 1.0 + norm(roar, -27)
    wrap_add(x, flare, T_STRIKE)
    # burning match: soft hiss until shaken out
    dur = T_OUT - T_STRIKE
    n = int(SR * (dur + 0.05))
    tt = np.arange(n) / SR
    burn = band(rng.normal(size=n), 400, 3500)
    env = np.clip((tt - 0.05) / 0.15, 0, 1) * np.clip((T_OUT - T_STRIKE - tt) / 0.12, 0, 1)
    burn = norm(burn, -40) * env * (1 + 0.25 * np.sin(2 * math.pi * 6.3 * tt))
    wrap_add(x, burn, T_STRIKE)
    # shake out: two quick airy whooshes
    for k in range(2):
        n = int(SR * 0.12)
        tt = np.arange(n) / SR
        wh = band(rng.normal(size=n), 250, 1800) * np.sin(math.pi * tt / tt[-1]) ** 2
        wrap_add(x, norm(wh, -33) * (1 - 0.3 * k), T_SHAKE + 0.02 + k * 0.1)
    # lantern catches: soft low fwump + paper flame breathing
    n = int(SR * 1.2)
    tt = np.arange(n) / SR
    fw = band(rng.normal(size=n), 60, 650, 4) * np.clip(tt / 0.04, 0, 1) * np.exp(-tt / 0.22)
    wrap_add(x, norm(fw, -24), T_LIGHT - 0.02)
    n = int(SR * 3.4)
    tt = np.arange(n) / SR
    fl = band(rng.normal(size=n), 150, 1200) * np.clip(tt / 0.2, 0, 1) * np.clip((3.4 - tt) / 1.2, 0, 1)
    wrap_add(x, norm(fl, -45), T_LIGHT)
    # placed at the child's hands, a little left of centre
    x = peak(x, -16.5)
    return x * 1.0, x * 0.78


def main(out):
    parts = [crickets(), party(), candles(), match_and_lantern()]
    L = sum(p[0] for p in parts)
    R = sum(p[1] for p in parts)
    st = np.stack([L, R], 1)
    print("peak %.1f dBFS, rms %.1f dBFS" % (20 * math.log10(np.max(np.abs(st))),
                                            20 * math.log10(np.sqrt(np.mean(st ** 2)))))
    st.astype(np.float32).tofile(out)


if __name__ == "__main__":
    main(sys.argv[1])
