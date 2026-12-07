#!/usr/bin/env python3
"""Alquimia Visual #02 - Silhouette Rhythm. 1080x1920, 30 fps, 12 s, perfect loop.

Frame i uses cyclic time a = i*12/359, so frame 359 == frame 0 (bit-identical source).
Layers (back to front): sky (gold -> magenta -> gold), sun + clouds, birds, far headlands,
water (glitter, wave lines, trembling reflections), pier + seated silhouette letting sand
slip from the hand, sand grains glinting against the sun, ripples where clumps hit the
water, foreground mooring post + floating dust/bokeh. A slow camera sway gives parallax:
each layer shifts by a different amount. Text is fixed and takes the ambient light.
"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
W, H, FPS, NF, LOOP = 1080, 1920, 30, 360, 12.0
HOR = 1160            # horizon line
WATER_AT_PIER = 1560  # where posts / falling sand meet the water (screen)
SUN = (322, 1108)     # low sun, just above the horizon, right behind the open hand
SUN_R = 60
# the figure/pier is designed in 'design coords' and scaled up around this anchor
FK, FAX, FAY, DWATER = 1.6, 566.0, 1478.0, 1478


def fig_xy(x, y):
    return FAX + (x - FAX) * FK - 0, WATER_AT_PIER + (y - FAY) * FK


def a_time(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)  # frame 359 -> exactly a=0


def cyc(a):
    """0 at gold, 1 at full magenta (a=6), back to 0 at a=12."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * a / LOOP)


def cam(a):
    return math.sin(2 * math.pi * a / LOOP)


def lerp(p, q, m):
    m = np.asarray(m, np.float32)
    if m.ndim > 0 and m.shape[-1] != 1:
        m = m[..., None]
    return np.asarray(p, np.float32) * (1 - m) + np.asarray(q, np.float32) * m


GOLD = dict(top=(0.58, 0.26, 0.15), mid=(0.98, 0.66, 0.33), hor=(1.0, 0.88, 0.58), sun=(1.0, 0.95, 0.78))
MAG = dict(top=(0.22, 0.07, 0.28), mid=(0.80, 0.24, 0.46), hor=(1.0, 0.50, 0.52), sun=(1.0, 0.78, 0.66))
INK = np.array([0.045, 0.025, 0.04], np.float32)


def pal(a):
    m = cyc(a)
    return {k: lerp(GOLD[k], MAG[k], m) for k in GOLD}


# ------------------------------------------------------------------ helpers
sys.path.insert(0, os.path.join(HERE, "..", "neon"))
from render_neon import blur_f  # noqa: E402  (FFT gaussian for float arrays)


def blur(a, r):
    if a.ndim == 2:
        return blur_f(a, r)
    return np.stack([blur(a[..., c], r) for c in range(a.shape[2])], -1)


def shift_x(a, dx):
    dx = int(round(dx))
    if dx == 0:
        return a
    out = np.empty_like(a)
    if dx > 0:
        out[:, dx:] = a[:, :-dx]
        out[:, :dx] = a[:, :1]
    else:
        out[:, :dx] = a[:, -dx:]
        out[:, dx:] = a[:, -1:]
    return out


def text_mask(txt, path, size, tracking=0, scale=3):
    fnt = ImageFont.truetype(path, size * scale)
    ws = [fnt.getlength(c) for c in txt]
    tot = int(sum(ws) + tracking * scale * (len(txt) - 1)) + 80 * scale
    asc, desc = fnt.getmetrics()
    im = Image.new("L", (tot, asc + desc + 40 * scale), 0)
    d = ImageDraw.Draw(im)
    x = 40 * scale
    for c, w in zip(txt, ws):
        d.text((x, 20 * scale), c, font=fnt, fill=255)
        x += w + tracking * scale
    im = im.crop(im.getbbox())
    im = im.resize((im.width // scale, im.height // scale), Image.LANCZOS)
    return np.array(im, np.float32) / 255


# ------------------------------------------------------------------ static
class S:
    pass


def build():
    st = S()
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    st.yy, st.xx = yy, xx
    # sky vertical parameter (0 top .. 1 horizon)
    st.v = np.clip(yy / HOR, 0, 1)
    # clouds: long thin streaks, a band of them above the horizon (static texture, shifted by sway)
    cw = W + 200
    cl = np.zeros((H, cw), np.float32)
    im = Image.new("L", (cw, H), 0)
    d = ImageDraw.Draw(im)
    for _ in range(46):
        cy = rng.uniform(780, 1040) if rng.random() < 0.7 else rng.uniform(380, 780)
        cx = rng.uniform(-100, cw)
        ln = rng.uniform(160, 620)
        th = rng.uniform(3, 12) * (0.6 + 0.6 * (cy - 380) / 660)
        d.ellipse([cx - ln / 2, cy - th / 2, cx + ln / 2, cy + th / 2], fill=int(rng.uniform(90, 230)))
    cl = np.array(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    st.clouds = cl
    # far headlands (left and right) on the horizon
    x = np.arange(W + 120, dtype=np.float32)
    hl = (np.clip(58 * np.exp(-((x - 40) / 190) ** 2) + 22 * np.exp(-((x - 190) / 70) ** 2), 0, None)
          + 6 * np.sin(x * 0.05) * np.exp(-((x - 80) / 200) ** 2))
    hr = 48 * np.exp(-((x - 1060) / 200) ** 2) + 18 * np.exp(-((x - 870) / 90) ** 2)
    st.far_h = np.maximum(hl, hr)
    # text layers
    cg = lambda n: os.path.join(FONTS, n)
    st.hook = text_mask("UN SABIO DIJO", cg("cormorant-garamond-latin-700-normal.woff"), 84, tracking=14)
    lines = ["No es que tengamos", "poco tiempo,", "es que perdemos", "mucho."]
    st.lines = [text_mask(t, cg("cormorant-garamond-latin-600-normal.woff"), 96, tracking=1) for t in lines]
    st.sig = text_mask("— atribuida a Séneca", cg("cormorant-garamond-latin-600-italic.woff"), 64, tracking=1)
    # compose text masks on a full-frame canvas
    tm = np.zeros((H, W), np.float32)
    hm = np.zeros((H, W), np.float32)
    sm = np.zeros((H, W), np.float32)

    def put(dst, m, y):
        h, w = m.shape
        x0 = (W - w) // 2
        dst[y:y + h, x0:x0 + w] = np.maximum(dst[y:y + h, x0:x0 + w], m)
        return y + h

    y = put(hm, st.hook, 176)
    # thin rule under the hook
    hm[y + 26:y + 29, 400:680] = 0.9
    y = 352
    for m in st.lines:
        y = put(tm, m, y) + 26
    put(sm, st.sig, y + 20)
    st.text_main, st.text_hook, st.text_sig = tm, hm, sm
    allt = np.maximum(np.maximum(tm, hm), sm)
    st.text_shadow = np.clip(blur(allt, 9) * 0.9 + blur(allt, 28) * 0.5, 0, 1)
    st.text_halo = blur(allt, 22)
    # sand grains: continuous release from the hand, periodic births
    n = 900
    st.sand = dict(b=rng.uniform(0, LOOP, n), life=rng.uniform(1.6, 3.6, n), vx=rng.uniform(-75, -25, n),
                   vy=rng.uniform(-14, 18, n), ax=rng.uniform(-70, -30, n), g=rng.uniform(40, 95, n),
                   tw=rng.integers(3, 9, n), ph=rng.uniform(0, 6.28, n), sz=rng.uniform(0.7, 1.9, n),
                   wob=rng.uniform(4, 16, n))
    # heavier clumps that reach the water (ripples + drop sounds); same release model, no wind lift
    st.clumps = [(0.35 + k * 1.5 + rng.uniform(-0.25, 0.25), rng.uniform(-40, -18), rng.uniform(-20, -6)) for k in range(8)]
    # dust motes in the air (wind), whole wraps per loop
    m = 70
    st.dust = dict(x0=rng.uniform(0, W + 200, m), y0=rng.uniform(300, 1350, m), k=rng.integers(1, 3, m),
                   ph=rng.uniform(0, 6.28, m), sz=rng.uniform(1.0, 2.6, m), tw=rng.integers(2, 7, m))
    # foreground bokeh
    st.bokeh = [(rng.uniform(0, W), rng.uniform(1150, 1900), rng.uniform(18, 46), rng.uniform(0, 6.28), int(rng.integers(1, 3)))
                for _ in range(9)]
    # birds: three gulls crossing once per loop
    st.birds = [(0.0, 0, 0.0), (40, -22, 0.7), (78, 14, 1.9)]
    return st


ST = None


def init():
    global ST
    ST = build()


# ------------------------------------------------------------------ figure & pier
def clump_pos(t, vx, vy):
    hx, hy = HAND
    return hx + vx * t - 12 * t * t, hy + vy * t + 0.5 * 420 * t * t


HAND_D = (418, 1296)
HAND = fig_xy(*HAND_D)


def clump_hit_time(vx, vy):
    hx, hy = HAND
    A, B, C = 0.5 * 420, vy, hy - WATER_AT_PIER
    return (-B + math.sqrt(B * B - 4 * A * C)) / (2 * A)


def draw_figure(d, a, s2, ox):
    """Pier + seated silhouette facing left. Coordinates scaled by s2, shifted by ox."""
    def P(x, y):
        X, Y = fig_xy(x, y)
        return ((X + ox) * s2, Y * s2)

    def poly(pts):
        d.polygon([P(*p) for p in pts], fill=255)

    def lin(p, q, w):
        d.line([P(*p), P(*q)], fill=255, width=int(w * s2 * FK))
        for c in (p, q):
            r = w * s2 * FK / 2
            cx, cy = P(*c)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)

    def circ(c, r):
        cx, cy = P(*c)
        r = r * FK
        d.ellipse([cx - r * s2, cy - r * s2, cx + r * s2, cy + r * s2], fill=255)

    # pier: deck, beam, posts
    poly([(486, 1384), (1200, 1384), (1200, 1400), (486, 1400)])
    poly([(492, 1400), (1200, 1400), (1200, 1412), (492, 1412)])
    for px in (504, 640, 790, 940, 1090):
        poly([(px - 9, 1400), (px + 9, 1400), (px + 10, DWATER + 3), (px - 10, DWATER + 3)])
    # cross braces
    lin((504, 1420), (640, 1470), 5)
    lin((640, 1420), (790, 1470), 5)
    # a coil of rope + bollard at the end
    poly([(700, 1384), (712, 1356), (728, 1356), (740, 1384)])
    breathe = 2.2 * math.sin(2 * math.pi * 3 * a / LOOP)  # 4 s breath
    sway = 1.5 * math.sin(2 * math.pi * 2 * a / LOOP + 0.6)
    hip = (566, 1382)
    sh = (552 + sway, 1272 - breathe)
    # legs over the edge
    lin(hip, (508, 1386), 30)
    swing = 6 * math.sin(2 * math.pi * 2 * a / LOOP)
    knee = (506, 1388)
    foot = (498 + swing * 0.4, 1468)
    lin(knee, foot, 22)
    poly([(foot[0] - 22, foot[1] - 4), (foot[0] + 8, foot[1] - 8), (foot[0] + 8, foot[1] + 8), (foot[0] - 24, foot[1] + 6)])
    # torso
    poly([(sh[0] - 30, sh[1] + 4), (sh[0] + 26, sh[1] - 2), (hip[0] + 26, hip[1]), (hip[0] - 34, hip[1] + 2)])
    # back arm resting on the deck
    lin((sh[0] + 12, sh[1] + 16), (606, 1336), 18)
    lin((606, 1336), (616, 1382), 15)
    # head + neck, slightly bowed toward the hand
    hd = (sh[0] - 14, sh[1] - 42)
    lin((sh[0] - 4, sh[1]), (hd[0] + 4, hd[1] + 20), 20)
    circ(hd, 27)
    poly([(hd[0] - 24, hd[1] - 2), (hd[0] - 30, hd[1] + 8), (hd[0] - 24, hd[1] + 12)])  # nose
    # hair lifting in the wind (strands toward the left, the wind direction)
    poly([(hd[0] - 20, hd[1] - 16), (hd[0] + 4, hd[1] - 30), (hd[0] + 26, hd[1] - 12), (hd[0] + 28, hd[1] + 14), (hd[0] + 10, hd[1] + 6)])
    fl = 5 * math.sin(2 * math.pi * 5 * a / LOOP)  # hair lifted by the wind behind the head
    poly([(hd[0] + 14, hd[1] - 22), (hd[0] + 46, hd[1] - 14 + fl), (hd[0] + 40, hd[1] - 4 + fl * 0.6),
          (hd[0] + 50, hd[1] + 4 + fl), (hd[0] + 24, hd[1] + 12)])
    # extended arm toward the sun; the hand slowly opens and tilts, sand slipping out
    el = (488, 1300 - breathe * 0.5)
    tilt = 3 * math.sin(2 * math.pi * 3 * a / LOOP + 1.0)
    hand = (HAND_D[0], HAND_D[1] + tilt * 0.3)
    lin((sh[0] - 14, sh[1] + 16), el, 19)
    lin(el, hand, 15)
    circ(hand, 11)
    for k in range(3):  # loose fingers, palm half open, pointing down-left
        ang = math.radians(150 + 18 * k + tilt * 3)
        lin(hand, (hand[0] + 22 * math.cos(ang), hand[1] + 22 * math.sin(ang) + 6), 5)


def render_frame(i):
    st = ST
    a = a_time(i)
    p = pal(a)
    c = cam(a)
    yy, xx = st.yy, st.xx
    img = np.zeros((H, W, 3), np.float32)
    # ---- sky
    v = st.v[..., None]
    sky = np.where(v < 0.55, lerp(p["top"], p["mid"], np.clip(v / 0.55, 0, 1)),
                   lerp(p["mid"], p["hor"], np.clip((v - 0.55) / 0.45, 0, 1) ** 1.4))
    img[:] = sky
    sx = SUN[0] + 4 * c
    d2 = (xx - sx) ** 2 + (yy - SUN[1]) ** 2
    glow = np.exp(-d2 / (2 * 120.0 ** 2)) * 0.55 + np.exp(-d2 / (2 * 380.0 ** 2)) * 0.35
    img += glow[..., None] * p["sun"][None, None, :] * 0.6
    disk = np.clip((SUN_R - np.sqrt(d2)) / 1.5, 0, 1)
    img = img * (1 - disk[..., None]) + disk[..., None] * (p["sun"] * 1.15)
    # clouds (lit from below by the sun, darker on top), slight drift with sway
    cl = st.clouds[:, 100 + int(round(-10 * c)):100 + int(round(-10 * c)) + W]
    cl_lit = lerp(p["mid"] * 0.75, p["sun"], np.clip(np.exp(-np.abs(xx - sx) / 420) * 0.9, 0, 1))
    img = img * (1 - 0.55 * cl[..., None]) + cl_lit * 0.55 * cl[..., None]
    # birds (mid-distance), crossing right->left once per loop, flapping
    bimg = Image.new("L", (W, H), 0)
    bd = ImageDraw.Draw(bimg)
    for dx, dy, phs in st.birds:
        bx = 1180 + dx - 1420 * (a / LOOP) + 18 * c
        by = 900 + dy + 10 * math.sin(2 * math.pi * 2 * a / LOOP + phs)
        fl = math.sin(2 * math.pi * 18 * a / LOOP + phs * 3)
        span = 15
        bd.line([(bx - span, by - 6 * fl), (bx, by + 2), (bx + span, by - 6 * fl)], fill=255, width=3)
    bm = np.array(bimg, np.float32)[..., None] / 255
    img = img * (1 - bm * 0.85) + INK * 1.5 * bm * 0.85
    # far headlands (hazy silhouettes)
    off = int(round(60 + 10 * c))
    fh = st.far_h[off:off + W]
    far = (yy >= HOR - fh[None, :]) & (yy < HOR)
    haze = lerp(p["hor"] * 0.55, INK * 3, 0.35)
    img[far] = haze
    # ---- water
    wy = yy[HOR:] - HOR
    depth = np.clip(wy / (H - HOR), 0, 1)
    mirror_v = np.clip((HOR - wy * 0.9) / HOR, 0, 1)[..., None]
    wsky = np.where(mirror_v < 0.55, lerp(p["top"], p["mid"], np.clip(mirror_v / 0.55, 0, 1)),
                    lerp(p["mid"], p["hor"], np.clip((mirror_v - 0.55) / 0.45, 0, 1) ** 1.4))
    wcol = wsky * (0.78 - 0.45 * depth[..., None]) + INK * 0.5
    # perspective wave lines moving toward the viewer
    persp = 1.0 / (wy + 6.0)
    wave = np.sin(2600 * persp * 0.35 + 2 * math.pi * 4 * a / LOOP + 0.8 * np.sin(xx[HOR:] * 0.013 + 2 * math.pi * a / LOOP))
    wcol *= (1 - 0.06 * (0.5 + 0.5 * wave))[..., None]
    # sun glitter column
    xw = xx[HOR:] - (sx + 10 * c)
    colw = 22 + 0.17 * wy
    col = np.exp(-(xw / colw) ** 2)
    g1 = 0.5 + 0.5 * np.sin(xx[HOR:] * 0.075 + 9 * np.sin(wy * 0.06) + 2 * math.pi * 5 * a / LOOP)
    g2 = 0.5 + 0.5 * np.sin(2600 * persp * 1.3 - 2 * math.pi * 7 * a / LOOP + xx[HOR:] * 0.01)
    gl = (g1 * g2) ** 7 * col * (1.3 - depth) * 0.85
    wcol += gl[..., None] * p["sun"] * 1.2
    img[HOR:] = wcol
    img[HOR - 1:HOR + 1] = img[HOR - 1:HOR + 1] * 0.7 + p["hor"] * 0.3
    # ---- pier + silhouette (mid layer, parallax 24 px)
    ox = 24 * c
    S2 = 2
    y0, y1 = 840, 1580
    fimg = Image.new("L", (W * S2, (y1 - y0) * S2), 0)
    fd = ImageDraw.Draw(fimg)

    class Off:
        pass
    # draw with y offset by shifting the drawing target
    fd2 = _OffsetDraw(fd, -y0)
    draw_figure(fd2, a, S2, ox)
    fm = np.array(fimg.resize((W, y1 - y0), Image.LANCZOS), np.float32) / 255
    fig = np.zeros((H, W), np.float32)
    fig[y0:y1] = fm
    # trembling reflection of the silhouette below the water line
    ref_h = H - WATER_AT_PIER
    ys = np.arange(ref_h, dtype=np.float32)
    src_y = np.clip((WATER_AT_PIER - 1 - ys * 1.05).round().astype(int), 0, H - 1)
    wob = 4.0 * np.sin(ys * 0.13 + 2 * math.pi * 6 * a / LOOP) + 2.2 * np.sin(ys * 0.37 - 2 * math.pi * 9 * a / LOOP)
    xs = np.clip((np.arange(W)[None, :] + wob[:, None] * (0.5 + ys[:, None] / ref_h)).round().astype(int), 0, W - 1)
    refl = fig[src_y[:, None].repeat(W, 1), xs]
    # broken by wave lines
    brk = 0.75 + 0.25 * np.sin(ys * 0.9 - 2 * math.pi * 8 * a / LOOP)[:, None]
    refl = blur(refl, 1.2) * brk * (1 - ys[:, None] / ref_h * 0.6)
    yr0 = WATER_AT_PIER
    img[yr0:yr0 + ref_h] = img[yr0:yr0 + ref_h] * (1 - 0.75 * refl[..., None]) + INK * 1.2 * 0.75 * refl[..., None]
    # silhouette with a rim of sunlight on the edges facing the sun (left/top)
    rim = np.clip(fig - np.roll(np.roll(fig, 3, axis=1), 2, axis=0), 0, 1)
    rim_amt = np.exp(-np.sqrt((xx - sx) ** 2 + (yy - SUN[1]) ** 2) / 520)
    img = img * (1 - fig[..., None]) + INK * fig[..., None]
    img += (rim * rim_amt * 1.4)[..., None] * p["sun"]
    # ---- sand grains glinting against the sun
    simg = np.zeros((H, W), np.float32)
    sd = st.sand
    hx, hy = HAND[0] + ox, HAND[1]
    age = (a - sd["b"]) % LOOP
    alive = age < sd["life"]
    t_ = age[alive]
    xs_ = hx + sd["vx"][alive] * t_ + 0.5 * sd["ax"][alive] * t_ ** 2 + sd["wob"][alive] * np.sin(2.3 * t_ + sd["ph"][alive])
    ys_ = hy + sd["vy"][alive] * t_ + 0.5 * sd["g"][alive] * t_ ** 2 - 6 * np.sin(1.7 * t_ + sd["ph"][alive])
    tw = 0.45 + 0.55 * (0.5 + 0.5 * np.sin(2 * math.pi * sd["tw"][alive] * a / LOOP * 4 + sd["ph"][alive] * 3)) ** 3
    fade = np.clip(t_ / 0.15, 0, 1) * np.clip((sd["life"][alive] - t_) / 0.6, 0, 1)
    backlit = 0.35 + 1.4 * np.exp(-np.sqrt((xs_ - sx) ** 2 + (ys_ - SUN[1]) ** 2) / 320)
    br = tw * fade * backlit
    xi, yi = np.round(xs_).astype(int), np.round(ys_).astype(int)
    ok = (xi > 1) & (xi < W - 2) & (yi > 1) & (yi < H - 2)
    for x_, y_, b_, s_ in zip(xi[ok], yi[ok], br[ok], sd["sz"][alive][ok]):
        simg[y_, x_] += b_ * s_
        if s_ > 1.2:
            simg[y_, x_ - 1] += b_ * 0.4
            simg[y_, x_ + 1] += b_ * 0.4
            simg[y_ - 1, x_] += b_ * 0.4
            simg[y_ + 1, x_] += b_ * 0.4
    # clumps falling into the water + ripples
    rimg = Image.new("L", (W, H), 0)
    rd = ImageDraw.Draw(rimg)
    for b, vx, vy in st.clumps:
        th = clump_hit_time(vx, vy)
        ag = (a - b) % LOOP
        if ag < th:
            x_, y_ = clump_pos(ag, vx, vy)
            x_ += ox
            xi_, yi_ = int(round(x_)), int(round(y_))
            simg[yi_ - 1:yi_ + 2, xi_ - 1:xi_ + 2] += 0.9
        elif ag < th + 0.9:
            x_, _ = clump_pos(th, vx, vy)
            x_ += ox
            r = 3 + 40 * (ag - th)
            al = int(220 * (1 - (ag - th) / 0.9) ** 1.5)
            rd.ellipse([x_ - r, WATER_AT_PIER - r * 0.22, x_ + r, WATER_AT_PIER + r * 0.22], outline=al, width=2)
    simg = simg + blur(simg, 2.0) * 2.2 + blur(simg, 7) * 2.0
    img += simg[..., None] * p["sun"][None, None, :] * 1.3
    rip = blur(np.array(rimg, np.float32) / 255, 0.8)
    img += rip[..., None] * p["sun"] * 0.45
    # ---- dust motes drifting with the wind (whole wraps per loop)
    du = st.dust
    span = W + 200
    dimg = np.zeros((H, W), np.float32)
    for j in range(len(du["x0"])):
        x_ = (du["x0"][j] - du["k"][j] * span * a / LOOP) % span - 100 + 40 * c
        y_ = du["y0"][j] + 14 * math.sin(2 * math.pi * du["k"][j] * a / LOOP + du["ph"][j])
        if 0 < x_ < W - 1:
            b_ = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(2 * math.pi * du["tw"][j] * a / LOOP + du["ph"][j])) ** 2
            dimg[int(y_), int(x_)] += b_ * du["sz"][j] * 0.6
    dimg = blur(dimg, 1.2) * 3 + blur(dimg, 5) * 2
    img += dimg[..., None] * p["sun"] * 0.6
    # ---- foreground: mooring post (big parallax, soft) + bokeh
    fx = 40 + 70 * c
    pimg = Image.new("L", (W, H), 0)
    pd = ImageDraw.Draw(pimg)
    pd.polygon([(fx - 70, 1560), (fx + 62, 1548), (fx + 74, H), (fx - 82, H)], fill=255)
    pd.ellipse([fx - 74, 1530, fx + 66, 1570], fill=255)
    pd.line([(fx + 60, 1600), (fx + 240, 1700), (fx + 420, 1760)], fill=255, width=12)  # rope
    pm = blur(np.array(pimg, np.float32) / 255, 3.5)
    img = img * (1 - pm[..., None]) + INK * 0.8 * pm[..., None]
    bk = np.zeros((H, W), np.float32)
    for bx, by, br_, ph, k in st.bokeh:
        x_ = bx + 70 * c + 20 * math.sin(2 * math.pi * k * a / LOOP + ph)
        y_ = by - 18 * math.sin(2 * math.pi * k * a / LOOP + ph * 0.7)
        rr = (xx[1100:] - x_) ** 2 + (yy[1100:] - y_) ** 2
        bk[1100:] += np.clip((br_ - np.sqrt(rr)) / 2.5, 0, 1) * (0.06 + 0.04 * math.sin(2 * math.pi * k * a / LOOP + ph))
    img += bk[..., None] * p["sun"]
    # ---- text: cream lit by the ambient, soft shadow for legibility, faint sun halo
    tcol = lerp((1.0, 0.97, 0.92), p["hor"], 0.28)
    hcol = lerp((1.0, 0.93, 0.80), p["sun"], 0.4)
    img = img * (1 - st.text_shadow[..., None] * np.array([0.50, 0.56, 0.52]))
    img += st.text_halo[..., None] * p["sun"] * 0.10
    for m_, col_ in ((st.text_main, tcol), (st.text_hook, hcol), (st.text_sig, tcol)):
        # light from the sun side: a touch warmer and brighter toward the bottom-left
        img = img * (1 - m_[..., None]) + col_ * m_[..., None]
    # ---- grade
    out = 1 - np.exp(-1.25 * img)
    out = out / (1 - math.exp(-1.25))
    vig = 1 - 0.22 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.55) / (H * 0.75)) ** 2)
    g = np.random.default_rng(500 + int(round(a * FPS)) % 24).normal(0, 0.008, (H // 2, W // 2)).astype(np.float32)
    out = out * vig[..., None] + g.repeat(2, 0).repeat(2, 1)[..., None]
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


class _OffsetDraw:
    """Wrap ImageDraw so figure coordinates (full-frame y) land in the crop buffer."""

    def __init__(self, d, dy):
        self.d, self.dy = d, dy

    def _t(self, pts):
        return [(x, y + self.dy * 2) for x, y in pts]

    def polygon(self, pts, fill):
        self.d.polygon(self._t(pts), fill=fill)

    def line(self, pts, fill, width):
        self.d.line(self._t(pts), fill=fill, width=width)

    def ellipse(self, box, fill):
        x0, y0, x1, y1 = box
        self.d.ellipse([x0, y0 + self.dy * 2, x1, y1 + self.dy * 2], fill=fill)


def worker(i):
    return i, render_frame(i).tobytes()


def main(out, frames_dir):
    import multiprocessing as mp
    init()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "slow", "-qp", "17", "-pix_fmt", "yuv420p", "-g", "30",
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)", "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0",
           "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            ff.stdin.write(buf)
            if i in (0, 90, 180, 270, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    if sys.argv[1] == "--still":
        init()
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, f"still_{i:03d}.png"))
    else:
        main(sys.argv[1], sys.argv[2])
