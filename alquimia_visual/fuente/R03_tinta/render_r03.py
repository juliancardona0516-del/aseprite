#!/usr/bin/env python3
"""Alquimia Visual R03 - Suspiro doble 2-1-6, estilo Chinese Ink Wash. 1080x1920, 30 fps, 18 s (540 frames).

Two 9 s breaths: 0-2 INHALA, 2-3 UN POCO MAS, 3-9 EXHALA LENTO, 9-11 INHALA, 11-12 UN POCO MAS, 12-18 EXHALA LENTO.
Time of frame i is t = i/30 exactly, so the phase word changes on frames 60, 90, 270, 330 and 360 and the
counter every 30 frames. The last frame (539) is rendered at t = 18 == 0, so it is identical to frame 0;
the breath is periodic in 9 s and everything else in 18 s.

A drop of ink falls from a bamboo leaf into a pond at 0 s and 9 s: the ink blooms in two pushes (the two
inhalations) and then dissolves slowly into the water while you exhale. Ink mountains in the mist behind,
bamboo in front swaying with the breath, and a dawn light that brightens as you inhale and fades as you
exhale.
usage: render_r03.py out.mp4 frames_dir | render_r03.py --still i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts", "sm", "package", "files")
SERIF = os.path.join(FONTS, "shippori-mincho-b1-latin-800-normal.woff")
SERIF6 = os.path.join(FONTS, "shippori-mincho-b1-latin-600-normal.woff")

W, H, FPS, NF, LOOP, CYC = 1080, 1920, 30, 540, 18.0, 9.0
TAU = 2 * math.pi
PHASES = [(0.0, 2.0, "INHALA"), (2.0, 3.0, "UN POCO MÁS"), (3.0, 9.0, "EXHALA LENTO")]

PAPER = np.array((0.955, 0.930, 0.862), np.float32)
INK = np.array((0.060, 0.058, 0.066), np.float32)
PEACH = np.array((0.990, 0.800, 0.640), np.float32)
ROSE = np.array((0.960, 0.680, 0.600), np.float32)
VERM = np.array((0.800, 0.220, 0.130), np.float32)

SHORE = 1182
POND_Y = 1500                 # where the drop meets the water
SQ = 0.46                     # perspective squash of the pond
RMAX = 300.0


class ST:
    pass


def t_of(i):
    return 0.0 if i == NF - 1 else i / FPS


def sms(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def breath(t):
    """0 = empty lungs, 1 = full; continuous, periodic in 9 s"""
    u = t % CYC
    if u < 2.0:
        return 0.7 * (0.5 - 0.5 * math.cos(math.pi * u / 2.0))
    if u < 3.0:
        return 0.7 + 0.3 * (0.5 - 0.5 * math.cos(math.pi * (u - 2.0)))
    return 0.5 + 0.5 * math.cos(math.pi * (u - 3.0) / 6.0)


def phase(t):
    u = t % CYC
    for k, (a, b, w) in enumerate(PHASES):
        if a <= u < b:
            return w, int(round(b - a)) - int((u - a) // 1)
    return PHASES[0][2], 2


def blur(a, sigma):
    a = np.asarray(a, np.float32)
    if a.ndim == 3:
        return np.stack([blur(a[..., c], sigma) for c in range(a.shape[2])], -1)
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


def shift_x(arr, dx):
    i = math.floor(dx)
    f = dx - i
    w = arr.shape[1]
    idx = np.clip(np.arange(w) - i, 0, w - 1)
    idx2 = np.clip(np.arange(w) - i - 1, 0, w - 1)
    return arr[:, idx] * (1 - f) + arr[:, idx2] * f


def ink_on(img, dens, y0=0, x0=0, col=INK):
    """lay ink of density dens (0..1) on the image region"""
    h, w = dens.shape
    reg = img[y0:y0 + h, x0:x0 + w]
    reg[:] = reg * (1 - dens[..., None]) + col * dens[..., None]


# ------------------------------------------------------------------ static art
def ridge(x, base, peaks, rng, rough=14):
    y = np.full_like(x, base, dtype=np.float32)
    for (px, ph, pw) in peaks:
        y = np.minimum(y, base - ph * np.exp(-((x - px) / pw) ** 2) ** 0.8)
    n = np.interp(x, np.linspace(0, x.max() + 1, 60), rng.normal(0, 1, 60))
    n2 = np.interp(x, np.linspace(0, x.max() + 1, 240), rng.normal(0, 1, 240))
    return y + rough * n + rough * 0.4 * n2


def mountain_layer(y_top, y_bot, prof, dens, fade, rng, wp):
    h = y_bot - y_top
    Y = (np.arange(h, dtype=np.float32) + y_top)[:, None]
    m = np.clip(Y - prof[None, :] + 0.5, 0, 1)
    depth = np.clip((Y - prof[None, :]) / fade, 0, 1)
    tex = pnoise(h, wp, 1.2, 9, rng) * 0.5 + pnoise(h, wp, 6, 6, rng) * 0.5      # vertical texture strokes
    cun = np.clip(pnoise(h, wp, 0.8, 4, rng), 0, None) * np.clip(1 - depth * 1.3, 0, 1)
    d = m * (1 - depth) ** 1.4 * (0.78 + 0.22 * tex) + 0.25 * m * cun * (1 - depth)
    edge = m * np.clip(1 - (Y - prof[None, :]) / 7, 0, 1)                         # the wet edge of the wash
    d = np.clip(d * dens + edge * dens * 0.5, 0, 1)
    return d.astype(np.float32)


def build_back(rng):
    wp = W + 40
    x = np.arange(wp, dtype=np.float32)
    # sky: paper with a dawn wash that the light scales
    Y = np.arange(H, dtype=np.float32)[:, None]
    ST.dawn = np.clip(1 - np.abs(Y - 1060) / 420, 0, 1) ** 1.6 * np.ones((1, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ST.sun_c = (792.0, 1016.0)
    rr = np.sqrt((xx - ST.sun_c[0]) ** 2 + (yy - ST.sun_c[1]) ** 2)
    ST.sun_disc = np.clip(58 - rr + 0.5, 0, 1).astype(np.float32)
    ST.sun_glow = np.exp(-(rr / 230) ** 2).astype(np.float32)
    # far range, mid range, near banks
    far_p = ridge(x, 1150, [(150, 230, 160), (430, 300, 120), (560, 210, 90), (860, 270, 170), (1060, 180, 120)], rng, 8)
    ST.far = mountain_layer(800, SHORE, far_p, 0.30, 170, rng, wp)
    mid_p = ridge(x, 1175, [(60, 150, 110), (300, 120, 140), (720, 170, 120), (930, 110, 90)], rng, 6)
    ST.mid = mountain_layer(960, SHORE, mid_p, 0.55, 120, rng, wp)
    bank_p = ridge(x, SHORE + 2, [(70, 34, 120), (250, 16, 90), (880, 26, 110), (1040, 40, 90)], rng, 3)
    ST.bank = mountain_layer(1100, SHORE + 8, bank_p, 0.82, 40, rng, wp)
    # reflections in the pond: flipped and softened
    def refl(layer, y_top, k):
        h = layer.shape[0]
        full = np.zeros((SHORE - y_top, wp), np.float32)
        full[:] = layer[:SHORE - y_top]
        fl = full[::-1]
        out = np.zeros((360, wp), np.float32)
        n = min(360, fl.shape[0])
        out[:n] = fl[:n]
        return blur(out, 2.5) * k
    ST.refl = np.maximum(refl(ST.far, 800, 0.45), refl(ST.mid, 960, 0.55))
    # mist bands (periodic noise so they can drift)
    ST.mist = []
    for (y0, h, a) in ((930, 120, 0.55), (1060, 140, 0.75), (1150, 70, 0.6)):
        n = np.clip(pnoise(h, W, 8, 70, rng) * 0.5 + 0.55, 0, 1)
        env = np.sin(np.linspace(0, math.pi, h)) ** 1.5
        ST.mist.append((y0, (n * env[:, None] * a).astype(np.float32)))
    # paper fibres
    fib = pnoise(H, W, 0.6, 3.0, rng) * 0.5 + pnoise(H, W, 2, 2, rng) * 0.5
    ST.paper = (1 + 0.022 * fib).astype(np.float32)
    # pond: faint ripple strokes (periodic in x so they drift)
    pr = np.zeros((H - SHORE, W), np.float32)
    for k in range(70):
        y = SHORE + 10 + (rng.uniform(0, 1) ** 1.4) * (H - SHORE - 20)
        L = rng.uniform(60, 260) * (0.5 + (y - SHORE) / (H - SHORE))
        x0 = rng.uniform(0, W)
        th = 1.0 + 2.0 * (y - SHORE) / (H - SHORE)
        xs = np.arange(W, dtype=np.float32)
        dxw = (xs - x0 + W / 2) % W - W / 2
        prof = np.clip(1 - np.abs(dxw) / (L / 2), 0, 1) ** 0.6
        yy_ = np.arange(H - SHORE, dtype=np.float32)[:, None] + SHORE
        pr += np.exp(-((yy_ - y) / th) ** 2) * prof[None, :] * rng.uniform(0.05, 0.14)
    ST.ripples = np.clip(pr, 0, 0.3)
    ST.wp = wp


def build_bamboo(rng):
    """stalk and leaf geometry in local coordinates; drawn every frame with the sway"""
    stalks = []
    # left clump: leaning out of the frame
    for (bx, tx, ty, w) in ((150, -90, 940, 30), (236, -10, 1010, 24), (70, -150, 1080, 34)):
        stalks.append(dict(base=(bx, 1960), top=(tx, ty), w=w, side=-1))
    # right stalk with the branch that drips
    stalks.append(dict(base=(985, 1960), top=(1160, 980), w=32, side=1))
    leaves = []
    def leaf_cluster(px, py, ang0, n, L, spread):
        for k in range(n):
            a = ang0 + spread * (k / max(1, n - 1) - 0.5) + rng.normal(0, 0.1)
            leaves.append((px, py, a, L * rng.uniform(0.75, 1.1), L * rng.uniform(0.09, 0.12)))
    leaf_cluster(120, 1120, 0.35, 5, 170, 1.4)
    leaf_cluster(60, 1290, 0.55, 4, 150, 1.2)
    leaf_cluster(205, 1240, 0.9, 4, 130, 1.0)
    leaf_cluster(170, 1420, 1.15, 3, 120, 0.9)
    leaf_cluster(1060, 1250, math.pi - 0.4, 4, 160, 1.1)
    leaf_cluster(1030, 1420, math.pi - 0.9, 3, 130, 0.8)
    # the drip branch: from the right stalk to a leaf tip above the pond
    br = [(1012, 1352), (880, 1290), (760, 1258), (668, 1246)]
    for (px, py), a in ((br[1], math.pi + 0.25), (br[2], math.pi - 0.55), (br[2], math.pi + 0.35)):
        leaves.append((px, py, a, rng.uniform(110, 140), 13))
    ST.stalks, ST.leaves, ST.branch = stalks, leaves, br
    ST.tip_leaf = (668, 1246, math.pi - 0.30, 118, 15)       # its tip is the drip point


def rot(p, c, a):
    s, co = math.sin(a), math.cos(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * co - y * s, c[1] + x * s + y * co)


def sway(t):
    b = breath(t)
    return -0.020 * b + 0.004 * math.sin(TAU * 2 * t / LOOP + 0.7)


def leaf_poly(px, py, a, L, w):
    pts = []
    for u in np.linspace(0, 1, 9):
        x = px + math.cos(a) * L * u
        y = py + math.sin(a) * L * u + 0.10 * L * u * u              # leaves droop a little
        ww = w * math.sin(math.pi * min(1, u * 1.15) ** 0.8) if u < 0.87 else w * (1 - u) * 3
        nx, ny = -math.sin(a), math.cos(a)
        pts.append(((x + nx * ww / 2, y + ny * ww / 2), (x - nx * ww / 2, y - ny * ww / 2)))
    tip = (px + math.cos(a) * L, py + math.sin(a) * L + 0.10 * L)
    return [p[0] for p in pts] + [p[1] for p in pts[::-1]], tip


def draw_bamboo(t):
    """returns (y0, ink density) of the bamboo and the drip point"""
    y0 = 880
    h = H - y0
    sc = 2
    im = Image.new("L", (W * sc, h * sc), 0)
    d = ImageDraw.Draw(im)
    def P(p):
        return (p[0] * sc, (p[1] - y0) * sc)
    a_l = sway(t) * 1.0
    a_r = -sway(t) * 0.8
    tip = None
    for st in ST.stalks:
        c = st["base"]
        a = a_l if st["side"] < 0 else a_r
        b, tp = st["base"], st["top"]
        n = 7
        for k in range(n):
            u0, u1 = k / n + 0.010, (k + 1) / n - 0.010
            p0 = rot((b[0] + (tp[0] - b[0]) * u0, b[1] + (tp[1] - b[1]) * u0), c, a)
            p1 = rot((b[0] + (tp[0] - b[0]) * u1, b[1] + (tp[1] - b[1]) * u1), c, a)
            w = st["w"] * (1 - 0.25 * u0)
            d.line([P(p0), P(p1)], fill=235, width=int(w * sc))
            # node: a darker knot
            pn = rot((b[0] + (tp[0] - b[0]) * (u1 + 0.006), b[1] + (tp[1] - b[1]) * (u1 + 0.006)), c, a)
            x, y = P(pn)
            r = w * sc * 0.62
            d.ellipse([x - r, y - r * 0.32, x + r, y + r * 0.32], fill=255)
    cl, cr = ST.stalks[0]["base"], ST.stalks[3]["base"]
    for (px, py, a, L, w) in ST.leaves:
        side_c = cl if px < 540 else cr
        aa = a_l if px < 540 else a_r
        q = rot((px, py), side_c, aa)
        poly, _ = leaf_poly(q[0], q[1], a + aa, L, w)
        d.polygon([P(p) for p in poly], fill=250)
    # the drip branch and its tip leaf
    br = [rot(p, cr, a_r) for p in ST.branch]
    for k in range(len(br) - 1):
        d.line([P(br[k]), P(br[k + 1])], fill=245, width=int((7 - 1.5 * k) * sc))
    px, py, a, L, w = ST.tip_leaf
    q = rot((px, py), cr, a_r)
    poly, tip = leaf_poly(q[0], q[1], a + a_r, L, w)
    d.polygon([P(p) for p in poly], fill=250)
    m = np.asarray(im, np.float32).reshape(h, sc, W, sc).mean(axis=(1, 3)) / 255
    return y0, m, tip


def drip_point(t):
    # the drop leaves the tip: the scene geometry at the release time (identical in both breaths)
    return draw_bamboo(t)[2]


# ------------------------------------------------------------------ the ink drop
T_REL = 8.55                                     # the drop leaves the leaf


def bloom_radius(u):
    r1 = 0.60 * RMAX
    if u < 2.0:
        return r1 * (1 - (1 - u / 2.0) ** 1.8)
    if u < 3.0:
        return r1 + (RMAX - r1) * (1 - (1 - (u - 2.0)) ** 2.2)
    return RMAX * (1 + 0.42 * sms((u - 3.0) / 6.0))


def build_bloom(rng):
    bx0, by0, bw, bh = 20, 1290, 1040, 440
    ST.bbox = (bx0, by0, bw, bh)
    cx, cy = ST.drop_x, POND_Y
    yy, xx = np.mgrid[by0:by0 + bh, bx0:bx0 + bw].astype(np.float32)
    ST.b_dx, ST.b_dy = (xx - cx).astype(np.float32), ((yy - cy) / SQ).astype(np.float32)
    ST.b_w1 = (pnoise(bh, bw, 22, 22, rng), pnoise(bh, bw, 22, 22, rng))
    ST.b_w2 = (pnoise(bh, bw, 8, 8, rng), pnoise(bh, bw, 8, 8, rng))
    ST.b_low = pnoise(bh, bw, 30, 30, rng)
    ST.b_smoke = pnoise(bh, bw, 12, 12, rng)
    K = 8
    ST.lobes = [(TAU * k / K + rng.uniform(-0.25, 0.25), rng.uniform(0.42, 0.62), rng.uniform(0.33, 0.47)) for k in range(K)]


def bloom_density(u):
    r = bloom_radius(u)
    if r < 1.0:
        return None
    diss = sms((u - 3.0) / 6.0) if u >= 3 else 0.0
    A1 = r * (0.06 + 0.12 * diss)
    A2 = r * (0.02 + 0.03 * diss)
    X = ST.b_dx + ST.b_w1[0] * A1 + ST.b_w2[0] * A2
    Y = ST.b_dy + ST.b_w1[1] * A1 + ST.b_w2[1] * A2
    rho = np.sqrt(X * X + Y * Y)
    th = np.arctan2(Y, X)
    petal = 1 + 0.10 * np.cos(5 * th + 0.6) + 0.06 * np.cos(8 * th + 2.0)
    edge = 4 + 0.025 * r + 55 * diss
    body = sm((r * petal - rho) / edge)
    lob = np.zeros_like(rho)
    rim = np.zeros_like(rho)
    rw = 2.5 + 0.022 * r + 22 * diss
    for (ang, dk, sk) in ST.lobes:
        cxk, cyk, rk = math.cos(ang) * dk * r, math.sin(ang) * dk * r, sk * r
        dist = np.sqrt((X - cxk) ** 2 + (Y - cyk) ** 2)
        lob = np.maximum(lob, sm((rk - dist) / edge))
        rim = np.maximum(rim, np.exp(-((dist - rk) / rw) ** 2))
    outer = np.exp(-((rho - r * petal) / rw) ** 2)
    swirl = th + 0.9 * ST.b_low * (0.3 + diss) + 0.8 * rho / (0.9 * r + 1)
    ten = (1 - np.abs(np.sin(7 * swirl))) ** 8 * sm((r * 1.02 - rho) / (2 * edge)) * sm((rho - 0.22 * r) / 20)
    core = np.exp(-(rho / (0.16 * r + 9)) ** 2)
    push = 0.0
    if u < 0.6:
        push = 1.0 - u / 0.6
    if 2.0 <= u < 2.8:
        push = 0.9 * (1 - (u - 2.0) / 0.8)
    shape = np.maximum(body, lob)
    wet = (1 - diss) ** 1.5
    dens = (0.16 * body + 0.26 * lob) * (0.8 + 0.2 * ST.b_low) \
        + 0.47 * np.maximum(rim * shape, outer) * sm((r * 1.12 - rho) / edge) * wet \
        + 0.32 * ten * wet + core * (0.30 + 0.55 * push)
    if diss > 0:
        dens = dens * (1 - 0.5 * diss) + shape * (0.30 + 0.25 * ST.b_smoke) * diss * 0.9
    amp = 1.0 if u < 3 else (1 - sms((u - 3.0) / 5.8)) ** 1.15
    return np.clip(dens * amp, 0, 0.93).astype(np.float32)


def draw_drop_and_rings(img, t, tip_now):
    u = t % CYC
    cx = ST.drop_x
    # the bead swelling at the leaf tip (it moves with the leaf), then the fall
    tx, ty = tip_now if u < T_REL else ST.tip
    yy, xx = np.ogrid[0:H, 0:W]
    def blob(x, y, rx, ry, dens):
        x0, x1 = int(x - rx - 3), int(x + rx + 4)
        y0, y1 = int(y - ry - 3), int(y + ry + 4)
        Y, X = np.ogrid[y0:y1, x0:x1]
        dd = np.sqrt(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2)
        m = np.clip((1 - dd) * min(rx, ry) + 0.5, 0, 1) * dens
        ink_on(img, m.astype(np.float32), y0, x0)
    if 5.4 <= u < T_REL:
        g = sms((u - 5.4) / (T_REL - 5.4 - 0.1))
        r = 1.5 + 6.0 * g
        blob(tx, ty + r * 0.9, r * 0.92, r * 1.05 + 1.5 * g, 0.9)
    if u >= T_REL:
        f = (u - T_REL) / (CYC - T_REL)
        y = ty + 6 + (POND_Y - ty - 6) * f * f
        stretch = 1 + 0.9 * f
        blob(tx + (cx - tx) * f, y, 6.0 / stretch ** 0.4, 6.0 * stretch, 0.92)
    # impact: a tiny crown of droplets, and rings spreading on the water
    if u < 0.45:
        for k in range(9):
            a = math.pi * (0.1 + 0.8 * k / 8)
            s = u / 0.45
            x = cx + math.cos(a) * 26 * s * (1 + 0.2 * (k % 3))
            y = POND_Y - math.sin(a) * 70 * s * (1 - s) * (0.7 + 0.3 * (k % 2))
            blob(x, y, 2.6 * (1 - 0.5 * s), 2.6 * (1 - 0.5 * s), 0.85 * (1 - s * 0.6))
    rings = [(0.0, 1.0), (0.22, 0.6), (2.0, 0.45)]
    y0, y1 = POND_Y - 160, POND_Y + 160
    Y, X = np.ogrid[y0:y1, 0:W]
    dist = np.sqrt((X - cx) ** 2 + ((Y - POND_Y) / SQ) ** 2)
    acc = np.zeros((y1 - y0, W), np.float32)
    for (t0, k) in rings:
        du = u - t0
        if 0 <= du < 3.2:
            R = 14 + 150 * du ** 0.8
            a = k * (1 - du / 3.2) ** 1.5 * 0.45
            acc += np.exp(-((dist - R) / (2.2 + 1.5 * du)) ** 2) * a
    if acc.max() > 0.003:
        ink_on(img, np.clip(acc, 0, 0.6), y0, 0)


# ------------------------------------------------------------------ text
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


def build_text(rng):
    ST.hook = text_mask("EL SUSPIRO QUE TE CALMA", SERIF, 52, 540, 196, track=4)
    ST.sub = text_mask("suspiro doble  2 · 1 · 6", SERIF6, 34, 540, 252)
    ST.sig = text_mask("— Alquimia Visual", SERIF6, 28, 540, 1830)
    ST.seal = np.zeros((H, W), np.float32)
    ST.seal[268:316, 868:916] = 1.0
    ST.seal_t = text_mask("AV", SERIF, 24, 892, 301)
    allh = np.maximum(np.maximum(ST.hook, ST.sub), ST.seal)
    ST.hook_halo = dilate(allh, 7) * 0.85
    ST.sig_halo = dilate(ST.sig, 5) * 0.8
    # brush rule under the hook
    rule = np.zeros((H, W), np.float32)
    xs = np.arange(330, 750)
    for x in xs:
        u = (x - 330) / 420
        w = 2.2 * math.sin(math.pi * u) ** 0.6 + 0.3
        rule[int(216 - w):int(216 + w) + 1, x] = 0.9
    ST.rule = blur(rule, 0.7)
    # phase words: one size for all, the largest that fits the safe zone (>= 96 px)
    f = ImageFont.truetype(SERIF, 200)
    trk = 3
    wmax = max(f.getlength(w) + trk * (len(w) - 1) * 200 / 100 for _, _, w in PHASES)
    size = int(min(124, 880 / wmax * 200))
    ST.word_size = size
    ST.words = {}
    for _, _, w_ in PHASES:
        m = text_mask(w_, SERIF, size, 540, 700, track=trk)
        ST.words[w_] = (m, dilate(m, 8), blur(m, 26))
    ST.digits = {d_: text_mask(str(d_), SERIF, 112, 540, 902) for d_ in range(1, 7)}
    # enso: a brush circle around the counter, with dry-brush texture and an open end
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = 540.0, 862.0
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    th = (np.arctan2(yy - cy, xx - cx) + math.pi * 0.62) % TAU
    u = th / TAU
    wdt = 4 + 9 * np.clip(np.sin(np.pi * np.clip(u / 0.93, 0, 1)), 0, 1) ** 0.7
    rad = 84 + 3 * np.sin(u * 7)
    ring = np.clip(wdt / 2 - np.abs(rr - rad) + 0.5, 0, 1) * (u < 0.93)
    dry = np.clip(0.75 + 0.5 * pnoise(H, W, 0.7, 0.7, rng), 0, 1)
    ST.enso = (ring * (0.65 + 0.35 * dry) * (1 - 0.35 * np.clip((u - 0.75) / 0.18, 0, 1))).astype(np.float32)
    ST.disc = np.clip(80 - rr + 0.5, 0, 1).astype(np.float32)


# ------------------------------------------------------------------ frame
def init():
    rng = np.random.default_rng(303)
    build_back(rng)
    build_bamboo(rng)
    ST.tip = drip_point(T_REL)
    ST.drop_x = ST.tip[0]
    build_bloom(rng)
    build_text(rng)


def render_frame(i):
    t = t_of(i)
    b = breath(t)
    u = t % CYC
    c = math.sin(TAU * t / LOOP)
    # paper sky with the dawn: brighter as you inhale
    light = 0.25 + 0.75 * b
    img = np.broadcast_to(PAPER, (H, W, 3)).copy()
    dawn = ST.dawn[..., None]
    warm = PEACH * 0.55 + ROSE * 0.45
    img = img * (1 - dawn * 0.42 * light) + warm * dawn * 0.42 * light
    img += ST.sun_glow[..., None] * np.array((0.05, 0.0, -0.06), np.float32) * light
    sd = ST.sun_disc * (0.30 + 0.45 * light)
    img = img * (1 - sd[..., None]) + (VERM * 1.08) * sd[..., None]
    # far range, mist, mid range, mist, banks (each drifting at its own pace)
    P = 20
    def put(layer, y0, dx, k=1.0):
        sh = shift_x(layer, dx)[:, P:P + W]
        ink_on(img, sh * k, y0)
    put(ST.far, 800, 3.0 * c, 0.95 - 0.15 * b)
    for k, (y0, m) in enumerate(ST.mist[:2]):
        sh = np.roll(m, int(round((60 if k == 0 else -45) * math.sin(TAU * t / LOOP + k))), axis=1)
        reg = img[y0:y0 + m.shape[0]]
        reg[:] = reg * (1 - sh[..., None] * (0.75 + 0.2 * b)) + (PAPER * 1.01) * sh[..., None] * (0.75 + 0.2 * b)
    put(ST.mid, 960, 7.0 * c)
    y0, m = ST.mist[2]
    sh = np.roll(m, int(round(30 * math.sin(TAU * t / LOOP + 2))), axis=1)
    reg = img[y0:y0 + m.shape[0]]
    reg[:] = reg * (1 - sh[..., None] * 0.7) + PAPER * sh[..., None] * 0.7
    put(ST.bank, 1100, 11.0 * c)
    # pond: reflections that waver, ripple strokes that drift, the sun's reflection
    rf = shift_x(ST.refl, 9.0 * c)[:, P:P + W]
    wav = np.arange(360, dtype=np.float32)
    off = (3 * np.sin(wav / 7 + TAU * 2 * t / LOOP)).astype(int)
    rf = np.stack([np.roll(rf[j], off[j]) for j in range(360)])
    ink_on(img, rf * (1 - np.arange(360, dtype=np.float32)[:, None] / 420), SHORE)
    sr = np.exp(-((np.arange(W, dtype=np.float32) - ST.sun_c[0] - 9 * c) / 40) ** 2)[None, :] * \
        np.exp(-(np.arange(200, dtype=np.float32)[:, None] / 120)) * (0.5 + 0.5 * np.sin(np.arange(200)[:, None] * 0.9 + TAU * 3 * t / LOOP)) ** 2
    img[SHORE:SHORE + 200] += sr[..., None] * np.array((0.04, -0.03, -0.07), np.float32) * light
    rp = shift_x(ST.ripples, 14 * math.sin(TAU * t / LOOP + 1.3))
    ink_on(img, rp * 0.8, SHORE)
    # the ink drop and its bloom
    dens = bloom_density(u)
    if dens is not None:
        bx0, by0, bw, bh = ST.bbox
        ink_on(img, dens, by0, bx0)
    y0, m, tip_now = draw_bamboo(t)
    draw_drop_and_rings(img, t, tip_now)
    # bamboo in front, swaying with the breath
    ink_on(img, m * 0.9, y0, col=INK * 1.1)
    # paper texture and light
    img *= ST.paper[..., None]
    img *= 0.95 + 0.06 * b
    # ---- text
    img[:] = img * (1 - ST.hook_halo[..., None]) + PAPER * ST.hook_halo[..., None]
    for msk, col in ((ST.hook, INK), (ST.sub, INK * 1.6), (ST.rule, INK * 1.2), (ST.seal, VERM)):
        img[:] = img * (1 - msk[..., None]) + col * msk[..., None]
    img[:] = img * (1 - ST.seal_t[..., None]) + PAPER * ST.seal_t[..., None]
    img[:] = img * (1 - ST.sig_halo[..., None]) + PAPER * ST.sig_halo[..., None]
    img[:] = img * (1 - ST.sig[..., None]) + INK * 1.5 * ST.sig[..., None]
    word, cnt = phase(t)
    m, halo, soft = ST.words[word]
    img[:] = img * (1 - soft[..., None] * 0.35) + PAPER * soft[..., None] * 0.35
    img[:] = img * (1 - halo[..., None]) + PAPER * halo[..., None]
    img[:] = img * (1 - m[..., None]) + INK * m[..., None]
    img[:] = img * (1 - ST.disc[..., None] * 0.9) + PAPER * ST.disc[..., None] * 0.9
    img[:] = img * (1 - ST.enso[..., None]) + INK * ST.enso[..., None]
    dm = ST.digits[cnt]
    img[:] = img * (1 - dm[..., None]) + VERM * dm[..., None]
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


KEYS = (0, 60, 90, 270, 330, 360, 539)


def main():
    init()
    if sys.argv[1] == "--still":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, "stills", f"still_{i:03d}.png"))
        return
    out, frames_dir = sys.argv[1], sys.argv[2]
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "18", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:" + "+".join(f"eq(n,{k})" for k in KEYS),
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 30, 59, 60, 75, 89, 90, 150, 240, 262, 269, 270, 330, 360, 538, 539):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 90 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
