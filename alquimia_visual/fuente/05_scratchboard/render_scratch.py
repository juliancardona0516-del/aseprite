#!/usr/bin/env python3
"""Alquimia Visual #05 - Scratchboard Long Take.
A tiny walker in a red cape (the only red) climbs a snowy mountain trail; the camera travels with
them in one continuous shot. Layers: static summit + sky (k=0), far ridge (k=0.5), trail slope (k=1),
foreground bank (k=1.6). Every layer travels exactly one period of its own content per loop.
Frame i uses cyclic time a = (i mod 359)*12/359, so frame 359 renders exactly the state of frame 0.
usage: render_scratch.py out.mp4 frames_dir   |   render_scratch.py --still i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
sys.path.insert(0, os.path.join(HERE, "..", "neon"))
from render_neon import blur_f  # FFT gaussian blur for float arrays

W, H, FPS, LOOP, NF = 1080, 1920, 30, 12.0, 360
D = 900.0            # trail-layer travel per loop (px) -> 75 px/s, slow and steady
S = 0.25             # trail slope (rises to the right)
STRIDES = 12         # walk cycles per loop (one stride per second)
T_STR = LOOP / STRIDES
H_TRAIL = 1547.5     # trail line on screen: y = H_TRAIL - S*x  (static for the k=1 layer)
X_WALK = 470.0
BAND = (318, 866)    # paper band in the sky (rows)
INK = np.array([0.020, 0.022, 0.030], np.float32)
RED = np.array([0.66, 0.07, 0.055], np.float32)
RED_HI = np.array([0.98, 0.26, 0.17], np.float32)


def a_time(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def cyc(a):  # 0 at the loop seam (cold dawn), 1 at mid-loop (golden light)
    return 0.5 - 0.5 * math.cos(2 * math.pi * a / LOOP)


def gust(a):  # shared with the audio script: wind strength 0..1, whole cycles per loop
    return 0.5 + 0.3 * math.sin(2 * math.pi * 2 * a / LOOP + 0.5) + 0.2 * math.sin(2 * math.pi * 3 * a / LOOP + 1.3)


def lights(a):
    c = cyc(a)
    amb = np.array([0.56, 0.68, 0.92]) * (1 - c) + np.array([0.93, 0.84, 0.68]) * c
    sun = np.array([0.74, 0.86, 1.00]) * (1 - c) + np.array([1.00, 0.80, 0.44]) * c
    inten = 0.80 + 0.35 * c
    return amb.astype(np.float32) * (0.86 + 0.14 * c), (sun * inten).astype(np.float32)


def lines(phase, T, aa):
    """Scratched lines: one per unit of phase, half-width T/2 (T in 0..1), anti-aliased over aa."""
    d = np.abs(phase - np.round(phase))
    return np.clip((0.5 * np.clip(T, 0, 1) - d) / aa + 0.5, 0, 1).astype(np.float32)


def down2(img):
    a = np.asarray(img, np.float32) / 255.0
    h, w = a.shape
    return a[: h - h % 2, : w - w % 2].reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ pine drawing (2x supersampled)
def draw_pine(dk, dw_sun, dw_amb, tip, height, rng, sc=2, coarse=1.0):
    """Black pine with scratched snow on the branch tops; lit strokes on the right side."""
    x0, y0 = tip[0] * sc, tip[1] * sc
    hh = height * sc
    n = max(4, int(height / 22))
    wmax = 0.36 * hh
    lw = max(2, int(round(1.6 * sc * coarse)))
    for k in range(n):
        f0 = k / n
        f1 = (k + 1.35) / n
        yt = y0 + f0 * hh * 0.92
        yb = y0 + min(1.0, f1) * hh * 0.92
        wt = wmax * (0.10 + 0.9 * f0 ** 0.9) * 0.35
        wb = wmax * (0.18 + 0.82 * min(1.0, f1) ** 0.9)
        jag = []
        m = 7
        for j in range(m + 1):
            fx = j / m
            xx = x0 - wb + 2 * wb * fx
            yy = yb - (0.10 + 0.25 * rng.random()) * (hh / n) * (j % 2)
            jag.append((xx, yy))
        dk.polygon([(x0 - wt, yt), (x0 + wt, yt)] + jag[::-1], fill=255)
        # snow on the upper edges: right side catches the sun, left side ambient only
        sl = [(x0 + wt * 0.3, yt + 1), (x0 + wb * 0.92, yb - (hh / n) * 0.35)]
        sr = [(x0 - wt * 0.3, yt + 1), (x0 - wb * 0.92, yb - (hh / n) * 0.35)]
        dw_sun.line(sl, fill=255, width=lw + sc)
        dw_amb.line(sr, fill=200, width=lw)
        # a few short scratches inside the lit half
        for _ in range(int(3 * coarse) + 2):
            fx = rng.uniform(0.15, 0.85)
            xx = x0 + fx * wb * 0.9
            yy = yt + (yb - yt) * rng.uniform(0.3, 0.8)
            ln = rng.uniform(4, 9) * sc * coarse
            dw_sun.line([(xx, yy), (xx + ln * 0.8, yy + ln * 0.35)], fill=210, width=max(1, lw - 1))
    # trunk
    tw = max(2, 0.035 * hh)
    dk.rectangle([x0 - tw, y0 + hh * 0.86, x0 + tw, y0 + hh * 1.02], fill=255)
    dk.polygon([(x0 - sc * 1.2, y0 - sc * 3), (x0 + sc * 1.2, y0 - sc * 3), (x0 + wmax * 0.06, y0 + hh * 0.05),
                (x0 - wmax * 0.06, y0 + hh * 0.05)], fill=255)


# ------------------------------------------------------------------ layer strips
class Strip:
    """A layer pre-rendered in its own world coords: channels (alpha, ambient whites, sun whites)."""

    def __init__(self, k, P, y0, diag):
        self.k, self.P, self.y0, self.diag = k, P, y0, diag
        self.sp = S * P if diag else 0.0
        self.rows = int(H - y0 + self.sp) + 2
        self.cols = int(W + P) + 2
        self.row_off = y0 - self.sp  # world y of strip row 0

    def grids(self):
        wy, wx = np.mgrid[0:self.rows, 0:self.cols].astype(np.float32)
        wy += self.row_off
        return wx, wy

    def sample(self, C):
        ox = self.k * C
        oy = self.sp - S * self.k * C if self.diag else 0.0
        ix, iy = int(math.floor(ox)), int(math.floor(oy))
        fx, fy = ox - ix, oy - iy
        n = H - self.y0
        a = self.data[iy:iy + n + 1, ix:ix + W + 1]
        top = a[:-1, :-1] * (1 - fx) + a[:-1, 1:] * fx
        bot = a[1:, :-1] * (1 - fx) + a[1:, 1:] * fx
        return top * (1 - fy) + bot * fy  # (n, W, 3)


def build_mid(rng):
    st = Strip(1.0, D, 760, True)
    P = st.P
    wx, wy = st.grids()
    h = wy + S * wx
    u = wx
    tau = 2 * math.pi / P
    ridge = H_TRAIL - 300 - 40 * np.sin(tau * u + 0.4) - 25 * np.sin(3 * tau * u + 1.7) - 12 * np.sin(7 * tau * u)
    up = (h >= ridge) & (h < H_TRAIL - 12)
    trail = (h >= H_TRAIL - 12) & (h < H_TRAIL + 6)
    lip = (h >= H_TRAIL + 6) & (h < H_TRAIL + 13)
    down = h >= H_TRAIL + 13
    A = (h >= ridge).astype(np.float32)
    # snowfield above the trail: contour lines that ride gentle drifts; the sun rakes from the right
    wob = 6 * np.sin(2 * tau * u + 0.3) + 3 * np.sin(5 * tau * u + 2.0)
    drift = np.sin(3 * tau * u + h / 41.0) * np.sin(2 * tau * u + 1.1)
    T_up = 0.46 + 0.20 * drift + 0.45 * np.exp(-(h - ridge) / 10.0) - 0.18 * sm((h - (H_TRAIL - 60)) / 48)
    L_up = np.clip(0.55 + 0.45 * drift, 0, 1)
    c_up = lines((h + wob) / 5.0, T_up, 0.2)
    # trail: packed bright snow, fine lines
    c_tr = lines((h + 0.6 * wob) / 3.2, 0.82, 0.31)
    # dark lip of shadow under the trail edge, then the falling slope in shade
    depth = np.clip((h - H_TRAIL) / 520.0, 0, 1)
    T_dn = 0.30 - 0.12 * depth + 0.10 * np.sin(4 * tau * u + h / 53.0)
    c_dn = lines((h * 0.92 + 0.25 * (wx % 7) * 0 + 1.6 * wob) / 5.5, T_dn, 0.18)
    Wv = np.where(up, c_up, 0) + np.where(trail, c_tr, 0) + np.where(lip, 0.0, 0) + np.where(down, c_dn, 0)
    Lv = np.where(up, L_up, 0) + np.where(trail, 0.75, 0) + np.where(down, 0.18, 0)
    Wa = (Wv * (1 - Lv)).astype(np.float32)
    Ws = (Wv * Lv).astype(np.float32)
    # pines: upslope stands and tree tops rising from below the trail
    sc = 2
    imk = Image.new("L", (st.cols * sc, st.rows * sc), 0)
    ims = Image.new("L", imk.size, 0)
    ima = Image.new("L", imk.size, 0)
    dk, ds, da = ImageDraw.Draw(imk), ImageDraw.Draw(ims), ImageDraw.Draw(ima)
    trees = []
    for j in range(7):  # above the trail (bases on the snowfield)
        uu = (j + rng.uniform(0.1, 0.9)) * P / 7
        hb = H_TRAIL - rng.uniform(70, 175)
        trees.append((uu, hb, rng.uniform(90, 165)))
    for j in range(5):  # below the trail: only tops show, never above the path
        uu = (j + rng.uniform(0.1, 0.9)) * P / 5
        hb = H_TRAIL + rng.uniform(260, 340)
        trees.append((uu, hb, hb - H_TRAIL - rng.uniform(45, 110)))
    trees.sort(key=lambda t: t[1])
    for uu, hb, ht in trees:
        seed = int(uu * 7 + hb)
        for n in (-1, 0, 1, 2):
            x = uu + n * P
            if x < -200 or x > st.cols + 200:
                continue
            yb = hb - S * x - st.row_off
            draw_pine(dk, ds, da, (x, yb - ht), ht, np.random.default_rng(seed), sc)
    tk, tsun, tamb = down2(imk), down2(ims), down2(ima)
    tk = np.maximum(tk, np.maximum(tsun, tamb))
    A = np.maximum(A, tk)
    Wa = Wa * (1 - tk) + tamb * 0.8
    Ws = Ws * (1 - tk) + tsun
    st.data = np.stack([A, Wa, Ws], -1).astype(np.float32)
    return st


def build_fg(rng):
    st = Strip(1.6, 1.6 * D, 1100, True)
    P = st.P
    wx, wy = st.grids()
    h = wy + S * wx
    u = wx
    tau = 2 * math.pi / P
    top = H_TRAIL + 330 + 40 * np.sin(tau * u + 2.2) + 22 * np.sin(3 * tau * u + 0.7) + 10 * np.sin(8 * tau * u)
    A = sm((h - top) / 1.5)
    dh = np.maximum(h - top, 0)
    T = 0.95 * np.exp(-dh / 9.0) + 0.30 * np.exp(-dh / 40.0) + 0.06 + 0.05 * np.sin(5 * tau * u + h / 31.0)
    c = lines((h + 5 * np.sin(4 * tau * u)) / 9.0, T, 0.12)
    Wa = c * 0.35 * A
    Ws = c * 0.65 * A
    sc = 2
    imk = Image.new("L", (st.cols * sc, st.rows * sc), 0)
    ims = Image.new("L", imk.size, 0)
    ima = Image.new("L", imk.size, 0)
    dk, ds, da = ImageDraw.Draw(imk), ImageDraw.Draw(ims), ImageDraw.Draw(ima)
    items = [(0.10, 325), (0.43, 265), (0.64, 335), (0.88, 295)]  # tips stay under the walker
    for fu, ht in items:
        uu = fu * P
        hb = H_TRAIL + 360
        for n in (-1, 0, 1, 2):
            x = uu + n * P
            if x < -300 or x > st.cols + 300:
                continue
            yb = hb - S * x - st.row_off
            draw_pine(dk, ds, da, (x, yb - ht), ht, np.random.default_rng(int(uu)), sc, coarse=1.8)
    tk, tsun, tamb = down2(imk), down2(ims), down2(ima)
    tk = np.maximum(tk, np.maximum(tsun, tamb))
    A = np.maximum(A, tk)
    Wa = Wa * (1 - tk) + tamb * 0.8
    Ws = Ws * (1 - tk) + tsun
    st.data = np.stack([A, Wa, Ws], -1).astype(np.float32)
    return st


def build_far(rng):
    st = Strip(0.5, 0.5 * D, 1000, False)
    P = st.P
    wx, wy = st.grids()
    tau = 2 * math.pi / P
    r = 1112 + 26 * np.sin(tau * wx + 1.0) + 14 * np.sin(2 * tau * wx + 0.2) + 7 * np.sin(5 * tau * wx + 2.5)
    d = wy - r
    A = sm(d / 1.2)
    T = 0.40 + 0.30 * np.exp(-d / 14.0) + 0.08 * np.sin(3 * tau * wx + d / 23.0)
    c = lines((d + 4 * np.sin(2 * tau * wx)) / 3.4, T, 0.3) * A
    rr = r[:, :1].copy()
    sc = 2
    imk = Image.new("L", (st.cols * sc, st.rows * sc), 0)
    ims = Image.new("L", imk.size, 0)
    ima = Image.new("L", imk.size, 0)
    dk, ds, da = ImageDraw.Draw(imk), ImageDraw.Draw(ims), ImageDraw.Draw(ima)
    rline = 1112 + 26 * np.sin(tau * np.arange(st.cols) + 1.0) + 14 * np.sin(2 * tau * np.arange(st.cols) + 0.2) \
        + 7 * np.sin(5 * tau * np.arange(st.cols) + 2.5)
    for j in range(16):
        uu = (j + rng.uniform(0.15, 0.85)) * P / 16
        ht = rng.uniform(16, 34)
        for n in (0, 1, 2, 3):
            x = uu + n * P
            if x > st.cols - 2:
                continue
            yb = rline[int(x)] + 6 - st.row_off
            draw_pine(dk, ds, da, (x, yb - ht), ht, np.random.default_rng(j), sc, coarse=0.6)
    tk, tsun, tamb = down2(imk), down2(ims), down2(ima)
    tk = np.maximum(tk, np.maximum(tsun, tamb)) * 0.9
    A = np.maximum(A, tk)
    Wa = c * 0.55 * (1 - tk) + tamb * 0.5
    Ws = c * 0.45 * (1 - tk) + tsun * 0.7
    st.data = np.stack([A, Wa, Ws], -1).astype(np.float32)
    return st


# ------------------------------------------------------------------ static sky, summit, band, text
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def text_mask(lines_, fnt, centers_y, tracking=0):
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    f2 = ImageFont.truetype(fnt.path, fnt.size * 2)
    for s, cy in zip(lines_, centers_y):
        if tracking:
            widths = [f2.getlength(ch) for ch in s]
            tot = sum(widths) + tracking * 2 * (len(s) - 1)
            x = W - tot / 2
            for ch, wdt in zip(s, widths):
                d.text((x, cy * 2), ch, font=f2, fill=255, anchor="lm")
                x += wdt + tracking * 2
        else:
            d.text((W, cy * 2), s, font=f2, fill=255, anchor="mm")
    return down2(im)


def build_static(rng):
    st = {}
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    st["yy"], st["xx"] = yy, xx
    GX, GY = 905.0, 985.0  # light source, low behind the summit
    dg = np.sqrt((xx - GX) ** 2 + ((yy - GY) * 1.25) ** 2)
    st["glow_d"] = dg
    # sky: horizontal scratched lines, wavy, denser toward the glow
    T_sky = 0.05 + 0.62 * np.exp(-dg / 230.0) + 0.20 * np.exp(-dg / 600.0) + 0.10 * sm((yy - 300) / 700)
    ph = (yy + 2.5 * np.sin(xx / 97.0 + yy / 210.0) + 1.5 * np.sin(xx / 41.0 + 1.3)) / 6.0
    c = lines(ph, T_sky, 0.17)
    near = np.clip(np.exp(-dg / 320.0) * 1.3, 0, 1)
    st["sky_a"], st["sky_s"] = c * (1 - near), c * near
    st["glow_add"] = (np.exp(-dg / 140.0) * 0.35 + np.exp(-dg / 420.0) * 0.18).astype(np.float32)
    # summit (k=0): the goal that never gets closer
    pk = [(-60, 1150), (150, 1060), (330, 1004), (470, 1048), (600, 978), (760, 918), (905, 1010), (990, 990),
          (1140, 1080)]
    px = np.array([p[0] for p in pk], np.float32)
    py = np.array([p[1] for p in pk], np.float32)
    r = np.interp(np.arange(W, dtype=np.float32), px, py)
    r = r + 4 * np.sin(np.arange(W) / 23.0) * 0.5 + 3 * np.sin(np.arange(W) / 9.0) * 0.4
    dr = np.gradient(r)
    d = yy - r[None, :]
    A = sm(d / 1.2)
    face = np.clip(dr[None, :] * 1.1, -1, 1)  # >0: slope faces right, toward the light
    T = 0.20 + 0.45 * np.clip(face, 0, 1) + 0.38 * np.exp(-d / 26.0) + 0.08 * np.sin(xx / 17.0 + d / 13.0)
    dirph = (d + xx * np.where(face > 0, -0.55, 0.55)) / 3.0
    cs = lines(dirph * 0.7 + d / 4.5 * 0.3, T, 0.32) * A
    Ls = np.clip(0.25 + 0.75 * np.clip(face, 0, 1) + 0.5 * np.exp(-d / 10.0), 0, 1)
    st["sum_A"], st["sum_a"], st["sum_s"] = A, cs * (1 - Ls), cs * Ls
    # stars (only meaningful above the band and in the gap below it)
    n = 150
    sx = rng.uniform(20, W - 20, n)
    sy = np.where(rng.random(n) < 0.7, rng.uniform(20, BAND[0] - 20, n), rng.uniform(BAND[1] + 15, 990, n))
    st["stars"] = (sx, sy, rng.uniform(0.4, 1.0, n), rng.integers(1, 4, n), rng.uniform(0, 2 * math.pi, n))
    # paper band with blade-scratched edges
    band = np.zeros((H, W), np.float32)
    band[BAND[0]:BAND[1]] = 1
    im = Image.new("L", (W * 2, H * 2), 0)
    dd = ImageDraw.Draw(im)
    for edge, sgn in ((BAND[0], -1), (BAND[1], 1)):
        for _ in range(260):
            dist = rng.exponential(7.0)
            y = edge + sgn * dist
            x0 = rng.uniform(-200, W)
            ln = rng.uniform(30, 260) * math.exp(-dist / 18)
            th = rng.uniform(1.4, 3.6)
            dd.line([(x0 * 2, y * 2), ((x0 + ln) * 2, (y + rng.uniform(-1.5, 1.5)) * 2)], fill=255,
                    width=int(th * 2))
    ext = down2(im)
    cut = Image.new("L", (W * 2, H * 2), 0)
    dc = ImageDraw.Draw(cut)
    for edge, sgn in ((BAND[0], 1), (BAND[1], -1)):
        for _ in range(60):
            y = edge + sgn * rng.exponential(4.0)
            x0 = rng.uniform(-100, W)
            dc.line([(x0 * 2, y * 2), ((x0 + rng.uniform(20, 120)) * 2, y * 2)], fill=255, width=2)
    band = np.clip(np.maximum(band, ext) - down2(cut) * 0.9, 0, 1)
    st["band"] = band
    grain = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
    grain = np.kron(grain, np.ones((4, 4), np.float32))
    st["paper_tex"] = (blur_f(grain, 2.0) * 0.035 + rng.normal(0, 0.006, (H, W)).astype(np.float32))
    st["band_light"] = (0.93 + 0.07 * np.clip((xx - 200) / 800, 0, 1)).astype(np.float32)
    # texts
    f_hook = font("im-fell-english-sc-latin-400-normal.woff", 78)
    f_ph = font("im-fell-english-latin-400-normal.woff", 96)
    f_sig = font("im-fell-english-latin-400-italic.woff", 58)
    st["hook"] = text_mask(["LÉELO OTRA VEZ"], f_hook, [204], tracking=7)
    st["phrase"] = text_mask(["No importa lo lento", "que vayas, mientras", "no te detengas."], f_ph,
                             [446, 562, 678])
    st["sig"] = text_mask(["— atribuida a Confucio"], f_sig, [790])
    # hook is scratched into the dark sky: faint engraving lines inside the letters
    st["hook_lines"] = 0.82 + 0.18 * lines(yy / 3.0, 0.7, 0.33)
    # vignette
    vx = (xx - W / 2) / (W / 2)
    vy = (yy - H * 0.55) / (H * 0.62)
    st["vig"] = (1 - 0.30 * np.clip(vx ** 2 + vy ** 2 - 0.25, 0, 1.5) / 1.5).astype(np.float32)
    # snow flakes: (x0, y0, size, depth, vy cycles, vx cycles, sway amp, phase)
    flakes = []
    for depth, n, sz, vyc, vxc, amp in ((0, 260, 1.4, 2, -1, 10), (1, 170, 2.3, 3, -2, 16), (2, 46, 4.4, 5, -3, 26)):
        for _ in range(n):
            flakes.append((rng.uniform(0, W + 80), rng.uniform(0, H + 80), sz * rng.uniform(0.75, 1.25), depth,
                           vyc, vxc, amp * rng.uniform(0.5, 1.2), rng.uniform(0, 2 * math.pi)))
    st["flakes"] = flakes
    # fog noise tables (periodic in x)
    st["fogA_ph"] = rng.uniform(0, 2 * math.pi, 6)
    st["fogB_ph"] = rng.uniform(0, 2 * math.pi, 6)
    return st


class State:
    pass


ST = State()


def init():
    rng = np.random.default_rng(5)
    ST.s = build_static(rng)
    ST.far = build_far(rng)
    ST.mid = build_mid(rng)
    ST.fg = build_fg(rng)


# ------------------------------------------------------------------ walker
def hip_world(t):
    return X_WALK + 12 * math.sin(2 * math.pi * t / LOOP) + D * t / LOOP


def foot_rel(t, j, stance=0.6, L=0.5 * 75 * 0.6 * 2 / 2, lead=22.5):
    """Foot x relative to the hip (world-fixed during stance, so nothing slides) and lift."""
    ph = t / T_STR + 0.5 * j
    n = math.floor(ph)
    f = ph - n
    tp = (n - 0.5 * j) * T_STR
    plant = hip_world(tp) + lead
    if f < stance:
        return plant - hip_world(t), 0.0, tp
    nxt = hip_world(tp + T_STR) + lead
    p = (f - stance) / (1 - stance)
    q = p * p * (3 - 2 * p)
    return plant + (nxt - plant) * q - hip_world(t), 7.0 * math.sin(math.pi * p), tp


def stick_rel(t):
    ph = t / T_STR - 0.42
    n = math.floor(ph)
    f = ph - n
    tp = (n + 0.42) * T_STR
    plant = hip_world(tp) + 27
    if f < 0.5:
        return plant - hip_world(t), 0.0
    nxt = hip_world(tp + T_STR) + 27
    p = (f - 0.5) / 0.5
    q = p * p * (3 - 2 * p)
    return plant + (nxt - plant) * q - hip_world(t), 6.0 * math.sin(math.pi * p)


def ik(hip, foot, l1=24.0, l2=24.0):
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    dist = min(math.hypot(dx, dy), l1 + l2 - 0.01)
    a = math.atan2(dy, dx)
    cosb = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    b = math.acos(max(-1, min(1, cosb)))
    ang = a + b  # knee bends forward (+x) for a leg hanging down
    return hip[0] + l1 * math.cos(ang), hip[1] + l1 * math.sin(ang)


def draw_walker(a):
    """Returns (x0, y0, black mask, red mask) for a small screen patch, drawn at 4x.
    Layering: far leg, torso, near leg, head -> red cape and hood -> front arm, hand and stick."""
    t = a
    xs = X_WALK + 12 * math.sin(2 * math.pi * t / LOOP)
    gy = H_TRAIL - S * xs  # screen y of the ground under the hip
    SC, PW, PH = 4, 190, 175
    ox, oy = xs - PW / 2, gy - 150
    k = (t / T_STR) % 1.0
    bob = 1.5 * math.cos(4 * math.pi * k)
    hip = (0.0, 54.0 + bob)
    lean = math.radians(10)
    sh = (hip[0] + 37 * math.sin(lean), hip[1] + 37 * math.cos(lean))
    head = (sh[0] + 15 * math.sin(lean + 0.12), sh[1] + 15 * math.cos(lean + 0.12))

    def P(p):  # body frame (y up) -> patch pixels (4x)
        return ((p[0] + PW / 2) * SC, (gy - oy - p[1]) * SC)

    back = Image.new("L", (PW * SC, PH * SC), 0)
    red = Image.new("L", back.size, 0)
    front = Image.new("L", back.size, 0)
    db, dr, dfr = ImageDraw.Draw(back), ImageDraw.Draw(red), ImageDraw.Draw(front)
    g = gust(a)
    lw = int(6.4 * SC)
    tw = 8.2
    nx, ny = math.cos(lean), -math.sin(lean)
    for j in (1, 0):  # far leg first
        fx, lift, _ = foot_rel(t, j)
        foot = (fx, S * fx + lift * 1.15 + 1.8)
        hj = (hip[0] + (1.8 if j else -1.8), hip[1])
        kn = ik(hj, foot, 29.0, 29.0)
        db.line([P(hj), P(kn), P(foot)], fill=255, width=lw, joint="curve")
        for q in (kn, foot):
            x, y = P(q)
            db.ellipse([x - lw / 2, y - lw / 2, x + lw / 2, y + lw / 2], fill=255)
        x, y = P(foot)
        db.polygon([(x - 2.4 * SC, y - 2.4 * SC), (x + 7.2 * SC, y - 1.2 * SC), (x + 7.2 * SC, y + 2.6 * SC),
                    (x - 3.6 * SC, y + 2.6 * SC)], fill=255)
        if j == 1:  # torso between the legs
            db.polygon([P((hip[0] - tw * nx, hip[1] - tw * ny)), P((hip[0] + tw * nx, hip[1] + tw * ny)),
                        P((sh[0] + (tw + 1) * nx, sh[1] + (tw + 1) * ny)),
                        P((sh[0] - (tw + 1) * nx, sh[1] - (tw + 1) * ny))], fill=255)
    hx, hy = P(head)
    rr = 8.6 * SC
    db.ellipse([hx - rr, hy - rr, hx + rr, hy + rr], fill=255)
    # red cape + hood, streaming back (left) in the wind
    om = 2 * math.pi * 30 / LOOP  # 30 flutters per loop
    back_top = (sh[0] - 8.5, sh[1] + 1)
    outer = []
    m = 9
    for i in range(m + 1):
        s_ = i / m
        bx = back_top[0] + (hip[0] - 12 - back_top[0]) * s_
        by = back_top[1] + (24 - back_top[1]) * s_
        dx = -(6 + 20 * g) * s_ ** 1.25 - 3.8 * math.sin(om * t - 3.0 * s_) * s_
        dy = (5 + 8 * g) * s_ ** 1.6 + 1.8 * math.sin(om * t - 2.2 * s_ + 1) * s_
        outer.append((bx + dx, by + dy))
    hem = []
    for i in range(1, 6):
        s_ = i / 6
        x0_, y0_ = outer[-1]
        hem.append((x0_ + (hip[0] + 3 - x0_) * s_, y0_ + (25 - y0_) * s_ + 2.2 * math.sin(om * t + 5 * s_)))
    frontc = [(hip[0] + 4, 36), (sh[0] + 4, sh[1] - 5), (sh[0] + 3, sh[1] + 4)]
    dr.polygon([P(p) for p in [back_top] + outer + hem + frontc], fill=255)
    hood = [(head[0] + 10 * math.cos(an), head[1] + 10 * math.sin(an))
            for an in np.linspace(math.radians(55), math.radians(250), 12)]
    tail = (head[0] - 15 - 6 * g, head[1] - 2 + 2.4 * math.sin(om * t + 0.7))
    dr.polygon([P(p) for p in hood + [tail, (head[0] - 3.5, head[1] - 8.5), (sh[0] - 7, sh[1] + 2)]], fill=255)
    # front arm, hand and walking stick (over the cape)
    sxr, slift = stick_rel(t)
    tip = (sxr, S * sxr + slift)
    shoulder = (sh[0] + 2.5, sh[1] - 3.5)
    hand = (shoulder[0] + 0.55 * (tip[0] - shoulder[0]) + 5, shoulder[1] + 0.42 * (tip[1] - shoulder[1]))
    vx, vy = hand[0] - tip[0], hand[1] - tip[1]
    nrm = math.hypot(vx, vy)
    top = (hand[0] + vx / nrm * 14, hand[1] + vy / nrm * 14)
    dfr.line([P(tip), P(top)], fill=255, width=int(2.6 * SC))
    elbow = ((shoulder[0] + hand[0]) / 2 + 3.5, (shoulder[1] + hand[1]) / 2 - 3.5)
    dfr.line([P(shoulder), P(elbow), P(hand)], fill=255, width=int(5.0 * SC), joint="curve")
    x, y = P(hand)
    dfr.ellipse([x - 3.1 * SC, y - 3.1 * SC, x + 3.1 * SC, y + 3.1 * SC], fill=255)
    small = lambda im: np.asarray(im.resize((PW, PH), Image.BOX), np.float32) / 255.0
    b, r, f = small(back), small(red), small(front)
    blk = np.clip(b * (1 - r) + f, 0, 1)
    rd = r * (1 - f)
    return int(round(ox)), int(round(oy)), blk, rd, (ox - round(ox), oy - round(oy))


def footprints(a):
    """Dark prints left in the trail: list of (x, y, rx, ry, opacity) on screen."""
    C = D * a / LOOP
    out = []
    for j in (0, 1):
        _, _, tp_now = foot_rel(a, j)
        for back in range(0, 26):
            tp = tp_now - back * T_STR
            age = a - tp
            if age < 0:
                continue
            u = hip_world(tp) + 22.5
            x = u - C
            if x < -20 or x > W + 20:
                continue
            side = -2.2 if j == 0 else 2.0
            y = H_TRAIL - S * x - 2 + side
            out.append((x, y, 6.0, 2.1, 0.85 * math.exp(-age / 9.0)))
    # stick holes
    ph = a / T_STR - 0.42
    n = math.floor(ph)
    for back in range(0, 13):
        tp = (n - back + 0.42) * T_STR
        if tp > a:
            continue
        x = hip_world(tp) + 27 - C
        if -10 < x < W + 10:
            out.append((x, H_TRAIL - S * x - 5.5, 1.6, 1.6, 0.7 * math.exp(-(a - tp) / 9.0)))
    return out


# ------------------------------------------------------------------ frame
def comp(img, rows, A, Wa, Ws, amb, sun):
    col = Wa[..., None] * amb + Ws[..., None] * sun + INK * (1 - np.clip(Wa + Ws, 0, 1))[..., None]
    img[rows] = img[rows] * (1 - A[..., None]) + col * A[..., None]


def render_frame(i):
    s = ST.s
    a = a_time(i)
    C = D * a / LOOP
    c = cyc(a)
    g = gust(a)
    amb, sun = lights(a)
    img = np.empty((H, W, 3), np.float32)
    img[:] = INK
    # sky + glow
    img += s["sky_a"][..., None] * amb * 0.9 + s["sky_s"][..., None] * sun
    img += s["glow_add"][..., None] * sun * (0.55 + 0.45 * c)
    # stars fade as the light warms; twinkle in whole cycles
    sx, sy, sb, sf, sph = s["stars"]
    vis = (1 - c) ** 1.6
    if vis > 0.01:
        for x, y, b, f, p in zip(sx, sy, sb, sf, sph):
            tw = 0.6 + 0.4 * math.sin(2 * math.pi * f * a / LOOP * 4 + p)
            v = b * tw * vis
            xi, yi = int(x), int(y)
            img[yi, xi] += amb * v
            img[yi - 1:yi + 2, xi] += amb * v * 0.35
            img[yi, xi - 1:xi + 2] += amb * v * 0.35
    # summit (static)
    full = slice(0, H)
    comp(img, full, s["sum_A"], s["sum_a"] * 0.85, s["sum_s"], amb, sun)
    # far ridge (k=0.5)
    far = ST.far.sample(C)
    rows = slice(ST.far.y0, H)
    comp(img, rows, far[..., 0], far[..., 1], far[..., 2], amb * 0.9, sun * 0.9)
    # fog A, drifting across the far ridge (period 540, whole period per loop)
    yy, xx = s["yy"], s["xx"]
    ph = s["fogA_ph"]
    y0, y1 = 1040, 1260
    xr = xx[y0:y1] + 540 * a / LOOP
    yr = yy[y0:y1]
    tau = 2 * math.pi / 540
    dens = (0.55 + 0.25 * np.sin(tau * xr + ph[0]) + 0.15 * np.sin(2 * tau * xr + ph[1] + yr / 40)
            + 0.08 * np.sin(5 * tau * xr + ph[2])) * np.exp(-((yr - 1150) / 55) ** 2)
    fl = 0.7 + 0.3 * lines(yr / 3.0 + 0.3 * np.sin(tau * xr * 2), 0.6, 0.33)
    fd = np.clip(dens * fl * 0.75, 0, 1)[..., None]
    img[y0:y1] = img[y0:y1] * (1 - fd) + (amb * 0.52 + sun * 0.10) * fd
    # far flakes
    draw_flakes(img, a, 0, amb, sun)
    # trail slope (k=1) with footprints
    mid = ST.mid.sample(C)
    r0 = ST.mid.y0
    A, Wa, Ws = mid[..., 0], mid[..., 1].copy(), mid[..., 2].copy()
    fp = Image.new("L", (W * 2, (H - r0) * 2), 0)
    dfp = ImageDraw.Draw(fp)
    for x, y, rx, ry, op in footprints(a):
        yy2 = (y - r0) * 2
        dfp.ellipse([(x - rx) * 2, yy2 - ry * 2, (x + rx) * 2, yy2 + ry * 2], fill=int(255 * op))
    fpm = down2(fp)
    Wa *= 1 - fpm
    Ws *= 1 - fpm
    comp(img, slice(r0, H), A, Wa, Ws, amb, sun)
    draw_flakes(img, a, 1, amb, sun)
    # walker
    wx0, wy0, bm, rm, _ = draw_walker(a)
    ph_ = img[wy0:wy0 + bm.shape[0], wx0:wx0 + bm.shape[1]]
    um = np.clip(bm + rm, 0, 1)
    rim = np.clip(um - np.roll(np.roll(um, -2, axis=1), 1, axis=0), 0, 1)  # edge facing right/up: the light
    yl, xl = np.mgrid[0:bm.shape[0], 0:bm.shape[1]].astype(np.float32)
    capelines = lines((xl * 0.5 + yl) / 2.6, 0.38, 0.4)
    redc = RED[None, None, :] * (1 - capelines[..., None] * 0.6) + RED_HI * 0.75 * capelines[..., None] * 0.6
    redc = redc * (0.75 + 0.35 * c)
    ph_[:] = ph_ * (1 - um[..., None]) + INK * bm[..., None] + redc * rm[..., None]
    rim_col = np.where(rm[..., None] > 0.3, RED_HI * (0.9 + 0.3 * c), sun * 0.95)
    ph_ += rim[..., None] * rim_col * 0.85
    # fog B: low valley mist under the trail (period 1080, whole period per loop)
    y0, y1 = 1360, H
    xr = xx[y0:y1] + 1080 * a / LOOP
    yr = yy[y0:y1]
    tau = 2 * math.pi / 1080
    phb = s["fogB_ph"]
    base_y = H_TRAIL + 170 - S * xx[y0:y1]
    dens = (0.5 + 0.3 * np.sin(tau * xr + phb[0]) + 0.2 * np.sin(3 * tau * xr + phb[1] + yr / 60)
            + 0.1 * np.sin(7 * tau * xr + phb[2])) * np.exp(-((yr - base_y) / 110) ** 2)
    fl = 0.7 + 0.3 * lines(yr / 4.0 + 0.4 * np.sin(tau * xr * 3), 0.6, 0.25)
    fd = np.clip(dens * fl * 0.70, 0, 1)[..., None]
    img[y0:y1] = img[y0:y1] * (1 - fd) + (amb * 0.50 + sun * 0.12) * fd
    # foreground (k=1.6)
    fgs = ST.fg.sample(C)
    comp(img, slice(ST.fg.y0, H), fgs[..., 0], fgs[..., 1], fgs[..., 2], amb, sun)
    draw_flakes(img, a, 2, amb, sun)
    # paper band in the sky: clean scratched-out strip that takes the light; the phrase in ink on it
    bnd = s["band"][..., None]
    paper = (np.array([0.90, 0.93, 0.97]) * (1 - c) + np.array([0.99, 0.93, 0.81]) * c).astype(np.float32)
    paper_img = (paper * (0.95 + 0.05 * c)) * s["band_light"][..., None] * (1 + s["paper_tex"][..., None])
    ink_t = np.clip(s["phrase"] + s["sig"] * 0.92, 0, 1)[..., None]
    ink_col = np.array([0.055, 0.050, 0.060], np.float32)
    paper_img = paper_img * (1 - ink_t) + ink_col * ink_t
    img = img * (1 - bnd) + paper_img * bnd
    # hook scratched into the night above the band, catching the light
    hk = (s["hook"] * s["hook_lines"])[..., None]
    hook_col = (np.array([0.88, 0.92, 0.98]) * (1 - c) + np.array([1.0, 0.93, 0.80]) * c).astype(np.float32)
    img = img * (1 - hk) + hook_col * hk
    # vignette, grain
    img *= s["vig"][..., None]
    gr = np.random.default_rng(900 + int(round(a * FPS)) % 24).normal(0, 0.006, (H // 2, W // 2)).astype(np.float32)
    img += np.kron(gr, np.ones((2, 2), np.float32))[..., None]
    return (np.clip(img, 0, 1) ** (1 / 1.0) * 255 + 0.5).astype(np.uint8)


def draw_flakes(img, a, depth, amb, sun):
    s = ST.s
    band = s["band"]
    Hh, Ww = H + 80, W + 80
    gl = gust(a)
    for x0, y0, sz, dpt, vyc, vxc, amp, ph in s["flakes"]:
        if dpt != depth:
            continue
        y = (y0 + vyc * Hh * a / LOOP) % Hh - 40
        x = (x0 + vxc * Ww * a / LOOP + amp * math.sin(2 * math.pi * 2 * a / LOOP + ph)
             + amp * 0.6 * math.sin(2 * math.pi * 5 * a / LOOP + 2 * ph)) % Ww - 40
        xi, yi = int(x), int(y)
        r = int(math.ceil(sz * 1.5)) + (2 if depth == 2 else 0)
        if xi - r < 0 or yi - r < 0 or xi + r + 1 >= W or yi + r + 1 >= H:
            continue
        if band[yi, xi] > 0.5:
            continue
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        fx, fy = x - xi, y - yi
        if depth == 2:  # near flakes: soft, streaked along their fall
            d2 = (xx - fx) ** 2 + ((yy - fy) * 0.55) ** 2
            v = np.exp(-d2 / (2 * (sz * 0.7) ** 2)) * 0.75
        else:
            d2 = (xx - fx) ** 2 + (yy - fy) ** 2
            v = np.clip(sz - np.sqrt(d2) + 0.5, 0, 1) * (0.55 if depth == 0 else 0.8)
        col = amb * 0.75 + sun * 0.30
        img[yi - r:yi + r + 1, xi - r:xi + r + 1] += v[..., None] * col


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
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "19", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)", "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 90, 180, 270, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
