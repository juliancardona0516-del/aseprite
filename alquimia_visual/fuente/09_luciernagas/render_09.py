#!/usr/bin/env python3
"""Alquimia Visual #09 - "Convierte lo que te duele en lo que te enseña."  Firefly Pointillism.
1080x1920, 30 fps, 12 s (360 frames), perfect loop.

A silhouette sits under a dry tree in a night field painted in dots of light. From a crack in the earth
fireflies rise and form a path of light around the figure and up the trunk; the head of the path reaches
the crown at 6.00 s (half the loop) and the first leaves of light sprout there, spreading through the
crown. Then fireflies and leaves drift away into the starry sky and the tree is bare and calm again.
Frame i shows scene time a = (i % 359) * 12 / 359, so frame 359 is rendered at a = 0 and is identical to
frame 0. Every ambient motion is periodic in 12 s; every story element is absent at the loop's ends.
usage: render_09.py out.mp4 frames_dir | render_09.py --still i [i ...] | render_09.py --events
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CG = os.path.join(HERE, "..", "fonts", "cg", "package", "files")
F_HOOK = os.path.join(CG, "cormorant-garamond-latin-700-normal.woff")
F_PHR = os.path.join(CG, "cormorant-garamond-latin-600-normal.woff")
F_SIG = os.path.join(CG, "cormorant-garamond-latin-500-italic.woff")

W, H, FPS, NF, LOOP = 1080, 1920, 30, 360, 12.0
TAU = 2 * math.pi
T_CROWN = 6.0                       # the path of fireflies reaches the crown; first leaves sprout
FIRE = np.array((1.0, 0.92, 0.48), np.float32)
WARM = np.array((1.0, 0.78, 0.40), np.float32)
SIL = np.array((0.010, 0.010, 0.024), np.float32)
COOLRIM = np.array((0.45, 0.55, 0.95), np.float32)


class ST:
    pass


def a_of(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def sms(x):
    x = min(max(x, 0.0), 1.0)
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
    """smooth noise, periodic over its own size"""
    X = np.fft.rfft2(rng.normal(size=(ny, nx)))
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.rfftfreq(nx)[None, :]
    X *= np.exp(-2 * (math.pi ** 2) * ((fy * sy) ** 2 + (fx * sx) ** 2))
    r = np.fft.irfft2(X, s=(ny, nx))
    return (r / r.std()).astype(np.float32)


def lum(img):
    return (img @ np.array((0.299, 0.587, 0.114), np.float32)).astype(np.float32)


_SPR = {}


def sprite(sig):
    q = round(sig * 4) / 4
    if q not in _SPR:
        r = int(math.ceil(q * 3.2)) + 1
        k = np.arange(-r, r + 1, dtype=np.float32)
        _SPR[q] = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * q * q)).astype(np.float32)
    return _SPR[q]


def splat(img, x, y, spr, col, amp):
    r = spr.shape[0] // 2
    hh, ww = img.shape[:2]
    xi, yi = int(round(x)), int(round(y))
    x0, x1, y0, y1 = xi - r, xi + r + 1, yi - r, yi + r + 1
    if x1 <= 0 or y1 <= 0 or x0 >= ww or y0 >= hh:
        return
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = spr.shape[1] - max(0, x1 - ww), spr.shape[0] - max(0, y1 - hh)
    s = spr[sy0:sy1, sx0:sx1]
    if img.ndim == 3:
        img[max(0, y0):min(hh, y1), max(0, x0):min(ww, x1)] += s[..., None] * (np.asarray(col, np.float32) * amp)
    else:
        img[max(0, y0):min(hh, y1), max(0, x0):min(ww, x1)] += s * amp


# ------------------------------------------------------------------ pointillist layers
LAYERS = {}          # name -> dict(y0, P, amp, groups, fill, alpha)
CAM_PHASE = 0.0


def cam(a):
    return math.sin(TAU * a / LOOP + CAM_PHASE)


def dot_layer(name, base, alpha, y0, P, amp, sp, rng, boost, rmin, rmax, lk, fill_k=0.22, breathe=(4, 0.0)):
    h, wp = alpha.shape
    groups = [np.zeros((h, wp, 3), np.float32) for _ in range(3)]
    L = lum(base)
    for y in np.arange(sp / 2, h, sp):
        for x in np.arange(sp / 2, wp, sp):
            xx = x + rng.uniform(-0.42, 0.42) * sp
            yy = y + rng.uniform(-0.42, 0.42) * sp
            xi, yi = int(min(wp - 1, max(0, xx))), int(min(h - 1, max(0, yy)))
            if alpha[yi, xi] < 0.5:
                continue
            c = np.clip(base[yi, xi] * boost + 0.004, 0, 1.3)
            r = rmin + (rmax - rmin) * math.sqrt(min(1.0, max(0.0, float(L[yi, xi])) * lk))
            g = groups[int(rng.integers(0, 3))]
            splat(g, xx, yy, sprite(r * 0.55), c, 1.0)
            splat(g, xx, yy, sprite(r * 1.7), c, 0.10)
    LAYERS[name] = dict(y0=y0, P=P, amp=amp, groups=groups, fill=(base * fill_k * alpha[..., None]).astype(np.float32),
                        alpha=alpha.astype(np.float32), breathe=breathe)


def layer_at(name, a):
    Ld = LAYERS[name]
    off = Ld["amp"] * cam(a)
    xs = Ld["P"] - off
    i0 = int(math.floor(xs))
    f = xs - i0
    n, ph = Ld["breathe"]
    comb = Ld["fill"][:, i0:i0 + W + 1].copy()
    for g, G in enumerate(Ld["groups"]):
        w = 0.70 + 0.30 * math.sin(TAU * n * a / LOOP + ph + g * TAU / 3)
        comb += G[:, i0:i0 + W + 1] * w
    al = Ld["alpha"][:, i0:i0 + W + 1]
    col = comb[:, :-1] * (1 - f) + comb[:, 1:] * f
    alp = al[:, :-1] * (1 - f) + al[:, 1:] * f
    return Ld["y0"], col, alp


def shift_static(arr, P, amp, a):
    xs = P - amp * cam(a)
    i0 = int(math.floor(xs))
    f = xs - i0
    s = arr[:, i0:i0 + W + 1]
    return s[:, :-1] * (1 - f) + s[:, 1:] * f


# ------------------------------------------------------------------ scenery
P_SKY, P_FAR, P_MID, P_FG = 6, 12, 22, 46
A_SKY, A_FAR, A_MID, A_FG = 4.0, 10.0, 22.0, 46.0


def build_sky(rng):
    h, wp = 1460, W + 2 * P_SKY
    y = np.arange(h, dtype=np.float32)[:, None, None]
    top = np.array((0.012, 0.016, 0.060), np.float32)
    midc = np.array((0.060, 0.050, 0.165), np.float32)
    hor = np.array((0.230, 0.140, 0.300), np.float32)
    k1 = np.clip(y / 1100, 0, 1)
    k2 = np.clip((y - 1120) / 260, 0, 1)
    base = top * (1 - k1) + midc * k1
    base = base * (1 - k2) + hor * k2
    base = np.broadcast_to(base, (h, wp, 3)).copy()
    # the milky way: a diagonal band of dust with dark lanes
    Y, X = np.mgrid[0:h, 0:wp].astype(np.float32)
    d = ((X - 120) * 0.62 - (Y - 980) * 0.78)
    band = np.exp(-(d / 210) ** 2)
    n1 = pnoise(h, wp, 22, 22, rng)
    n2 = pnoise(h, wp, 6, 6, rng)
    dust = np.clip(0.55 + 0.35 * n1 + 0.25 * n2, 0, 1.6) * band
    lane = np.clip(0.5 + 0.6 * pnoise(h, wp, 10, 30, rng), 0, 1) * np.exp(-(d / 70) ** 2)
    tint = np.stack([0.5 + 0.25 * pnoise(h, wp, 40, 40, rng), 0.45 + 0.1 * n1, 0.75 + 0.2 * n2], -1)
    base += (dust * (1 - 0.7 * lane))[..., None] * tint * 0.16
    alpha = np.ones((h, wp), np.float32)
    dot_layer("sky", base, alpha, 0, P_SKY, A_SKY, 10.0, rng, 1.9, 0.9, 3.4, 4.5, fill_k=0.30, breathe=(4, 0.0))
    # twinkling stars
    stars = []
    for k in range(260):
        sx, sy = rng.uniform(0, wp), rng.uniform(0, 1250) ** 1.0
        b = rng.uniform(0.25, 1.0) ** 2.2
        stars.append((sx, sy, b, int(rng.integers(2, 6)), rng.uniform(0, TAU), rng.choice([0, 1, 2])))
    ST.stars = stars


def build_far(rng):
    y0, h, wp = 1060, 460, W + 2 * P_FAR
    x = np.arange(wp, dtype=np.float32)
    prof = 1262 + 24 * np.sin(x / 210 + 0.6) + 15 * np.sin(x / 93 + 2.1) + 7 * np.sin(x / 37)
    Y = (np.arange(h, dtype=np.float32) + y0)[:, None]
    alpha = np.clip(Y - prof[None, :] + 0.5, 0, 1)
    depth = np.clip((Y - prof[None, :]) / 160, 0, 1)[..., None]
    rim = np.array((0.11, 0.13, 0.27), np.float32)
    low = np.array((0.035, 0.055, 0.11), np.float32)
    base = rim * (1 - depth) + low * depth
    base = base * (1 + 0.25 * pnoise(h, wp, 8, 8, rng)[..., None])
    dot_layer("far", base, alpha, y0, P_FAR, A_FAR, 10.0, rng, 2.4, 0.9, 3.2, 5.0, fill_k=0.35, breathe=(3, 1.0))


def build_mid(rng):
    y0, h, wp = 1290, H - 1290, W + 2 * P_MID
    x = np.arange(wp, dtype=np.float32)
    prof = 1374 + 9 * np.sin(x / 160 + 1.2) + 5 * np.sin(x / 61)
    prof -= 26 * np.exp(-((x - P_MID - 650) / 260) ** 2)                  # a soft rise under the tree
    Y = (np.arange(h, dtype=np.float32) + y0)[:, None]
    alpha = np.clip(Y - prof[None, :] + 0.5, 0, 1)
    depth = np.clip((Y - prof[None, :]) / 520, 0, 1)[..., None]
    far_c = np.array((0.060, 0.085, 0.120), np.float32)
    near_c = np.array((0.045, 0.085, 0.070), np.float32)
    base = far_c * (1 - depth) + near_c * depth
    grass = pnoise(h, wp, 1.5, 6, rng) * 0.5 + pnoise(h, wp, 5, 14, rng) * 0.5
    base = base * (1 + 0.35 * grass[..., None])
    base[..., 1] *= 1 + 0.15 * pnoise(h, wp, 30, 30, rng)
    # the crack: a dark jagged seam (its light is drawn as emission)
    im = Image.new("L", (wp * 2, h * 2), 0)
    d = ImageDraw.Draw(im)
    pts = [((px + P_MID) * 2, (py - y0) * 2) for px, py in CRACK]
    d.line(pts, fill=255, width=14, joint="curve")
    for (px, py), wd in zip(CRACK, (10, 16, 12, 18, 12, 8)):
        d.ellipse([((px + P_MID) - wd / 2) * 2, (py - y0 - wd / 4) * 2, ((px + P_MID) + wd / 2) * 2, (py - y0 + wd / 4) * 2], fill=255)
    cm = np.asarray(im, np.float32).reshape(h, 2, wp, 2).mean(axis=(1, 3)) / 255
    base = base * (1 - 0.92 * cm[..., None])
    ST.crack_mask = cm
    dot_layer("mid", base, alpha, y0, P_MID, A_MID, 9.0, rng, 2.6, 0.9, 3.0, 5.0, fill_k=0.35, breathe=(4, 2.0))


CRACK = [(176, 1652), (242, 1626), (298, 1634), (352, 1602), (420, 1610), (486, 1580)]


def build_fg(rng):
    """foreground: a strip of dotted earth at the bottom + swaying grass blades (drawn per frame)"""
    y0, h, wp = 1840, H - 1840, W + 2 * P_FG
    x = np.arange(wp, dtype=np.float32)
    prof = 1872 + 10 * np.sin(x / 120) + 6 * np.sin(x / 47 + 1)
    Y = (np.arange(h, dtype=np.float32) + y0)[:, None]
    alpha = np.clip(Y - prof[None, :] + 0.5, 0, 1)
    base = np.broadcast_to(np.array((0.03, 0.05, 0.045), np.float32), (h, wp, 3)).copy()
    base *= 1 + 0.4 * pnoise(h, wp, 3, 3, rng)[..., None]
    dot_layer("fg", base, alpha, y0, P_FG, A_FG, 8.0, rng, 2.2, 0.9, 2.6, 6.0, fill_k=0.25, breathe=(4, 4.0))
    blades = []
    for k in range(110):
        bx = rng.uniform(-30, W + 30)
        # keep the centre-left low so the crack stays visible
        hmax = 230 if (bx < 140 or bx > 760) else (95 if bx < 560 else 160)
        hb = rng.uniform(0.45, 1.0) * hmax
        blades.append((bx, 1925 + rng.uniform(-10, 10), hb, rng.uniform(5, 11), rng.uniform(-0.35, 0.35),
                       int(rng.integers(1, 3)), rng.uniform(0, TAU), rng.uniform(0.05, 0.11)))
    ST.blades = blades


def build_mist(rng):
    m1 = np.clip(pnoise(220, 540, 10, 40, rng) * 0.6 + 0.2, 0, 2)
    m2 = np.clip(pnoise(220, 360, 14, 30, rng) * 0.6 + 0.3, 0, 2)
    yy = np.arange(220, dtype=np.float32)[:, None]
    env = np.exp(-((yy - 110) / 55) ** 2)
    ST.mist1, ST.mist2, ST.mist_env = m1.astype(np.float32), m2.astype(np.float32), env.astype(np.float32)


def mist_at(a):
    s1 = 540 * a / LOOP
    s2 = -360 * a / LOOP
    xs = np.arange(W, dtype=np.float32)
    def samp(m, s, per):
        u = (xs + s) % per
        i0 = u.astype(int)
        f = u - i0
        return m[:, i0] * (1 - f) + m[:, (i0 + 1) % per] * f
    return samp(ST.mist1, s1, 540) * samp(ST.mist2, s2, 360) * ST.mist_env


# ------------------------------------------------------------------ the tree
def build_tree(rng):
    segs = []

    def seg(x0, y0, x1, y1, w0, w1, dep):
        segs.append((x0, y0, x1, y1, w0, w1, dep))

    def branch(x, y, ang, length, w, dep):
        bend = rng.normal(0, 0.16)
        xm, ym = x + 0.5 * length * math.sin(ang), y - 0.5 * length * math.cos(ang)
        a2 = ang + bend
        x1, y1 = xm + 0.5 * length * math.sin(a2), ym - 0.5 * length * math.cos(a2)
        wm = w * 0.86
        w1 = w * 0.72
        seg(x, y, xm, ym, w, wm, dep)
        seg(xm, ym, x1, y1, wm, w1, dep)
        if dep >= 5:
            return
        n = 2 if rng.random() < 0.7 else 3
        spread = 0.46 + 0.06 * dep
        for k in range(n):
            da = spread * (k - (n - 1) / 2) * (1.0 if n == 2 else 0.8) + rng.normal(0, 0.13)
            na = a2 + da
            na = na * 0.92                                                       # keep the crown upright
            branch(x1, y1, na, length * rng.uniform(0.68, 0.80), w1 * 0.88, dep + 1)
        # short dry twigs
        if dep >= 2 and rng.random() < 0.6:
            ta = a2 + rng.choice([-1, 1]) * rng.uniform(0.7, 1.1)
            tl = length * 0.35
            seg(xm, ym, xm + tl * math.sin(ta), ym - tl * math.cos(ta), wm * 0.45, wm * 0.2, dep + 2)

    bx, by = 650, 1506
    seg(bx, by, 646, 1400, 58, 46, 0)
    seg(646, 1400, 638, 1300, 46, 40, 0)
    seg(638, 1300, 642, 1236, 40, 36, 0)
    for ang, ln in ((-0.70, 150), (0.02, 165), (0.66, 148)):
        branch(642, 1236, ang + rng.normal(0, 0.05), ln, 26, 1)
    # roots
    for dx, dy in ((-46, 10), (44, 8), (-20, 14), (26, 13)):
        seg(bx + dx * 0.3, by - 8, bx + dx, by + dy, 20, 4, 0)
    ST.segs = segs
    wp = W + 2 * P_MID
    im = Image.new("L", (wp * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    for (x0, y0, x1, y1, w0, w1, dep) in segs:
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / ln, dx / ln
        pts = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
               (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
        d.polygon([((px + P_MID) * 2, py * 2) for px, py in pts], fill=255)
        r = w1 / 2
        d.ellipse([((x1 + P_MID) - r) * 2, (y1 - r) * 2, ((x1 + P_MID) + r) * 2, (y1 + r) * 2], fill=255)
    m = np.asarray(im, np.float32).reshape(H, 2, wp, 2).mean(axis=(1, 3)) / 255
    ST.tree = m.astype(np.float32)
    ST.tree_edge = np.clip(m * (1 - blur(m, 2.5)) * 3.0, 0, 1).astype(np.float32)
    # leaf spots along the thinner branches
    leaves = []
    for (x0, y0, x1, y1, w0, w1, dep) in segs:
        if dep < 2:
            continue
        ln = math.hypot(x1 - x0, y1 - y0)
        for t in np.arange(0.15, 1.0, 9.0 / max(ln, 1)):
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for _ in range(2 if dep >= 4 else 1):
                leaves.append((px + rng.normal(0, 8), py + rng.normal(0, 7)))
    leaves = np.array(leaves, np.float32)
    rng.shuffle(leaves)
    ST.leaf_xy = leaves[:1100]
    # where the path enters the crown: the branch point nearest to (662, 1010)
    pts = np.array([(s[2], s[3]) for s in segs if 1 <= s[6] <= 3], np.float32)
    k = np.argmin(((pts - np.array((662, 1010))) ** 2).sum(1))
    ST.E = tuple(pts[k])


# ------------------------------------------------------------------ story plan (shared with the audio)
def catmull(pts, n=40):
    pts = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = map(np.array, pts[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-2]))
    return np.array(out, np.float32)


def front(t):
    f = min(max((t - 1.0) / (T_CROWN - 1.0), 0.0), 1.0)
    return 0.5 * (f + f * f)


SPEED = 0.30


def plan():
    rng = np.random.default_rng(909)
    build_tree(rng)
    ctrl = [(330, 1608), (292, 1534), (338, 1442), (428, 1352), (500, 1262), (585, 1186), (636, 1108), ST.E]
    pl = catmull(ctrl, 60)
    seg_l = np.sqrt(((pl[1:] - pl[:-1]) ** 2).sum(1))
    s = np.concatenate([[0], np.cumsum(seg_l)])
    ST.path_len = s[-1]
    ST.path_s = s / s[-1]
    ST.path_xy = pl
    tang = np.gradient(pl, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-6
    ST.path_n = np.stack([-tang[:, 1], tang[:, 0]], 1)
    # fireflies of the stream
    N = 230
    ff = []
    crack = np.array(CRACK, np.float32)
    for j in range(N):
        te = 1.0 + 3.5 * (j / N) ** 0.85 + rng.uniform(0, 0.06)
        ci = rng.uniform(0, len(CRACK) - 1)
        c0 = crack[int(ci)] + (crack[min(int(ci) + 1, len(CRACK) - 1)] - crack[int(ci)]) * (ci - int(ci))
        # arrival time at the crown (s = 1)
        tt = np.arange(te, 12.0, 0.004)
        sj = np.minimum((tt - te) * SPEED, np.array([front(t) for t in tt]))
        ta = float(tt[np.argmax(sj >= 0.9995)]) if (sj >= 0.9995).any() else 11.0
        ff.append(dict(te=te, c0=c0, ta=ta, wob=rng.uniform(6, 16), wf=rng.uniform(1.5, 3.2), ph=rng.uniform(0, TAU),
                       bf=rng.uniform(5, 9), bp=rng.uniform(0, TAU), b=rng.uniform(0.6, 1.0)))
    # leaves: a wave of sprouting from the entry point E, starting exactly at T_CROWN
    Ex, Ey = ST.E
    lx, ly = ST.leaf_xy[:, 0], ST.leaf_xy[:, 1]
    dist = np.sqrt((lx - Ex) ** 2 + (ly - Ey) ** 2)
    jit = rng.uniform(0, 0.22, len(dist)) * np.clip(dist / 90, 0, 1)
    ST.leaf_ts = (T_CROWN + np.maximum(0, dist - 34) / 175 + jit).astype(np.float32)
    ST.leaf_td = (8.5 + rng.uniform(0, 1.0, len(dist)) + 0.25 * (ly < 1000)).astype(np.float32)
    ST.leaf_r = rng.uniform(1.6, 3.0, len(dist)).astype(np.float32)
    pal = np.array([(0.55, 1.0, 0.38), (0.85, 1.0, 0.42), (0.40, 0.95, 0.62), (1.0, 0.90, 0.45), (0.65, 1.0, 0.55)], np.float32)
    ST.leaf_c = pal[rng.integers(0, len(pal), len(dist))]
    ST.leaf_mv = np.stack([rng.normal(0, 22, len(dist)), -rng.uniform(35, 85, len(dist))], 1).astype(np.float32)
    # each firefly lands on a leaf that sprouts after it arrives, then disperses to the sky
    order = np.argsort(ST.leaf_ts)
    for j, f in enumerate(ff):
        cand = order[np.searchsorted(ST.leaf_ts[order], f["ta"] + 0.25):]
        k = int(cand[int(rng.integers(0, max(1, min(len(cand), 60))))]) if len(cand) else int(order[-1])
        f["leaf"] = k
        f["td"] = max(f["ta"] + 0.7, 8.2 + rng.uniform(0, 1.2))
        ang = math.atan2(ST.leaf_xy[k, 1] - 1030, ST.leaf_xy[k, 0] - 650)
        f["v"] = (math.cos(ang) * rng.uniform(30, 70), -rng.uniform(60, 130))
    ST.ff = ff
    # ambient fireflies over the field (periodic)
    amb = []
    for k in range(34):
        amb.append(dict(x=rng.uniform(40, W - 40), y=rng.uniform(1320, 1800), ax=rng.uniform(15, 45), ay=rng.uniform(8, 25),
                        nx=int(rng.integers(1, 3)), ny=int(rng.integers(1, 3)), px=rng.uniform(0, TAU), py=rng.uniform(0, TAU),
                        nb=int(rng.integers(3, 7)), pb=rng.uniform(0, TAU)))
    ST.amb = amb
    # pointillist dots of the path of light
    rib = []
    for k in range(700):
        sk = rng.uniform(0, 1) ** 0.9
        rib.append((sk, rng.normal(0, 7), rng.uniform(1.0, 1.8), rng.uniform(0, TAU), rng.uniform(4, 10)))
    ST.rib = rib
    ST.rng = rng


def path_at(s):
    s = min(max(s, 0.0), 1.0)
    i = int(np.searchsorted(ST.path_s, s, side="right") - 1)
    i = min(max(i, 0), len(ST.path_s) - 2)
    f = (s - ST.path_s[i]) / (ST.path_s[i + 1] - ST.path_s[i] + 1e-9)
    p = ST.path_xy[i] * (1 - f) + ST.path_xy[i + 1] * f
    return p, ST.path_n[i]


def firefly_state(f, t):
    """position (mid-plane coords) and brightness of a stream firefly at time t, or None"""
    if t < f["te"]:
        return None
    blink = 0.78 + 0.22 * math.sin(f["bf"] * t + f["bp"])
    age = t - f["te"]
    if t < f["ta"]:
        s = min(age * SPEED, front(t))
        p, n = path_at(s)
        wob = f["wob"] * math.sin(f["wf"] * t + f["ph"]) * min(1.0, s * 6)
        q = p + n * wob
        e = sms(age / 0.6)
        q = f["c0"] * (1 - e) + q * e
        b = f["b"] * blink * (0.35 + 0.65 * sms(age / 0.35))
        return q, b
    lx, ly = ST.leaf_xy[f["leaf"]]
    Ex, Ey = ST.E
    u = sms((t - f["ta"]) / 0.7)
    hx = lx + 5 * math.sin(2.3 * t + f["ph"])
    hy = ly + 4 * math.cos(1.9 * t + f["ph"])
    x, y = Ex + (hx - Ex) * u, Ey + (hy - Ey) * u
    b = f["b"] * blink * (1 - 0.3 * u)
    if t > f["td"]:
        dt = t - f["td"]
        vx, vy = f["v"]
        x += vx * dt + 10 * math.sin(1.3 * t + f["ph"]) * min(1, dt)
        y += vy * dt - 9 * dt * dt
        b *= 1 - sms(dt / 1.8)
        if dt > 1.8:
            return None
    return np.array((x, y), np.float32), b


def g_warm(a):
    """how much the night has warmed with the fireflies' light (0 at both ends of the loop)"""
    return sms((a - 1.4) / 4.6) * (1 - sms((a - 8.4) / 2.8))


def crack_glow(a):
    return 0.30 + 0.10 * math.sin(TAU * 2 * a / LOOP) + 0.95 * sms((a - 0.5) / 0.6) * (1 - sms((a - 4.6) / 1.3))


def ribbon_k(a):
    return sms((a - 1.0) / 0.4) * (1 - sms((a - 6.9) / 1.6))


# ------------------------------------------------------------------ the figure
POSE = [  # time, torso lean, head tilt (+ = looking up), hand target
    (0.0, -0.30, -0.78, (512, 1430)),
    (0.9, -0.30, -0.78, (512, 1430)),
    (2.3, -0.20, -0.42, (470, 1466)),
    (3.6, -0.12, -0.10, (466, 1426)),
    (5.0, -0.04, 0.36, (520, 1414)),
    (6.4, 0.02, 0.62, (520, 1414)),
    (8.6, 0.02, 0.60, (520, 1414)),
    (9.9, -0.04, 0.38, (520, 1414)),
    (11.3, -0.30, -0.78, (512, 1430)),
    (12.0, -0.30, -0.78, (512, 1430)),
]


def pose_at(a):
    for k in range(len(POSE) - 1):
        t0, t1 = POSE[k][0], POSE[k + 1][0]
        if t0 <= a <= t1:
            u = sms((a - t0) / (t1 - t0))
            p0, p1 = POSE[k], POSE[k + 1]
            hand = (p0[3][0] + (p1[3][0] - p0[3][0]) * u, p0[3][1] + (p1[3][1] - p0[3][1]) * u)
            return p0[1] + (p1[1] - p0[1]) * u, p0[2] + (p1[2] - p0[2]) * u, hand
    return POSE[0][1], POSE[0][2], POSE[0][3]


def ik(S, T, l1, l2):
    dx, dy = T[0] - S[0], T[1] - S[1]
    d = min(math.hypot(dx, dy), l1 + l2 - 0.5)
    base = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    al = math.acos(max(-1, min(1, c)))
    a1 = base + al                         # elbow hangs below the shoulder-hand line (figure faces left)
    E = (S[0] + l1 * math.cos(a1), S[1] + l1 * math.sin(a1))
    a2 = math.atan2(T[1] - E[1], T[0] - E[0])
    Tn = (E[0] + l2 * math.cos(a2), E[1] + l2 * math.sin(a2))
    return E, Tn


FIG_HIP, FIG_S, FIG_DX = (600, 1494), 1.15, -28


def figure_mask(a, ox):
    """silhouette of the sitting figure, drawn in a crop; returns (y0, x0, mask)"""
    th, hd, hand = pose_at(a)
    X0, Y0, w, h = 360, 1160, 340, 380
    sc = 3
    im = Image.new("L", (w * sc, h * sc), 0)
    d = ImageDraw.Draw(im)
    def P(p):
        x = FIG_HIP[0] + (p[0] - FIG_HIP[0]) * FIG_S + FIG_DX
        y = FIG_HIP[1] + (p[1] - FIG_HIP[1]) * FIG_S
        return ((x + ox - X0) * sc, (y - Y0) * sc)
    def cap(p, q, wd):
        wd = wd * FIG_S
        d.line([P(p), P(q)], fill=255, width=int(wd * sc))
        for c in (p, q):
            x, y = P(c)
            r = wd * sc / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    Hp = (600, 1494)
    K1, F1 = (516, 1418), (478, 1494)
    K2, F2 = (530, 1426), (500, 1497)
    S = (Hp[0] + 96 * math.sin(th), Hp[1] - 96 * math.cos(th))
    # far leg, near leg
    cap(Hp, K2, 30); cap(K2, F2, 21)
    cap(Hp, K1, 34); cap(K1, F1, 23)
    for F in (F1, F2):
        x, y = P((F[0] - 8, F[1]))
        d.ellipse([x - 15 * sc * FIG_S, y - 6 * sc * FIG_S, x + 12 * sc * FIG_S, y + 4 * sc * FIG_S], fill=255)
    # hips and torso (a little wider at the back)
    x, y = P(Hp)
    d.ellipse([x - 28 * sc * FIG_S, y - 22 * sc * FIG_S, x + 26 * sc * FIG_S, y + 6 * sc * FIG_S], fill=255)
    cap(Hp, S, 42)
    mid = ((Hp[0] + S[0]) / 2 + 6 * math.cos(th), (Hp[1] + S[1]) / 2)
    cap(mid, S, 46)
    # neck and head
    ha = th + hd
    N = (S[0] + 12 * math.sin(th), S[1] - 12 * math.cos(th))
    C = (N[0] + 22 * math.sin(ha), N[1] - 22 * math.cos(ha))
    cap(S, N, 17)
    cap(N, C, 15)
    x, y = P(C)
    r = 22 * sc * FIG_S
    d.ellipse([x - r, y - r * 1.06, x + r, y + r * 1.06], fill=255)
    # face direction: left of the head axis -> nose and chin
    fx, fy = -math.cos(ha), -math.sin(ha)
    ux, uy = math.sin(ha), -math.cos(ha)
    for dd, du, rr in ((20, -1, 6.5), (16, -11, 6.0), (12, 12, 7.5)):
        cx, cy = C[0] + fx * dd + ux * -du * 0.0 + ux * (-du), C[1] + fy * dd + uy * (-du)
        x, y = P((cx, cy))
        d.ellipse([x - rr * sc * FIG_S, y - rr * sc * FIG_S, x + rr * sc * FIG_S, y + rr * sc * FIG_S], fill=255)
    # near arm
    E, T = ik(S, hand, 60, 56)
    cap(S, E, 19)
    cap(E, T, 15)
    x, y = P(T)
    d.ellipse([x - 8 * sc * FIG_S, y - 7 * sc * FIG_S, x + 8 * sc * FIG_S, y + 7 * sc * FIG_S], fill=255)
    m = np.asarray(im, np.float32).reshape(h, sc, w, sc).mean(axis=(1, 3)) / 255
    return Y0, X0, m


# ------------------------------------------------------------------ text
def text_mask(s, path, size, cx, y, track=0):
    im = Image.new("L", (W * 2, 1400), 0)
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
    return (np.asarray(im, np.float32) / 255).reshape(700, 2, W, 2).mean(axis=(1, 3))


def build_text():
    ST.hook = text_mask("SOLO POR HOY", F_HOOK, 60, 540, 214, track=10)
    rule = np.zeros((700, W), np.float32)
    rule[248:250, 480:600] = 0.7
    ST.hook = np.maximum(ST.hook, rule)
    f = ImageFont.truetype(F_PHR, 200)
    wmax = max(f.getlength("Convierte lo que te duele"), f.getlength("en lo que te enseña."))
    size = int(min(86, 960 / wmax * 200))
    l1 = text_mask("Convierte lo que te duele", F_PHR, size, 540, 344)
    l2 = text_mask("en lo que te enseña.", F_PHR, size, 540, 344 + int(size * 1.12))
    ST.phr = np.maximum(l1, l2)
    ST.sig = text_mask("— Alquimia Visual", F_SIG, 36, 540, 344 + int(size * 1.12) + 72)
    allm = np.maximum(np.maximum(ST.hook, ST.phr), ST.sig)
    ST.t_halo = np.clip(blur(allm, 9) * 2.4, 0, 1) * 0.78
    ST.t_halo2 = np.clip(blur(allm, 3) * 2.5, 0, 1) * 0.55
    yy, xx = np.mgrid[0:700, 0:W].astype(np.float32)
    ST.t_diag = (xx + 0.45 * yy).astype(np.float32)
    rng = np.random.default_rng(99)
    pts = np.argwhere(np.maximum(ST.phr, ST.hook) > 0.8)
    ST.t_spark = pts[rng.choice(len(pts), 70, replace=False)]
    ST.t_spark_t = rng.uniform(0, 0.9, 70)


# ------------------------------------------------------------------ frame
def init():
    plan()
    rng = np.random.default_rng(4242)
    build_sky(rng)
    build_far(rng)
    build_mid(rng)
    build_fg(rng)
    build_mist(rng)
    build_text()


def lowres_blur_up(lo, sigma):
    b = blur(lo, sigma)
    return np.asarray(Image.fromarray(b).resize((W, H), Image.BILINEAR), np.float32)


def bloom(E):
    lo = E.reshape(H // 4, 4, W // 4, 4, 3).mean(axis=(1, 3))
    out = []
    for c in range(3):
        b = blur(lo[..., c], 3.0) * 0.7 + blur(lo[..., c], 9.0) * 0.5
        out.append(np.asarray(Image.fromarray(b).resize((W, H), Image.BILINEAR), np.float32))
    return np.stack(out, -1)


def render_frame(i):
    a = a_of(i)
    g = g_warm(a)
    oxm = A_MID * cam(a)                         # mid-plane shift on screen
    oxs = A_SKY * cam(a)
    # ---------------- emission sources (mid-plane) and the glow they cast
    E = np.zeros((H, W, 3), np.float32)
    glo = np.zeros((H // 8, W // 8), np.float32)

    def add_glow(x, y, b):
        xi, yi = int(x / 8), int(y / 8)
        if 0 <= xi < W // 8 and 0 <= yi < H // 8:
            glo[yi, xi] += b

    # crack light
    cg = crack_glow(a)
    for k in range(len(CRACK) - 1):
        (x0, y0), (x1, y1) = CRACK[k], CRACK[k + 1]
        for u in np.linspace(0, 1, 9, endpoint=False):
            x, y = x0 + (x1 - x0) * u + oxm, y0 + (y1 - y0) * u
            fl = 0.75 + 0.25 * math.sin(7 * u + 3.1 * k + TAU * 3 * a / LOOP)
            splat(E, x, y - 2, sprite(2.6), FIRE * np.array((1.0, 0.95, 0.75), np.float32), 0.55 * cg * fl)
            splat(E, x, y - 2, sprite(1.1), FIRE, 0.7 * cg * fl)
            add_glow(x, y, 0.35 * cg)
    # path of light (pointillist ribbon)
    rk = ribbon_k(a)
    fr = front(a)
    if rk > 0.001:
        for (sk, off, r, ph, fq) in ST.rib:
            if sk > fr:
                continue
            p, n = path_at(sk)
            tw = 0.55 + 0.45 * math.sin(fq * a + ph)
            head = math.exp(-((fr - sk) / 0.06) ** 2) if a < T_CROWN + 0.3 else 0.0
            amp = rk * (0.22 + 0.5 * head) * tw
            x, y = p[0] + n[0] * off + oxm, p[1] + n[1] * off
            splat(E, x, y, sprite(r * 0.6), np.array((1.0, 0.86, 0.42), np.float32), amp)
        for sk in np.linspace(0, fr, 24):
            p, _ = path_at(sk)
            add_glow(p[0] + oxm, p[1], 0.10 * rk)
    # stream fireflies
    for f in ST.ff:
        st = firefly_state(f, a)
        if st is None:
            continue
        (x, y), b = st
        x += oxm
        splat(E, x, y, sprite(1.7), FIRE, 1.25 * b)
        splat(E, x, y, sprite(6.5), FIRE, 0.16 * b)
        add_glow(x, y, 0.55 * b)
    # arrival burst at the crown
    if a >= T_CROWN - 0.05:
        bu = math.exp(-max(0.0, a - T_CROWN) / 0.35) * sms((a - T_CROWN + 0.05) / 0.05)
        if bu > 0.01:
            Ex, Ey = ST.E
            splat(E, Ex + oxm, Ey, sprite(22), WARM, 0.38 * bu)
            splat(E, Ex + oxm, Ey, sprite(5), FIRE, 1.2 * bu)
            add_glow(Ex + oxm, Ey, 6.0 * bu)
    # leaves of light
    if a >= T_CROWN:
        on = a >= ST.leaf_ts
        for k in np.nonzero(on)[0]:
            ts, td = ST.leaf_ts[k], ST.leaf_td[k]
            gr = 0.30 + 0.70 * sms((a - ts) / 0.45)
            pop = math.exp(-(a - ts) / 0.18)
            out = sms((a - td) / 0.8)
            x, y = ST.leaf_xy[k]
            x += oxm
            if out < 1:
                sz = ST.leaf_r[k] * gr * (1 - 0.5 * out)
                amp = (0.55 + 0.9 * pop) * (1 - out)
                splat(E, x, y, sprite(sz * 0.7), ST.leaf_c[k], amp)
                splat(E, x, y, sprite(sz * 2.2), ST.leaf_c[k], 0.10 * amp)
                add_glow(x, y, 0.10 * amp)
            if a > td:                                      # the leaf's light drifts away as a mote
                dt = a - td
                mb = sms(dt / 0.5) * (1 - sms(dt / 1.7)) * 0.7
                if mb > 0.01:
                    vx, vy = ST.leaf_mv[k]
                    mx = x + vx * dt + 6 * math.sin(2.1 * dt + k)
                    my = y + vy * dt - 6 * dt * dt
                    splat(E, mx, my, sprite(1.2), FIRE * np.array((0.9, 1.0, 0.85), np.float32), mb)
    # ambient fireflies (always there, periodic)
    for m in ST.amb:
        x = m["x"] + m["ax"] * math.sin(TAU * m["nx"] * a / LOOP + m["px"]) + oxm * 1.1
        y = m["y"] + m["ay"] * math.sin(TAU * m["ny"] * a / LOOP + m["py"])
        bl = max(0.0, math.sin(TAU * m["nb"] * a / LOOP + m["pb"])) ** 3
        if bl > 0.01:
            splat(E, x, y, sprite(1.5), FIRE, 1.0 * bl)
            splat(E, x, y, sprite(6.0), FIRE, 0.12 * bl)
            add_glow(x, y, 0.35 * bl)
    glow = lowres_blur_up(glo, 5.0) * 0.55 + lowres_blur_up(glo, 14.0) * 1.6
    glow = np.clip(glow, 0, 2.5)
    # ---------------- scenery
    img = np.zeros((H, W, 3), np.float32)
    y0, col, al = layer_at("sky", a)
    img[y0:y0 + col.shape[0]] = col
    # stars
    for (sx, sy, b, n, ph, kind) in ST.stars:
        x = sx - P_SKY + oxs
        tw = 0.55 + 0.45 * math.sin(TAU * n * a / LOOP + ph)
        c = (0.85, 0.9, 1.0) if kind == 0 else ((1.0, 0.92, 0.8) if kind == 1 else (0.8, 0.85, 1.0))
        splat(img, x, sy, sprite(0.9 + 0.8 * b), c, (0.35 + 0.9 * b) * tw)
        if b > 0.75:
            splat(img, x, sy, sprite(4.5), c, 0.12 * b * tw)
    for name in ("far", "mid"):
        y0, col, al = layer_at(name, a)
        reg = img[y0:y0 + col.shape[0]]
        reg[:] = reg * (1 - al[..., None]) + col
        if name == "far":
            ms = mist_at(a)                                 # mist drifting over the field
            mreg = img[1235:1455]
            mreg += ms[..., None] * np.array((0.15, 0.15, 0.27), np.float32) * (1 + 0.8 * g)
    # light: the night is cool blue and warms with the fireflies
    cool = np.array((0.92, 0.98, 1.30), np.float32)
    warmamb = np.array((1.15, 0.98, 0.80), np.float32)
    amb = cool * (1 - g) + warmamb * g
    light = amb[None, None, :] + glow[..., None] * WARM[None, None, :] * 2.4
    img *= light
    # ---------------- silhouettes: the tree and the figure, rim-lit by the glow
    tm = shift_static(ST.tree, P_MID, A_MID, a)
    te = shift_static(ST.tree_edge, P_MID, A_MID, a)
    img[:] = img * (1 - tm[..., None]) + SIL * tm[..., None]
    img += te[..., None] * (COOLRIM * 0.22 + np.clip(glow, 0, 1.5)[..., None] * WARM * 0.7)
    fy0, fx0, fm = figure_mask(a, oxm)
    fh, fw = fm.shape
    fe = np.clip(fm * (1 - blur(fm, 2.2)) * 3.0, 0, 1)
    reg = img[fy0:fy0 + fh, fx0:fx0 + fw]
    gl = glow[fy0:fy0 + fh, fx0:fx0 + fw]
    reg[:] = reg * (1 - fm[..., None]) + SIL * fm[..., None]
    reg += fe[..., None] * (COOLRIM * 0.26 + np.clip(gl, 0, 1.5)[..., None] * WARM * 0.8)
    # ---------------- emission
    img += E
    # ---------------- foreground: dotted earth + grass blades in silhouette
    y0, col, al = layer_at("fg", a)
    reg = img[y0:y0 + col.shape[0]]
    reg[:] = reg * (1 - al[..., None]) + col * light[y0:y0 + col.shape[0]]
    gy0, gh, sc = 1600, H - 1600, 2
    im = Image.new("L", (W * sc, gh * sc), 0)
    d = ImageDraw.Draw(im)
    oxf = A_FG * cam(a)
    for (bx, by, hb, wb, lean, n, ph, sw) in ST.blades:
        sway = lean + sw * math.sin(TAU * n * a / LOOP + ph)
        pts_l, pts_r = [], []
        for u in np.linspace(0, 1, 7):
            bend = sway * u * u
            x = bx + oxf + hb * math.sin(bend) * u
            y = by - hb * u * math.cos(bend)
            ww = wb * (1 - u) ** 0.8 + 0.4
            pts_l.append(((x - ww / 2) * sc, (y - gy0) * sc))
            pts_r.append(((x + ww / 2) * sc, (y - gy0) * sc))
        d.polygon(pts_l + pts_r[::-1], fill=255)
    gm = np.asarray(im, np.float32).reshape(gh, sc, W, sc).mean(axis=(1, 3)) / 255
    ge = np.clip(gm * (1 - blur(gm, 1.8)) * 3.0, 0, 1)
    reg = img[gy0:]
    reg[:] = reg * (1 - gm[..., None]) + SIL * 1.3 * gm[..., None]
    reg += ge[..., None] * (COOLRIM * 0.12 + np.clip(glow[gy0:], 0, 1.5)[..., None] * WARM * 0.6)
    # ---------------- bloom of every light
    img += bloom(E) * 0.9
    # ---------------- text, lit by the night (cool) and by the fireflies (warm)
    reg = img[:700]
    reg *= (1 - ST.t_halo[..., None])
    reg *= (1 - ST.t_halo2[..., None])
    cool_t = np.array((0.88, 0.92, 1.0), np.float32)
    warm_t = np.array((1.0, 0.93, 0.74), np.float32)
    fc = cool_t * (1 - g) + warm_t * g
    hc = np.array((0.80, 0.86, 1.0), np.float32) * (1 - g) + np.array((1.0, 0.84, 0.50), np.float32) * g
    reg[:] = reg * (1 - ST.phr[..., None]) + fc * ST.phr[..., None]
    reg[:] = reg * (1 - ST.sig[..., None]) + fc * 0.82 * ST.sig[..., None]
    reg[:] = reg * (1 - ST.hook[..., None]) + hc * ST.hook[..., None]
    d = a - T_CROWN
    if 0 <= d < 1.3:                                      # the letters light up as the path reaches the crown
        pos = -150 + 1600 * (d / 1.1)
        band = np.exp(-((ST.t_diag - pos) / 60) ** 2) * (1 - sm((d - 0.9) / 0.4))
        gm2 = np.maximum(np.maximum(ST.phr, ST.hook), ST.sig) * band
        reg += gm2[..., None] * FIRE * 0.75
        for (py, px), t0 in zip(ST.t_spark, ST.t_spark_t):
            u = d - t0 * (px / W)
            if 0 <= u < 0.5:
                splat(reg, px, py, sprite(1.6), FIRE, 1.2 * math.sin(math.pi * u / 0.5))
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def events():
    """story events for the sound: (scene time, kind, strength)"""
    ev = [(f["te"], "emerge", f["b"]) for f in ST.ff]
    ev.append((T_CROWN, "crown", 1.0))
    ts = np.sort(ST.leaf_ts)
    for t in ts[::12]:
        ev.append((float(t), "leaf", 1.0))
    for t in np.sort(ST.leaf_td)[::25]:
        ev.append((float(t), "away", 1.0))
    return sorted(ev)


def worker(i):
    return i, render_frame(i).tobytes()


def main():
    if sys.argv[1] == "--events":
        plan()
        for e in events():
            print(f"{e[0]:.4f} {e[1]} {e[2]:.2f}")
        return
    init()
    if sys.argv[1] == "--still":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, "stills", f"still_{i:03d}.png"))
        return
    out, frames_dir = sys.argv[1], sys.argv[2]
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "21", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)",
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 60, 120, 150, 179, 180, 195, 225, 270, 300, 330, 358, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
