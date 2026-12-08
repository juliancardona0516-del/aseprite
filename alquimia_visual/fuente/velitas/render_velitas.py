#!/usr/bin/env python3
"""Alquimia Visual - Especial Noche de Velitas (Firefly Pointillism).
A village street on the night of the little candles: a row of coloured paper lanterns on the sidewalk,
houses with lit windows, a church at the end, mountains and a starry sky full of rising lights.
A child (silhouette) lights a paper balloon-lantern with a match and lets it go; it dissolves into
fireflies that spiral up into the sky. At the end fireflies come down and rebuild the lantern in the
child's hands, so the loop closes.
The world is painted as glowing dots (fixed jittered dot canvas, dot size = light); flames, fireflies
and the child are drawn crisp on top.
Frame i uses cyclic time a = (i mod 449)*15/449, so frame 449 renders exactly the state of frame 0.
usage: render_velitas.py out.mp4 frames_dir   |   render_velitas.py --still i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")

W, H, FPS, LOOP, NF = 1080, 1920, 30, 15.0, 450
TAU = 2 * math.pi
YH, XVP, FOC, HC = 1240.0, 480.0, 1100.0, 1.5      # horizon, vanishing x, focal (px), camera height (m)
SP = 8                                              # dot canvas spacing
PAR_SKY, PAR_MTN, PAR_HOUSE, PAR_CHILD = 1.5, 3.5, 6.0, 24.0
HR0, HR1 = 700, 1620                                # rows of the houses layer
MR0, MR1 = 760, 1264                                # rows of the mountains layer
GR0 = 1240                                          # first ground row
AMB = np.array((0.22, 0.26, 0.46), np.float32)      # night ambient on lit surfaces
WIN_COL = np.array((1.0, 0.56, 0.22), np.float32)


def a_time(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def cam(a):
    return math.sin(TAU * a / LOOP)


def ground_dx(y, c):
    return c * (PAR_HOUSE + (PAR_CHILD - PAR_HOUSE) * np.clip((np.asarray(y, np.float64) - YH) / 655.0, 0, None))


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ssf(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lerp(a, b, m):
    return a + (b - a) * m


def wv(a, k, ph):
    return math.sin(TAU * k * a / LOOP + ph)


def blur(a, sigma):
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
    X = np.fft.rfft2(rng.normal(size=(ny, nx)))
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.rfftfreq(nx)[None, :]
    X *= np.exp(-2 * (math.pi ** 2) * ((fy * sy) ** 2 + (fx * sx) ** 2))
    r = np.fft.irfft2(X, s=(ny, nx))
    return (r / r.std()).astype(np.float32)


def shift_x(arr, dx):
    i = math.floor(dx)
    f = dx - i
    w = arr.shape[1]
    idx = np.clip(np.arange(w) - i, 0, w - 1)
    idx2 = np.clip(np.arange(w) - i - 1, 0, w - 1)
    return arr[:, idx] * (1 - f) + arr[:, idx2] * f


def shift_rows(arr, dxr):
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


def down2(img):
    a = np.asarray(img, np.float32) / 255.0
    h, w = a.shape
    return a[: h - h % 2, : w - w % 2].reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))


def up_bilinear(a, h, w):
    return np.array(Image.fromarray(np.ascontiguousarray(a, np.float32), "F").resize((w, h), Image.BILINEAR))


def proj(X, Z, Y=0.0):
    return XVP + FOC * X / Z, YH + FOC * (HC - Y) / Z


def key(t, keys):
    if t <= keys[0][0]:
        return np.array(keys[0][1], np.float64)
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            m = ssf((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            return np.array(v0, np.float64) + (np.array(v1, np.float64) - np.array(v0, np.float64)) * m
    return np.array(keys[-1][1], np.float64)


class State:
    pass


ST = State()

# ------------------------------------------------------------------ colours
PAPER = [np.array(c, np.float32) for c in ((1.0, 0.16, 0.10), (1.0, 0.72, 0.12), (0.30, 0.90, 0.22),
                                           (0.22, 0.42, 1.0), (1.0, 0.30, 0.58), (1.0, 0.42, 0.08),
                                           (0.62, 0.28, 1.0))]
FL_OUT = np.array((1.0, 0.42, 0.09), np.float32) * 1.7
FL_CORE = np.array((1.0, 0.93, 0.72), np.float32) * 2.3
FL_BLUE = np.array((0.30, 0.42, 1.0), np.float32) * 0.9
WARM = np.array((1.0, 0.60, 0.26), np.float32)
FIRE = np.array((1.0, 0.80, 0.38), np.float32)
CHILD_COL = np.array((0.016, 0.020, 0.042), np.float32)


def flicker(a, ph, ks=(23, 41, 67, 97)):
    return (1 + 0.10 * wv(a, ks[0], ph[0]) + 0.06 * wv(a, ks[1], ph[1]) + 0.035 * wv(a, ks[2], ph[2])
            + 0.02 * wv(a, ks[3], ph[3]))


# ------------------------------------------------------------------ static world
def build_sky(rng):
    y = np.arange(H, dtype=np.float32)[:, None]
    stops = [(0, (0.008, 0.012, 0.045)), (450, (0.012, 0.020, 0.070)), (850, (0.025, 0.040, 0.125)),
             (1080, (0.060, 0.055, 0.140)), (1250, (0.150, 0.085, 0.110))]
    ys = np.array([s[0] for s in stops], np.float32)
    sky = np.zeros((H, W, 3), np.float32)
    for ch in range(3):
        sky[..., ch] = np.interp(y[:, 0], ys, [s[1][ch] for s in stops])[:, None]
    n = pnoise(H // 8, W // 8, 10, 14, rng)
    n = up_bilinear(n, H, W)
    sky *= (1 + 0.16 * n)[..., None]
    # faint milky band
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    band = np.exp(-(((yy - 0.55 * xx - 520) / 170) ** 2)) * (0.6 + 0.4 * np.clip(n, -1, 2))
    sky += band[..., None] * np.array((0.020, 0.022, 0.040), np.float32)
    ST.sky = sky
    # town glow (breathes during the loop)
    gy, gx = np.mgrid[600:1300, 0:W].astype(np.float32)
    ST.town = (np.exp(-((gx - XVP - 30) / 430) ** 2 - ((gy - 1200) / 230) ** 2)).astype(np.float32)


def build_mountains(rng):
    x = np.arange(W, dtype=np.float32)
    def ridge(base, amp, seeds):
        r = np.full(W, base, np.float32)
        for k, (A, ph) in enumerate(seeds):
            r += A * amp * np.sin(TAU * (k + 1) * x / (W * 1.6) + ph)
        return r
    far = ridge(890, 1.0, [(38, 0.3), (22, 1.9), (12, 4.0), (6, 2.2), (3, 0.7)])
    far -= 85 * np.exp(-((x - 300) / 170) ** 2) + 60 * np.exp(-((x - 860) / 140) ** 2)              # a taller peak behind the church tower side
    near = ridge(985, 1.0, [(26, 2.6), (16, 0.4), (8, 5.1), (4, 3.3)])
    y = np.arange(MR0, MR1, dtype=np.float32)[:, None]
    af = np.clip(y - far[None, :] + 0.5, 0, 1)
    an = np.clip(y - near[None, :] + 0.5, 0, 1)
    haze_f = np.clip((y - far[None, :]) / 200, 0, 1)
    cf = np.array((0.040, 0.048, 0.105), np.float32)[None, None] + haze_f[..., None] * np.array((0.05, 0.03, 0.03), np.float32)
    cn = np.array((0.020, 0.024, 0.055), np.float32)[None, None] + np.clip((y - near[None, :]) / 160, 0, 1)[..., None] * np.array((0.05, 0.028, 0.02), np.float32)
    rim = np.exp(-np.clip(y - far[None, :], 0, None) / 3.0) * af * (1 - an)
    ST.mt_a = np.maximum(af, an).astype(np.float32)
    ST.mt_c = (cf * (af * (1 - an))[..., None] + cn * an[..., None] + rim[..., None] * np.array((0.05, 0.06, 0.12), np.float32)).astype(np.float32)


def build_ground(rng):
    py = np.arange(GR0, H, dtype=np.float32)[:, None] + 0.5
    px = np.arange(W, dtype=np.float32)[None, :] + 0.5
    Z = FOC * HC / np.maximum(py - YH, 0.4)
    X = (px - XVP) * Z / FOC
    foot = Z * Z / (FOC * HC)                               # metres per pixel (depth)
    detail = np.clip(1 - foot / 0.07, 0, 1)
    hsh = lambda i, j: (np.sin(i * 12.9898 + j * 78.233) * 43758.5453) % 1.0
    # cobblestones in the street
    v = Z / 0.19
    row = np.floor(v)
    u = X / 0.25 + 0.5 * (row % 2)
    col = np.floor(u)
    fu, fv = u - col, v - row
    mort = np.minimum(np.minimum(fu, 1 - fu) * 0.25 / 0.03, np.minimum(fv, 1 - fv) * 0.19 / 0.03)
    stone = 0.070 * (0.75 + 0.5 * hsh(col, row)) * (0.85 + 0.15 * np.clip(mort, 0, 1))
    street = lerp(0.068, np.where(mort < 1, 0.032 + 0.03 * np.clip(mort, 0, 1), stone), detail)
    # sidewalks: concrete slabs
    sv = Z / 0.6
    su = X / 0.6
    joint = np.minimum(np.abs(sv - np.round(sv)), np.abs(su - np.round(su))) * 0.6 / 0.02
    slab = lerp(0.10, np.where(joint < 1, 0.06, 0.105 * (0.9 + 0.2 * hsh(np.floor(su), np.floor(sv)))), detail)
    alb = street.copy()
    side = ((X < -1.25) | (X > 3.4))
    alb = np.where(side, slab, alb)
    curb = ((X >= -1.25) & (X < -1.12)) | ((X > 3.27) & (X <= 3.4))
    alb = np.where(curb, 0.14, alb)
    tint = np.array((1.0, 0.93, 0.86), np.float32)
    g = alb[..., None].astype(np.float32) * tint * 1.35
    # far ground fades to the horizon haze
    g *= (0.55 + 0.45 * np.clip((py - YH) / 60, 0, 1))[..., None]
    ST.ground = g.astype(np.float32)


class C2:
    """2x supersampled drawing canvas for the houses rows."""
    def __init__(self):
        self.rgb = Image.new("RGB", (W * 2, (HR1 - HR0) * 2), 0)
        self.a = Image.new("L", (W * 2, (HR1 - HR0) * 2), 0)
        self.win = [Image.new("L", (W * 2, (HR1 - HR0) * 2), 0) for _ in range(3)]
        self.dr = ImageDraw.Draw(self.rgb)
        self.da = ImageDraw.Draw(self.a)
        self.dw = [ImageDraw.Draw(w) for w in self.win]

    @staticmethod
    def p(pts):
        return [(x * 2, (y - HR0) * 2) for x, y in pts]

    def poly(self, pts, col):
        q = self.p(pts)
        self.dr.polygon(q, fill=tuple(int(np.clip(c, 0, 1) * 255) for c in col))
        self.da.polygon(q, fill=255)

    def window(self, pts, g, level=255):
        self.dw[g].polygon(self.p(pts), fill=level)

    def unwindow(self, pts):
        for d in self.dw:
            d.polygon(self.p(pts), fill=0)


WALLS = [(0.80, 0.58, 0.30), (0.82, 0.80, 0.74), (0.36, 0.52, 0.78), (0.48, 0.68, 0.46), (0.80, 0.42, 0.30),
         (0.84, 0.52, 0.58), (0.86, 0.74, 0.40)]


def side_houses(cv, rng, X, zs, ze, out):
    """Row of colonial facades on the plane X between depths zs..ze; out = +1 toward the street."""
    segs = []
    z = zs
    while z < ze:
        L = rng.uniform(5.0, 8.5)
        segs.append((z, min(z + L, ze), rng.uniform(3.4, 5.4), WALLS[rng.integers(len(WALLS))]))
        z += L
    for z1, z2, hh, wc in reversed(segs):
        wcol = np.array(wc) * 0.34
        bands = [(0, 1.0, 1.7), (1.0, 2.0, 1.35), (2.0, 3.0, 1.05), (3.0, hh, 0.85)]
        for y1_, y2_, k in bands:
            warmk = np.array((1.0, 0.82, 0.62)) * (k - 0.85) / 1.05 + (1 - (k - 0.85) / 1.05)
            cv.poly([proj(X, z1, y1_), proj(X, z2, y1_), proj(X, z2, y2_), proj(X, z1, y2_)], wcol * k * warmk)
        # base skirt (zócalo)
        cv.poly([proj(X, z1, 0), proj(X, z2, 0), proj(X, z2, 0.6), proj(X, z1, 0.6)], wcol * 1.1)
        # eave + tile roof edge
        cv.poly([proj(X, z1, hh), proj(X, z2, hh), proj(X + out * 0.45, z2, hh + 0.32), proj(X + out * 0.45, z1, hh + 0.32)],
                (0.15, 0.06, 0.04))
        cv.poly([proj(X + out * 0.45, z1, hh + 0.32), proj(X + out * 0.45, z2, hh + 0.32), proj(X - out * 0.3, z2, hh + 0.55),
                 proj(X - out * 0.3, z1, hh + 0.55)], (0.24, 0.09, 0.05))
        # openings along the facade
        zz = z1 + rng.uniform(0.5, 1.0)
        while zz < z2 - 1.3:
            kind = rng.random()
            if kind < 0.3:          # door
                dw = 1.15
                q = [proj(X, zz, 0), proj(X, zz + dw, 0), proj(X, zz + dw, 2.4), proj(X, zz, 2.4)]
                if rng.random() < 0.45:
                    cv.poly(q, (0.05, 0.03, 0.02))
                    cv.window(q, rng.integers(3), int(rng.uniform(150, 230)))
                else:
                    cv.poly(q, (0.20, 0.10, 0.05))
                zz += dw + rng.uniform(0.6, 1.4)
            else:                   # window with iron bars
                ww = rng.uniform(0.9, 1.2)
                y0, y1 = 1.0, 2.3
                q = [proj(X, zz, y0), proj(X, zz + ww, y0), proj(X, zz + ww, y1), proj(X, zz, y1)]
                lit = rng.random() < 0.7
                cv.poly(q, (0.04, 0.03, 0.03))
                if lit:
                    cv.window(q, rng.integers(3), int(rng.uniform(170, 255)))
                    for b in range(1, 4):
                        zb = zz + ww * b / 4
                        cv.unwindow([proj(X, zb - 0.025, y0), proj(X, zb + 0.025, y0), proj(X, zb + 0.025, y1),
                                     proj(X, zb - 0.025, y1)])
                # sill
                cv.poly([proj(X, zz - 0.08, y0 - 0.1), proj(X, zz + ww + 0.08, y0 - 0.1), proj(X, zz + ww + 0.08, y0),
                         proj(X, zz - 0.08, y0)], wcol * 1.25)
                if hh > 4.9:
                    q2 = [proj(X, zz, 3.2), proj(X, zz + ww, 3.2), proj(X, zz + ww, 4.2), proj(X, zz, 4.2)]
                    cv.poly(q2, (0.04, 0.03, 0.03))
                    if rng.random() < 0.55:
                        cv.window(q2, rng.integers(3), int(rng.uniform(120, 220)))
                zz += ww + rng.uniform(0.8, 1.8)


def front_rect(cv, X1, X2, Y1, Y2, Z, col):
    cv.poly([proj(X1, Z, Y1), proj(X2, Z, Y1), proj(X2, Z, Y2), proj(X1, Z, Y2)], col)


def build_houses(rng):
    cv = C2()
    ZC = 70.0
    # church at the end of the street
    wall = np.array((0.66, 0.60, 0.52)) * 0.75
    front_rect(cv, -7.5, 3.4, 0, 12, ZC, wall)
    cv.poly([proj(-7.5, ZC, 12), proj(3.4, ZC, 12), proj(-2.05, ZC, 15.8)], wall * 0.95)
    front_rect(cv, 3.4, 7.2, 0, 23, ZC, wall * 1.05)                  # bell tower
    front_rect(cv, 3.2, 7.4, 23, 23.6, ZC, wall * 0.7)
    front_rect(cv, 3.8, 6.8, 23.6, 26.0, ZC, wall * 1.0)
    cv.poly([proj(3.8, ZC, 26), proj(6.8, ZC, 26), proj(5.3, ZC, 29.0)], (0.20, 0.10, 0.07))
    front_rect(cv, 5.22, 5.38, 29, 31, ZC, (0.15, 0.12, 0.1))
    front_rect(cv, 4.7, 5.9, 30.0, 30.16, ZC, (0.15, 0.12, 0.1))
    for (x1, x2, y1, y2, g, lv) in ((4.1, 6.5, 18.5, 21.8, 0, 230), (-3.4, -0.7, 0, 4.6, 1, 255), (-2.5, -1.6, 8.8, 10.4, 2, 150)):
        q = [proj(x1, ZC, y1), proj(x2, ZC, y1), proj(x2, ZC, y2), proj(x1, ZC, y2)]
        cv.poly(q, (0.06, 0.03, 0.02))
        cv.window(q, g, lv)
    # side rows
    side_houses(cv, rng, 4.8, 8.6, 66.0, -1)
    side_houses(cv, rng, -3.2, 5.0, 66.0, +1)
    rgb = np.asarray(cv.rgb, np.float32) / 255.0
    rgb = rgb[: rgb.shape[0] // 2 * 2].reshape(rgb.shape[0] // 2, 2, W, 2, 3).mean(axis=(1, 3))
    al = down2(cv.a)
    ST.h_rgb = (rgb).astype(np.float32)                   # premultiplied (black outside)
    ST.h_a = al.astype(np.float32)
    ST.h_win = [down2(w) for w in cv.win]


def build_lights(rng):
    """Candles and paper lanterns on the sidewalks, plus the plaza."""
    L = []
    zs = 2.65 * 1.19 ** np.arange(18)
    for k, z in enumerate(zs):
        kind = "vela" if k % 3 == 2 else "farol"
        L.append(dict(X=-1.42 + rng.uniform(-0.05, 0.05), Z=float(z), kind=kind, col=PAPER[k % len(PAPER)],
                      ph=rng.uniform(0, TAU, 4), ks=tuple(int(v) for v in rng.integers([19, 37, 61, 89], [29, 47, 79, 113])),
                      sw=rng.uniform(0, TAU, 2)))
    for k, z in enumerate(9.0 * 1.16 ** np.arange(14)):
        if k in (2, 3):
            continue
        kind = "farol" if k % 2 == 0 else "vela"
        L.append(dict(X=3.62 + rng.uniform(-0.05, 0.05), Z=float(z), kind=kind, col=PAPER[(k * 3 + 1) % len(PAPER)],
                      ph=rng.uniform(0, TAU, 4), ks=tuple(int(v) for v in rng.integers([19, 37, 61, 89], [29, 47, 79, 113])),
                      sw=rng.uniform(0, TAU, 2)))
    for z in (7.4, 10.8, 15.5, 22.5, 31.0, 44.0):
        L.append(dict(X=-2.95, Z=z, kind="vela", col=PAPER[0], ph=rng.uniform(0, TAU, 4),
                      ks=tuple(int(v) for v in rng.integers([19, 37, 61, 89], [29, 47, 79, 113])), sw=rng.uniform(0, TAU, 2)))
    for z in (12.5, 19.0, 28.0, 41.0):
        L.append(dict(X=4.55, Z=z, kind="vela", col=PAPER[0], ph=rng.uniform(0, TAU, 4),
                      ks=tuple(int(v) for v in rng.integers([19, 37, 61, 89], [29, 47, 79, 113])), sw=rng.uniform(0, TAU, 2)))
    for (X, Z) in ((0.02, 3.25), (0.26, 2.95), (0.47, 3.45)):
        L.append(dict(X=X, Z=Z, kind="vela", col=PAPER[1], ph=rng.uniform(0, TAU, 4),
                      ks=tuple(int(v) for v in rng.integers([19, 37, 61, 89], [29, 47, 79, 113])), sw=rng.uniform(0, TAU, 2)))
    L.sort(key=lambda d: -d["Z"])                       # far first (painter order)
    ST.lights = L
    ST.plaza = [(float(x), 68.5) for x in np.arange(-7.0, 7.0, 0.7)]
    # festive bulb strings across the street
    strings = []
    for zs_, sag in ((13.5, 0.75), (25.0, 0.6), (40.0, 0.5)):
        Xs = np.arange(-3.1, 4.75, 0.5)
        for j, X in enumerate(Xs):
            u = (X - 0.8) / 3.95
            strings.append((float(X), zs_, 4.7 - sag * (1 - u * u), PAPER[(j * 5 + int(zs_)) % len(PAPER)],
                            rng.uniform(0, TAU)))
    ST.bulbs = strings


def build_stars(rng):
    n = 460
    ST.st_x = rng.uniform(0, W, n)
    ST.st_y = rng.uniform(10, 1150, n) ** 1.0
    b = rng.exponential(0.35, n) + 0.08
    ST.st_b = np.clip(b, 0, 2.2)
    ST.st_k = rng.integers(1, 5, n)
    ST.st_ph = rng.uniform(0, TAU, n)
    tint = rng.random(n)
    ST.st_c = np.where(tint[:, None] < 0.5, np.array((0.80, 0.88, 1.0)), np.where(tint[:, None] < 0.8,
                       np.array((1.0, 0.96, 0.86)), np.array((1.0, 0.85, 0.66)))).astype(np.float32)
    # distant rising lanterns of other people
    m = 34
    ST.sl_x = rng.uniform(30, W - 30, m)
    ST.sl_off = rng.uniform(0, 1, m)
    ST.sl_k = rng.choice([1, 1, 2], m)
    ST.sl_y0 = rng.uniform(1040, 1150, m)
    ST.sl_span = rng.uniform(330, 470, m)
    ST.sl_s = rng.uniform(1.0, 2.0, m)
    ST.sl_ph = rng.uniform(0, TAU, m)
    # ambient fireflies in the street
    q = 18
    ST.ff_x = rng.uniform(60, 1020, q)
    ST.ff_y = rng.uniform(1260, 1780, q)
    ST.ff_ax = rng.uniform(25, 70, q)
    ST.ff_ay = rng.uniform(15, 45, q)
    ST.ff_k = rng.integers(1, 3, (q, 3))
    ST.ff_ph = rng.uniform(0, TAU, (q, 3))


def build_dots(rng):
    gy, gx = H // SP, W // SP
    cx = (np.arange(gx)[None, :] + 0.5) * SP + rng.uniform(-2.6, 2.6, (gy, gx))
    cy = (np.arange(gy)[:, None] + 0.5) * SP + rng.uniform(-2.6, 2.6, (gy, gx))
    py = np.arange(H)[:, None] + 0.5
    px = np.arange(W)[None, :] + 0.5
    ci = (np.arange(H) // SP)[:, None] * np.ones((1, W), np.int64)
    cj = (np.arange(W) // SP)[None, :] * np.ones((H, 1), np.int64)
    best = np.full((H, W), 1e9, np.float32)
    bidx = np.zeros((H, W), np.int32)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            ii = np.clip(ci + di, 0, gy - 1)
            jj = np.clip(cj + dj, 0, gx - 1)
            d2 = ((cx[ii, jj] - px) ** 2 + (cy[ii, jj] - py) ** 2).astype(np.float32)
            m = d2 < best
            best = np.where(m, d2, best)
            bidx = np.where(m, (ii * gx + jj).astype(np.int32), bidx)
    ST.dot_D = np.sqrt(best).astype(np.float32)
    ST.dot_idx = bidx
    n = gy * gx
    sy = np.clip((cy.ravel() // 4).astype(int), 0, H // 4 - 1)
    sx = np.clip((cx.ravel() // 4).astype(int), 0, W // 4 - 1)
    ST.dot_samp = sy * (W // 4) + sx
    ST.dot_sz = rng.uniform(0.82, 1.15, n).astype(np.float32)
    ST.dot_tint = np.clip(1 + 0.13 * rng.normal(size=(n, 3)), 0.6, 1.4).astype(np.float32)
    ST.dot_k = rng.integers(1, 4, n).astype(np.float32)
    ST.dot_ph = rng.uniform(0, TAU, n).astype(np.float32)


# ------------------------------------------------------------------ the balloon lantern sprite
LX0, LY0 = 80, 182          # sprite offset: local (0,0) = centre of the bottom ring
LHT, LWM = 165.0, 62.0


def build_lantern(rng):
    ly, lx = np.mgrid[-LY0:16, -LX0:LX0 + 1].astype(np.float32)
    v = -ly / LHT
    vc = np.clip(v, 0, 1)
    f = np.where(vc < 0.62, 0.55 + 0.45 * np.sin(math.pi / 2 * vc / 0.62) ** 0.9,
                 np.sqrt(np.clip(1 - ((vc - 0.62) / 0.38) ** 2, 0, 1)))
    w = LWM * f
    a = np.clip(w - np.abs(lx) + 0.5, 0, 1) * np.clip(v * LHT + 0.5, 0, 1)
    phi = np.arcsin(np.clip(lx / np.maximum(w, 1e-3), -1, 1))
    rp = phi / (math.pi / 8)
    rib = np.exp(-((rp - np.round(rp)) ** 2) / (2 * 0.06 ** 2)) * np.clip(np.cos(phi), 0, 1) ** 0.5
    seam = np.exp(-((v - 0.36) / 0.008) ** 2) * 0.6 + np.exp(-((v - 0.7) / 0.008) ** 2) * 0.5
    # wire ring at the opening
    ring = np.clip(1.6 - np.abs(np.sqrt((lx / 34.0) ** 2 + (ly / 5.0) ** 2) - 1) * 12, 0, 1)
    ring *= (ly > -5.5)
    a = np.maximum(a, ring)
    rr = np.clip((lx / np.maximum(w, 1e-3)) ** 2, 0, 1)
    em = (0.42 + 1.05 * np.exp(-((v - 0.10) / 0.30) ** 2)) * (1 - 0.50 * rr) * (1 - 0.45 * rib) * (1 - 0.35 * seam)
    em *= 1 - 0.25 * np.clip((v - 0.8) / 0.2, 0, 1)
    em = np.clip(em, 0, None)
    emn = np.clip(em / 1.4, 0, 1)
    col = (np.array((1.0, 0.50, 0.16), np.float32)[None, None] * (1 - emn[..., None])
           + np.array((1.0, 0.84, 0.50), np.float32)[None, None] * emn[..., None])
    ST.l_em = (col * em[..., None] * 1.35 * (1 - ring[..., None] * 0.9)).astype(np.float32)
    shade = (0.13 + 0.10 * np.clip(-lx / np.maximum(w, 1e-3), 0, 1) + 0.05 * (1 - vc)) * (1 - 0.4 * rib) * (1 - 0.3 * seam)
    unlit = np.array((0.62, 0.27, 0.19), np.float32)[None, None] * shade[..., None]
    unlit = unlit * (1 - ring[..., None]) + ring[..., None] * np.array((0.03, 0.025, 0.02), np.float32)
    inner = np.clip(a * 3, 0, 1)[..., None]
    ST.l_em = (ST.l_em * inner).astype(np.float32)
    ST.l_un = (unlit * inner).astype(np.float32)
    ST.l_a = a.astype(np.float32)
    n = pnoise(a.shape[0], a.shape[1], 7, 7, rng) + 0.35 * pnoise(a.shape[0], a.shape[1], 2, 2, rng)
    flat = n.ravel()
    rank = np.empty(flat.size, np.float32)
    rank[np.argsort(flat)] = np.linspace(0, 1, flat.size, dtype=np.float32)
    ST.l_n = rank.reshape(n.shape)
    # fireflies: born from the dissolving paper, and the ones that rebuild it
    ys, xs = np.nonzero(a > 0.6)
    pick = rng.choice(len(ys), 96, replace=False)
    ST.fa_q = np.stack([xs[pick] - LX0, ys[pick] - LY0], 1).astype(np.float64)
    ST.fa_n = ST.l_n[ys[pick], xs[pick]].astype(np.float64)
    ST.fa_tb = 5.0 + 1.4 * (ST.fa_n - 0.04 + 0.15) / 1.3
    ST.fa_w = rng.uniform(0.9, 1.5, 96)
    ST.fa_v = rng.uniform(34, 46, 96)
    ST.fa_dr = rng.uniform(12, 22, 96)
    ST.fa_ph = rng.uniform(0, TAU, 96)
    ST.fa_sg = rng.choice([-1, 1], 96)
    pick2 = rng.choice(len(ys), 96, replace=False)
    ST.fd_q = np.stack([xs[pick2] - LX0, ys[pick2] - LY0], 1).astype(np.float64)
    ST.fd_n = ST.l_n[ys[pick2], xs[pick2]].astype(np.float64)
    ST.fd_ta = 13.2 + 1.2 * (1.15 - ST.fd_n + 0.04) / 1.3
    ST.fd_D = rng.uniform(3.0, 4.2, 96)
    ST.fd_sx = rng.uniform(260, 880, 96)
    ST.fd_sy = rng.uniform(760, 900, 96)
    ST.fd_R = rng.uniform(50, 140, 96)
    ST.fd_w = rng.uniform(1.6, 2.6, 96)
    ST.fd_ph = rng.uniform(0, TAU, 96)


# ------------------------------------------------------------------ text
def text_layer():
    big = os.path.join(FONTS, "cormorant-garamond-latin-700-normal.woff")
    ital = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.woff")
    f90 = ImageFont.truetype(big, 180)
    f66 = ImageFont.truetype(big, 132)
    fsg = ImageFont.truetype(ital, 104)
    normal = Image.new("L", (W * 2, 1700), 0)
    paz = Image.new("L", (W * 2, 1700), 0)
    hook = Image.new("L", (W * 2, 1700), 0)
    sig = Image.new("L", (W * 2, 1700), 0)
    dn, dp, dh, ds = (ImageDraw.Draw(i) for i in (normal, paz, hook, sig))
    s = "NOCHE DE VELITAS"
    tr = 9 * 2
    widths = [f66.getlength(ch) for ch in s]
    x = W - (sum(widths) + tr * (len(s) - 1)) / 2
    for ch, wd in zip(s, widths):
        dh.text((x, 186 * 2), ch, font=f66, fill=255, anchor="ls")
        x += wd + tr
    ST.hook_span = ((W - (sum(widths) + tr * (len(s) - 1)) / 2) / 2, (W + (sum(widths) + tr * (len(s) - 1)) / 2) / 2)
    base = [330, 436, 542, 648]
    for txt, yb in zip(["Que cada vela encendida", None, "salud y nuevos", "comienzos."], base):
        if txt:
            dn.text((W, yb * 2), txt, font=f90, fill=255, anchor="ms")
    full = "sea un deseo de paz,"
    x0 = W - f90.getlength(full) / 2
    dn.text((x0, base[1] * 2), "sea un deseo de ", font=f90, fill=255, anchor="ls")
    xp = x0 + f90.getlength("sea un deseo de ")
    dp.text((xp, base[1] * 2), "paz", font=f90, fill=255, anchor="ls")
    dn.text((x0 + f90.getlength("sea un deseo de paz"), base[1] * 2), ",", font=f90, fill=255, anchor="ls")
    ds.text((W, 742 * 2), "— Alquimia Visual", font=fsg, fill=255, anchor="ms")
    T = 850
    m = {k: np.zeros((T, W), np.float32) for k in ("n", "p", "h", "s")}
    for k, im in (("n", normal), ("p", paz), ("h", hook), ("s", sig)):
        m[k] = down2(im)[:T]
    ST.t_n, ST.t_p, ST.t_h, ST.t_s = m["n"], m["p"], m["h"], m["s"]
    uni = np.maximum.reduce([m["n"], m["p"], m["h"], m["s"]])
    ST.t_shadow = np.clip(blur(uni, 12) * 2.4, 0, 1) * 0.62
    ST.t_pglow = blur(m["p"], 10)
    ST.t_pglow /= ST.t_pglow.max()
    ST.t_pglow2 = blur(m["p"], 26)
    ST.t_pglow2 /= ST.t_pglow2.max()
    ST.T = T


def init():
    rng = np.random.default_rng(1207)
    build_sky(rng)
    build_mountains(rng)
    build_ground(rng)
    build_houses(rng)
    build_lights(rng)
    build_stars(rng)
    build_dots(rng)
    build_lantern(rng)
    text_layer()


# ------------------------------------------------------------------ drawing primitives
def blob(buf, x, y, sig, col, amp=1.0):
    r = int(3 * sig + 2)
    xi, yi = int(x), int(y)
    x0, x1, y0, y1 = max(xi - r, 0), min(xi + r + 1, W), max(yi - r, 0), min(yi + r + 1, H)
    if x0 >= x1 or y0 >= y1:
        return
    py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    g = np.exp(-((px - x) ** 2 + (py - y) ** 2) / (2 * sig * sig)) * amp
    buf[y0:y1, x0:x1] += g[..., None] * col


def splat(buf, xs, ys, cols):
    x0 = np.floor(xs - 0.5).astype(int)
    y0 = np.floor(ys - 0.5).astype(int)
    fx = (xs - 0.5 - x0)[:, None]
    fy = (ys - 0.5 - y0)[:, None]
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        xi, yi = x0 + dx, y0 + dy
        m = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
        np.add.at(buf, (yi[m], xi[m]), (cols * w)[m])


def flame(buf, x, yb, h, sway, inten):
    if inten <= 0:
        return
    if h < 3.0:
        blob(buf, x, yb - h * 0.45, max(h * 0.32, 0.55), FL_OUT * 0.8 + FL_CORE * 0.2, inten * min(h, 2.0))
        return
    x0, x1 = max(int(x - h * 0.8) - 2, 0), min(int(x + h * 0.8) + 3, W)
    y0, y1 = max(int(yb - h * 1.3) - 2, 0), min(int(yb + h * 0.25) + 2, H)
    if x0 >= x1 or y0 >= y1:
        return
    py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    v = (yb - py) / h
    xs = x + sway * h * 0.42 * np.clip(v, 0, None) ** 1.8
    u = (px - xs) / h
    t = np.clip((v + 0.1) / 1.1, 0, 1)
    r = 0.30 * np.sqrt(t) * (1 - t) ** 0.8 * 1.9
    inside = np.clip((r - np.abs(u)) * h + 0.6, 0, 1) * (v > -0.12)
    core = np.clip((r * 0.5 - np.abs(u)) * h + 0.6, 0, 1) * np.clip((0.62 - v) * h / 3, 0, 1) * inside
    blue = inside * np.exp(-((v - 0.0) / 0.10) ** 2) * 0.55
    col = inside[..., None] * FL_OUT + core[..., None] * (FL_CORE - FL_OUT)
    col = col * (1 - blue[..., None]) + blue[..., None] * FL_BLUE
    buf[y0:y1, x0:x1] += col * inten
    blob(buf, x + sway * h * 0.1, yb - h * 0.45, h * 0.75, WARM, 0.22 * inten)


def farol(E, S, xb, yb, s, col, fl):
    hp, wp = 0.22 * s, 0.155 * s
    if hp < 2.5:
        blob(E, xb, yb - hp * 0.5, max(hp * 0.4, 0.6), col * 0.6 + WARM * 0.4, 1.2 * fl * min(hp, 2.0))
        return
    x0, x1 = max(int(xb - wp * 0.62) - 2, 0), min(int(xb + wp * 0.62) + 3, W)
    y0, y1 = max(int(yb - hp) - 2, 0), min(int(yb) + 2, H)
    if x0 >= x1 or y0 >= y1:
        return
    py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    v = (yb - py) / hp
    u = (px - xb) / (wp / 2)
    half = 1 + 0.08 * v
    ins = np.clip((half - np.abs(u)) * wp / 2 + 0.5, 0, 1) * np.clip(v * hp + 0.5, 0, 1) * np.clip((1 - v) * hp + 0.5, 0, 1)
    fold = 1 - 0.22 * np.exp(-((np.abs(u) - 0.5) / 0.06) ** 2)
    glow = (0.30 + 1.15 * np.exp(-((v - 0.30) / 0.34) ** 2) * (1 - 0.55 * u * u)) * fold
    glow *= np.where(v > 0.9, 0.55, 1.0) * np.where(v < 0.05, 0.6, 1.0)
    core = np.exp(-((u / 0.35) ** 2 + ((v - 0.28) / 0.16) ** 2))
    c = ins[..., None] * (glow[..., None] * col * 1.5 + core[..., None] * FL_CORE * 0.45) * fl
    E[y0:y1, x0:x1] += c
    S[y0:y1, x0:x1] += c * 0.5


def vela(E, S, xb, yb, s, fl, sway):
    hp, wp = 0.11 * s, 0.03 * s
    if hp >= 2.5:
        x0, x1 = max(int(xb - wp) - 1, 0), min(int(xb + wp) + 2, W)
        y0, y1 = max(int(yb - hp) - 1, 0), min(int(yb) + 1, H)
        if x0 < x1 and y0 < y1:
            py, px = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
            v = (yb - py) / hp
            ins = np.clip((wp / 2 - np.abs(px - xb)) + 0.5, 0, 1) * np.clip(v * hp + 0.5, 0, 1) * np.clip((1 - v) * hp + 0.5, 0, 1)
            wax = np.array((0.95, 0.86, 0.68), np.float32) * ((0.18 + 0.75 * np.clip(v, 0, 1) ** 2.2) * fl)[..., None]
            E[y0:y1, x0:x1] += ins[..., None] * wax
            S[y0:y1, x0:x1] += ins[..., None] * wax * 0.5
    flame(E, xb, yb - hp + 0.004 * s, 0.055 * s * (0.85 + 0.25 * (fl - 1) * 3), sway, 1.0)


# ------------------------------------------------------------------ timeline
FAR_REST, NEAR_REST = (655.0, 1582.0), (677.0, 1578.0)
FAR_KEYS = [(0, FAR_REST), (2.4, FAR_REST), (3.2, (660, 1452)), (3.45, (660, 1452)), (4.8, (806, 1650)),
            (12.0, (806, 1650)), (13.2, FAR_REST), (15, FAR_REST)]
NEAR_KEYS = [(0, NEAR_REST), (0.30, NEAR_REST), (0.60, (806, 1655)), (0.85, (722, 1620)), (1.45, (680, 1597)),
             (1.60, (680, 1597)), (1.95, (730, 1630)), (2.15, (730, 1630)), (2.45, NEAR_REST), (3.2, (682, 1448)),
             (3.45, (682, 1448)), (4.8, (782, 1658)), (12.0, (782, 1658)), (13.2, NEAR_REST), (15, NEAR_REST)]
HEAD_KEYS = [(0, (-0.22,)), (2.4, (-0.22,)), (3.2, (-0.02,)), (5.0, (0.42,)), (6.4, (0.55,)), (9.0, (0.60,)),
             (10.6, (0.50,)), (12.2, (0.05,)), (13.2, (-0.22,)), (15, (-0.22,))]
T_STRIKE, T_LIGHT, T_OUT, T_REL = 0.85, 1.60, 2.15, 3.2
D0, D1, R0, R1 = 5.0, 6.4, 13.2, 14.4


def hands(t):
    far = key(t, FAR_KEYS)
    near = key(t, NEAR_KEYS)
    if 1.95 < t < 2.15:
        near = near + np.array((7 * math.sin(TAU * 9 * (t - 1.95)) * math.sin(math.pi * (t - 1.95) / 0.2), 0))
    return far, near


def lantern_state(t, c):
    """anchor (bottom ring centre), scale, tilt, parallax coefficient, visible mask kind."""
    far, _ = hands(t)
    held = far + np.array((11.0, -10.0))
    if t < T_REL or t >= R0:
        return held, 1.0, 0.0, PAR_CHILD
    tau = t - T_REL
    rise = 380.0 * ssf(tau / 2.6) + 25.0 * tau
    anc = held + np.array((22 * ssf(tau / 3.2) + 9 * math.sin(1.7 * tau) * ssf(tau), -rise))
    sc = 1 - 0.36 * ssf(tau / 3.2)
    tilt = 0.06 * math.sin(1.3 * tau) * ssf(tau)
    par = lerp(PAR_CHILD, 10.0, ssf(tau / 3.0))
    return anc, sc, tilt, par


def lantern_lit(t):
    if t < 1.55 or t >= 6.6:
        return 0.0
    return ssf((t - 1.56) / 0.12) * (1 + 0.35 * math.exp(-max(t - 1.62, 0) / 0.18))


def dissolve_p(t):
    return -0.15 + 1.3 * min(max((t - D0) / (D1 - D0), 0), 1)


def reform_q(t):
    return 1.15 - 1.3 * min(max((t - R0) / (R1 - R0), 0), 1)


def lantern_xform(q, anc, sc, tilt):
    cs, sn = math.cos(tilt), math.sin(tilt)
    x = q[..., 0] * sc
    y = q[..., 1] * sc
    return anc[0] + x * cs - y * sn, anc[1] + x * sn + y * cs


# ------------------------------------------------------------------ child
def ik(sh, tg, l1, l2):
    d = tg - sh
    L = max(min(np.hypot(*d), l1 + l2 - 0.5), abs(l1 - l2) + 0.5)
    base = math.atan2(d[1], d[0])
    cosA = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L)
    A = math.acos(max(min(cosA, 1), -1))
    ang = base - A          # elbow below/behind for an arm reaching to the left
    el = sh + l1 * np.array((math.cos(ang), math.sin(ang)))
    if el[1] < sh[1] + 0.5 * (tg[1] - sh[1]) and tg[0] < sh[0]:
        ang = base + A
        el = sh + l1 * np.array((math.cos(ang), math.sin(ang)))
    hand = el + (tg - el) / max(np.hypot(*(tg - el)), 1e-6) * l2
    return el, hand


PX0, PY0, PW, PH = 500, 1300, 420, 620   # child patch (before parallax)


def child_masks(t, a, dx):
    s2 = 2
    ox = PX0 + int(math.floor(dx))
    fx = dx - math.floor(dx)
    back = Image.new("L", (PW * s2, PH * s2), 0)
    near = Image.new("L", (PW * s2, PH * s2), 0)
    db, dn = ImageDraw.Draw(back), ImageDraw.Draw(near)
    def P(x, y):
        return ((x - PX0 + fx) * s2, (y - PY0) * s2)
    def line(d, pts, w):
        q = [P(*p) for p in pts]
        d.line(q, fill=255, width=int(w * s2), joint="curve")
        for p in q:
            d.ellipse([p[0] - w, p[1] - w, p[0] + w, p[1] + w], fill=255)
    br = 1.2 * math.sin(TAU * 4 * a / LOOP)        # breathing
    sway = 1.5 * math.sin(TAU * 1 * a / LOOP + 0.7)
    def B(x, y, k=1.0):
        return (x + sway * k, y)
    # legs and shoes
    line(db, [B(790, 1715, .5), B(786, 1800, .2), B(788, 1870, 0)], 23)
    line(db, [B(814, 1715, .5), B(818, 1800, .2), B(818, 1870, 0)], 22)
    db.polygon([P(*B(772, 1862, 0)), P(*B(802, 1860, 0)), P(*B(806, 1897, 0)), P(*B(752, 1897, 0)), P(*B(756, 1880, 0))], fill=255)
    db.polygon([P(*B(804, 1862, 0)), P(*B(834, 1860, 0)), P(*B(838, 1897, 0)), P(*B(786, 1897, 0)), P(*B(790, 1880, 0))], fill=255)
    # shorts + shirt
    db.polygon([P(*B(760, 1650, .6)), P(*B(840, 1650, .6)), P(*B(847, 1742, .5)), P(*B(802, 1746, .5)), P(*B(756, 1742, .5))], fill=255)
    db.polygon([P(*B(768, 1482 - br, 1)), P(*B(818, 1477 - br, 1)), P(*B(836, 1506, 1)), P(*B(841, 1590, .8)),
                P(*B(848, 1670, .6)), P(*B(752, 1672, .6)), P(*B(754 - br * 0.5, 1590, .8)), P(*B(758, 1525, 1))], fill=255)
    # neck + head
    phi = key(t, HEAD_KEYS)[0] + 0.05 * math.sin(TAU * 3 * a / LOOP) * ssf((t - 6.0) / 1.0) * ssf((11.0 - t) / 1.0)
    nk = np.array(B(793, 1480 - br, 1))
    line(db, [tuple(nk), tuple(nk + (-6, -26))], 19)
    cs, sn = math.cos(-phi), math.sin(-phi)
    def R(x, y):   # head-local (x right, y down) rotated about the neck; positive phi = looking up
        return (nk[0] + x * cs - y * sn, nk[1] + x * sn + y * cs)
    def ell(cx, cy, rx, ry):
        q = P(*R(cx, cy))
        db.ellipse([q[0] - rx * s2, q[1] - ry * s2, q[0] + rx * s2, q[1] + ry * s2], fill=255)
    ell(-14, -58, 45, 47)
    ell(-4, -72, 47, 40)                                                               # hair mass
    db.polygon([P(*R(-54, -64)), P(*R(-68, -50)), P(*R(-55, -42))], fill=255)          # nose
    db.polygon([P(*R(-52, -40)), P(*R(-42, -22)), P(*R(-18, -16)), P(*R(-30, -42))], fill=255)  # chin
    for (x1, y1, x2, y2, x3, y3) in ((-34, -100, -40, -118, -18, -106), (-12, -108, -6, -124, 8, -106),
                                     (14, -104, 30, -116, 32, -96), (34, -90, 52, -94, 42, -74)):
        db.polygon([P(*R(x1, y1)), P(*R(x2, y2)), P(*R(x3, y3))], fill=255)                     # tufts
    ell(20, -60, 9, 12)                                                                # ear
    # arms
    far, nr = hands(t)
    sh_far = np.array(B(804, 1502 - br, 1))
    sh_near = np.array(B(794, 1504 - br, 1))
    e1, h1 = ik(sh_far, far, 92, 86)
    line(db, [tuple(sh_far), tuple(e1)], 18)
    line(db, [tuple(e1), tuple(h1)], 15)
    db.ellipse([P(*h1)[0] - 12 * s2, P(*h1)[1] - 11 * s2, P(*h1)[0] + 12 * s2, P(*h1)[1] + 11 * s2], fill=255)
    e2, h2 = ik(sh_near, nr, 92, 86)
    line(dn, [tuple(sh_near), tuple(e2)], 19)
    line(dn, [tuple(e2), tuple(h2)], 16)
    dn.ellipse([P(*h2)[0] - 13 * s2, P(*h2)[1] - 12 * s2, P(*h2)[0] + 13 * s2, P(*h2)[1] + 12 * s2], fill=255)
    return ox, down2(back), down2(near), h2


def comp_child(P_, al, ox, lightL, lightT, CA=None):
    y0, x0 = PY0, ox
    x1, y1 = min(x0 + PW, W), PY0 + PH
    xs0 = max(x0, 0)
    al = al[: y1 - y0, xs0 - x0: x1 - x0]
    if al.size == 0:
        return
    rimL = al.copy()
    rimL[:, 3:] = al[:, 3:] * (1 - al[:, :-3])
    rimT = al.copy()
    rimT[4:, :] = al[4:, :] * (1 - al[:-4, :])
    rimL2 = al.copy()
    rimL2[:, 9:] = al[:, 9:] * (1 - al[:, :-9])
    col = (CHILD_COL[None, None] + rimL[..., None] * lightL * 0.55 + (rimL2 - rimL)[..., None].clip(0) * lightL * 0.10
           + rimT[..., None] * lightT)
    reg = P_[y0:y1, xs0:x1]
    P_[y0:y1, xs0:x1] = reg * (1 - al[..., None]) + col * al[..., None]
    if CA is not None:
        CA[y0:y1, xs0:x1] = np.maximum(CA[y0:y1, xs0:x1], al)


# ------------------------------------------------------------------ frame
def sample(arr, sy, sx):
    h, w = arr.shape[:2]
    x0 = np.clip(np.floor(sx).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(sy).astype(int), 0, h - 2)
    fx = np.clip(sx - x0, 0, 1)
    fy = np.clip(sy - y0, 0, 1)
    valid = ((sx >= -0.5) & (sx <= w - 0.5) & (sy >= -0.5) & (sy <= h - 0.5)).astype(np.float32)
    if arr.ndim == 3:
        fx, fy, valid = fx[..., None], fy[..., None], valid[..., None]
    r = (arr[y0, x0] * (1 - fx) * (1 - fy) + arr[y0, x0 + 1] * fx * (1 - fy) + arr[y0 + 1, x0] * (1 - fx) * fy
         + arr[y0 + 1, x0 + 1] * fx * fy)
    return r * valid


def render_frame(i):
    a = a_time(i)
    t = a
    c = cam(a)
    rng_flick = ST
    S = ST.sky.copy()
    breath = 1 + 0.18 * math.sin(TAU * a / LOOP + 2.2) + 0.05 * math.sin(TAU * 3 * a / LOOP)
    S[600:1300] += ST.town[..., None] * np.array((0.26, 0.12, 0.045), np.float32) * breath
    # mountains
    ma = shift_x(ST.mt_a, PAR_MTN * c)
    mc = shift_x(ST.mt_c, PAR_MTN * c)
    S[MR0:MR1] = S[MR0:MR1] * (1 - ma[..., None]) + mc
    occ = np.zeros((H, W), np.float32)
    occ[MR0:MR1] = ma
    # albedo of ground + houses
    A = np.zeros((H, W, 3), np.float32)
    aa = np.zeros((H, W), np.float32)
    rows = np.arange(GR0, H) + 0.5
    A[GR0:] = shift_rows(ST.ground, ground_dx(rows, c))
    aa[GR0:] = 1
    ha = shift_x(ST.h_a, PAR_HOUSE * c)
    hr = shift_x(ST.h_rgb, PAR_HOUSE * c)
    A[HR0:HR1] = A[HR0:HR1] * (1 - ha[..., None]) + hr
    aa[HR0:HR1] = aa[HR0:HR1] * (1 - ha) + ha
    occ = np.maximum(occ, aa)

    # ---- light sources
    E = np.zeros((H, W, 3), np.float32)        # crisp world emission (after the dots)
    srcs = []
    gfl = []
    for d in ST.lights:
        s = FOC / d["Z"]
        xb, yb = proj(d["X"], d["Z"])
        xb += float(ground_dx(yb, c))
        fl = flicker(a, d["ph"], d["ks"])
        gfl.append(fl)
        sway = 0.5 * wv(a, 2, d["sw"][0]) + 0.35 * wv(a, 5, d["sw"][1]) + 0.25 * math.sin(TAU * 3 * a / LOOP)
        if d["kind"] == "farol":
            farol(E, S, xb, yb, s, d["col"], fl)
            lc = d["col"] * 0.45 + WARM * 0.55
            srcs.append((xb, yb - 0.08 * s, 0.80 * s, 1.0 * fl, lc))
        else:
            vela(E, S, xb, yb, s, fl, sway)
            srcs.append((xb, yb - 0.1 * s, 0.70 * s, 1.05 * fl, WARM))
    gf = float(np.mean(gfl))
    for k, (X, Z) in enumerate(ST.plaza):
        xb, yb = proj(X, Z)
        xb += float(ground_dx(yb, c))
        fl = 1 + 0.25 * math.sin(TAU * (17 + k % 5) * a / LOOP + k)
        blob(E, xb, yb - 0.6, 0.7, WARM * 0.7 + FL_CORE * 0.15, 0.9 * fl)
    xb, yb = proj(-1.5, 68.5)
    srcs.append((XVP - 20 + float(ground_dx(yb, c)), yb, 70, 1.4 * gf, WARM))
    # bulbs across the street
    for (X, Z, Y, col, ph) in ST.bulbs:
        x, y = proj(X, Z, Y + 0.05 * math.sin(TAU * 2 * a / LOOP + X * 0.6))
        x += float(ground_dx(proj(X, Z)[1], c))
        s = FOC / Z
        tw = 0.85 + 0.15 * math.sin(TAU * 7 * a / LOOP + ph)
        blob(E, x, y, max(0.05 * s, 0.7), col * 0.8 + 0.2, 1.4 * tw)
        blob(S, x, y, max(0.18 * s, 2.0), col * 0.5 + WARM * 0.5, 0.25 * tw)

    # child's lantern, match
    anc, lsc, ltilt, lpar = lantern_state(t, c)
    lanc = anc + np.array((lpar * c, 0))
    lit = lantern_lit(t)
    burn = flicker(a, (0.3, 1.1, 2.0, 4.0), (29, 43, 71, 101))
    if t < D0:
        lfrac = 1.0
    elif t < D1 + 0.1:
        lfrac = 1 - ssf((t - D0) / (D1 - D0))
    else:
        lfrac = 0.0
    Il = lit * burn * lfrac
    lcen = (lanc[0], lanc[1] - 75 * lsc)
    if Il > 0:
        srcs.append((lcen[0], lcen[1] + 40, 175 * lsc, 2.3 * Il, np.array((1.0, 0.62, 0.28), np.float32)))
        blob(S, lcen[0], lcen[1], 150 * lsc, np.array((0.9, 0.45, 0.15), np.float32), 0.10 * Il)
    m_on = 0.0
    if T_STRIKE <= t < T_OUT:
        m_on = ssf((t - T_STRIKE) / 0.03) * ssf((T_OUT - t) / 0.15) * (1 + 1.3 * math.exp(-(t - T_STRIKE) / 0.10))
    far_h, near_h = hands(t)
    tip = near_h + np.array((PAR_CHILD * c, 0)) + np.array((-13.0, -18.0))
    if m_on > 0:
        srcs.append((tip[0], tip[1], 70, 1.3 * m_on, WARM))

    # ---- light field on surfaces (low-res)
    LH, LW = H // 4, W // 4
    F = np.zeros((LH, LW, 3), np.float32)
    gyy = (np.arange(LH) * 4 + 2.0)[:, None]
    gxx = (np.arange(LW) * 4 + 2.0)[None, :]
    for (x, y, r, I, col) in srcs:
        r = max(r, 3.0)
        R = 5.0 * r
        i0, i1 = max(int((y - R) / 4), 0), min(int((y + R / 1.6) / 4) + 1, LH)
        j0, j1 = max(int((x - R) / 4), 0), min(int((x + R) / 4) + 1, LW)
        if i0 >= i1 or j0 >= j1:
            continue
        dx_ = (gxx[:, j0:j1] - x) / r
        dy_ = (gyy[i0:i1] - y) / r
        dy_ = np.where(dy_ > 0, dy_ * 1.7, dy_)
        F[i0:i1, j0:j1] += (I / (1 + dx_ * dx_ + dy_ * dy_) ** 1.5)[..., None] * col
    Fu = np.stack([up_bilinear(F[..., k], H, W) for k in range(3)], -1)
    S = S * (1 - aa[..., None]) + A * (AMB + Fu)
    # windows
    wl = np.zeros((HR1 - HR0, W), np.float32)
    for g, wm in enumerate(ST.h_win):
        wl += shift_x(wm, PAR_HOUSE * c) * flicker(a, (g, g * 2.1, g * 0.7, 1.0), (13 + g * 4, 31 + g * 6, 53, 83))
    S[HR0:HR1] += wl[..., None] * WIN_COL * 0.95
    E[HR0:HR1] += wl[..., None] * WIN_COL * 0.28

    # ---- sky lights: stars, other people's rising lanterns
    skyvis = 1 - occ
    tw = 0.72 + 0.28 * np.sin(TAU * ST.st_k * a / LOOP + ST.st_ph)
    sx = ST.st_x + PAR_SKY * c
    sy = ST.st_y
    vis = skyvis[np.clip(sy.astype(int), 0, H - 1), np.clip(sx.astype(int), 0, W - 1)]
    splat(E, sx, sy, ST.st_c * (ST.st_b * tw * vis)[:, None] * 0.9)
    for k in np.nonzero(ST.st_b > 1.0)[0]:
        blob(E, sx[k], sy[k], 1.1, ST.st_c[k], 0.35 * ST.st_b[k] * tw[k] * vis[k])
    u = (ST.sl_k * a / LOOP + ST.sl_off) % 1.0
    for k in range(len(u)):
        y = ST.sl_y0[k] - ST.sl_span[k] * u[k]
        x = ST.sl_x[k] + 16 * math.sin(TAU * u[k] + ST.sl_ph[k]) + 2.0 * c
        env = ssf(u[k] / 0.12) * ssf((1 - u[k]) / 0.45) * (0.8 + 0.2 * math.sin(TAU * 9 * a / LOOP + ST.sl_ph[k]))
        yi, xi = int(min(max(y, 0), H - 1)), int(min(max(x, 0), W - 1))
        v_ = skyvis[yi, xi] * env
        if v_ > 0.01:
            blob(E, x, y, ST.sl_s[k], FIRE, 1.1 * v_)
            blob(E, x, y, ST.sl_s[k] * 3.5, WARM, 0.07 * v_)

    # ---- ambient fireflies
    for k in range(len(ST.ff_x)):
        x = ST.ff_x[k] + ST.ff_ax[k] * wv(a, ST.ff_k[k, 0], ST.ff_ph[k, 0]) + float(ground_dx(ST.ff_y[k], c))
        y = ST.ff_y[k] + ST.ff_ay[k] * wv(a, ST.ff_k[k, 1], ST.ff_ph[k, 1])
        b = max(0.0, wv(a, ST.ff_k[k, 2] + 3, ST.ff_ph[k, 2])) ** 2
        if b > 0.01:
            blob(E, x, y, 1.6, np.array((0.80, 1.0, 0.40), np.float32), 1.5 * b)
            blob(E, x, y, 6.0, np.array((0.55, 0.8, 0.25), np.float32), 0.10 * b)

    # ---- sky glow where the lantern fireflies gather
    if 6.0 < t < 12.5:
        k = ssf((t - 6.0) / 1.5) * ssf((12.5 - t) / 2.0)
        blob(S, lanc[0] + 20, 900, 230, np.array((0.5, 0.32, 0.12), np.float32), 0.05 * k)

    # ---- pointillism
    Ss = S.reshape(H // 4, 4, W // 4, 4, 3).mean(axis=(1, 3)).reshape(-1, 3)
    cd = Ss[ST.dot_samp]
    L = cd @ np.array((0.30, 0.55, 0.15), np.float32)
    rad = SP * (0.15 + 0.47 * np.sqrt(np.clip(L * 2.4, 0, 1))) * ST.dot_sz * (1 + 0.10 * np.sin(TAU * ST.dot_k * a / LOOP + ST.dot_ph))
    dc = cd * ST.dot_tint * 1.75
    cov = np.clip(rad[ST.dot_idx] - ST.dot_D + 0.5, 0, 1)
    BG = 0.26
    P = S * BG + cov[..., None] * (dc[ST.dot_idx] - S * BG)
    P += E

    # ---- child, lantern, near arm
    G = np.zeros((H, W, 3), np.float32)        # extra glow sources from the foreground
    dxc = PAR_CHILD * c
    ox, alb, aln, h2 = child_masks(t, a, dxc)
    near_l = Il * ssf((1300 - (lcen[1])) / -200 + 1) if Il > 0 else 0.0
    lightL = WARM * (0.22 + 0.05 * (gf - 1) * 5) + WARM * (1.2 * near_l + 0.9 * m_on)
    lightT = np.array((0.10, 0.13, 0.25), np.float32) + WARM * 0.5 * Il * ssf((1400 - lcen[1]) / 200)
    CA = np.zeros((H, W), np.float32)
    comp_child(P, alb, ox, lightL, lightT, CA)
    # lantern sprite
    vis_kind = None
    if t < D1 + 0.1:
        vis_kind = "d"
    elif t >= R0:
        vis_kind = "r"
    if vis_kind:
        bx0, bx1 = int(lanc[0] - 90 * lsc) - 2, int(lanc[0] + 90 * lsc) + 3
        by0, by1 = int(lanc[1] - 190 * lsc) - 2, int(lanc[1] + 20 * lsc) + 3
        bx0, by0 = max(bx0, 0), max(by0, 0)
        bx1, by1 = min(bx1, W), min(by1, H)
        py, px = np.mgrid[by0:by1, bx0:bx1].astype(np.float32) + 0.5
        cs, sn = math.cos(-ltilt), math.sin(-ltilt)
        rx, ry = (px - lanc[0]) / lsc, (py - lanc[1]) / lsc
        lx = rx * cs - ry * sn
        ly = rx * sn + ry * cs
        sxp, syp = lx + LX0, ly + LY0
        al = sample(ST.l_a, syp, sxp)
        nn = sample(ST.l_n, syp, sxp)
        if vis_kind == "d":
            p = dissolve_p(t)
            msk = sm((nn - p) / 0.08) if t >= D0 else np.ones_like(nn)
            edge = np.exp(-((nn - p + 0.04) / 0.035) ** 2) * (1.0 if D0 <= t <= D1 + 0.05 else 0.0)
        else:
            q = reform_q(t)
            msk = sm((nn - q) / 0.08)
            edge = np.exp(-((nn - q + 0.04) / 0.035) ** 2) * ssf((R1 + 0.12 - t) / 0.12)
        a_eff = al * msk
        un = sample(ST.l_un, syp, sxp)
        em = sample(ST.l_em, syp, sxp)
        unl = un * (1 + 1.6 * m_on * (t < T_LIGHT)) * (0.9 + 0.1 * gf)
        col = unl * (1 - min(lit, 1)) + em * (lit * burn)
        reg = P[by0:by1, bx0:bx1]
        P[by0:by1, bx0:bx1] = reg * (1 - a_eff[..., None]) + col * a_eff[..., None]
        G[by0:by1, bx0:bx1] += em * (lit * burn) * a_eff[..., None] * 0.55
        ed = (al * edge)[..., None] * FIRE * 2.2
        P[by0:by1, bx0:bx1] += ed
        G[by0:by1, bx0:bx1] += ed * 0.6
        if lit > 0:
            bxp, byp = lantern_xform(np.array((0.0, -6.0)), lanc, lsc, ltilt)
            fm = float(sample(ST.l_a, np.array([LY0 - 6.0]), np.array([LX0 + 0.0]))[0])
            fmask = 1.0 if vis_kind == "d" and t < D0 else float(sm((ST.l_n[LY0 - 30, LX0] - dissolve_p(t)) / 0.08))
            flame(P, bxp, byp, 26 * lsc * (0.9 + 0.2 * (burn - 1) * 3), 0.25 * math.sin(TAU * 11 * a / LOOP), 1.1 * lit * fmask * fm)
    comp_child(P, aln, ox, lightL, lightT, CA)
    # match in the near hand
    if 0.6 <= t < T_OUT:
        hx, hy = h2[0] + ox - PX0 + (dxc - math.floor(dxc)) * 0, h2[1]
        hx = near_h[0] + dxc
        hy = near_h[1]
        d = np.array((-0.58, -0.81))
        for s_ in np.linspace(0, 1, 12):
            px_, py_ = hx + d[0] * (6 + 16 * s_), hy + d[1] * (6 + 16 * s_)
            blob(P, px_, py_, 0.9, np.array((0.35, 0.22, 0.12), np.float32) * (0.2 + 0.8 * m_on), 0.5)
        if m_on > 0:
            fh = 13 * (1 + 0.9 * math.exp(-(t - T_STRIKE) / 0.10)) * ssf((T_OUT - t) / 0.15) * (0.92 + 0.08 * burn)
            flame(P, tip[0], tip[1] + 2, fh, -0.3 + 0.2 * math.sin(TAU * 13 * a / LOOP), 1.0)
            blob(G, tip[0], tip[1] - 5, 10, WARM, 0.8 * m_on)
            if t < T_STRIKE + 0.12:
                k = 1 - (t - T_STRIKE) / 0.12
                for j in range(7):
                    ang = j * 0.9 + 0.4
                    rr = 8 + 26 * (1 - k)
                    blob(P, tip[0] + rr * math.cos(ang), tip[1] - rr * abs(math.sin(ang)), 1.0, FIRE, 1.8 * k)

    # ---- lantern fireflies (rising) and the ones that come back
    F2 = np.zeros((0, 4))
    pts = []
    if D0 - 0.05 < t < 12.5:
        for k in range(len(ST.fa_tb)):
            tb = ST.fa_tb[k]
            tau = t - tb
            if tau < 0:
                continue
            anc_b, sc_b, tl_b, par_b = lantern_state(tb, 0.0)
            bx, by = lantern_xform(ST.fa_q[k], anc_b, sc_b, tl_b)
            cx = anc_b[0] + 18 * math.sin(0.55 * tau + ST.fa_ph[k]) - 18 * math.sin(ST.fa_ph[k])
            R0_ = max(abs(bx - anc_b[0]), 6.0)
            th0 = math.acos(max(min((bx - anc_b[0]) / R0_, 1), -1)) * ST.fa_sg[k]
            Rr = R0_ + ST.fa_dr[k] * tau
            th = th0 + ST.fa_w[k] * tau
            x = cx + Rr * math.cos(th) + par_b * c
            y = by - ST.fa_v[k] * tau + 0.25 * (Rr * math.sin(th) - R0_ * math.sin(th0))
            depth = 0.78 + 0.22 * math.sin(th)
            b = (0.85 + 1.6 * math.exp(-tau / 0.22)) * (0.75 + 0.25 * math.sin(7.0 * tau + ST.fa_ph[k])) * depth
            b *= ssf((y - 735) / 140) * ssf((6.4 - tau) / 1.2)
            if b > 0.01:
                pts.append((x, y, b, 1.0 + 0.6 * depth))
    if 8.5 < t < R1 + 0.6:
        for k in range(len(ST.fd_ta)):
            ta, D = ST.fd_ta[k], ST.fd_D[k]
            ts = ta - D
            if t < ts or t > ta + 0.5:
                continue
            tx, ty = lantern_xform(ST.fd_q[k], np.array(FAR_REST) + np.array((11.0, -10.0)), 1.0, 0.0)
            tx += PAR_CHILD * c
            if t <= ta:
                s_ = (t - ts) / D
                e = 1 - (1 - s_) ** 2.2
                ex = s_ * s_ * (3 - 2 * s_)
                Rr = ST.fd_R[k] * (1 - s_) ** 1.3
                th = ST.fd_ph[k] + ST.fd_w[k] * (t - ts)
                x = ST.fd_sx[k] + (tx - ST.fd_sx[k]) * ex + Rr * math.cos(th)
                y = ST.fd_sy[k] + (ty - ST.fd_sy[k]) * e + 0.3 * Rr * math.sin(th)
                b = ssf(s_ / 0.12) * (0.8 + 0.2 * math.sin(9 * t + ST.fd_ph[k])) * (0.8 + 0.2 * math.sin(th))
            else:
                x, y = tx, ty
                b = 1.5 * math.exp(-(t - ta) / 0.16) * ssf((ta + 0.45 - t) / 0.1)
            if b > 0.01:
                pts.append((x, y, b, 1.5))
    for (x, y, b, sg) in pts:
        blob(P, x, y, sg * 1.15, FIRE, 2.0 * b)
        blob(G, x, y, sg * 4.0, WARM, 0.30 * b)

    # ---- glow (bloom)
    src = E + G
    hs = src.reshape(H // 2, 2, W // 2, 2, 3).mean(axis=(1, 3))
    gl = np.zeros((H, W, 3), np.float32)
    for ch in range(3):
        g1 = blur(hs[..., ch], 3.0)
        g2 = blur(hs[..., ch], 14.0)
        gl[..., ch] = up_bilinear(0.9 * g1 + 1.6 * g2, H, W)
    P += gl * (1 - 0.75 * CA)[..., None] + G * 0.3

    # ---- tone map
    P = np.where(P < 0.62, P, 0.62 + 0.38 * (1 - np.exp(-np.maximum(P - 0.62, 0) / 0.38)))

    # ---- text
    T = ST.T
    reg = P[:T]
    reg *= (1 - ST.t_shadow)[..., None]
    ty = np.linspace(0, 1, T, dtype=np.float32)[:, None, None]
    fl_t = 0.97 + 0.03 * (gf - 1) * 6
    cream = (np.array((0.97, 0.93, 0.84), np.float32) * (1 - ty * 0.6)
             + np.array((1.0, 0.84, 0.62), np.float32) * (ty * 0.6)) * fl_t
    gold = np.array((1.0, 0.80, 0.42), np.float32)
    pazc = np.array((1.0, 0.74, 0.30), np.float32) * (0.97 + 0.05 * (gf - 1) * 6)
    sigc = np.array((0.93, 0.80, 0.60), np.float32)
    pg = (ST.t_pglow * 0.55 + ST.t_pglow2 * 0.35) * (0.85 + 0.3 * (gf - 1) * 6)
    reg += pg[..., None] * np.array((0.95, 0.42, 0.10), np.float32) * (1 - reg)
    for m, cc in ((ST.t_n, cream), (ST.t_p, pazc), (ST.t_h, gold), (ST.t_s, sigc)):
        reg[:] = reg * (1 - m[..., None]) + cc * m[..., None]
    P[:T] = reg
    return (np.clip(P, 0, 1) * 255 + 0.5).astype(np.uint8)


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
           "-force_key_frames", "expr:eq(n,0)+eq(n,449)", "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 27, 50, 75, 100, 170, 300, 400, 440, 449):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
