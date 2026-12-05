#!/usr/bin/env python3
"""Alquimia Visual #04 - Woodcut Print short. 1080x1920, 30 fps, 12 s, perfect loop.

Video: frame i uses cyclic time a = i*12/359 so frame 359 == frame 0 (impact frame).
Hammer cycle: 3 s (4 strikes per loop). Impact at a = 0, 3, 6, 9 (and 12 == 0).
"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
W, H = 1080, 1920
FPS, NF = 30, 360
LOOP = 12.0
CYCLE = 3.0

INK = np.array([26, 20, 17], np.float32)
PAPER = np.array([236, 225, 200], np.float32)
RED = np.array([172, 42, 28], np.float32)
ORANGE = np.array([214, 112, 38], np.float32)
YELLOW = np.array([246, 204, 112], np.float32)

# panel (scene) placement
PX, PY, PW, PH = 70, 370, 940, 790
OY = 70  # scene design coords are shifted down by OY inside the panel
FLOOR = 600
IMPACT = (605, 440)

# voice timing (video seconds) measured from frase_04.mp3 placed at 0.4 s
PENSAMOS = (3.98, 4.88)


def a_time(i):
    return i * LOOP / (NF - 1)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (x * 6 - 15) + 10)


# ---------------------------------------------------------------- static layers
def make_paper(seed=4):
    rng = np.random.default_rng(seed)
    # low-frequency mottling
    lo = rng.random((H // 120 + 2, W // 120 + 2)).astype(np.float32)
    lo = np.array(Image.fromarray((lo * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    fibers = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(fibers)
    for _ in range(900):
        x, y = rng.random() * W, rng.random() * H
        ang = rng.random() * math.pi
        ln = 6 + rng.random() * 22
        d.line([(x, y), (x + ln * math.cos(ang), y + ln * math.sin(ang))], fill=int(40 + rng.random() * 60), width=1)
    fib = np.array(fibers.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255
    shade = 1.0 + (lo - 0.5) * 0.03 + fine * 0.016 - fib * 0.08
    # vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2
    shade *= 1.0 - 0.10 * v
    return np.clip(PAPER[None, None, :] * shade[..., None], 0, 255)


def make_ink_grain(seed=9):
    """Fraction (0..1) of ink that actually transferred; woodcut prints have speckles."""
    rng = np.random.default_rng(seed)
    n = rng.random((H, W)).astype(np.float32)
    speck = (n > 0.985).astype(np.float32)
    speck = np.array(Image.fromarray((speck * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
    lo = rng.random((H // 6 + 2, W // 6 + 2)).astype(np.float32)
    lo = np.array(Image.fromarray((lo * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    return np.clip(1.0 - speck * 0.75 - (lo > 0.82) * 0.10, 0, 1)


def text_mask(txt, fnt, tracking=0, scale=2):
    """Render text to an anti-aliased mask (float32 0..1) with optional tracking."""
    big = ImageFont.truetype(fnt.path, fnt.size * scale)
    widths = [big.getlength(c) for c in txt]
    total = sum(widths) + tracking * scale * (len(txt) - 1)
    asc, desc = big.getmetrics()
    im = Image.new("L", (int(total) + 40 * scale, asc + desc + 20 * scale), 0)
    d = ImageDraw.Draw(im)
    x = 20 * scale
    for c, w in zip(txt, widths):
        d.text((x, 10 * scale), c, font=big, fill=255)
        x += w + tracking * scale
    bb = im.getbbox()
    im = im.crop(bb)
    im = im.resize((max(1, im.width // scale), max(1, im.height // scale)), Image.LANCZOS)
    return np.array(im, np.float32) / 255


def roughen(mask, seed, amt=0.9):
    """Hand-cut wobble on glyph edges without hurting legibility."""
    rng = np.random.default_rng(seed)
    h, w = mask.shape
    n = rng.random((h // 3 + 2, w // 3 + 2)).astype(np.float32)
    n = np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    m = np.clip((mask - 0.5) * 1.6 + 0.5 + (n - 0.5) * 0.35 * amt, 0, 1)
    return m


def shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    xs0, xs1 = max(0, -dx), min(w, w - dx)
    ys0, ys1 = max(0, -dy), min(h, h - dy)
    out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = a[ys0:ys1, xs0:xs1]
    return out


def blur(a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.array(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


class Layout:
    pass


def build_static():
    L = Layout()
    paper = make_paper()
    grain = make_ink_grain()
    L.paper, L.grain = paper, grain
    canvas = paper.copy()

    def put_ink(mask, x, y, color=INK, carve=1):
        h, w = mask.shape
        reg = canvas[y:y + h, x:x + w]
        g = grain[y:y + h, x:x + w]
        m = mask * g
        reg[:] = reg * (1 - m[..., None]) + color[None, None, :] * m[..., None]
        if carve:  # shallow carve: faint lighter inner lip at bottom-right
            inner = np.clip(mask - shift(mask, -carve, -carve), 0, 1) * mask
            reg[:] = reg * (1 - 0.22 * inner[..., None]) + PAPER * 0.22 * inner[..., None]

    # ---- hook: UN SABIO DIJO
    hook = roughen(text_mask("UN SABIO DIJO", font("alfa-slab-one-latin-400-normal.woff", 92), tracking=8), 11, 0.6)
    hx = (W - hook.shape[1]) // 2
    hy = 228
    put_ink(hook, hx, hy, INK, carve=0)
    L.hook_box = (hx, hy, hook.shape[1], hook.shape[0])
    # rules + diamonds (cut by hand look)
    d = Image.new("L", (W, H), 0)
    dd = ImageDraw.Draw(d)
    ry = hy + hook.shape[0] + 26
    dd.line([(150, ry), (W // 2 - 34, ry)], fill=255, width=4)
    dd.line([(W // 2 + 34, ry), (W - 150, ry)], fill=255, width=4)
    dd.line([(190, ry + 10), (W // 2 - 50, ry + 10)], fill=255, width=2)
    dd.line([(W // 2 + 50, ry + 10), (W - 190, ry + 10)], fill=255, width=2)
    cx = W // 2
    dd.polygon([(cx, ry - 14), (cx + 16, ry + 5), (cx, ry + 24), (cx - 16, ry + 5)], fill=255)
    for sx in (150, W - 150):
        dd.polygon([(sx, ry - 7), (sx + 8, ry), (sx, ry + 7), (sx - 8, ry)], fill=255)
    dmask = np.array(d, np.float32) / 255
    red_m = np.zeros_like(dmask)
    red_m[ry - 20:ry + 30, cx - 20:cx + 20] = dmask[ry - 20:ry + 30, cx - 20:cx + 20]
    put_ink(dmask - red_m, 0, 0, INK, carve=0)
    put_ink(red_m, 0, 0, RED, carve=0)

    # ---- panel frame (outer heavy border + thin inner line), drawn later over scene
    fr = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fr)
    fd.rectangle([PX - 14, PY - 14, PX + PW + 13, PY + PH + 13], outline=255, width=10)
    fd.rectangle([PX - 1, PY - 1, PX + PW, PY + PH], outline=255, width=3)
    L.frame = roughen(np.array(fr, np.float32) / 255, 21, 0.5)

    # ---- quote
    fq = font("im-fell-english-sc-latin-400-normal.woff", 84)
    fk = font("im-fell-english-sc-latin-400-normal.woff", 122)
    l1 = roughen(text_mask("No nos afectan las cosas,", fq, tracking=1), 31, 0.5)
    l2a = roughen(text_mask("sino lo que", fq, tracking=1), 32, 0.5)
    kw = text_mask("pensamos", fk, tracking=3)
    l3 = roughen(text_mask("de ellas.", fq, tracking=1), 33, 0.5)
    y1 = 1225
    put_ink(l1, (W - l1.shape[1]) // 2, y1, INK)
    # line 2: "sino lo que" + big keyword on its own line for weight
    y2 = y1 + l1.shape[0] + 34
    put_ink(l2a, (W - l2a.shape[1]) // 2, y2, INK)
    y3 = y2 + l2a.shape[0] + 26
    kx = (W - kw.shape[1]) // 2
    L.kw = (kw, kx, y3)
    y4 = y3 + kw.shape[0] + 30
    # "de ellas." under the keyword
    put_ink(l3, (W - l3.shape[1]) // 2, y4, INK)
    # signature
    fs = font("im-fell-english-latin-400-italic.woff", 54)
    sig = text_mask("— atribuida a Epicteto", fs, tracking=1)
    ys = y4 + l3.shape[0] + 44
    put_ink(sig * 0.92, (W - sig.shape[1]) // 2, ys, INK, carve=0)
    L.text_bottom = ys + sig.shape[0]
    L.base = canvas
    L.kw_mask = roughen(kw, 34, 0.4)
    return L


def deep_carve(canvas, L, depth=1.0, glint=None):
    """Keyword 'pensamos': red ink, cut deeper: gouge outline + bevel shading."""
    kw, kx, ky = L.kw_mask, L.kw[1], L.kw[2]
    pad = 18
    h, w = kw.shape
    m = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    m[pad:pad + h, pad:pad + w] = kw
    x0, y0 = kx - pad, ky - pad
    reg = canvas[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
    g = L.grain[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
    # gouge channel around letters (wood cut away -> dark ink outline ring)
    dil = np.clip(blur(m, 2.4) * 4.0 - 0.15, 0, 1)
    ring = np.clip(dil - m, 0, 1)
    reg[:] = reg * (1 - 0.85 * ring[..., None] * g[..., None]) + INK * (0.85 * ring[..., None] * g[..., None])
    # red ink body
    mm = m * g
    reg[:] = reg * (1 - mm[..., None]) + RED * mm[..., None]
    # bevel: deeper cut => stronger shadow on top-left inner walls, light on bottom-right
    k = int(round(4 + 3 * depth))
    sh = np.clip(m - shift(m, k, k), 0, 1) * m
    hl = np.clip(m - shift(m, -k // 2 - 1, -k // 2 - 1), 0, 1) * m
    sh = blur(sh, 0.5)
    hl = blur(hl, 0.4)
    reg[:] = reg * (1 - 0.75 * sh[..., None]) + INK * 0.75 * sh[..., None]
    reg[:] = reg * (1 - 0.35 * hl[..., None]) + np.array([240, 150, 120], np.float32) * 0.35 * hl[..., None]
    if glint is not None:
        # light band sweeping across the carved letters
        xx = np.arange(m.shape[1], dtype=np.float32)[None, :]
        yy = np.arange(m.shape[0], dtype=np.float32)[:, None]
        c = glint * (m.shape[1] + 200) - 100
        band = np.exp(-((xx + 0.35 * yy - c) / 34.0) ** 2) * m
        reg[:] = reg * (1 - 0.55 * band[..., None]) + YELLOW * 0.55 * band[..., None]


# ---------------------------------------------------------------- screens
def make_screens():
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    wob = 1.6 * np.sin(yy * 0.021 + xx * 0.013) + 0.9 * np.sin(xx * 0.047 - yy * 0.009)

    def tri(angle, period, wobk=1.0):
        a = math.radians(angle)
        u = xx * math.cos(a) + yy * math.sin(a) + wob * wobk
        f = u / period
        return np.abs(2 * (f - np.floor(f)) - 1).astype(np.float32), period

    return {
        0: tri(90, 10),   # wall: horizontal cuts (lines run horizontally)
        1: tri(90, 7, 0.6),  # floor
        2: tri(35, 6, 0.4),  # figure
        3: tri(-25, 6, 0.3),  # anvil/iron
        4: tri(0, 7, 0.5),   # hood: vertical lines
        5: tri(90, 4.5, 1.3),  # stump wood grain
    }


# ---------------------------------------------------------------- scene geometry
# All scene coordinates below are "design coords" (panel-relative, y shifted by OY when drawn).
SH0 = np.array([438.0, 262.0])   # hammer shoulder at rest (impact pose)
L1, L2, LH = 98.0, 94.0, 112.0   # upper arm, forearm, hammer handle


def arm_pose(s):
    """s=0 impact, s=1 fully raised. Returns shoulder, elbow, hand, head-center, psi."""
    S = SH0 + np.array([-14 * s, -8 * s])
    hand_imp = np.array([IMPACT[0] - LH, IMPACT[1] - 33.0])
    d = hand_imp - SH0
    phi0, r0 = math.atan2(d[1], d[0]), float(np.hypot(*d))
    phi1, r1 = math.radians(-110), 165.0
    phi = phi0 + (phi1 - phi0) * s
    r = r0 + (r1 - r0) * s
    psi = (math.radians(-170)) * s
    H_ = S + r * np.array([math.cos(phi), math.sin(phi)])
    cb = (L1 * L1 + r * r - L2 * L2) / (2 * L1 * r)
    beta = math.acos(max(-1, min(1, cb)))
    E = S + L1 * np.array([math.cos(phi + beta), math.sin(phi + beta)])
    head = H_ + LH * np.array([math.cos(psi), math.sin(psi)])
    return S, E, H_, head, psi


def swing_s(u):
    """u in [0,1): phase of the 3 s cycle, u=0 impact."""
    if u < 0.70:
        return 0.06 * math.sin(math.pi * min(u / 0.09, 1.0)) + smooth(u / 0.70) * 1.0
    if u < 0.80:
        return 1.0 + 0.05 * math.sin(math.pi * (u - 0.70) / 0.10)
    v = (u - 0.80) / 0.20
    return 1.0 - v ** 2.3


def thick_line(d, p, q, w, fill):
    d.line([tuple(p), tuple(q)], fill=fill, width=int(w))
    r = w / 2
    for c in (p, q):
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=fill)


def glow_flicker(a):
    return 1.0 + 0.06 * math.sin(2 * math.pi * 17 * a / LOOP + 0.3) + 0.04 * math.sin(2 * math.pi * 29 * a / LOOP + 1.7) \
        + 0.03 * math.sin(2 * math.pi * 43 * a / LOOP + 2.9)


def flash_amt(a):
    age = a % CYCLE
    return math.exp(-age / 0.09)


YY, XX = None, None


def render_scene(a, SCR):
    """Returns RGB float array (PH,PW,3) for the panel at cyclic time a."""
    global YY, XX
    if YY is None:
        YY, XX = np.mgrid[0:PH, 0:PW].astype(np.float32)
        YY = YY - OY  # design coords
    S2 = 2
    tone = Image.new("L", (PW * S2, PH * S2), 0)
    reg = Image.new("L", (PW * S2, PH * S2), 0)
    dt, dr = ImageDraw.Draw(tone), ImageDraw.Draw(reg)

    def T2(p):
        return (p[0] * S2, (p[1] + OY) * S2)

    def poly(pts, t, r):
        q = [T2(p) for p in pts]
        dt.polygon(q, fill=t)
        dr.polygon(q, fill=r)

    def line(p, q, w, t, r):
        thick_line(dt, np.array(T2(p)), np.array(T2(q)), w * S2, t)
        thick_line(dr, np.array(T2(p)), np.array(T2(q)), w * S2, r)

    def circ(c, rad, t, r):
        x, y = T2(c)
        box = [x - rad * S2, y - rad * S2, x + rad * S2, y + rad * S2]
        dt.ellipse(box, fill=t)
        dr.ellipse(box, fill=r)

    poly([(0, FLOOR), (PW, FLOOR), (PW, PH), (0, PH)], 60, 1)
    # hood + chimney (region 4)
    poly([(10, 330), (270, 330), (195, 40), (95, 40)], 30, 4)
    poly([(95, 40), (195, 40), (190, -OY), (100, -OY)], 22, 4)
    poly([(20, 330), (262, 330), (262, FLOOR), (20, FLOOR)], 25, 4)
    poly([(62, 420), (220, 420), (220, 520), (62, 520)], 255, 6)
    # tool rack on the back wall: bar + hanging tongs, hammers, horseshoes (region 3)
    poly([(640, 150), (900, 150), (900, 160), (640, 160)], 20, 3)
    for k_, x_ in enumerate((668, 712, 760, 812, 862)):
        if k_ % 2 == 0:  # tongs
            line((x_, 160), (x_ - 8, 292), 6, 20, 3)
            line((x_, 160), (x_ + 8, 292), 6, 20, 3)
            circ((x_, 160), 8, 20, 3)
        else:  # hammer hanging head-down
            line((x_, 160), (x_, 262), 7, 40, 3)
            poly([(x_ - 22, 262), (x_ + 22, 262), (x_ + 22, 286), (x_ - 22, 286)], 15, 3)
    # quench tub (right, front)
    poly([(818, 520), (920, 520), (912, FLOOR), (826, FLOOR)], 40, 5)
    poly([(812, 512), (926, 512), (926, 524), (812, 524)], 15, 3)
    poly([(822, 552), (918, 552), (917, 560), (823, 560)], 15, 3)
    # stump (region 5)
    poly([(572, 518), (668, 518), (678, FLOOR), (562, FLOOR)], 75, 5)
    # anvil (region 3)
    anvil = [(508, 450), (700, 450), (712, 452), (806, 458), (712, 472), (700, 476), (654, 478), (646, 506),
             (686, 512), (686, 522), (554, 522), (554, 512), (594, 506), (586, 478), (528, 476), (508, 462)]
    poly(anvil, 10, 3)
    poly([(510, 450), (700, 450), (712, 452), (796, 457), (712, 456), (700, 455), (510, 455)], 235, 3)
    # glowing workpiece
    poly([(552, 440), (654, 438), (656, 450), (550, 450)], 255, 6)

    # ---- smith (region 2): stocky, planted stance
    u = (a % CYCLE) / CYCLE
    s = swing_s(u)
    lean = 12 * s
    sq = 6 * (1 - s)  # knees bend a bit on the strike
    hips = (412, 418 + sq)
    # far arm with tongs (behind body)
    sh_b = (462 - lean, 278 - 6 * s)
    el_b = (494, 364)
    ha_b = (534, 418)
    line(sh_b, el_b, 34, 6, 2)
    line(el_b, ha_b, 28, 6, 2)
    circ(ha_b, 15, 6, 2)
    line(ha_b, (596, 446), 7, 20, 3)
    line(ha_b, (594, 436), 6, 20, 3)
    # legs (wide stance, knees bent)
    line((392, 420 + sq), (360, 512 + sq / 2), 50, 6, 2)
    line((360, 512 + sq / 2), (348, 588), 42, 6, 2)
    line((440, 420 + sq), (492, 506 + sq / 2), 50, 6, 2)
    line((492, 506 + sq / 2), (500, 588), 42, 6, 2)
    poly([(318, 580), (378, 576), (382, 602), (314, 602)], 4, 2)
    poly([(482, 580), (546, 582), (548, 602), (480, 602)], 4, 2)
    # torso (broad back, barrel chest)
    shb = (378 - lean, 262 - 6 * s)
    shf = (488 - lean, 270 - 6 * s)
    poly([shb, (shb[0] + 30, shb[1] - 18), (shf[0] - 20, shf[1] - 16), shf, (shf[0] + 8, shf[1] + 60),
          (468, 426 + sq), (384, 430 + sq), (shb[0] - 6, shb[1] + 70)], 6, 2)
    # leather apron (lighter block with its own cut)
    poly([(470 - lean * 0.8, 300 - 4 * s), (500 - lean * 0.6, 330), (486, 486 + sq), (420, 492 + sq), (436, 330)], 46, 2)
    # neck + head
    hc = (468 - lean * 1.1, 206 - 7 * s)
    line((hc[0] - 10, hc[1] + 26), (hc[0] - 14, hc[1] + 58), 34, 6, 2)
    circ(hc, 36, 8, 2)
    poly([(hc[0] - 2, hc[1] + 10), (hc[0] + 36, hc[1] + 8), (hc[0] + 22, hc[1] + 50), (hc[0] - 4, hc[1] + 44)], 4, 2)
    poly([(hc[0] - 38, hc[1] - 6), (hc[0] + 30, hc[1] - 24), (hc[0] + 24, hc[1] - 40), (hc[0] - 28, hc[1] - 36)], 4, 2)
    # hammer arm (front)
    S, E, Hn, head, psi = arm_pose(s)
    line(S, E, 38, 10, 2)
    line(E, Hn, 31, 10, 2)
    circ(Hn, 18, 10, 2)
    line(Hn, head, 12, 60, 5)
    nx, ny = -math.sin(psi), math.cos(psi)
    tx, ty = math.cos(psi), math.sin(psi)
    hl, ht = 44, 27
    cpts = [(head[0] + nx * hl + tx * ht, head[1] + ny * hl + ty * ht), (head[0] + nx * hl - tx * ht, head[1] + ny * hl - ty * ht),
            (head[0] - nx * hl * 0.8 - tx * ht * 0.85, head[1] - ny * hl * 0.8 - ty * ht * 0.85),
            (head[0] - nx * hl * 0.8 + tx * ht * 0.85, head[1] - ny * hl * 0.8 + ty * ht * 0.85)]
    poly(cpts, 0, 7)

    tone = np.array(tone.resize((PW, PH), Image.BOX), np.float32) / 255
    region = np.array(reg, np.uint8)[::2, ::2]

    # ---- lighting
    fl = glow_flicker(a)
    fa = flash_amt(a)
    gx, gy = 141, 470
    d2 = (XX - gx) ** 2 + (YY - gy) ** 2
    glow = 0.60 * fl * np.exp(-d2 / (2 * 230.0 ** 2))
    dI = (XX - IMPACT[0]) ** 2 + (YY - IMPACT[1]) ** 2
    hot = 0.26 * np.exp(-dI / (2 * 70.0 ** 2)) + 0.55 * fa * np.exp(-dI / (2 * 190.0 ** 2))
    light = glow + hot
    T = tone.copy()
    wall = region == 0
    T[wall] = 0.24 + 0.85 * light[wall]
    floor = region == 1
    persp = np.clip((YY - FLOOR) / (PH - OY - FLOOR), 0, 1)
    T[floor] = 0.30 + 0.18 * persp[floor] + 0.80 * light[floor]
    fig = region == 2
    T[fig] = T[fig] + 0.10 * light[fig]
    obj = (region == 3) | (region == 5)
    T[obj] = T[obj] + 0.22 * light[obj]
    T[region == 4] = T[region == 4] + 0.35 * glow[region == 4]
    figm = ((region == 2) | (region == 3) | (region == 7)).astype(np.float32)
    rimL = np.clip(figm - shift(figm, 7, 0), 0, 1)
    rimR = np.clip(figm - shift(figm, -6, 2), 0, 1)
    T = T + rimL * 0.85 * np.clip(glow * 1.7, 0, 1) + rimR * np.clip(hot * 1.6, 0, 0.9)
    T = np.clip(T, 0, 1)

    Wt = np.zeros_like(T)
    for rid, (tri, per) in SCR.items():
        m = region == rid
        Tm = T[m] * 1.25 - 0.2  # pure black below ~0.16, pure white near 1
        Wt[m] = np.clip((Tm - tri[m]) * per / 2 + 0.5, 0, 1)
    m7 = region == 7  # hammer head: solid iron with rim only
    Wt[m7] = np.clip(T[m7] * 1.2 - 0.15, 0, 1)
    bright = region == 6
    Wt[bright] = 1.0
    hearth = (region == 4) & (YY >= 330)
    mort = ((YY % 26) < 3) | ((((XX + ((YY // 26) % 2) * 22) % 44) < 3))
    Wt[hearth] = np.where(mort[hearth], np.clip(0.35 + glow[hearth], 0, 1), Wt[hearth] * 0.5)

    # ---- second block: flat warm colour, cut in two steps, slightly off-register
    warm = shift(np.clip(light * 1.25, 0, 1), 3, -2)
    edge = 0.012 * np.sin(XX * 0.045 + YY * 0.03)  # gently hand-cut block edge
    col = PAPER[None, None, :] * np.ones((PH, PW, 1), np.float32)
    b1 = ((warm + edge) > 0.36)[..., None]
    b2 = ((warm + edge) > 0.66)[..., None]
    col = np.where(b1, ORANGE[None, None, :] * 0.42 + PAPER[None, None, :] * 0.58, col)
    col = np.where(b2, ORANGE[None, None, :] * 0.80 + YELLOW[None, None, :] * 0.20, col)
    coal = np.zeros((PH, PW), bool)
    for cx_, cy_, rr in ((84, 506, 14), (112, 500, 12), (140, 509, 15), (172, 502, 13), (200, 508, 12), (98, 486, 8),
                         (156, 488, 9), (190, 484, 7)):
        coal |= ((XX - cx_) ** 2 + (YY - cy_) ** 2) < rr * rr
    hotcol = YELLOW * 0.6 + ORANGE * 0.4
    col = np.where(bright[..., None], hotcol[None, None, :], col)
    Wt[coal & bright] = 0.12
    rgb = INK[None, None, :] * (1 - Wt[..., None]) + col * Wt[..., None]
    return rgb, s, None


# ---------------------------------------------------------------- particles
def spark_set(k):
    rng = np.random.default_rng(100 + k)
    n = 52
    ang = rng.uniform(math.radians(-172), math.radians(-8), n)
    spd = rng.uniform(260, 1000, n) * (0.6 + 0.4 * np.abs(np.cos(ang)))
    life = rng.uniform(0.45, 1.5, n)
    vx, vy = np.cos(ang) * spd, np.sin(ang) * spd
    return vx, vy, life, rng.uniform(1.6, 3.2, n)


SPARKS = [spark_set(k) for k in range(4)]
EMB_RNG = np.random.default_rng(7)
EMB = [(EMB_RNG.uniform(0, LOOP), EMB_RNG.uniform(70, 210), EMB_RNG.uniform(2.0, 3.4), EMB_RNG.uniform(-14, 14),
        EMB_RNG.uniform(0, 6.28)) for _ in range(34)]
G = 1500.0


def spark_pos(x0, y0, vx, vy, t):
    x = x0 + vx * t
    y = y0 + vy * t + 0.5 * G * t * t
    if y > FLOOR - 2:
        A, B, C = 0.5 * G, vy, y0 - (FLOOR - 2)
        disc = B * B - 4 * A * C
        th = (-B + math.sqrt(max(disc, 0))) / (2 * A)
        vyh = (vy + G * th) * -0.35
        tt = t - th
        x = x0 + vx * th + vx * 0.55 * tt
        y = min((FLOOR - 2) + vyh * tt + 0.5 * G * tt * tt, FLOOR - 2)
    return x, y


def draw_particles(a):
    S2 = 2
    im = Image.new("RGBA", (PW * S2, PH * S2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def T2(p):
        return (p[0] * S2, (p[1] + OY) * S2)

    k = int(a // CYCLE) % 4
    age = a % CYCLE
    vx, vy, life, wd = SPARKS[k]
    x0, y0 = IMPACT[0], IMPACT[1] - 2
    for j in range(len(vx)):
        if age > life[j]:
            continue
        f = age / life[j]
        p1 = spark_pos(x0, y0, vx[j], vy[j], age)
        p0 = spark_pos(x0, y0, vx[j], vy[j], max(0.0, age - 0.035))
        if age < 0.02:
            p1 = (x0 + vx[j] * 0.024, y0 + vy[j] * 0.024)
            p0 = (x0 + vx[j] * 0.005, y0 + vy[j] * 0.005)
        if f < 0.35:
            c = YELLOW * (1 - f / 0.35) + ORANGE * (f / 0.35)
        else:
            c = ORANGE * (1 - (f - 0.35) / 0.65) + RED * ((f - 0.35) / 0.65)
        alpha = int(255 * (1 - max(0, f - 0.75) / 0.25))
        d.line([T2(p0), T2(p1)], fill=(int(c[0]), int(c[1]), int(c[2]), alpha), width=max(2, int(wd[j] * S2 * (1 - 0.5 * f))))
    if age < 0.12:  # impact starburst, carved rays
        fa = 1 - age / 0.12
        for r in range(15):
            th = math.radians(-180 + r * (180 / 14))
            r0, r1 = 34, 34 + 100 * (0.6 + 0.4 * ((r * 7) % 5) / 4)
            d.line([T2((x0 + math.cos(th) * r0, y0 + math.sin(th) * r0)), T2((x0 + math.cos(th) * r1, y0 + math.sin(th) * r1))],
                   fill=(int(YELLOW[0]), int(YELLOW[1]), int(YELLOW[2]), int(255 * fa)), width=int(5 * S2))
    for b, ex, lf, drift, ph in EMB:
        ea = (a - b) % LOOP
        if ea > lf:
            continue
        f = ea / lf
        x = ex + drift * ea + 9 * math.sin(ph + ea * 3.1)
        y = 418 - 150 * ea - 10 * ea * ea
        if y < -OY:
            continue
        c = ORANGE * (1 - f) + RED * f
        rr = 2.6 * (1 - 0.6 * f)
        cx, cy = T2((x, y))
        d.ellipse([cx - rr * S2, cy - rr * S2, cx + rr * S2, cy + rr * S2],
                  fill=(int(c[0]), int(c[1]), int(c[2]), int(230 * (1 - f * f))))
    im = im.resize((PW, PH), Image.LANCZOS)
    return np.array(im, np.float32)


# ---------------------------------------------------------------- frame
STATIC = None
SCREENS = None


def init():
    global STATIC, SCREENS
    STATIC = build_static()
    SCREENS = make_screens()


def render_frame(i):
    L = STATIC
    a = a_time(i)
    t_real = i / FPS
    canvas = L.base.copy()
    rgb, s, _ = render_scene(a, SCREENS)
    # ink grain on scene ink
    g = L.grain[PY:PY + PH, PX:PX + PW]
    lum_ink = np.clip(1 - (rgb.mean(axis=2) - INK.mean()) / (PAPER.mean() - INK.mean()), 0, 1)
    paper_patch = L.paper[PY:PY + PH, PX:PX + PW]
    rgb = rgb + (paper_patch - rgb) * ((1 - g) * lum_ink)[..., None]
    part = draw_particles(a)
    al = part[..., 3:4] / 255
    rgb = rgb * (1 - al) + part[..., :3] * al
    canvas[PY:PY + PH, PX:PX + PW] = rgb
    fm = L.frame * L.grain
    canvas = canvas * (1 - fm[..., None]) + INK * fm[..., None]
    # keyword: deeper carve + glint while it is spoken (returns to rest before loop end)
    p0, p1 = PENSAMOS
    if p0 <= t_real <= p1:
        x = (t_real - p0) / (p1 - p0)
        depth = 1.0 + 0.8 * math.sin(math.pi * x)
        deep_carve(canvas, L, depth=depth, glint=x)
    else:
        deep_carve(canvas, L, depth=1.0)
    return np.clip(canvas + 0.5, 0, 255).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


def main():
    out = sys.argv[1]
    frames_dir = sys.argv[2] if len(sys.argv) > 2 else None
    import multiprocessing as mp
    init()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "slow", "-qp", "15", "-pix_fmt", "yuv420p", "-g", "30", "-force_key_frames", "expr:eq(n,0)+eq(n,359)", "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.Pool(4, initializer=init) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            ff.stdin.write(buf)
            if frames_dir and i in (0, 45, 90, 120, 135, 150, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 30 == 0:
                print("frame", i, flush=True)
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--still":
        init()
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, f"still_{i:03d}.png"))
    else:
        main()
