#!/usr/bin/env python3
"""Alquimia Visual R02 - Respiracion coherente 5-5, estilo Ukiyo-e. 1080x1920, 30 fps, 20 s (600 frames).

Time of frame i is t = i/30 exactly, so the phases change on frames 150, 300 and 450 (5, 10, 15 s)
and the counter changes every 30 frames. The last frame (599) is rendered at t = 20 == 0, so it is
identical to frame 0 (last frame = first frame); everything else is periodic in 20 s.

A swell rises while you inhale (0-5, 10-15 s) and draws back while you exhale (5-10, 15-20 s): the
height of the water against the tide post marks the phase. A traveller in a straw hat sits on the rock
and breathes with it.
usage: render_r02.py out.mp4 frames_dir   |   render_r02.py --still i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
SERIF = os.path.join(FONTS, "sm", "package", "files", "shippori-mincho-b1-latin-800-normal.woff")
SERIF5 = os.path.join(FONTS, "sm", "package", "files", "shippori-mincho-b1-latin-600-normal.woff")

W, H, FPS, NF, LOOP, PH = 1080, 1920, 30, 600, 20.0, 5.0
TAU = 2 * math.pi

# palette (woodblock inks on paper)
PAPER = np.array((0.95, 0.90, 0.79), np.float32)
INK = np.array((0.08, 0.10, 0.19), np.float32)
PRUSSIAN = np.array((0.10, 0.21, 0.42), np.float32)
DEEP = np.array((0.06, 0.13, 0.29), np.float32)
AQUA = np.array((0.36, 0.62, 0.68), np.float32)
SKYMID = np.array((0.44, 0.62, 0.74), np.float32)
PEACH = np.array((0.97, 0.80, 0.62), np.float32)
ROSE = np.array((0.96, 0.66, 0.56), np.float32)
VERM = np.array((0.84, 0.27, 0.15), np.float32)
FOAM = np.array((0.97, 0.95, 0.88), np.float32)

Y_LOW, Y_HIGH = 1585.0, 1165.0      # crest height at the tide post: empty lungs / full lungs
X_POST = 868.0
HORIZON = 1118


def t_of(i):
    return 0.0 if i == NF - 1 else i / FPS


def breath(t):
    t = t % LOOP
    k = int(t // PH)
    u = (t - k * PH) / PH
    return 0.5 - 0.5 * math.cos(math.pi * u) if k % 2 == 0 else 0.5 + 0.5 * math.cos(math.pi * u)


def breath_vel(t):
    t = t % LOOP
    k = int(t // PH)
    u = (t - k * PH) / PH
    v = 0.5 * math.pi * math.sin(math.pi * u) / PH
    return v if k % 2 == 0 else -v


def phase(t):
    t = t % LOOP
    k = int(t // PH)
    return k, ("INHALA" if k % 2 == 0 else "EXHALA"), 5 - int((t - k * PH) // 1)


def level(b):
    return Y_LOW + (Y_HIGH - Y_LOW) * b


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def shift_x(arr, dx, wrap=False):
    i = math.floor(dx)
    f = dx - i
    w = arr.shape[1]
    if wrap:
        return np.roll(arr, i, axis=1) * (1 - f) + np.roll(arr, i + 1, axis=1) * f
    idx = np.clip(np.arange(w) - i, 0, w - 1)
    idx2 = np.clip(np.arange(w) - i - 1, 0, w - 1)
    return arr[:, idx] * (1 - f) + arr[:, idx2] * f


def blur(a, sigma):
    a = np.asarray(a, np.float32)
    pad = int(3 * sigma) + 2
    p = np.pad(a, pad, mode="edge")
    ky = np.fft.fftfreq(p.shape[0])[:, None]
    kx = np.fft.rfftfreq(p.shape[1])[None, :]
    G = np.exp(-2 * (math.pi ** 2) * (sigma ** 2) * (kx ** 2 + ky ** 2))
    return np.fft.irfft2(np.fft.rfft2(p) * G, s=p.shape)[pad:-pad, pad:-pad].astype(np.float32)


def pnoise(ny, nx, sy, sx, rng):
    X = np.fft.rfft2(rng.normal(size=(ny, nx)))
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.rfftfreq(nx)[None, :]
    X *= np.exp(-2 * (math.pi ** 2) * ((fy * sy) ** 2 + (fx * sx) ** 2))
    r = np.fft.irfft2(X, s=(ny, nx))
    return (r / r.std()).astype(np.float32)


class Layer:
    """2x supersampled drawing -> premultiplied RGB + alpha at 1x, cropped to rows y0..y1."""

    def __init__(self, y0=0, y1=H):
        self.y0, self.y1 = y0, y1
        self.rgb = Image.new("RGB", (W * 2, (y1 - y0) * 2), 0)
        self.a = Image.new("L", (W * 2, (y1 - y0) * 2), 0)
        self.dr = ImageDraw.Draw(self.rgb)
        self.da = ImageDraw.Draw(self.a)

    def P(self, pts):
        return [(x * 2, (y - self.y0) * 2) for x, y in pts]

    @staticmethod
    def C(col):
        return tuple(int(np.clip(c, 0, 1) * 255) for c in col)

    def poly(self, pts, col, outline=None, w=0):
        q = self.P(pts)
        self.dr.polygon(q, fill=self.C(col))
        self.da.polygon(q, fill=255)
        if outline is not None:
            self.line(pts + [pts[0]], outline, w)

    def line(self, pts, col, w):
        q = self.P(pts)
        self.dr.line(q, fill=self.C(col), width=int(w * 2), joint="curve")
        self.da.line(q, fill=255, width=int(w * 2), joint="curve")
        for p in (q[0], q[-1]):
            self.dr.ellipse([p[0] - w, p[1] - w, p[0] + w, p[1] + w], fill=self.C(col))
            self.da.ellipse([p[0] - w, p[1] - w, p[0] + w, p[1] + w], fill=255)

    def ellipse(self, cx, cy, rx, ry, col, outline=None, w=0):
        box = [(cx - rx) * 2, (cy - ry - self.y0) * 2, (cx + rx) * 2, (cy + ry - self.y0) * 2]
        self.dr.ellipse(box, fill=self.C(col), outline=self.C(outline) if outline is not None else None, width=int(w * 2))
        self.da.ellipse(box, fill=255)

    def done(self):
        rgb = np.asarray(self.rgb, np.float32) / 255.0
        h = rgb.shape[0] // 2
        rgb = rgb.reshape(h, 2, W, 2, 3).mean(axis=(1, 3))
        a = (np.asarray(self.a, np.float32) / 255.0).reshape(h, 2, W, 2).mean(axis=(1, 3))
        return rgb.astype(np.float32), a.astype(np.float32)


def over(img, rgb, a, y0, dx=0.0):
    if dx:
        rgb, a = shift_x(rgb, dx), shift_x(a, dx)
    y1 = y0 + a.shape[0]
    img[y0:y1] = img[y0:y1] * (1 - a[..., None]) + rgb


class State:
    pass


ST = State()


# ------------------------------------------------------------------ static art
def build_sky(rng):
    y = np.arange(H, dtype=np.float32)
    stops = [(0, DEEP * 0.9), (230, PRUSSIAN), (520, SKYMID * 0.92), (820, SKYMID), (1000, np.array((0.80, 0.80, 0.76))),
             (HORIZON, PEACH)]
    ys = [s[0] for s in stops]
    sky = np.stack([np.interp(y, ys, [s[1][c] for s in stops]) for c in range(3)], -1).astype(np.float32)
    ST.sky = np.repeat(sky[:, None, :], W, axis=1)
    # warm light that grows with the breath (horizon glow, sun side)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ST.warm = (np.exp(-((yy - 1040) / 260) ** 2) * (0.55 + 0.45 * np.exp(-((xx - 240) / 420) ** 2))).astype(np.float32)
    ST.sunglow = np.exp(-(((xx - 238) ** 2 + (yy - 1004) ** 2) / (2 * 150.0 ** 2))).astype(np.float32)
    # woodgrain in the sky block + paper fibres everywhere
    grain = pnoise(H // 2, W // 2, 1.2, 60, rng)
    grain = np.asarray(Image.fromarray(grain).resize((W, H), Image.BILINEAR))
    fib = pnoise(H, W, 0.7, 0.7, rng)
    ST.paper = (1 + 0.035 * fib + 0.03 * grain * (yy < HORIZON)).astype(np.float32)


def build_far(rng):
    L = Layer(880, HORIZON + 2)
    x = np.arange(0, W + 1, 6, dtype=np.float32)
    ridge = 1030 - 46 * np.exp(-((x - 640) / 170) ** 2) - 30 * np.exp(-((x - 420) / 120) ** 2) \
        + 10 * np.sin(x / 47) + 6 * np.sin(x / 19 + 1)
    pts = [(0, HORIZON + 2)] + list(zip(x.tolist(), ridge.tolist())) + [(W, HORIZON + 2)]
    L.poly(pts, (0.50, 0.58, 0.68))
    rgb, a = L.done()
    # bokashi: darker at the top of the range, fading into the haze at its foot
    yy = np.arange(880, HORIZON + 2, dtype=np.float32)[:, None]
    top = np.interp(np.arange(W), x, ridge)[None, :]
    k = np.clip((yy - top) / 70, 0, 1)
    col = (np.array((0.33, 0.42, 0.56))[None, None] * (1 - k[..., None]) + np.array((0.70, 0.72, 0.74))[None, None] * k[..., None])
    ST.far = ((col * a[..., None]).astype(np.float32), a, 880)
    # headland on the right with little pines
    L = Layer(960, HORIZON + 30)
    pts = [(1080, HORIZON + 28), (700, HORIZON + 28), (760, 1092), (830, 1068), (900, 1050), (980, 1040), (1080, 1036)]
    L.poly(pts, (0.22, 0.33, 0.36), INK, 2)
    for px_, py_ in ((850, 1062), (905, 1046), (948, 1040), (1010, 1034), (1050, 1032)):
        L.line([(px_, py_), (px_ + 2, py_ - 34)], (0.12, 0.10, 0.10), 2)
        for k_ in range(3):
            yk = py_ - 14 - k_ * 9
            L.poly([(px_ - 18 + k_ * 4, yk + 3), (px_ + 22 - k_ * 4, yk + 1), (px_ + 4, yk - 9)], (0.12, 0.22, 0.18))
    ST.head = L.done() + (960,)
    # mist bands (kasumi)
    bands = []
    for (y, x0, x1, h_, col) in ((1006, -160, 600, 26, (0.98, 0.88, 0.78)), (1072, 420, 1240, 22, (0.97, 0.84, 0.76)),
                                 (478, -200, 330, 24, (0.93, 0.89, 0.82)), (512, 820, 1300, 20, (0.92, 0.88, 0.82))):
        L = Layer(y - 20, y + 20)
        L.poly([(x0 + h_ / 2, y - h_ / 2), (x1 - h_ / 2, y - h_ / 2), (x1 - h_ / 2, y + h_ / 2), (x0 + h_ / 2, y + h_ / 2)], col)
        L.ellipse(x0 + h_ / 2, y, h_ / 2, h_ / 2, col)
        L.ellipse(x1 - h_ / 2, y, h_ / 2, h_ / 2, col)
        rgb, a = L.done()
        a = a * 0.92
        bands.append((rgb * 0.92, a, y - 20))
    ST.bands = bands


def build_sea(rng):
    """Far sea from the horizon down: flat prussian with rows of small wave marks (tileable, 240 px)."""
    y0 = HORIZON
    hh = H - y0
    P = 240
    img = np.zeros((hh, P * 5, 3), np.float32)
    yy = np.arange(hh, dtype=np.float32)[:, None]
    depth = np.clip(yy / 500, 0, 1)
    base = PRUSSIAN[None, None] * (1 - depth[..., None]) * 0.9 + DEEP[None, None] * depth[..., None] + \
        np.array((0.20, 0.25, 0.30))[None, None] * np.exp(-yy / 14)[..., None]
    img[:] = base
    L = Image.new("L", (P * 2, hh * 2), 0)
    d = ImageDraw.Draw(L)
    r = np.random.default_rng(5)
    ys = []
    y = 6.0
    while y < hh:
        ys.append(y)
        y += 5 + y * 0.075
    for yv in ys:
        s = 1 + yv * 0.02
        n = max(2, int(round(P / (22 * s))))
        for k in range(n):
            if r.random() < 0.40 / s:
                continue
            x = (k + r.uniform(-0.3, 0.3)) * P / n
            w_ = 9 * s
            for sh in (-P, 0, P):
                xx = x + sh
                d.arc([(xx - w_) * 2, (yv - w_ * 0.5) * 2, (xx + w_) * 2, (yv + w_ * 0.5) * 2], 200, 340, fill=255,
                      width=max(2, int(1.4 * s)))
    m = (np.asarray(L, np.float32) / 255).reshape(hh, 2, P, 2).mean(axis=(1, 3))
    tile = np.tile(m, (1, W // P + 1))[:, :W]
    ST.sea_marks = tile.astype(np.float32)
    ST.sea_base = base[:, :1].repeat(W, axis=1).astype(np.float32)
    ST.sea_P = P


def build_rock(rng):
    L = Layer(1240, H)
    top = [(0, 1300), (40, 1288), (110, 1296), (160, 1326), (205, 1336), (330, 1336), (372, 1344), (420, 1392),
           (452, 1460), (478, 1560), (520, 1700), (560, 1840), (600, H), (0, H)]
    L.poly(top, (0.27, 0.24, 0.20), INK, 3.5)
    # lit top face
    L.poly([(30, 1294), (110, 1300), (160, 1330), (205, 1340), (330, 1340), (366, 1350), (300, 1372), (160, 1368), (60, 1344), (8, 1320)],
           (0.46, 0.40, 0.29))
    # rock faces and cracks
    for pts in ([(372, 1346), (392, 1440), (410, 1560), (450, 1700), (480, 1840)], [(250, 1372), (268, 1470), (250, 1580), (276, 1720)],
                [(120, 1366), (110, 1460), (140, 1560), (118, 1700), (150, 1840)], [(300, 1372), (330, 1420)], [(60, 1500), (90, 1560)]):
        L.line(pts, INK, 2.2)
    L.poly([(392, 1440), (452, 1460), (478, 1560), (410, 1560)], (0.21, 0.19, 0.17))
    L.poly([(410, 1560), (478, 1560), (520, 1700), (450, 1700)], (0.19, 0.17, 0.16))
    for _ in range(70):
        x = rng.uniform(10, 360)
        y = rng.uniform(1335, 1372) if rng.random() < 0.5 else rng.uniform(1380, 1900)
        if y > 1380 and x > 360 + (y - 1380) * 0.25:
            continue
        r = rng.uniform(3, 7)
        L.ellipse(x, y, r * 1.6, r, (0.30, 0.42, 0.26))
    # small rock at the bottom right
    L.poly([(890, H), (918, 1800), (970, 1770), (1040, 1776), (1080, 1790), (1080, H)], (0.25, 0.22, 0.19), INK, 3)
    L.poly([(925, 1806), (970, 1780), (1040, 1784), (1000, 1800)], (0.40, 0.35, 0.27))
    ST.rock = L.done() + (1240,)


def build_post():
    L = Layer(1000, H)
    x = X_POST
    L.poly([(x - 9, 1040), (x + 9, 1036), (x + 11, H), (x - 11, H)], (0.42, 0.30, 0.20), INK, 2.5)
    L.poly([(x - 12, 1040), (x + 12, 1034), (x + 9, 1026), (x - 9, 1030)], (0.30, 0.21, 0.15), INK, 2)
    for k in range(6):                                  # one mark per second of the inhale
        y = level(0.5 - 0.5 * math.cos(math.pi * k / 5))
        L.line([(x - 9, y), (x + 15, y - 1)], INK, 2.4)
    L.line([(x - 4, 1060), (x - 2, 1900)], (0.55, 0.42, 0.28), 1.5)
    ST.post = L.done() + (1000,)


def build_pine():
    L = Layer(250, 560)
    br = [(1100, 360), (1010, 376), (940, 372), (880, 392), (820, 400), (760, 420)]
    L.line(br, (0.30, 0.21, 0.15), 15)
    L.line(br, INK, 2)
    L.line([(940, 372), (900, 330), (850, 318)], (0.30, 0.21, 0.15), 8)
    L.line([(880, 392), (850, 440), (800, 458)], (0.30, 0.21, 0.15), 7)
    for (cx, cy, rx, ry) in ((1040, 330, 70, 30), (960, 330, 58, 26), (860, 300, 62, 24), (790, 405, 56, 22),
                             (815, 450, 50, 20), (900, 445, 60, 22), (1050, 410, 60, 24), (720, 425, 42, 18)):
        L.ellipse(cx, cy, rx, ry, (0.16, 0.28, 0.21), INK, 2.5)
        for k in range(int(rx / 6)):
            xx = cx - rx * 0.8 + k * 12
            L.line([(xx, cy + ry * 0.3), (xx + 7, cy - ry * 0.55)], (0.09, 0.16, 0.12), 1.4)
    ST.pine = L.done() + (250,)


def text_mask(s, path, size, cx, y, anchor="ms", track=0):
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(path, size * 2)
    if track:
        ws = [f.getlength(ch) for ch in s]
        x = cx * 2 - (sum(ws) + track * 2 * (len(s) - 1)) / 2
        for ch, wd in zip(s, ws):
            d.text((x, y * 2), ch, font=f, fill=255, anchor="ls")
            x += wd + track * 2
    else:
        d.text((cx * 2, y * 2), s, font=f, fill=255, anchor=anchor)
    return (np.asarray(im, np.float32) / 255).reshape(H, 2, W, 2).mean(axis=(1, 3))


def dilate(m, r):
    return np.clip(blur(m, r * 0.55) * 3.0, 0, 1)


def build_text():
    # title cartouche (top)
    L = Layer(100, 330)
    L.poly([(150, 116), (930, 116), (930, 290), (150, 290)], PAPER, INK, 4)
    L.poly([(164, 130), (916, 130), (916, 276), (164, 276)], PAPER, INK, 1.6)
    L.poly([(842, 238), (900, 238), (900, 296), (842, 296)], VERM, INK, 1.5)       # seal
    ST.cart = L.done() + (100,)
    ST.hook = text_mask("RESPIRA CON LA OLA", SERIF, 52, 540, 200, track=3)
    ST.sub = text_mask("respiración coherente 5 · 5", SERIF5, 34, 520, 256)
    ST.seal = text_mask("AV", SERIF, 28, 871, 277)
    ST.sig = text_mask("— Alquimia Visual", SERIF5, 30, 540, 340)
    ST.sig_halo = dilate(ST.sig, 4)
    # phase words and counter digits
    ST.words = {}
    for w_ in ("INHALA", "EXHALA"):
        m = text_mask(w_, SERIF, 128, 540, 752, track=6)
        ST.words[w_] = (m, dilate(m, 7), blur(m, 22))
    ST.digits = {}
    for d_ in range(1, 6):
        m = text_mask(str(d_), SERIF, 112, 540, 912)
        ST.digits[d_] = m
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt((xx - 540) ** 2 + (yy - 872) ** 2)
    ST.disc = np.clip(74 - rr + 0.5, 0, 1)
    ST.ring = np.clip(np.minimum(rr - 66, 74 - rr) + 0.5, 0, 1) * (rr > 60) + np.clip(np.minimum(rr - 79, 82 - rr) + 0.5, 0, 1)


def init():
    rng = np.random.default_rng(2002)
    build_sky(rng)
    build_far(rng)
    build_sea(rng)
    build_rock(rng)
    build_post()
    build_pine()
    build_text()
    ST.spray = rng.uniform(0, 1, (70, 5))
    ST.flecks = rng.uniform(0, 1, (40, 4))


# ------------------------------------------------------------------ dynamic pieces
def crest_y(x, t, b):
    """Top of the swell. Zero offset at the tide post, so the post reads the true level."""
    ph = TAU * t / 10.0
    und = lambda xx: (16 + 18 * b) * np.sin(TAU * xx / 520 + ph) + 9 * np.sin(TAU * xx / 230 - 2 * ph + 1.0)
    lean = -70 * b * np.exp(-((x - 640) / 260) ** 2)
    lean_p = -70 * b * math.exp(-((X_POST - 640) / 260) ** 2)
    return level(b) + und(x) - und(np.array([X_POST]))[0] + lean - lean_p


def draw_wave(img, t, b, vel):
    x = np.arange(W, dtype=np.float32)
    yc = crest_y(x, t, b)
    top = int(max(yc.min() - 70, HORIZON))
    yy = np.arange(top, H, dtype=np.float32)[:, None]
    d = yy - yc[None, :]                                      # depth under the crest (px)
    # foam fringe: scalloped lobes riding on the crest, bigger at full lungs
    lobe_w = 46.0
    ph = TAU * t / 10.0 * 2
    lob = np.abs(np.sin(math.pi * (x + 30 * math.sin(ph)) / lobe_w))[None, :] ** 0.55
    fh = (6 + 26 * b) * lob + 3
    body = np.clip(d + 0.5, 0, 1)
    fringe = np.clip(d + fh + 0.5, 0, 1)
    # colour of the swell body: translucent aqua under the crest, deep prussian below
    k = np.clip(d / 260, 0, 1)[..., None]
    col = AQUA * (1 - k) + DEEP * k
    col = col * (0.9 + 0.25 * b)
    # flow lines parallel to the crest
    lines = np.zeros_like(d)
    for j, dd in enumerate((26, 54, 88, 128, 176, 236, 310, 400, 505, 625)):
        off = dd * (0.75 + 0.25 * b) + 6 * np.sin(TAU * x / (300 + 40 * j) + j + ph * 0.5)[None, :]
        brk = (np.sin(TAU * x / (140 + 23 * j) + j * 1.7 - ph * 0.25)[None, :] > -0.55)
        lines = np.maximum(lines, np.clip(1.6 - np.abs(d - off), 0, 1) * brk)
    col = col * (1 - lines[..., None] * 0.75) + lines[..., None] * INK * 0.75
    # white foam lace in the body while the water draws back
    lace = np.clip(1.2 - np.abs(d - 18 - 10 * np.sin(TAU * x / 90 + ph)[None, :]), 0, 1) * max(0.0, -vel) * 3.0
    col = col * (1 - lace[..., None]) + FOAM * lace[..., None]
    # foam band right at the crest and the fringe above it
    fb = np.clip((8 + 10 * b) - d + 0.5, 0, 1) * body
    foam_a = np.maximum(fringe - body, 0) + fb
    edge = np.clip(1.8 - np.abs(d + fh), 0, 1)                 # key-block outline of the fringe
    reg = img[top:]
    a = np.maximum(body, fringe)
    out = reg * (1 - a[..., None]) + (col * body[..., None] * (1 - fb[..., None]) + FOAM * foam_a[..., None])
    out = out * (1 - edge[..., None] * 0.9) + INK * edge[..., None] * 0.9
    img[top:] = out
    return yc


def draw_spray(img, t, b, vel, yc):
    L = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(L)
    n = 0
    for k, (u, v, w_, p_, s_) in enumerate(ST.spray):
        life = 1.6
        tt = ((t / life + p_) % 1.0)
        x0 = 420 + u * 640
        amp = max(b, 0.3) * (0.4 + 0.6 * v)
        if amp < 0.12:
            continue
        y0 = float(np.interp(x0, np.arange(W), yc)) - 6
        x = x0 + (w_ - 0.3) * 90 * tt
        y = y0 - (160 * amp) * tt + 230 * tt * tt
        r = 2 + 4 * s_ * (1 - tt)
        if y < y0 + 4:
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
            n += 1
    m = np.asarray(L, np.float32) / 255
    m = blur(m, 0.6)
    img[:] = img * (1 - m[..., None]) + FOAM * m[..., None]


def draw_figure(img, t, b, dx):
    """Traveller in a straw hat sitting on the rock, facing the sea, breathing."""
    L = Layer(1080, 1360)
    lift = 6 * b
    ox = dx
    # crossed legs + hips
    L.poly([(170 + ox, 1338), (176 + ox, 1312), (212 + ox, 1296), (300 + ox, 1298), (330 + ox, 1318), (336 + ox, 1340)],
           (0.11, 0.13, 0.22), INK, 2)
    # torso (kimono), widens a little on the inhale
    sw = 2.5 * b
    L.poly([(214 + ox - sw, 1302), (290 + ox + sw, 1302), (284 + ox + sw, 1226 - lift), (262 + ox, 1206 - lift), (232 + ox, 1206 - lift),
            (214 + ox - sw, 1232 - lift)], (0.12, 0.15, 0.27), INK, 2)
    # collar line and sleeve with hands resting in the lap
    L.line([(258 + ox, 1208 - lift), (270 + ox, 1240 - lift * 0.6), (284 + ox, 1262 - lift * 0.4)], (0.62, 0.55, 0.45), 2)
    L.poly([(270 + ox, 1236 - lift * 0.7), (300 + ox, 1270 - lift * 0.3), (306 + ox, 1300), (262 + ox, 1300), (252 + ox, 1262)],
           (0.09, 0.11, 0.20), INK, 2)
    L.ellipse(300 + ox, 1294, 9, 7, (0.20, 0.17, 0.16), INK, 1.5)
    # head + hat
    hy = 1186 - lift
    L.ellipse(250 + ox, hy, 19, 21, (0.12, 0.12, 0.17), INK, 2)
    L.poly([(186 + ox, hy - 6), (312 + ox, hy - 10), (250 + ox, hy - 52)], (0.48, 0.38, 0.22), INK, 2.5)
    L.line([(212 + ox, hy - 14), (250 + ox, hy - 46), (290 + ox, hy - 17)], (0.36, 0.28, 0.16), 1.3)
    rgb, a = L.done()
    over(img, rgb, a, 1080)


def draw_gulls(img, t):
    L = Image.new("L", (W * 2, 700 * 2), 0)
    d = ImageDraw.Draw(L)
    for (off, y0, s, fl) in ((0.0, 430, 1.0, 3.0), (0.55, 395, 0.7, 3.5)):
        u = (t / LOOP + off) % 1.0
        x = -80 + 1240 * u
        y = y0 + 14 * math.sin(TAU * 2 * u + off * 5)
        f = math.sin(TAU * fl * t)
        wy = 9 * s * f
        pts = [(x - 20 * s, y - 4 * s + wy), (x - 9 * s, y - 6 * s - wy * 0.3), (x, y), (x + 9 * s, y - 6 * s - wy * 0.3),
               (x + 20 * s, y - 4 * s + wy)]
        d.line([(p[0] * 2, p[1] * 2) for p in pts], fill=255, width=int(5 * s), joint="curve")
    m = (np.asarray(L, np.float32) / 255).reshape(700, 2, W, 2).mean(axis=(1, 3))
    img[:700] = img[:700] * (1 - m[..., None] * 0.85) + INK * m[..., None] * 0.85


def render_frame(i):
    t = t_of(i)
    b = breath(t)
    vel = breath_vel(t)
    c = math.sin(TAU * t / LOOP)
    img = ST.sky.copy()
    # light: horizon warms and the sun glows with the full breath
    img += ST.warm[..., None] * (ROSE - 0.6) [None, None] * 0.0
    img = img * (1 - ST.warm[..., None] * 0.35 * b) + (PEACH * 1.02)[None, None] * ST.warm[..., None] * 0.35 * b
    img += ST.sunglow[..., None] * np.array((0.35, 0.16, 0.06), np.float32) * (0.35 + 0.65 * b)
    # sun disk
    yy, xx = np.ogrid[900:1120, 100:380]
    sd = np.clip(84 - np.sqrt((xx - 238.0 - 1.5 * c) ** 2 + (yy - 1004.0) ** 2) + 0.5, 0, 1)
    img[900:1120, 100:380] = img[900:1120, 100:380] * (1 - sd[..., None]) + (VERM * (0.95 + 0.1 * b))[None, None] * sd[..., None]
    # mist bands drift slowly in front of the sky
    for k, (rgb, a, y0) in enumerate(ST.bands[2:]):
        over(img, rgb, a, y0, dx=(18 if k == 0 else -14) * math.sin(TAU * t / LOOP + k))
    draw_gulls(img, t)
    rgb, a, y0 = ST.far
    over(img, rgb, a, y0, dx=3.0 * c)
    for k, (rgb, a, y0) in enumerate(ST.bands[:2]):
        over(img, rgb, a, y0, dx=(26 if k == 0 else -22) * math.sin(TAU * t / LOOP + 0.6 * k) + 5 * c)
    # far sea with travelling wave marks
    rgb, a, y0 = ST.head
    sea = ST.sea_base * (0.92 + 0.12 * b)
    marks = shift_x(ST.sea_marks, ST.sea_P * t / LOOP * 2 + 6 * c, wrap=True)
    sea = sea * (1 - marks[..., None] * 0.8) + np.array((0.80, 0.86, 0.86), np.float32) * marks[..., None] * 0.8
    img[HORIZON:] = sea
    over(img, rgb, a, y0, dx=6.0 * c)
    # the swell (marks the breath)
    yc = draw_wave(img, t, b, vel)
    # tide post, submerged below the waterline
    prgb, pa, py0 = ST.post
    pre = img.copy()
    over(img, prgb, pa, py0, dx=10.0 * c)
    ycp = crest_y(np.array([X_POST + 10.0 * c]), t, b)[0]
    sub = (np.arange(H)[:, None] > ycp + 1).astype(np.float32)
    img[:] = img * (1 - sub[..., None] * 0.55) + pre * sub[..., None] * 0.55
    draw_spray(img, t, b, vel, yc)
    # foreground rock, traveller, pine
    rgb, a, y0 = ST.rock
    over(img, rgb, a, y0, dx=14.0 * c)
    draw_figure(img, t, b, 14.0 * c)
    rgb, a, y0 = ST.pine
    over(img, rgb, a, y0, dx=-16.0 * c + 4 * math.sin(TAU * 3 * t / LOOP))
    # paper + print texture
    img *= ST.paper[..., None]
    # ---- text
    rgb, a, y0 = ST.cart
    over(img, rgb, a, y0)
    for m, cc in ((ST.hook, INK), (ST.sub, INK * 1.3), (ST.seal, PAPER)):
        img[:] = img * (1 - m[..., None]) + cc * m[..., None]
    img[:] = img * (1 - ST.sig_halo[..., None] * 0.55) + INK * ST.sig_halo[..., None] * 0.55
    img[:] = img * (1 - ST.sig[..., None]) + PAPER * ST.sig[..., None]
    k, word, cnt = phase(t)
    m, halo, soft = ST.words[word]
    img[:] = img * (1 - soft[..., None] * 0.35)
    img[:] = img * (1 - halo[..., None]) + INK * halo[..., None]
    lit = PAPER * (0.96 + 0.06 * b) + np.array((0.02, -0.01, -0.04), np.float32) * b
    img[:] = img * (1 - m[..., None]) + lit * m[..., None]
    img[:] = img * (1 - ST.disc[..., None]) + PAPER * ST.disc[..., None]
    img[:] = img * (1 - ST.ring[..., None]) + INK * ST.ring[..., None]
    dm = ST.digits[cnt]
    img[:] = img * (1 - dm[..., None]) + VERM * dm[..., None]
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


def main():
    init()
    if sys.argv[1] == "--still":
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, f"still_{i:03d}.png"))
        return
    out, frames_dir = sys.argv[1], sys.argv[2]
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "18", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:eq(n,0)+eq(n,150)+eq(n,300)+eq(n,450)+eq(n,599)",
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 75, 149, 150, 225, 299, 300, 449, 450, 598, 599):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 100 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
