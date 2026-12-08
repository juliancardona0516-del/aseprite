#!/usr/bin/env python3
"""Alquimia Visual #06 - Watercolor Brush.
A mountain river painted in watercolor: the current runs toward us, coloured leaves float down,
a painted figure stands in the water. Twice per loop a paper-coloured fog erases the river and
brush strokes paint it again, different (version A -> B -> A).
Frame i uses cyclic time a = (i mod 359)*12/359, so frame 359 renders exactly the state of frame 0.
usage: render_water.py out.mp4 frames_dir   |   render_water.py --still i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")

W, H, FPS, LOOP, NF = 1080, 1920, 30, 12.0, 360
YH, F = 950.0, 1000.0          # horizon of the water plane, focal factor: y = YH + F/Z
Y_SRC = 1030                   # where the river comes out between the hills
WR = 0.62                      # river half-width in world units -> hw(y) = WR*(y - YH)
FLOW = 0.4                     # water speed (Z units/s): 4.8 per loop = 2 texture periods
PZ = 2.4
FIG_Y = 1540.0                 # figure waterline
FIG_X = 560.0 + 120.0 * math.sin((FIG_Y - 1030) / 260.0 + 0.3) - 95.0

# brush/fog timeline (s): fog rolls in, then 8 strokes repaint the river
FOG1, PAINT_B = (2.3, 4.0), 4.1
FOG2, PAINT_A = (8.3, 10.0), 10.1
N_STROKES, STROKE_GAP, STROKE_DUR = 8, 0.16, 0.22


def a_time(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def cyc(a):  # 0: golden morning (loop seam), 1: lilac evening (mid-loop)
    return 0.5 - 0.5 * math.cos(2 * math.pi * a / LOOP)


def cam(a):
    return math.sin(2 * math.pi * a / LOOP)


def wind(a):
    return 0.5 + 0.3 * math.sin(2 * math.pi * 2 * a / LOOP + 0.4) + 0.2 * math.sin(2 * math.pi * 5 * a / LOOP + 1.1)


def stroke_times(t0):
    return [(t0 + k * STROKE_GAP, t0 + k * STROKE_GAP + STROKE_DUR) for k in range(N_STROKES)]


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def lerp(a, b, m):
    return a + (b - a) * m


def blur(a, sigma):
    """Gaussian blur (FFT) with edge padding, so masks that touch the frame get no false edges."""
    a = np.asarray(a, np.float32)
    f = 1
    if sigma > 24:
        f = 4
    elif sigma > 8:
        f = 2
    h, w = a.shape
    small = a[: h - h % f, : w - w % f].reshape(h // f, f, w // f, f).mean(axis=(1, 3)) if f > 1 else a
    s = sigma / f
    pad = int(3 * s) + 2
    p = np.pad(small, pad, mode="edge")
    ky = np.fft.fftfreq(p.shape[0])[:, None]
    kx = np.fft.rfftfreq(p.shape[1])[None, :]
    G = np.exp(-2 * (math.pi ** 2) * (s ** 2) * (kx ** 2 + ky ** 2))
    r = np.fft.irfft2(np.fft.rfft2(p) * G, s=p.shape)[pad:-pad, pad:-pad].astype(np.float32)
    if f > 1:
        r = np.array(Image.fromarray(r, "F").resize((w - w % f, h - h % f), Image.BILINEAR))
        out = np.empty((h, w), np.float32)
        out[: r.shape[0], : r.shape[1]] = r
        out[r.shape[0]:, :] = out[r.shape[0] - 1:r.shape[0], :]
        out[:, r.shape[1]:] = out[:, r.shape[1] - 1:r.shape[1]]
        return out
    return r


def pnoise(ny, nx, sy, sx, rng):
    """Periodic gaussian noise with correlation lengths sy, sx (texels); std 1."""
    X = np.fft.rfft2(rng.normal(size=(ny, nx)))
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.rfftfreq(nx)[None, :]
    X *= np.exp(-2 * (math.pi ** 2) * ((fy * sy) ** 2 + (fx * sx) ** 2))
    r = np.fft.irfft2(X, s=(ny, nx))
    return (r / r.std()).astype(np.float32)


def wash(mask, gran, edge=0.9, sig=2.2, inner=None, base=0.8):
    """Watercolour density from a soft mask: pigment pools at the edges, settles in the paper grain."""
    m = np.clip(mask, 0, 1).astype(np.float32)
    e = np.clip(m - blur(m, sig), 0, 1)
    d = m * base
    if inner is not None:
        d = d * (0.75 + 0.25 * inner)
    d = d + edge * e * 2.2
    return np.clip(d * (0.88 + 0.24 * gran), 0, 1)


def pigment(img, d, color):
    """Subtractive glaze: transparent layer of density d and transmittance colour."""
    img *= 1 - d[..., None] * (1 - np.asarray(color, np.float32))


def factor(d, color):
    return (1 - d[..., None] * (1 - np.asarray(color, np.float32))).astype(np.float32)


def shift_x(arr, dx):
    i = math.floor(dx)
    f = dx - i
    w = arr.shape[1]
    idx = np.clip(np.arange(w) - i, 0, w - 1)
    idx2 = np.clip(np.arange(w) - i - 1, 0, w - 1)
    return arr[:, idx] * (1 - f) + arr[:, idx2] * f


def shift_rows(arr, dxr):
    """Shift each row by its own (fractional) dx."""
    n, w = arr.shape[0], arr.shape[1]
    i = np.floor(dxr).astype(np.int64)
    f = (dxr - i).astype(np.float32)
    base = np.arange(w)[None, :]
    i1 = np.clip(base - i[:, None], 0, w - 1)
    i2 = np.clip(base - i[:, None] - 1, 0, w - 1)
    rows = np.arange(n)[:, None]
    if arr.ndim == 3:
        return arr[rows, i1] * (1 - f)[:, None, None] + arr[rows, i2] * f[:, None, None]
    return arr[rows, i1] * (1 - f)[:, None] + arr[rows, i2] * f[:, None]


def xc0(y):  # meandering centre line: comes out of the hills, bends right, then back left toward us
    return 560.0 + 120.0 * np.sin((y - Y_SRC) / 260.0 + 0.3)


def dx_rows(a, y):
    return cam(a) * (6.0 + 26.0 * np.clip((y - Y_SRC) / 890.0, 0, 1))


def down2(img):
    a = np.asarray(img, np.float32) / 255.0
    h, w = a.shape
    return a[: h - h % 2, : w - w % 2].reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))


class State:
    pass


ST = State()


# ------------------------------------------------------------------ static painting
def build(rng):
    s = ST
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    s.yy, s.xx = yy, xx
    g1 = blur(rng.normal(size=(H, W)).astype(np.float32), 0.8)
    g2 = blur(rng.normal(size=(H, W)).astype(np.float32), 3.0)
    gran = g1 / g1.std() * 0.6 + g2 / g2.std() * 0.4
    s.gran = gran.astype(np.float32)
    low = blur(rng.normal(size=(H, W)).astype(np.float32), 40)
    s.low = (low / low.std()).astype(np.float32)
    mid = blur(rng.normal(size=(H, W)).astype(np.float32), 12)
    s.mid = (mid / mid.std()).astype(np.float32)

    # sky density maps (coloured per frame)
    s.sky_top = (0.13 * sm((820 - yy) / 820) * (0.85 + 0.15 * s.low)).astype(np.float32)
    gx, gy = 800.0, 880.0
    dg = np.sqrt(((xx - gx) / 1.3) ** 2 + (yy - gy) ** 2)
    s.sky_glow = (0.42 * np.exp(-(dg / 330) ** 2) * sm((1070 - yy) / 90) * (0.9 + 0.1 * s.mid)).astype(np.float32)
    s.sky_band = (0.16 * np.exp(-((yy - 900) / 120) ** 2) * (0.8 + 0.3 * s.low)).astype(np.float32)

    # far mountains (granulating ultramarine-violet)
    x1 = np.arange(W, dtype=np.float32)
    ridge = 905 - 70 * np.exp(-((x1 - 300) / 150) ** 2) - 95 * np.exp(-((x1 - 690) / 120) ** 2) \
        - 40 * np.exp(-((x1 - 960) / 140) ** 2) + 6 * np.sin(x1 / 23) + 3 * np.sin(x1 / 7.3)
    m = sm((yy - ridge[None, :] + 4 * s.mid) / 3.0) * (yy < 1060)
    fade = np.clip(1 - (yy - ridge[None, :]) / 220, 0.35, 1)
    s.far_d = wash(m * fade, s.gran, edge=0.7, inner=s.low, base=0.42)
    # mid hills with pines, the river comes out between them
    hill = 1000 - 55 * np.exp(-((x1 - 120) / 260) ** 2) - 35 * np.exp(-((x1 - 1000) / 220) ** 2) \
        + 30 * np.exp(-((x1 - 560) / 90) ** 2) + 4 * np.sin(x1 / 17)
    mh = sm((yy - hill[None, :] + 3 * s.mid) / 2.5) * sm((1095 - yy) / 40)
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    for _ in range(140):
        x = rng.uniform(0, W)
        if abs(x - 560) < 70:
            continue
        hb = hill[int(x)] + rng.uniform(4, 40)
        ht = rng.uniform(26, 60)
        wd = ht * rng.uniform(0.22, 0.3)
        d.polygon([(x * 2, (hb - ht) * 2), ((x + wd) * 2, hb * 2), ((x - wd) * 2, hb * 2)], fill=255)
    pines = blur(down2(im), 1.0) * sm((1095 - yy) / 30)
    s.hill_f = factor(wash(mh, s.gran, edge=0.8, inner=s.low, base=0.5), (0.50, 0.66, 0.58)) * \
        factor(wash(pines, s.gran, edge=0.6, base=0.55), (0.28, 0.45, 0.40))

    # banks (meadow, shore pines, shadows) for y >= 1000; masked by the river per frame
    rows = slice(1000, H)
    by, bx = yy[rows], xx[rows]
    meadow = sm((by - 990) / 130)
    md = wash(meadow * (0.62 + 0.25 * s.low[rows]), s.gran[rows], edge=0.0, inner=s.mid[rows], base=0.70)
    ochre = np.clip(0.5 + 0.5 * s.low[rows], 0, 1) * meadow
    im = Image.new("L", (W * 2, (H - 1000) * 2), 0)
    d = ImageDraw.Draw(im)
    for side in (-1, 1):
        for _ in range(90):
            y = rng.uniform(1040, 1560)
            hw = WR * (y - YH)
            x = xc0(y) + side * (hw + rng.uniform(15, 220) * (y - YH) / 300)
            ht = rng.uniform(50, 110) * (y - YH) / 250
            wd = ht * 0.24
            yb = y - 1000
            d.polygon([(x * 2, (yb - ht) * 2), ((x + wd) * 2, yb * 2), ((x - wd) * 2, yb * 2)], fill=255)
    pine2 = blur(down2(im), 1.2)
    autumn = []
    for ci in range(3):
        aim = Image.new("L", (W * 2, (H - 1000) * 2), 0)
        da = ImageDraw.Draw(aim)
        for _ in range(16):
            side = rng.choice([-1, 1])
            y = rng.uniform(1060, 1520)
            hw = WR * (y - YH)
            x = xc0(y) + side * (hw + rng.uniform(10, 160) * (y - YH) / 300)
            r_ = rng.uniform(16, 34) * (y - YH) / 300
            yb = y - 1000
            for _k in range(4):
                ox_, oy_ = rng.uniform(-0.6, 0.6) * r_, rng.uniform(-0.9, 0.1) * r_
                da.ellipse([(x + ox_ - r_) * 2, (yb + oy_ - 1.6 * r_) * 2, (x + ox_ + r_) * 2, (yb + oy_) * 2], fill=255)
        autumn.append(blur(down2(aim), 2.0))
    shade = np.clip(1 - np.abs(bx - xc0(by)) / (WR * (by - YH) + 120), 0, 1) ** 2
    bank_f = factor(md, (0.66, 0.78, 0.48)) * factor(np.clip(ochre * 0.35, 0, 1), (0.92, 0.78, 0.45)) * factor(wash(pine2, s.gran[rows], edge=0.7, base=0.7), (0.25, 0.42, 0.33))
    for am, col in zip(autumn, ((0.85, 0.42, 0.22), (0.92, 0.62, 0.22), (0.80, 0.30, 0.25))):
        bank_f = lerp(bank_f, 1.0, (am * 0.8)[..., None])  # paper reserved for the autumn crowns
        bank_f *= factor(wash(am, s.gran[rows], edge=0.8, sig=2.5, inner=s.mid[rows], base=0.62), col)
    bank_f *= factor(np.clip(0.45 * shade * meadow + 0.15 * sm((by - 1500) / 300), 0, 1), (0.42, 0.55, 0.45))
    s.bank_f = bank_f.astype(np.float32)

    # flow textures for two rivers: horizontal dashes (long across, short along the flow)
    s.tex = {}
    for ver, seed in (("A", 11), ("B", 29)):
        r = np.random.default_rng(seed)
        s.tex[ver] = (pnoise(1024, 512, 3.0, 40.0, r), pnoise(1024, 512, 3.0, 26.0, r),
                      pnoise(1024, 512, 12.0, 40.0, r))
    # river extras per version: rocks with foam, sandbar for B, drawn at cam=0
    s.extra = {}
    for ver, rocks, seed in (("A", [(0.32, 3.4, 0.08), (-0.15, 4.5, 0.06), (0.26, 1.35, 0.10), (0.05, 7.0, 0.05)], 3),
                             ("B", [(0.40, 2.0, 0.10), (-0.40, 3.6, 0.08), (0.06, 1.22, 0.08), (-0.2, 6.0, 0.05)], 8)):
        r = np.random.default_rng(seed)
        rim = Image.new("L", (W * 2, H * 2), 0)
        fim = Image.new("L", (W * 2, H * 2), 0)
        dr, df = ImageDraw.Draw(rim), ImageDraw.Draw(fim)
        for X, Z, sz in rocks:
            y = YH + F / Z
            x = xc0(y) + X * (y - YH)
            rad = sz * (y - YH)
            pts = []
            for k in range(14):
                an = 2 * math.pi * k / 14
                rr = rad * r.uniform(0.75, 1.1)
                pts.append(((x + rr * math.cos(an)) * 2, (y + 0.55 * rr * math.sin(an) - 0.2 * rad) * 2))
            dr.polygon(pts, fill=255)
            for k in range(5):  # foam arcs around the rock, downstream side
                rr = rad * (1.15 + 0.25 * k)
                df.arc([(x - rr) * 2, (y - 0.4 * rr) * 2, (x + rr) * 2, (y + 0.6 * rr) * 2], 10 + 8 * k, 170 - 8 * k,
                       fill=255, width=max(2, int(rad * 0.12)))
        rk = blur(down2(rim), 1.0)
        fm = blur(down2(fim), 1.4)
        under = np.clip(rk - np.roll(rk, -int(3), axis=0), 0, 1)
        f_r = factor(wash(rk, s.gran, edge=0.9, inner=s.mid, base=0.62), (0.58, 0.52, 0.50)) * \
            factor(np.clip(under * 0.8, 0, 1), (0.35, 0.33, 0.45))
        if ver == "B":  # ochre sandbar on the left
            sb = sm((0.5 - np.sqrt(((xx - 300) / 150) ** 2 + ((yy - 1640) / 40) ** 2)) * 3 + 0.2 * s.mid)
            f_r = f_r * factor(wash(sb, s.gran, edge=0.8, base=0.45), (0.85, 0.70, 0.40))
            rk = np.maximum(rk, sb)
        s.extra[ver] = (f_r.astype(np.float32), fm.astype(np.float32), rk.astype(np.float32))
    # bristle noise for brush strokes and fog billows
    s.bristle = pnoise(H, W, 1.5, 60.0, np.random.default_rng(71))
    s.fogn = pnoise(H, W, 70.0, 110.0, np.random.default_rng(72))
    # mist (periodic in x: 360 and 540 px tiles)
    s.mist1 = pnoise(256, 360, 14.0, 40.0, np.random.default_rng(73))
    s.mist2 = pnoise(256, 540, 18.0, 60.0, np.random.default_rng(74))
    # clouds: soft wet-in-wet blobs
    s.clouds = []
    for k in range(6):
        cx, cy = rng.uniform(60, 1020), rng.uniform(820, 930)
        s.clouds.append((cx, cy, rng.uniform(120, 220), rng.uniform(18, 34), rng.uniform(0, 2 * math.pi)))
    # foreground rocks (corners)
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    for cx, cy, rx, ry in ((70, 1860, 230, 120), (980, 1880, 210, 110), (220, 1930, 200, 90)):
        pts = []
        for k in range(18):
            an = 2 * math.pi * k / 18
            rr = rng.uniform(0.85, 1.08)
            pts.append(((cx + rx * rr * math.cos(an)) * 2, (cy + ry * rr * math.sin(an)) * 2))
        d.polygon(pts, fill=255)
    fr = blur(down2(im), 1.5)
    top_lit = np.clip(fr - np.roll(fr, 6, axis=0), 0, 1)
    s.fg_f = (factor(wash(fr, s.gran, edge=1.0, inner=s.mid, base=0.72), (0.45, 0.40, 0.42)) *
              factor(np.clip(fr * 0.35 - top_lit * 0.3, 0, 1), (0.30, 0.30, 0.48))).astype(np.float32)
    s.fg_mask = fr
    s.reeds = [(rng.uniform(0, 300) if k < 18 else rng.uniform(820, 1080), rng.uniform(1760, 1850),
                rng.uniform(140, 300), rng.uniform(-0.35, 0.1) if k < 18 else rng.uniform(-0.1, 0.35),
                rng.uniform(0, 2 * math.pi)) for k in range(30)]
    # branch over the river (top right) with leaves
    s.branch_leaves = [(rng.uniform(0.15, 1.0), rng.uniform(-30, 30), rng.integers(0, 4), rng.uniform(0, 2 * math.pi))
                       for _ in range(26)]
    # floating leaves on the river: (X, phase, colour, size, spin, spin speed)
    s.leaves = [(rng.uniform(-0.48, 0.48), (k + rng.uniform(0, 0.7)) / 11, k % 4, rng.uniform(0.8, 1.2),
                 rng.uniform(0, 2 * math.pi), rng.choice([-1, 1]) * rng.integers(1, 3)) for k in range(11)]
    s.air = [(rng.uniform(650, 1050), (k + rng.uniform(0, 0.6)) / 5, k % 4, rng.uniform(0, 2 * math.pi)) for k in range(5)]
    # texts
    s.hook = text_mask(["EL AGUA ENSEÑA"], "cormorant-garamond-latin-700-normal.woff", 70, [196], tracking=9)
    s.phrase = text_mask(["Nadie se baña", "dos veces en", "el mismo río."], "cormorant-garamond-latin-700-normal.woff",
                         118, [372, 500, 628])
    s.sig = text_mask(["— Heráclito"], "cormorant-garamond-latin-600-italic.woff", 64, [752])
    ink = np.clip(s.phrase + s.sig, 0, 1)
    s.ink_d = wash(ink, s.gran, edge=0.35, sig=1.2, base=0.93)
    s.hook_d = wash(s.hook, s.gran, edge=0.4, sig=1.2, base=0.85)
    vx = (xx - W / 2) / (W / 2)
    vy = (yy - H / 2) / (H / 2)
    s.vig = np.clip(vx ** 2 * 0.6 + vy ** 2 * 0.5 - 0.25, 0, 1).astype(np.float32)


def text_mask(lines, fname, size, ys, tracking=0):
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    f2 = ImageFont.truetype(os.path.join(FONTS, fname), size * 2)
    for s_, cy in zip(lines, ys):
        if tracking:
            widths = [f2.getlength(ch) for ch in s_]
            x = W - (sum(widths) + tracking * 2 * (len(s_) - 1)) / 2
            for ch, wd in zip(s_, widths):
                d.text((x, cy * 2), ch, font=f2, fill=255, anchor="lm")
                x += wd + tracking * 2
        else:
            d.text((W, cy * 2), s_, font=f2, fill=255, anchor="mm")
    return down2(im)


def init():
    build(np.random.default_rng(6))


# ------------------------------------------------------------------ dynamic pieces
LEAF_COL = [np.array(c, np.float32) for c in ((0.80, 0.24, 0.14), (0.93, 0.52, 0.14), (0.86, 0.68, 0.22),
                                               (0.60, 0.70, 0.22))]


def leaf_poly(cx, cy, L, ang, squash=1.0, flip=1.0):
    out = []
    n = 10
    for k in range(n + 1):  # upper edge
        s_ = k / n
        out.append((s_ - 0.5, 0.36 * math.sin(math.pi * s_) ** 0.8))
    for k in range(n, -1, -1):
        s_ = k / n
        out.append((s_ - 0.5, -0.30 * math.sin(math.pi * s_) ** 0.8))
    ca, sa = math.cos(ang), math.sin(ang)
    res = []
    for px, py in out:
        px *= L
        py *= L * flip
        rx, ry = px * ca - py * sa, px * sa + py * ca
        res.append((cx + rx, cy + ry * squash))
    stem = (cx + (-0.62 * L) * ca, cy + (-0.62 * L) * sa * squash)
    return res, stem


def paint_leaves(img, items, region=None):
    """items: (cx, cy, L, ang, squash, flip, colour idx, alpha). Painted wet: darker rims."""
    if not items:
        return
    xs = [it[0] for it in items]
    ys = [it[1] for it in items]
    Lm = max(it[2] for it in items)
    x0 = int(max(0, min(xs) - Lm - 8))
    x1 = int(min(W, max(xs) + Lm + 8))
    y0 = int(max(0, min(ys) - Lm - 8))
    y1 = int(min(H, max(ys) + Lm + 8))
    if x1 <= x0 or y1 <= y0:
        return
    ph, pw = y1 - y0, x1 - x0
    masks = {}
    for cx, cy, L, ang, sq, fl, ci, al in items:
        im = masks.setdefault(ci, Image.new("L", (pw * 2, ph * 2), 0))
        d = ImageDraw.Draw(im)
        poly, stem = leaf_poly((cx - x0) * 2, (cy - y0) * 2, L * 2, ang, sq, fl)
        d.polygon(poly, fill=int(255 * al))
        d.line([poly[0], stem], fill=int(255 * al), width=max(2, int(L * 0.1)))
    gr = ST.gran[y0:y1, x0:x1]
    total = np.zeros((ph, pw), np.float32)
    for ci, im in masks.items():
        m = down2(im)[:ph, :pw]
        total = np.maximum(total, m)
        dd = wash(m, gr, edge=0.8, sig=1.3, base=0.78)
        sub = img[y0:y1, x0:x1]
        # reserve the paper under the leaf first (painters leave leaves white), then glaze the colour
        sub[:] = sub * (1 - m[..., None] * 0.85) + ST.paper[y0:y1, x0:x1] * m[..., None] * 0.85
        pigment(sub, dd, LEAF_COL[ci])
    return


def figure_patch(a):
    """Painted figure standing in the river, looking down at the water passing. Returns patch info."""
    t = a
    br = 1.3 * math.sin(2 * math.pi * 3 * t / LOOP)
    sw = 1.0 * math.sin(2 * math.pi * 1 * t / LOOP + 0.5)
    hand = 2.0 * math.sin(2 * math.pi * 2 * t / LOOP)
    hem = 2.5 * math.sin(2 * math.pi * 6 * t / LOOP)
    PW, PH, SC = 220, 420, 2
    ox, oy = FIG_X - 120, FIG_Y - 360  # patch origin in screen
    fx = FIG_X + dx_rows(a, np.array([FIG_Y]))[0]
    ox = fx - 120

    def P(x, y):  # figure coords (x left negative, y up from the waterline) -> patch px (2x)
        return ((x + 120 + sw * y / 330) * SC, (360 - y) * SC)

    im = Image.new("L", (PW * SC, PH * SC), 0)
    d = ImageDraw.Draw(im)
    body = [(31 + hem * 0.4, 72), (28, 140), (26, 205), (28 + br * 0.2, 250), (22, 280 + br), (8, 292 + br),
            (-6, 290 + br), (-16, 277 + br), (-22, 240), (-23, 190), (-20, 158), (-26, 110), (-31 + hem * 0.4, 72)]
    d.polygon([P(*p) for p in body], fill=255)
    # two legs below the coat, knee-deep in the current (the water pushes them a touch downstream)
    d.polygon([P(5, 80), P(19, 80), P(18 + hem * 0.3, -45), P(5 + hem * 0.3, -45)], fill=255)
    d.polygon([P(-19, 80), P(-5, 80), P(-6 + hem * 0.3, -45), P(-19 + hem * 0.3, -45)], fill=255)
    hx, hy = -9, 316 + br
    rr = 20
    cx, cy = P(hx, hy)
    d.ellipse([cx - rr * SC, cy - rr * SC, cx + rr * SC, cy + rr * SC], fill=255)
    bx, by = P(12, 326 + br)
    d.ellipse([bx - 9 * SC, by - 9 * SC, bx + 9 * SC, by + 9 * SC], fill=255)  # hair knot
    d.polygon([P(-26, 318 + br), P(-31, 309 + br), P(-24, 305 + br)], fill=255)  # nose, face turned down
    arm = [(-14, 270 + br), (-36, 205 + br * 0.5), (-70, 166 + hand), (-92, 158 + hand)]
    d.line([P(*p) for p in arm], fill=255, width=15 * SC // 1, joint="curve")
    ex, ey = P(-92, 158 + hand)
    d.ellipse([ex - 7 * SC, ey - 6 * SC, ex + 9 * SC, ey + 5 * SC], fill=255)
    m = down2(im)
    return m, int(round(ox)), int(round(oy)), ox - round(ox)


# ------------------------------------------------------------------ frame
def palette(a):
    c = cyc(a)
    P = {}
    P["paper"] = lerp(np.array([0.985, 0.955, 0.90]), np.array([0.955, 0.945, 0.975]), c)
    P["sky_top"] = lerp(np.array([0.92, 0.80, 0.55]), np.array([0.70, 0.66, 0.92]), c)
    P["glow"] = lerp(np.array([1.0, 0.72, 0.38]), np.array([0.95, 0.52, 0.66]), c)
    P["band"] = lerp(np.array([0.95, 0.70, 0.55]), np.array([0.70, 0.60, 0.85]), c)
    P["far"] = lerp(np.array([0.62, 0.60, 0.86]), np.array([0.55, 0.52, 0.82]), c)
    P["ink"] = lerp(np.array([0.30, 0.17, 0.10]), np.array([0.17, 0.15, 0.32]), c)
    P["hook"] = lerp(np.array([0.72, 0.30, 0.12]), np.array([0.48, 0.24, 0.55]), c)
    P["grade"] = lerp(np.array([1.0, 0.975, 0.92]), np.array([0.95, 0.94, 1.0]), c)
    return {k: v.astype(np.float32) for k, v in P.items()}


WATER = {"A": dict(base=(0.30, 0.62, 0.66), dark=(0.30, 0.36, 0.72), deep=(0.22, 0.40, 0.55)),
         "B": dict(base=(0.24, 0.44, 0.56), dark=(0.34, 0.24, 0.55), deep=(0.16, 0.34, 0.40))}


def timeline(a):
    """Which river is shown, and the per-pixel visibility rules for it."""
    if a < FOG1[1]:
        return "A", ("fog", FOG1) if a >= FOG1[0] else ("full", None)
    if a < FOG2[0]:
        return "B", ("paint", PAINT_B)
    if a < FOG2[1]:
        return "B", ("fog", FOG2)
    return "A", ("paint", PAINT_A)


def render_frame(i):
    s = ST
    a = a_time(i)
    c = cyc(a)
    cm = cam(a)
    P = palette(a)
    yy, xx = s.yy, s.xx
    paper = np.broadcast_to(P["paper"], (H, W, 3)) * (1 + 0.025 * s.gran[..., None] * 0.5)
    s.paper = paper.astype(np.float32)
    img = s.paper.copy()
    # sky glazes
    pigment(img, s.sky_top, P["sky_top"])
    pigment(img, s.sky_glow * (0.85 + 0.15 * math.cos(2 * math.pi * a / LOOP)), P["glow"])
    # clouds: wet-in-wet blobs drifting gently (whole cycles)
    sub = np.zeros((240, W), np.float32)
    for k, (cx, cy, rx, ry, ph) in enumerate(s.clouds):
        x = cx + 28 * math.sin(2 * math.pi * a / LOOP + ph) + 1.5 * cm
        sub += np.exp(-(((xx[760:1000] - x) / rx) ** 2 + ((yy[760:1000] - cy) / ry) ** 2))
    cloud = np.clip(sub * (0.75 + 0.35 * s.mid[760:1000]) - 0.15, 0, 1)
    sub_img = img[760:1000]
    pigment(sub_img, wash(cloud, s.gran[760:1000], edge=0.6, sig=3, base=0.22), P["band"])
    # far mountains and hills (parallax)
    far_d = shift_x(s.far_d, 3 * cm)
    pigment(img, far_d, P["far"])
    # mist 1 drifting across the far range (period 360 per loop)
    y0, y1 = 870, 1060
    off = 360 * a / LOOP
    cols = (np.arange(W) - off) % 360
    i0 = np.floor(cols).astype(int)
    f = (cols - i0)[None, :]
    rowsm = ((np.arange(y0, y1) - y0) * 256 // (y1 - y0))[:, None]
    m1 = s.mist1[rowsm, i0] * (1 - f) + s.mist1[rowsm, (i0 + 1) % 360] * f
    dens = np.clip(0.45 + 0.35 * m1, 0, 1) * np.exp(-((yy[y0:y1] - 975) / 50) ** 2)
    img[y0:y1] = lerp(img[y0:y1], s.paper[y0:y1], (dens * 0.8)[..., None])
    img *= shift_x(s.hill_f, 6 * cm)
    # mist 2 low over the hills (period 540)
    y0, y1 = 980, 1110
    off = 540 * a / LOOP
    cols = (np.arange(W) - off) % 540
    i0 = np.floor(cols).astype(int)
    f = (cols - i0)[None, :]
    rowsm = ((np.arange(y0, y1) - y0) * 256 // (y1 - y0))[:, None]
    m2 = s.mist2[rowsm, i0] * (1 - f) + s.mist2[rowsm, (i0 + 1) % 540] * f
    dens = np.clip(0.4 + 0.4 * m2, 0, 1) * np.exp(-((yy[y0:y1] - 1040) / 38) ** 2)
    img[y0:y1] = lerp(img[y0:y1], s.paper[y0:y1], (dens * 0.75)[..., None])

    # ---- river geometry for this frame (camera sway grows toward us)
    R0 = 1000
    ry = yy[R0:]
    rx = xx[R0:]
    dxr = dx_rows(a, np.arange(R0, H, dtype=np.float32))
    xcen = xc0(ry) + dxr[:, None]
    depth = np.maximum(ry - YH, 1.0)
    hw = WR * depth + 3 * np.sin(ry / 23.0) + 4 * s.mid[R0:]
    u = (rx - xcen) / hw
    river = sm((hw - np.abs(rx - xcen)) / 2.5) * sm((ry - Y_SRC + 6) / 6)
    # banks around the river
    bank = shift_rows(s.bank_f, dxr)
    img[R0:] *= lerp(np.ones_like(bank), bank, (1 - river)[..., None])

    ver, (mode, win) = timeline(a)
    vis, edge_boost, bloom, veil = river_visibility(a, ver, mode, win, u, ry)
    # ---- water
    WC = WATER[ver]
    Z = F / depth
    X = (rx - xcen) / depth
    tz = ((Z + FLOW * a) / PZ * 1024.0) % 1024.0
    tx = np.clip((X + 0.8) / 1.6 * 511.0, 0, 510.99)
    t1, t2, t3 = s.tex[ver]

    def samp(T):
        iz = np.floor(tz).astype(np.int64)
        ix = np.floor(tx).astype(np.int64)
        fz, fx_ = tz - iz, tx - ix
        iz2 = (iz + 1) % 1024
        return (T[iz, ix] * (1 - fz) * (1 - fx_) + T[iz2, ix] * fz * (1 - fx_) + T[iz, ix + 1] * (1 - fz) * fx_
                + T[iz2, ix + 1] * fz * fx_)

    tpp = F / depth ** 2 * 1024 / PZ  # texels per pixel along the flow
    detail = 1 - np.clip((tpp - 1.2) / 2.5, 0, 1)
    n_dark = lerp(samp(t3), samp(t1), detail)
    n_lite = lerp(samp(t3), samp(t2), detail)
    near = np.clip((ry - Y_SRC) / 890, 0, 1)
    base_d = (0.42 + 0.18 * near + 0.08 * s.low[R0:]) * (1 + 0.15 * s.gran[R0:])
    refl = np.exp(-(ry - Y_SRC) / 170.0)  # the far water mirrors the sky
    dark_d = sm((n_dark - 0.8) / 0.6) * (0.25 + 0.35 * detail)
    lite = sm((-n_lite - 0.75) / 0.5) * (0.35 + 0.55 * detail)
    wd = np.clip(base_d * (1 - 0.9 * lite) * (1 - 0.6 * refl), 0, 1)
    wd = wd * river * vis * (1 + bloom)
    water = s.paper[R0:].copy()
    pigment(water, wd, WC["base"])
    pigment(water, np.clip(refl * 0.35 * river * vis, 0, 1), P["glow"])
    pigment(water, np.clip(dark_d * river * vis * (1 + bloom), 0, 1), WC["dark"])
    pigment(water, np.clip(0.30 * near ** 2 * river * vis, 0, 1), WC["deep"])
    # bank reflections: dark soft smear along both edges
    edge_ref = np.clip(1 - (hw - np.abs(rx - xcen)) / (22 + 0.08 * depth), 0, 1) * river
    pigment(water, np.clip(edge_ref * 0.35 * vis * (1 - lite), 0, 1), (0.35, 0.50, 0.42))
    # rocks + foam (version-specific, painted in with the river)
    ex_f, foam, rk = s.extra[ver]
    exf = shift_rows(ex_f[R0:], dxr)
    fm = shift_rows(foam[R0:], dxr)
    water = lerp(water, s.paper[R0:], (np.clip(fm * 0.9, 0, 1) * vis * river)[..., None])
    water *= lerp(np.ones_like(exf), exf, (vis * river)[..., None])
    # brush front: pigment pooling at the wet edge while the stroke is moving
    pigment(water, np.clip(edge_boost * river, 0, 1), WC["dark"])
    img[R0:] = lerp(img[R0:], water, river[..., None])
    # fog front: a faint grey-blue breath at its edge, and a veil over banks and figure
    # ---- leaves on the water (drawn before / after the figure by depth)
    fig_m, fox, foy, ffx = figure_patch(a)
    leaves_far, leaves_near = [], []
    for X0, ph, ci, szf, spin0, spd in s.leaves:
        p = (ph + a / LOOP) % 1.0
        Zl = 0.95 + 4.8 * (1 - p)
        y = YH + F / Zl
        if y < Y_SRC + 4:
            continue
        dpt = y - YH
        x = xc0(y) + dx_rows(a, np.array([y]))[0] + X0 * dpt
        L = 0.075 * dpt * szf
        al = min(1.0, p / 0.12) * min(1.0, (1 - p) / 0.04)
        ang = spin0 + spd * 2 * math.pi * a / LOOP
        # leaves travel with the paint: under the fog, revealed by the strokes
        jy = int(min(H - 1, max(R0, y)))
        jx = int(min(W - 1, max(0, x)))
        al *= float(vis[jy - R0, jx])
        if al <= 0.02:
            continue
        item = (x, y, L, ang, 0.45, 1.0, ci, al)
        (leaves_near if y > FIG_Y else leaves_far).append(item)
    paint_leaves(img, leaves_far)
    # ---- figure, reflection, wake
    fh, fw = fig_m.shape
    yA, yB = foy, foy + fh
    xA, xB = fox, fox + fw
    m = shift_x(fig_m, ffx)
    wl = FIG_Y - foy  # waterline row in the patch
    above = m.copy()
    above[int(wl):] *= np.linspace(0.55, 0.0, fh - int(wl))[:, None] ** 0.6  # legs fade into the water
    rimm = np.clip(m - np.roll(m, -3, axis=1), 0, 1)  # lit edge on the right (light from behind-right)
    fd = wash(above, s.gran[yA:yB, xA:xB], edge=0.9, sig=2.0, inner=s.mid[yA:yB, xA:xB], base=0.97)
    fd = np.clip(fd - rimm * 0.55, 0, 1) * (1 - 0.35 * veil_at(veil, yA, yB, xA, xB, R0))
    fcol = lerp(np.array([0.24, 0.21, 0.38]), np.array([0.21, 0.18, 0.36]), c)
    pigment(img[yA:yB, xA:xB], fd, fcol)
    pigment(img[yA:yB, xA:xB], fd * 0.55, fcol)
    # reflection: mirrored, broken by the light dashes of the current
    rh = int(min(fh - int(wl), int(wl)))
    refl_m = m[int(wl) - rh:int(wl)][::-1]
    ry0 = int(FIG_Y)
    ry1 = min(H, ry0 + int(rh * 0.6))
    rr = np.array(Image.fromarray(refl_m).resize((fw, ry1 - ry0), Image.BILINEAR))
    li = lite[ry0 - R0:ry1 - R0, xA:xB]
    rvis = vis[ry0 - R0:ry1 - R0, xA:xB]
    rd = np.clip(rr * 0.42 * (1 - 0.85 * li) * np.linspace(1, 0.2, ry1 - ry0)[:, None], 0, 1) * rvis
    pigment(img[ry0:ry1, xA:xB], rd, (0.32, 0.30, 0.50))
    # wake: pale V lines downstream of the legs, flickering in whole cycles
    wk = Image.new("L", (fw * 2, 120 * 2), 0)
    dw = ImageDraw.Draw(wk)
    cxp = (FIG_X + dx_rows(a, np.array([FIG_Y]))[0] - xA) * 2
    for k in range(3):
        ph_ = (2 * math.pi * 24 * a / LOOP + k * 2.1)
        sp = 40 + 26 * k + 4 * math.sin(ph_)
        dy = 14 + 22 * k
        dw.line([(cxp - 34, 8), (cxp - 34 - sp * 2, dy * 2)], fill=200 - 50 * k, width=5)
        dw.line([(cxp + 34, 8), (cxp + 34 + sp * 2, dy * 2)], fill=200 - 50 * k, width=5)
    wkm = blur(down2(wk), 1.2) * vis[int(FIG_Y) - R0:int(FIG_Y) - R0 + 120, xA:xB]
    seg = img[int(FIG_Y) - 6:int(FIG_Y) + 114, xA:xB]
    seg[:] = lerp(seg, s.paper[int(FIG_Y) - 6:int(FIG_Y) + 114, xA:xB], (wkm * 0.75)[..., None])
    paint_leaves(img, leaves_near)
    # fog veil on what the fog passes over (banks, figure) + soft grey edge
    if veil is not None:
        vv = veil[..., None]
        img[R0:] = lerp(img[R0:], s.paper[R0:], vv * 0.55)

    # ---- branch (top right) and falling leaves, foreground
    wnd = wind(a)
    bx0, by0 = 1130 + 30 * cm, 935
    ang = math.radians(196 + 3.5 * math.sin(2 * math.pi * 2 * a / LOOP) + 2 * wnd)
    bl = 430
    bx1, by1 = bx0 + bl * math.cos(ang), by0 - bl * math.sin(ang) * -1
    bim = Image.new("L", (W * 2, 320 * 2), 0)
    db = ImageDraw.Draw(bim)
    oyb = 760
    pts = []
    for k in range(12):
        s_ = k / 11
        x = bx0 + (bx1 - bx0) * s_
        y = by0 + (by1 - by0) * s_ + 30 * s_ ** 2
        pts.append(((x) * 2, (y - oyb) * 2))
    for k in range(11):
        wdt = int((14 - 10 * k / 11) * 2)
        db.line([pts[k], pts[k + 1]], fill=255, width=max(2, wdt))
    bm = blur(down2(bim), 1.0)
    pigment(img[oyb:oyb + 320], wash(bm, s.gran[oyb:oyb + 320], edge=0.7, base=0.75), (0.40, 0.30, 0.28))
    items = []
    for fs, off, ci, ph in s.branch_leaves:
        x = bx0 + (bx1 - bx0) * fs
        y = by0 + (by1 - by0) * fs + 30 * fs ** 2 + off * 0.6
        a2 = ph + 0.25 * math.sin(2 * math.pi * 3 * a / LOOP + ph) * wnd
        items.append((x + 22 * math.cos(a2), y + 22 * math.sin(a2), 46, a2, 1.0, 1.0, int(ci), 0.95))
    paint_leaves(img, items)
    air = []
    for x0, ph, ci, sp in s.air:
        p = (ph + a / LOOP) % 1.0
        y = 930 + p * 1050
        x = x0 - 380 * p + 40 * math.sin(2 * math.pi * (2 * p) + sp) + 20 * cm
        al = min(1.0, p / 0.06) * min(1.0, (1 - p) / 0.08)
        fl = math.cos(2 * math.pi * 3 * p + sp)
        air.append((x, y, 38, sp + 2 * math.pi * 2 * p, 1.0, fl if abs(fl) > 0.15 else 0.15, ci, al))
    paint_leaves(img, air)
    img *= shift_x(s.fg_f, 45 * cm)
    rim = Image.new("L", (W * 2, 400 * 2), 0)
    dr = ImageDraw.Draw(rim)
    for x0, yb, ln, lean, ph in s.reeds:
        x0 = x0 + 45 * cm
        sw = lean + 0.10 * math.sin(2 * math.pi * 2 * a / LOOP + ph) * (0.6 + 0.6 * wnd)
        pts = []
        for k in range(8):
            q = k / 7
            pts.append(((x0 + math.sin(sw * q) * ln * q * 1.0) * 2, (yb - 1520 - ln * q * math.cos(sw * q)) * 2))
        for k in range(7):
            dr.line([pts[k], pts[k + 1]], fill=255, width=max(2, int(8 - k)))
    rm_ = blur(down2(rim), 0.9)
    pigment(img[1520:], wash(rm_, s.gran[1520:], edge=0.6, base=0.7), (0.42, 0.55, 0.30))

    # ---- text: ink glazes on the paper sky, coloured by the light
    pigment(img, s.ink_d, P["ink"])
    pigment(img, s.hook_d, P["hook"])
    # grade + vignette (light colour of the moment)
    img *= P["grade"]
    img *= 1 - 0.18 * s.vig[..., None] * (1 - np.array([0.0, 0.08, 0.2], np.float32) * (1 - c))
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def veil_at(veil, yA, yB, xA, xB, R0):
    if veil is None:
        return 0.0
    out = np.zeros((yB - yA, xB - xA), np.float32)
    lo = max(yA, R0)
    out[lo - yA:] = veil[lo - R0:yB - R0, xA:xB]
    return out


def river_visibility(a, ver, mode, win, u, ry):
    """vis: how much of the current river is painted; edge_boost: pigment pooling at a moving stroke;
    bloom: extra wetness right after a stroke; veil: fog over the non-river parts (or None)."""
    s = ST
    R0 = 1000
    v = (ry - Y_SRC) / (H - Y_SRC)
    if mode == "full":
        return np.ones_like(u), 0.0, 0.0, None
    if mode == "fog":
        q = (a - win[0]) / (win[1] - win[0])
        q = q * q * (3 - 2 * q)
        front = -0.35 + 1.75 * q
        drift = int(40 * (a - win[0]))
        fn = np.roll(s.fogn[R0:], drift, axis=1)
        fog = sm((front - v + 0.16 * fn) / 0.10)
        veil = fog * 0.6 * sm((1 - np.abs(u) * 0.35))
        edge = np.exp(-((front - v + 0.16 * fn) / 0.09) ** 2) * 0.16 * (0.6 + 0.4 * fn)
        return np.clip(1 - fog, 0, 1), edge, 0.0, veil
    # painting: strokes reveal the new river band by band, top (far) to bottom (near)
    R = np.zeros_like(u)
    eb = np.zeros_like(u)
    bl = np.zeros_like(u)
    bn = s.bristle[R0:]
    times = stroke_times(win)
    done_all = a >= times[-1][1] + 0.35
    if done_all:
        return np.ones_like(u), 0.0, 0.0, None
    for k, (ta, tb) in enumerate(times):
        if a < ta:
            continue
        p = min(1.0, (a - ta) / (tb - ta))
        p = 1 - (1 - p) ** 2
        vk = (k + 0.5) / N_STROKES
        band = sm((0.11 - np.abs(v - vk) + 0.02 * bn) / 0.02)
        dirn = 1 if k % 2 == 0 else -1
        frontu = -1.3 + 2.6 * p
        m = band * sm((frontu - dirn * u + 0.07 * bn) / 0.08)
        R = np.maximum(R, m)
        if p < 1:
            eb = np.maximum(eb, band * np.exp(-((frontu - dirn * u) / 0.06) ** 2) * 0.35)
        else:
            bl = np.maximum(bl, band * 0.30 * math.exp(-(a - tb) / 0.12))
    # the fog still hangs where nothing is painted yet
    left = 1 - (a - win) / (times[-1][1] + 0.35 - win)
    veil = (1 - R) * 0.6 * sm(1 - np.abs(u) * 0.35) * max(0.0, left)
    return R, eb, bl, veil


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
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)", "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 60, 90, 130, 180, 270, 315, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
