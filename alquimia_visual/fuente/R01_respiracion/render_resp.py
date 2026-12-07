#!/usr/bin/env python3
"""Alquimia Visual R01 - Box breathing 4-4-4-4, Neon Tubes. 1080x1920, 30 fps, 16 s (480 frames).

Time of frame i is t = i/30 (exact). Phases switch on frames 120, 240, 360 (4/8/12 s);
counter digits switch every 30 frames. Everything is periodic in 16 s, so the frame that
would follow frame 479 (t = 16) is bit-identical to frame 0: the loop does not jump.

The square is traced from the bottom-left corner: up (INHALA), right (SOSTEN), down (EXHALA),
left (SOSTEN). At t = 0 (== 16) the closed square is fully lit and fades out over ~0.9 s
while the new trace starts, so the closure and restart read as one continuous gesture.
"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "neon"))
import render_neon as RN  # noqa: E402  (wall, blur, text, emission helpers from short #05)

W, H, FPS = 1080, 1920, 30
NF, LOOP, PHASE = 480, 16.0, 4.0
GROUND = RN.GROUND
RAIN_SPAN = H + 300

CYAN = np.array([0.12, 0.85, 1.00], np.float32)
VIOLET = np.array([0.62, 0.40, 1.00], np.float32)
PINK = np.array([1.0, 0.10, 0.52], np.float32)
AMBER = np.array([1.0, 0.58, 0.14], np.float32)
PHASES = [("INHALA", CYAN), ("SOSTÉN", VIOLET), ("EXHALA", PINK), ("SOSTÉN", VIOLET)]

# square geometry (inside the Shorts safe area)
X0, X1, Y0, Y1 = 190, 890, 560, 1260
CORNERS = [(X0, Y1), (X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
TUBE = 10


def phase_of(t):
    t = t % LOOP
    k = int(t // PHASE)
    tp = t - k * PHASE
    return k, tp


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def breath(t):
    """0..1 'lung' level: rises on inhale, holds, falls on exhale, holds."""
    k, tp = phase_of(t)
    u = tp / PHASE
    if k == 0:
        return 0.5 - 0.5 * math.cos(math.pi * u)
    if k == 1:
        return 1.0
    if k == 2:
        return 0.5 + 0.5 * math.cos(math.pi * u)
    return 0.0


# ------------------------------------------------------------ crops
class Crop:
    """Emission of one neon element, stored only around its bounding box."""

    def __init__(self, mask, color, pad=200):
        ys, xs = np.nonzero(mask > 0.01)
        self.y0, self.y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
        self.x0, self.x1 = max(0, xs.min() - pad), min(W, xs.max() + pad)
        m = mask[self.y0:self.y1, self.x0:self.x1]
        core = np.clip((RN.blur_f(m, 1.6) - 0.62) / 0.25, 0, 1)
        g1, g2, g3 = RN.blur_f(m, 6), RN.blur_f(m, 18), RN.blur_f(m, 52)
        self.lit = (color[None, None, :] * (m * 0.85 + g1 * 0.85 + g2 * 0.5 + g3 * 0.3)[..., None]
                    + core[..., None] * 0.55).astype(np.float32)
        self.unlit = (color[None, None, :] * (m * 0.14)[..., None] + core[..., None] * 0.04).astype(np.float32)
        q = mask[::4, ::4]
        self.light_q = (color[None, None, :] * (RN.blur_f(q, 22) * 2.2 + RN.blur_f(q, 55) * 3.0)[..., None]).astype(np.float32)

    def add(self, img, k=1.0, unlit=False):
        img[self.y0:self.y1, self.x0:self.x1] += (self.unlit if unlit else self.lit) * k


def mask_text(txt, size, cx, y):
    m = np.zeros((H, W), np.float32)
    RN.place(m, RN.text_mask(txt, size), cx, y)
    return m


def side_mask(k):
    s = 3
    im = Image.new("L", (W * s, H * s), 0)
    d = ImageDraw.Draw(im)
    (ax, ay), (bx, by) = CORNERS[k], CORNERS[k + 1]
    d.line([(ax * s, ay * s), (bx * s, by * s)], fill=255, width=TUBE * s)
    r = TUBE * s / 2
    for cx, cy in ((ax, ay), (bx, by)):
        d.ellipse([cx * s - r, cy * s - r, cx * s + r, cy * s + r], fill=255)
    return np.array(im.resize((W, H), Image.LANCZOS), np.float32) / 255


class Static:
    pass


def build():
    st = Static()
    st.alb, st.wet = RN.build_wall(seed=8)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    st.amb = np.array([0.045, 0.055, 0.085], np.float32)[None, None, :] * (1.1 - 0.5 * yy) * np.ones((1, W, 1), np.float32)
    # hook (fixed from frame 0)
    hm = np.maximum(mask_text("RESPIRA CONMIGO", 100, W / 2, 160), mask_text("16 SEGUNDOS", 116, W / 2, 292))
    st.hook = Crop(hm, AMBER)
    # square sides (lit + glass) and their along-side coordinate
    st.sides = []
    for k in range(4):
        sm = side_mask(k)
        col = PHASES[k][1]
        c = Crop(sm, col, pad=170)
        (ax, ay), (bx, by) = CORNERS[k], CORNERS[k + 1]
        L = math.hypot(bx - ax, by - ay)
        yy_, xx_ = np.mgrid[c.y0:c.y1, c.x0:c.x1].astype(np.float32)
        c.s = (((xx_ - ax) * (bx - ax) + (yy_ - ay) * (by - ay)) / (L * L)).astype(np.float32)
        yq, xq = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
        c.sq = (((xq - ax) * (bx - ax) + (yq - ay) * (by - ay)) / (L * L)).astype(np.float32)
        c.L = L
        st.sides.append(c)
    # phase words and counter digits, one emission per (phase colour, glyph)
    st.words = {}
    st.digits = {}
    for name, col in PHASES:
        key = (name, tuple(col))
        if key not in st.words:
            st.words[key] = Crop(mask_text(name, 150, W / 2, 742), col)
        for dgt in "1234":
            dk = (dgt, tuple(col))
            if dk not in st.digits:
                st.digits[dk] = Crop(mask_text(dgt, 230, W / 2, 940), col)
    # comet head sprite
    r = 180
    yy_, xx_ = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    d2 = xx_ ** 2 + yy_ ** 2
    st.head = (np.exp(-d2 / (2 * 7.0 ** 2)) * 1.6 + np.exp(-d2 / (2 * 22.0 ** 2)) * 0.5 + np.exp(-d2 / (2 * 50.0 ** 2)) * 0.25)
    st.head_r = r
    # rain (distant: fine, faint) - speeds give whole wraps per 16 s
    rng = np.random.default_rng(21)
    nd = 520
    st.drops = dict(x0=rng.uniform(-200, W + 40, nd), k=rng.integers(10, 17, nd), ph=rng.uniform(0, RAIN_SPAN, nd),
                    alpha=rng.uniform(0.07, 0.26, nd), yg=rng.uniform(GROUND + 25, H - 10, nd))
    yq, xq = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    st.orb_d2 = ((xq * 4 - (X0 + X1) / 2) ** 2 + (yq * 4 - (Y0 + Y1) / 2) ** 2).astype(np.float32)
    st.YY, st.XX = np.mgrid[0:H, 0:W].astype(np.float32)
    return st


ST = None


def init():
    global ST
    ST = build()


def side_weights(t):
    """Per-side lit amount as a function (field) of the along-side coordinate s, plus head position."""
    k, tp = phase_of(t)
    q = tp / PHASE
    ghost = 1.0 - smooth(t % LOOP / 0.9)  # closed square from the previous breath fading out
    return k, q, ghost


def weight_field(s, k_side, k, q, ghost, L):
    if k_side < k:
        w = np.ones_like(s)
    elif k_side > k:
        w = np.zeros_like(s)
    else:
        w = np.clip((q - s) * L / 26.0 + 0.5, 0, 1)
    return np.maximum(w, ghost)


def rain_layer(t):
    d = ST.drops
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    rip = Image.new("L", (W, H), 0)
    drp = ImageDraw.Draw(rip)
    sl = 0.10
    for j in range(len(d["x0"])):
        v = d["k"][j] * RAIN_SPAN / LOOP
        yh = (d["ph"][j] + v * t) % RAIN_SPAN - 300
        ln = 0.013 * v
        y0, y1 = yh - ln, min(yh, d["yg"][j])
        if y1 > y0:
            dr.line([(d["x0"][j] + sl * y0, y0), (d["x0"][j] + sl * y1, y1)], fill=int(255 * d["alpha"][j]), width=1)
        period = RAIN_SPAN / v
        ac = ((d["yg"][j] + 300 - d["ph"][j]) / v) % period
        age = (t - ac) % period
        if age < 0.5:
            r = 3 + 34 * age
            cx = d["x0"][j] + sl * d["yg"][j]
            drp.ellipse([cx - r, d["yg"][j] - r * 0.28, cx + r, d["yg"][j] + r * 0.28], outline=int(150 * (1 - age / 0.5) ** 1.5),
                        width=1)
    return RN.blur_f(np.array(im, np.float32) / 255, 0.5), RN.blur_f(np.array(rip, np.float32) / 255, 0.7)


def render_frame(i):
    st = ST
    t = (i / FPS) % LOOP
    k, tp = phase_of(t)
    _, q, ghost = side_weights(t)
    shimmer = 1.0 + 0.008 * math.sin(2 * math.pi * 29 * t / LOOP) + 0.005 * math.sin(2 * math.pi * 53 * t / LOOP + 1.3)
    E = np.zeros((H, W, 3), np.float32)
    Lq = np.zeros((H // 4, W // 4, 3), np.float32)
    # hook
    st.hook.add(E, shimmer)
    Lq += st.hook.light_q * 0.8
    # square: glass always visible, lit portion follows the phase
    for ks, c in enumerate(st.sides):
        w = weight_field(c.s, ks, k, q, ghost, c.L)
        E[c.y0:c.y1, c.x0:c.x1] += c.unlit * 1.6 * (1 - w[..., None]) + c.lit * (w[..., None] * shimmer)
        wq = weight_field(c.sq, ks, k, q, ghost, c.L)
        Lq += c.light_q * wq[..., None]
    # comet head at the tip of the trace
    (ax, ay), (bx, by) = CORNERS[k], CORNERS[k + 1]
    hx, hy = ax + (bx - ax) * q, ay + (by - ay) * q
    r = st.head_r
    col = PHASES[k][1]
    hs = st.head[..., None] * (0.55 * col + 0.45)[None, None, :]
    yi, xi = int(round(hy)), int(round(hx))
    E[yi - r:yi + r + 1, xi - r:xi + r + 1] += hs
    # breathing orb: soft light inside the square that fills on the inhale and empties on the exhale
    b = breath(t)
    rad = 150 + 170 * b
    orb_col = 0.5 * col + 0.5 * np.array([0.6, 0.7, 1.0], np.float32)
    Lq += orb_col[None, None, :] * (0.10 + 0.55 * b) * np.exp(-st.orb_d2 / (2 * rad * rad))[..., None]
    # phase word + countdown digit (switch exactly on the phase / second boundary)
    name = PHASES[k][0]
    st.words[(name, tuple(col))].add(E, (0.86 + 0.14 * min(1.0, tp / 0.1)) * shimmer)
    dgt = str(4 - int(tp))
    st.digits[(dgt, tuple(col))].add(E, (0.86 + 0.14 * min(1.0, (tp % 1.0) / 0.1)) * shimmer)
    # light on the wall
    L = np.array(Image.fromarray(Lq[..., 0], "F").resize((W, H), Image.BILINEAR))
    L = np.stack([L] + [np.array(Image.fromarray(Lq[..., c], "F").resize((W, H), Image.BILINEAR)) for c in (1, 2)], -1)
    img = st.alb * (st.amb + L) * 2.2 + st.wet[..., None] * 0.55 * L * 0.35
    img += E
    R, Rp = rain_layer(t)
    img += R[..., None] * (np.array([0.08, 0.09, 0.12], np.float32) + 1.2 * L)
    # wet pavement reflection, rippling (whole cycles per loop)
    hgt = H - GROUND
    ys = np.arange(hgt, dtype=np.float32)
    src = img[GROUND - hgt - 20:GROUND].copy()
    src = np.stack([RN.blur_f(src[..., c], 3.5) for c in range(3)], -1)
    src = 0.5 * src + 0.5 * np.concatenate([src[:6], src[:-6]], 0)
    wob = (2.5 * np.sin(2 * math.pi * ys * 0.045 + 2 * math.pi * 6 * t / LOOP)
           + 1.5 * np.sin(2 * math.pi * ys * 0.11 - 2 * math.pi * 11 * t / LOOP))
    xs = np.arange(W, dtype=np.float32)[None, :] + wob[:, None] * (0.4 + ys[:, None] / hgt)
    xi_ = np.clip(xs.round().astype(np.int32), 0, W - 1)
    yi_ = np.clip((GROUND - 12 - ys).round().astype(np.int32) - (GROUND - hgt - 20), 0, src.shape[0] - 1)[:, None].repeat(W, 1)
    refl = src[yi_, xi_] * (0.40 * (1 - ys / hgt) + 0.08)[:, None, None]
    refl = refl * (1 + 1.8 * Rp[GROUND:, :, None]) + Rp[GROUND:, :, None] * 0.04
    img[GROUND:] = img[GROUND:] * 0.5 + refl
    out = 1.0 - np.exp(-1.35 * img)
    vig = 1 - 0.28 * (((st.XX - W / 2) / (W * 0.7)) ** 2 + ((st.YY - H * 0.45) / (H * 0.7)) ** 2)
    g = np.random.default_rng(3000 + (i % 24)).normal(0, 0.011, (H // 2, W // 2)).astype(np.float32)
    g = g.repeat(2, 0).repeat(2, 1)
    out = out * vig[..., None] + g[..., None]
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


def main(out, frames_dir):
    import multiprocessing as mp
    init()  # build once, workers inherit via fork
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "slow", "-qp", "18", "-pix_fmt", "yuv420p", "-g", "30",
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    keep = {0, 1, 60, 119, 120, 239, 240, 359, 360, 420, 479}
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            ff.stdin.write(buf)
            if i in keep:
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    ff.stdin.close()
    ff.wait()
    # the frame that would follow the last one (t = 16 s) - must equal frame 0
    Image.fromarray(render_frame(NF)).save(os.path.join(frames_dir, f"f{NF:03d}_t16.png"))


if __name__ == "__main__":
    if sys.argv[1] == "--still":
        init()
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, f"still_{i:03d}.png"))
    else:
        main(sys.argv[1], sys.argv[2])
