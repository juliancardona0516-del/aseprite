#!/usr/bin/env python3
"""Alquimia Visual - especial Telescopio Roman. 1080x1920, 30 fps, 15 s (450 frames), perfect loop.

Base: the user's photo (assets/roman_nebula.jpg, NASA / Nancy Grace Roman Space Telescope). Every style is
computed from that photo's own colours and shapes:
  0-2.5 s photo (slow zoom, twinkling stars) -> 2.5 Firefly Pointillism -> 5 Watercolor Brush ->
  7.5 Oil Impasto (thick colour strokes along the nebula's currents, lit by a moving light) -> 10 Stained Glass -> 12.5 back to the photo.
Each change is a wave of light born at the bright star (~630, 690) that runs out to the edges.
Frame i shows a = (i % 449) * 15 / 449: frame 449 is rendered at a = 0 and is identical to frame 0.
usage: render_roman.py photo.jpg out.mp4 frames_dir | --still photo.jpg i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CG = os.path.join(HERE, "..", "fonts", "cg", "package", "files")
W, H, FPS, NF, LOOP = 1080, 1920, 30, 450, 15.0
TAU = 2 * math.pi
T_TR = [2.5, 5.0, 7.5, 10.0, 12.5]          # transitions: style k -> k+1
TR_D = 1.7                                   # duration of the light wave


def a_of(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def blur(a, sigma):
    a = np.asarray(a, np.float32)
    if a.ndim == 3:
        return np.stack([blur(a[..., c], sigma) for c in range(a.shape[2])], -1)
    pad = int(3 * sigma) + 2
    p = np.pad(a, pad, mode="reflect")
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


def lum(img):
    return (img @ np.array((0.299, 0.587, 0.114), np.float32)).astype(np.float32)


def maxfilt(a, r):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx or dy:
                out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out


class State:
    pass


ST = State()


# ------------------------------------------------------------------ analysis of the photo
def analyse(src, rng):
    L = lum(src)
    hp = L - blur(L, 4)
    mx = maxfilt(hp, 3)
    cand = np.argwhere((hp >= mx) & (hp > 0.05))
    vals = hp[cand[:, 0], cand[:, 1]]
    order = np.argsort(vals)[::-1]
    cand, vals = cand[order], vals[order]
    ST.stars = [(int(x), int(y), float(v), src[y, x].copy()) for (y, x), v in zip(cand[:500], vals[:500])]
    # the bright star near (630, 690)
    Lb = blur(L, 3)
    win = Lb[640:740, 580:680]
    yy, xx = np.unravel_index(np.argmax(win), win.shape)
    ST.cx, ST.cy = 580 + xx, 640 + yy
    # starless versions (stars painted over with their surroundings)
    m = np.clip((hp - 0.03) / 0.05, 0, 1)
    m = np.clip(blur(m, 2.0) * 3, 0, 1)
    sl = src.copy()
    for s in (4, 8):
        sl = sl * (1 - m[..., None]) + blur(sl, s) * m[..., None]
    ST.starless = sl
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    ST.dist = np.sqrt((X - ST.cx) ** 2 + (Y - ST.cy) ** 2).astype(np.float32)
    ST.theta = np.arctan2(Y - ST.cy, X - ST.cx).astype(np.float32)
    ST.Y, ST.X = Y, X


def sprite(sig, n=None):
    r = int(math.ceil(sig * 3.2)) if n is None else n
    k = np.arange(-r, r + 1, dtype=np.float32)
    return np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * sig * sig)).astype(np.float32)


def splat(img, x, y, spr, col, amp):
    r = spr.shape[0] // 2
    xi, yi = int(round(x)), int(round(y))
    x0, x1, y0, y1 = xi - r, xi + r + 1, yi - r, yi + r + 1
    if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
        return
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = spr.shape[1] - max(0, x1 - W), spr.shape[0] - max(0, y1 - H)
    img[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] += spr[sy0:sy1, sx0:sx1, None] * (np.asarray(col, np.float32) * amp)


# ------------------------------------------------------------------ styles
def build_pointillism(src, rng):
    col = blur(src, 2.5)
    L = lum(col)
    groups = [np.zeros((H, W, 3), np.float32) for _ in range(4)]
    cache = {}
    sp = 12.0
    for y in np.arange(6, H, sp):
        for x in np.arange(6, W, sp):
            xx = x + rng.uniform(-4.5, 4.5)
            yy = y + rng.uniform(-4.5, 4.5)
            xi, yi = int(min(W - 1, max(0, xx))), int(min(H - 1, max(0, yy)))
            l = float(L[yi, xi])
            if l < 0.035 and rng.random() < 0.6:
                continue
            c = np.clip(col[yi, xi] * 1.7 + 0.03, 0, 1.4)
            rad = 1.0 + 3.6 * math.sqrt(min(1.0, l * 1.6))
            q = round(rad * 2) / 2
            if q not in cache:
                cache[q] = (sprite(q * 0.55), sprite(q * 1.8))
            core, halo = cache[q]
            g = groups[int(rng.integers(0, 4))]
            splat(g, xx, yy, core, c, 1.0)
            splat(g, xx, yy, halo, c, 0.16)
    # the true stars of the photo as larger fireflies
    for k, (x, y, v, c) in enumerate(ST.stars[:160]):
        q = 2.0 + 6 * min(1.0, v * 2)
        g = groups[k % 4]
        splat(g, x, y, sprite(q * 0.5), np.clip(c * 1.2, 0, 1.2), 1.0)
        splat(g, x, y, sprite(q * 2.2), np.clip(c, 0, 1), 0.25)
    ST.pt_groups = groups
    ST.pt_bg = blur(src, 10) * 0.16


def build_watercolor(rng):
    paper = np.array((0.975, 0.950, 0.895), np.float32)
    fib = pnoise(H, W, 0.8, 0.8, rng) * 0.6 + pnoise(H, W, 3, 3, rng) * 0.4
    ST.paper_tex = (1 + 0.025 * fib).astype(np.float32)
    gran = pnoise(H, W, 3.0, 3.0, rng)
    blotch = pnoise(H // 4, W // 4, 6, 6, rng)
    blotch = np.asarray(Image.fromarray(blotch).resize((W, H), Image.BILINEAR))
    sl = ST.starless
    out = []
    for sig, spread in ((6.0, 1.0), (15.0, 1.12)):
        wc = blur(sl, sig)
        lw = lum(wc)
        lmax = np.maximum(lw, 0.035)[..., None]
        hue = np.clip(wc / lmax * 0.48, 0, 1)
        g = lum(hue)[..., None]
        hue = np.clip(g + (hue - g) * 1.55, 0, 1)
        d = np.clip((lw - 0.05) / 0.40, 0, 1) ** 0.85
        d = np.clip(d * spread + 0.06 * blotch, 0, 1)
        dq = np.floor(d * 5) / 5
        d = 0.55 * d + 0.45 * blur(dq, 2.5)
        edge = np.clip(np.abs(d - blur(d, 7)) * 4.5, 0, 1)                    # pigment pooling at the edges
        dens = np.clip(0.05 + 0.92 * d + 0.35 * edge, 0, 1) * (1 + 0.05 * gran)
        img = paper[None, None] * (1 - dens[..., None] * (1 - hue))
        img = img * (1 - 0.25 * edge[..., None] * dens[..., None])
        out.append((img * ST.paper_tex[..., None]).astype(np.float32))
    # masking-fluid stars: little paper-white spots
    for k, (x, y, v, c) in enumerate(ST.stars[:120]):
        r = 1.5 + 4.5 * min(1.0, v * 2)
        spr = np.clip(r + 0.5 - np.sqrt(np.add.outer(np.arange(-8, 9) ** 2, np.arange(-8, 9) ** 2)), 0, 1).astype(np.float32)
        for img in out:
            y0, x0 = y - 8, x - 8
            if 0 <= y0 and y0 + 17 <= H and 0 <= x0 and x0 + 17 <= W:
                reg = img[y0:y0 + 17, x0:x0 + 17]
                reg[:] = reg * (1 - spr[..., None]) + paper * spr[..., None]
    ST.wc = out


def bilin(img, x, y):
    x = np.clip(x, 0, W - 1.001)
    y = np.clip(y, 0, H - 1.001)
    x0 = x.astype(np.int32)
    y0 = y.astype(np.int32)
    fx, fy = x - x0, y - y0
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def lic(tex, vx, vy, n):
    """line-integral convolution of tex along the line field (vx, vy), n steps each way (triangle weights)"""
    acc = tex * float(n + 1)
    wsum = float(n + 1)
    for sgn in (1.0, -1.0):
        x, y = ST.X.copy(), ST.Y.copy()
        px, py = vx * sgn, vy * sgn
        for s in range(1, n + 1):
            x = x + px
            y = y + py
            w = float(n + 1 - s)
            acc = acc + bilin(tex, x, y) * w
            wsum += w
            qx, qy = bilin(vx, x, y), bilin(vy, x, y)
            flip = np.sign(qx * px + qy * py + 1e-6)                  # a line field has no sign: keep going forward
            qn = np.sqrt(qx * qx + qy * qy) + 1e-6
            px, py = qx / qn * flip, qy / qn * flip
    return (acc / wsum).astype(np.float32)


def build_oil(src, rng):
    """Oil impasto: thick, saturated brush strokes that follow the nebula's own currents, lit by a moving light"""
    L = blur(lum(src), 5.0)
    gy, gx = np.gradient(L)
    jxx, jxy, jyy = blur(gx * gx, 14), blur(gx * gy, 14), blur(gy * gy, 14)
    ang = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + math.pi / 2                    # along the cloud contours
    coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy + 1e-9)
    na = pnoise(H // 4, W // 4, 9, 9, rng) * 1.3
    na = np.asarray(Image.fromarray(na).resize((W, H), Image.BILINEAR))
    w = np.clip(coh * 2.2, 0, 1) * np.clip((jxx + jyy) / np.percentile(jxx + jyy, 60), 0, 1)
    c2 = w * np.cos(2 * ang) + (1 - w) * np.cos(2 * na)                       # blend as double angles
    s2 = w * np.sin(2 * ang) + (1 - w) * np.sin(2 * na)
    c2, s2 = blur(c2, 6), blur(s2, 6)
    th = 0.5 * np.arctan2(s2, c2)
    vx, vy = np.cos(th).astype(np.float32), np.sin(th).astype(np.float32)
    # stroke texture: bristle streaks + broader dabs
    fine = blur(rng.normal(size=(H, W)).astype(np.float32), 0.9)
    dab = pnoise(H, W, 7, 7, rng)
    bristle = lic(fine, vx, vy, 9)
    bristle = bristle / (bristle.std() + 1e-6)
    dabs = lic(dab, vx, vy, 16)
    dabs = dabs / (dabs.std() + 1e-6)
    # pigment: the photo's colours, lifted and saturated; the dark sky becomes deep ultramarine paint
    col = blur(src, 2.0)
    lc = lum(col)[..., None]
    deep = np.array((0.07, 0.08, 0.26), np.float32)
    col = col * 1.45 + deep * (1 - np.clip(lc * 5, 0, 1))
    g = lum(col)[..., None]
    col = np.clip(g + (col - g) * 1.65, 0, 1.25)
    col = col * (1 + 0.10 * dabs[..., None] + 0.04 * bristle[..., None])
    col = lic(col, vx, vy, 7)                                                   # the brush drags the colour
    # thick light-paint dabs for the brightest stars
    hgt = 0.68 * dabs + 0.32 * bristle
    for (x, y, v, c) in ST.stars[:90]:
        r = 2.5 + 7 * min(1.0, v * 2)
        R = int(r * 1.6) + 2
        k = np.arange(-R, R + 1, dtype=np.float32)
        d = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
        blob = np.clip(1 - (d / r) ** 2, 0, 1).astype(np.float32)
        y0, x0 = y - R, x - R
        if 0 <= y0 and y0 + 2 * R + 1 <= H and 0 <= x0 and x0 + 2 * R + 1 <= W:
            sl = (slice(y0, y0 + 2 * R + 1), slice(x0, x0 + 2 * R + 1))
            lightc = np.clip(c * 0.5 + np.array((0.62, 0.58, 0.48), np.float32), 0, 1.1)
            col[sl] = col[sl] * (1 - blob[..., None]) + lightc * blob[..., None]
            hgt[sl] += blob * 2.2
    canvas = pnoise(H, W, 0.7, 0.7, rng) * 0.25
    hgt = hgt + canvas
    hy, hx = np.gradient(blur(hgt, 0.8))
    s = 1.9
    nx, ny, nz = -hx * s, -hy * s, np.ones_like(hx)
    nn = np.sqrt(nx * nx + ny * ny + 1)
    ST.oil_col = col.astype(np.float32)
    ST.oil_n = (nx / nn).astype(np.float32), (ny / nn).astype(np.float32), (nz / nn).astype(np.float32)


def build_glass(src, rng):
    g = 56.0
    ny, nx = int(H / g) + 2, int(W / g) + 2
    seeds = np.zeros((ny, nx, 2), np.float32)
    for j in range(ny):
        for i in range(nx):
            seeds[j, i] = ((i + rng.uniform(0.15, 0.85)) * g, (j + rng.uniform(0.15, 0.85)) * g)
    X, Y = ST.X, ST.Y
    ci, cj = (X // g).astype(int), (Y // g).astype(int)
    d1 = np.full((H, W), 1e9, np.float32)
    d2 = np.full((H, W), 1e9, np.float32)
    lab = np.zeros((H, W), np.int32)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            jj, ii = np.clip(cj + dj, 0, ny - 1), np.clip(ci + di, 0, nx - 1)
            sx, sy = seeds[jj, ii, 0], seeds[jj, ii, 1]
            d = np.sqrt((X - sx) ** 2 + (Y - sy) ** 2)
            idx = jj * nx + ii
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            lab = np.where(closer, idx, lab)
            d1 = np.where(closer, d, d1)
    n = ny * nx
    cnt = np.bincount(lab.ravel(), minlength=n).astype(np.float32) + 1e-6
    s2 = blur(src, 2.0)
    mean = np.stack([np.bincount(lab.ravel(), s2[..., c].ravel(), minlength=n) / cnt for c in range(3)], -1)
    ml = (mean @ np.array((0.299, 0.587, 0.114)))[:, None]
    mean = np.clip(ml + (mean - ml) * 1.45, 0, 1)
    mean = np.clip(mean * 1.35 + 0.06, 0, 1)
    glass = mean[lab].astype(np.float32)
    shade = 0.80 + 0.28 * (1 - np.clip(d1 / (g * 0.75), 0, 1))
    tex = pnoise(H, W, 2.0, 2.0, rng) * 0.04 + pnoise(H, W, 9, 9, rng) * 0.05
    glass = glass * (shade + tex)[..., None]
    lead = np.clip(1 - (d2 - d1 - 2.2) / 2.5, 0, 1).astype(np.float32)
    leadc = np.array((0.045, 0.04, 0.05), np.float32)
    hl = np.clip(1 - np.abs(d2 - d1 - 5.0) / 1.2, 0, 1) * 0.25
    ST.glass = glass.astype(np.float32)
    ST.lead = lead
    ST.leadc = leadc
    ST.glass_hl = hl.astype(np.float32)
    cx_ = seeds[..., 0].ravel()
    cy_ = seeds[..., 1].ravel()
    ST.cell_dist = np.sqrt((cx_ - ST.cx) ** 2 + (cy_ - ST.cy) ** 2)[lab].astype(np.float32)
    ST.cell_rand = rng.uniform(0, 1, n)[lab].astype(np.float32)


# ------------------------------------------------------------------ style images over time
def style_img(k, a):
    if k in (0, 5):
        img = ST.src.copy()
        for j, (x, y, v, c) in enumerate(ST.stars[:350]):
            n = 2 + (j % 4)
            tw = math.sin(TAU * n * a / LOOP + j * 2.39)
            amp = 0.20 * min(1.0, v * 3) * tw
            spr = ST.spr_s if j > 30 else ST.spr_b
            splat(img, x, y, spr, np.clip(c + 0.2, 0, 1), amp)
        return img
    if k == 1:
        img = ST.pt_bg.copy()
        for g, grp in enumerate(ST.pt_groups):
            w = 0.62 + 0.38 * math.sin(TAU * 6 * a / LOOP + g * math.pi / 2)
            img += grp * w
        return img
    if k == 2:
        u = float(sm((a - 4.6) / 3.2))
        return ST.wc[0] * (1 - u) + ST.wc[1] * u
    if k == 3:
        phi = -2.4 + 1.3 * (a - 7.5) / 5.0                                    # the light slides across the paint
        lx, ly, lz = math.cos(phi) * 0.75, math.sin(phi) * 0.75, 0.66
        hx, hy, hz = lx, ly, lz + 1.0
        hn = math.sqrt(hx * hx + hy * hy + hz * hz)
        nx, ny, nz = ST.oil_n
        dif = nx * lx + ny * ly + nz * lz
        spec = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1) ** 28
        img = ST.oil_col * (0.40 + 0.72 * dif)[..., None] + (0.30 * spec)[..., None]
        img += np.exp(-(ST.dist / 75) ** 2)[..., None] * np.array((1.0, 0.93, 0.75), np.float32) * 0.55
        return img
    if k == 4:
        rot = 0.22 * a
        rays = (0.5 + 0.5 * np.cos(14 * ST.theta + rot)) ** 5 + 0.6 * (0.5 + 0.5 * np.cos(9 * ST.theta - 0.6 * rot + 1)) ** 7
        fall = np.exp(-ST.dist / 700)
        shimmer = 0.06 * np.sin(TAU * ST.cell_rand + 2.1 * a)
        light = 0.82 + (0.9 * rays * fall + 0.55 * np.exp(-(ST.dist / 170) ** 2)) + shimmer
        img = ST.glass * light[..., None]
        img = img + ST.glass_hl[..., None]
        img = img * (1 - ST.lead[..., None]) + ST.leadc * ST.lead[..., None]
        img += np.exp(-(ST.dist / 60) ** 2)[..., None] * np.array((1.0, 0.95, 0.8), np.float32) * 0.9
        return img
    raise ValueError(k)


def transition(a):
    """(from style, to style, mask, ring) at scene time a"""
    k = 0
    for j, t in enumerate(T_TR):
        if a >= t:
            k = j + 1
    if k == 0:
        return 0, 0, None, 0.0
    t0 = T_TR[k - 1]
    p = (a - t0) / TR_D
    if p >= 1:
        return k, k, None, 0.0
    e = 1 - (1 - p) ** 2.2
    R = -120 + 1650 * e
    if k == 4:                                           # the paint breaks into glass, cell by cell
        m = sm((R - ST.cell_dist + 40 * ST.cell_rand) / 50)
    elif k == 5:                                         # the glass dissolves back to the photo
        m = sm((R - ST.dist + 180 * ST.noise_f) / 110)
    else:
        m = sm((R - ST.dist + 70 * ST.noise_c[k]) / 90)
    return k - 1, k, m.astype(np.float32), R


def render_scene(a):
    s0, s1, m, R = transition(a)
    if m is None:
        img = style_img(s1, a)
    else:
        img = style_img(s0, a) * (1 - m[..., None]) + style_img(s1, a) * m[..., None]
        p = (a - T_TR[s1 - 1]) / TR_D
        ring = np.exp(-((ST.dist - R) / 38) ** 2) * (1 - p) ** 0.6
        col = {1: (1.0, 0.86, 0.55), 2: (1.0, 0.97, 0.92), 3: (1.0, 0.90, 0.70), 4: (0.95, 0.92, 1.0), 5: (1.0, 0.96, 0.88)}[s1]
        img += ring[..., None] * np.array(col, np.float32) * 0.55
        burst = math.exp(-max(0.0, a - T_TR[s1 - 1]) / 0.25)
        img += np.exp(-(ST.dist / 90) ** 2)[..., None] * np.array(col, np.float32) * 0.6 * burst
    return img, s0, s1, m


def zoom(img, a):
    z = 1.0 + 0.055 * (0.5 - 0.5 * math.cos(TAU * a / LOOP))
    if abs(z - 1) < 1e-9:
        return img
    ys = ST.cy + (np.arange(H, dtype=np.float32) - ST.cy) / z
    xs = ST.cx + (np.arange(W, dtype=np.float32) - ST.cx) / z
    y0 = np.clip(np.floor(ys).astype(int), 0, H - 2)
    fy = (ys - y0).clip(0, 1)[:, None, None]
    x0 = np.clip(np.floor(xs).astype(int), 0, W - 2)
    fx = (xs - x0).clip(0, 1)[None, :, None]
    r = img[y0] * (1 - fy) + img[y0 + 1] * fy
    return r[:, x0] * (1 - fx) + r[:, x0 + 1] * fx


# ------------------------------------------------------------------ text
PAL = {0: ((1.0, 0.96, 0.90), (0.01, 0.01, 0.05), 0.72),
       1: ((1.0, 0.94, 0.80), (0.02, 0.01, 0.05), 0.74),
       2: ((0.13, 0.11, 0.30), (0.985, 0.96, 0.90), 0.82),
       3: ((1.0, 0.96, 0.86), (0.02, 0.02, 0.07), 0.88),
       4: ((1.0, 0.97, 0.88), (0.03, 0.03, 0.04), 0.80),
       5: ((1.0, 0.96, 0.90), (0.01, 0.01, 0.05), 0.72)}


def text_mask(s, path, size, cx, y, track=0):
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
        d.text((cx * 2, y * 2), s, font=f, fill=255, anchor="ms")
    return (np.asarray(im, np.float32) / 255).reshape(H, 2, W, 2).mean(axis=(1, 3))


def build_text():
    hook = text_mask("LO QUE VIO EL TELESCOPIO ROMAN", os.path.join(CG, "cormorant-garamond-latin-700-normal.woff"), 46, 540, 190, track=3)
    f6 = os.path.join(CG, "cormorant-garamond-latin-600-normal.woff")
    lines = ["Gracias, Nancy Grace Roman,", "por recordarnos lo inmensa", "que es la creación", "y lo pequeños que somos", "ante ella."]
    phr = np.zeros((H, W), np.float32)
    for k, s in enumerate(lines):
        phr = np.maximum(phr, text_mask(s, f6, 70, 540, 302 + 78 * k))
    sig = text_mask("Imagen: NASA / Telescopio Espacial Nancy Grace Roman", os.path.join(CG, "cormorant-garamond-latin-500-italic.woff"), 30, 540, 1712)
    # thin rule under the hook
    L = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(L).line([(2 * 400, 2 * 214), (2 * 680, 2 * 214)], fill=255, width=3)
    rule = (np.asarray(L, np.float32) / 255).reshape(H, 2, W, 2).mean(axis=(1, 3))
    allm = np.maximum.reduce([hook, phr, sig, rule])
    ST.t_fill = allm
    ST.t_halo = np.clip(blur(allm, 5.0) * 2.6, 0, 1)
    ST.t_soft = np.clip(blur(allm, 24.0) * 1.6, 0, 1)
    rows = np.where(allm.max(axis=1) > 0)[0]
    ST.t_rows = (int(rows.min()) - 80, int(rows.max()) + 80)


def put_text(img, s0, s1, m):
    y0, y1 = 100, 720
    for (ya, yb) in ((y0, y1), (1650, 1760)):
        reg = img[ya:yb]
        mm = m[ya:yb, :, None] if m is not None else 0.0
        f0, h0, a0 = PAL[s0]
        f1, h1, a1 = PAL[s1]
        f0, h0, f1, h1 = (np.array(v, np.float32) for v in (f0, h0, f1, h1))
        fill = f0 * (1 - mm) + f1 * mm
        halo = h0 * (1 - mm) + h1 * mm
        ha = a0 * (1 - mm) + a1 * mm
        local = blur(reg[::8, ::8], 3)
        local = np.repeat(np.repeat(local, 8, 0), 8, 1)[:reg.shape[0], :reg.shape[1]]
        fill = fill * 0.9 + np.clip(local, 0, 1) * 0.1 * (1 if s1 not in (2, 3) else 0.4)
        soft = ST.t_soft[ya:yb, :, None]
        reg[:] = reg * (1 - soft * ha * 0.55) + halo * soft * ha * 0.55
        hl = ST.t_halo[ya:yb, :, None]
        reg[:] = reg * (1 - hl * ha) + halo * hl * ha
        tf = ST.t_fill[ya:yb, :, None]
        reg[:] = reg * (1 - tf) + fill * tf


# ------------------------------------------------------------------ frame
def init(photo):
    rng = np.random.default_rng(1215)
    src = np.asarray(Image.open(photo).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255.0
    ST.src = src
    analyse(src, rng)
    ST.spr_s = sprite(1.2)
    k = np.arange(-14, 15, dtype=np.float32)
    Xk, Yk = np.meshgrid(k, k)
    ST.spr_b = (np.exp(-(Xk ** 2 + Yk ** 2) / 3.0) + 0.5 * (np.exp(-(Xk ** 2) / 0.8) * np.exp(-np.abs(Yk) / 4) +
                                                            np.exp(-(Yk ** 2) / 0.8) * np.exp(-np.abs(Xk) / 4))).astype(np.float32)
    build_pointillism(src, rng)
    build_watercolor(rng)
    build_oil(src, rng)
    build_glass(src, rng)
    ST.noise_c = [pnoise(H // 4, W // 4, 5, 5, rng) for _ in range(6)]
    ST.noise_c = [np.asarray(Image.fromarray(n).resize((W, H), Image.BILINEAR)) for n in ST.noise_c]
    ST.noise_f = np.clip(pnoise(H, W, 2.5, 2.5, rng) * 0.6 + pnoise(H, W, 12, 12, rng) * 0.6, -2.5, 2.5).astype(np.float32)
    build_text()


def render_frame(i):
    a = a_of(i)
    img, s0, s1, m = render_scene(a)
    img = zoom(img, a)
    if m is not None:
        m = zoom(m[..., None], a)[..., 0]
    img = np.clip(img, 0, 1)
    put_text(img, s0, s1, m)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


def main():
    if sys.argv[1] == "--still":
        init(sys.argv[2])
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for i in map(int, sys.argv[3:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, "stills", f"still_{i:03d}.png"))
        return
    init(sys.argv[1])
    out, frames_dir = sys.argv[2], sys.argv[3]
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "20", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:eq(n,0)+eq(n,449)",
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 60, 90, 120, 165, 200, 255, 300, 330, 390, 420, 448, 449):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 90 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
