#!/usr/bin/env python3
"""Alquimia Visual #05 - Neon Tubes short. 1080x1920, 30 fps, 12 s, perfect loop.

Frame i uses cyclic time a = i*12/359, so frame 359 == frame 0 (bit-identical source).
Keyword "detengas." is lit at frame 0, sputters out at 0.8 s, flickers, re-ignites at 2.6 s.
Rain, ripples, hum shimmer and reflections are all exactly periodic in 12 s.
"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fonts", "tilt-neon-latin-400-normal.woff")
W, H = 1080, 1920
FPS, NF, LOOP = 30, 360, 12.0
GROUND = 1500          # wall meets wet pavement
RAIN_SPAN = H + 300

PINK = np.array([1.0, 0.10, 0.52], np.float32)
CYAN = np.array([0.12, 0.85, 1.00], np.float32)
VIOLET = np.array([0.72, 0.58, 1.00], np.float32)


def a_time(i):
    return i * LOOP / (NF - 1)


# ------------------------------------------------------------ keyword flicker
FLASHES = [(1.02, 1.07, 0.85), (1.10, 1.13, 0.50), (1.42, 1.58, 0.90), (1.62, 1.65, 0.35), (1.95, 2.00, 0.70),
           (2.22, 2.25, 0.40), (2.30, 2.34, 0.80)]
OUT_T, IGN_T = 0.80, 2.60


def kw_intensity(a):
    a = a % LOOP
    if a < OUT_T:
        return 1.0
    if a < IGN_T:
        v = 0.04 + 0.96 * math.exp(-(a - OUT_T) / 0.02)  # snaps off
        for s, e, lv in FLASHES:
            if s <= a < e:
                v = max(v, lv)
        return v
    if a < IGN_T + 0.10:
        return 0.04 + (1.30 - 0.04) * ((a - IGN_T) / 0.10) ** 0.6
    v = 1.0 + 0.30 * math.exp(-(a - IGN_T - 0.10) / 0.15)
    if 7.40 <= a < 7.47:  # one tiny hiccup later on
        v *= 0.55
    return v


def hum_shimmer(a):
    return 1.0 + 0.010 * math.sin(2 * math.pi * 37 * a / LOOP) + 0.006 * math.sin(2 * math.pi * 61 * a / LOOP + 1.1)


# ------------------------------------------------------------ helpers
def blur_f(a, sigma):
    """Gaussian blur of a float 2D array (FFT, padded). Large sigmas run at reduced resolution."""
    a = np.asarray(a, np.float32)
    f = 1
    if sigma > 24:
        f = 4
    elif sigma > 8:
        f = 2
    h, w = a.shape
    if f > 1:
        small = a[: h - h % f, : w - w % f].reshape(h // f, f, w // f, f).mean(axis=(1, 3))
    else:
        small = a
    s = sigma / f
    pad = int(3 * s) + 2
    p = np.pad(small, pad, mode="constant")
    ph, pw = p.shape
    ky = np.fft.fftfreq(ph)[:, None]
    kx = np.fft.rfftfreq(pw)[None, :]
    G = np.exp(-2 * (math.pi ** 2) * (s ** 2) * (kx ** 2 + ky ** 2))
    r = np.fft.irfft2(np.fft.rfft2(p) * G, s=p.shape)[pad:-pad, pad:-pad]
    if f > 1:
        r = np.array(Image.fromarray(r.astype(np.float32), "F").resize((w - w % f, h - h % f), Image.BILINEAR))
        out = np.zeros((h, w), np.float32)
        out[: r.shape[0], : r.shape[1]] = r
        out[r.shape[0]:, :] = out[r.shape[0] - 1:r.shape[0], :]
        out[:, r.shape[1]:] = out[:, r.shape[1] - 1:r.shape[1]]
        return out
    return r.astype(np.float32)


def text_mask(txt, size, scale=3):
    fnt = ImageFont.truetype(FONT, size * scale)
    bb = fnt.getbbox(txt)
    im = Image.new("L", (bb[2] - bb[0] + 40 * scale, bb[3] - bb[1] + 40 * scale), 0)
    ImageDraw.Draw(im).text((20 * scale - bb[0], 20 * scale - bb[1]), txt, font=fnt, fill=255)
    im = im.crop(im.getbbox())
    im = im.resize((im.width // scale, im.height // scale), Image.LANCZOS)
    return np.array(im, np.float32) / 255


def place(canvas_mask, m, cx, y):
    h, w = m.shape
    x = int(round(cx - w / 2))
    canvas_mask[y:y + h, x:x + w] = np.maximum(canvas_mask[y:y + h, x:x + w], m)
    return (x, y, w, h)


def rounded_rect_mask(x0, y0, x1, y1, r, width, gaps=()):
    s = 3
    im = Image.new("L", (W * s, H * s), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], radius=r * s, outline=255, width=int(width * s))
    for gx, gy, gw, gh in gaps:  # little breaks where the glass tube is bent/joined
        d.rectangle([gx * s, gy * s, (gx + gw) * s, (gy + gh) * s], fill=0)
    im = im.resize((W, H), Image.LANCZOS)
    return np.array(im, np.float32) / 255


# ------------------------------------------------------------ static build
class S:
    pass


def emission(mask, color):
    core = np.clip((blur_f(mask, 1.6) - 0.62) / 0.25, 0, 1)
    g1, g2, g3 = blur_f(mask, 6), blur_f(mask, 18), blur_f(mask, 52)
    lit = color[None, None, :] * (mask * 0.85 + g1 * 0.85 + g2 * 0.50 + g3 * 0.30)[..., None] + core[..., None] * 0.55
    unlit = color[None, None, :] * (mask * 0.16)[..., None] + core[..., None] * 0.05
    light = color[None, None, :] * (blur_f(mask, 90) * 2.2 + blur_f(mask, 220) * 3.0)[..., None]
    return lit.astype(np.float32), unlit.astype(np.float32), light.astype(np.float32)


def build_wall(seed=5):
    rng = np.random.default_rng(seed)
    alb = np.zeros((H, W, 3), np.float32)
    wet = np.zeros((H, W), np.float32)
    bw, bh, mort = 124, 46, 6
    yy, xx = np.mgrid[0:H, 0:W]
    row = yy // bh
    off = (row % 2) * (bw // 2)
    col = (xx + off) // bw
    in_m = ((yy % bh) < mort) | (((xx + off) % bw) < mort)
    # per-brick colour
    ids = (row * 97 + col * 31) % 100000
    tint_tab = rng.uniform(0.75, 1.25, 100000).astype(np.float32)
    hue_tab = rng.uniform(-0.06, 0.06, 100000).astype(np.float32)
    t = tint_tab[ids]
    hshift = hue_tab[ids]
    base = np.array([0.20, 0.085, 0.065], np.float32)
    alb[..., 0] = base[0] * t * (1 + hshift)
    alb[..., 1] = base[1] * t
    alb[..., 2] = base[2] * t * (1 - hshift)
    n = rng.normal(0, 1, (H, W)).astype(np.float32)
    n = blur_f(n, 1.2)
    alb *= (1 + 0.35 * n)[..., None]
    alb[in_m] = np.array([0.05, 0.05, 0.055], np.float32)
    # wet sheen mask: streaky vertical rivulets + patches
    lo = blur_f(rng.random((H, W)).astype(np.float32), 18)
    lo = (lo - lo.min()) / (lo.max() - lo.min())
    streak = blur_f((rng.random((1, W)) > 0.985).astype(np.float32).repeat(H, 0) * rng.random((H, 1)).astype(np.float32), 1.5)
    wet = np.clip((lo - 0.45) * 2.5, 0, 1) * (~in_m) + np.clip(streak * 3, 0, 1)
    # ground: dark wet pavement
    g = yy >= GROUND
    alb[g] = np.array([0.025, 0.026, 0.03], np.float32)
    alb[(yy >= GROUND - 10) & (yy < GROUND)] = np.array([0.16, 0.16, 0.17], np.float32)  # curb edge
    return np.clip(alb, 0, 1), np.clip(wet, 0, 1).astype(np.float32)


def build():
    st = S()
    m_static = np.zeros((H, W), np.float32)
    m_hook = np.zeros((H, W), np.float32)
    m_kw = np.zeros((H, W), np.float32)
    m_sig = np.zeros((H, W), np.float32)
    # hook
    place(m_hook, text_mask("LÉELO OTRA VEZ", 104), W / 2, 196)
    hu = rounded_rect_mask(250, 352, 830, 360, 4, 6, gaps=((536, 348, 8, 16),))
    m_hook = np.maximum(m_hook, hu)
    # sign: border tube + three cyan lines + pink keyword
    border = rounded_rect_mask(84, 560, 996, 1302, 46, 8, gaps=((520, 554, 10, 14), (90, 920, 14, 10), (982, 1000, 14, 10)))
    m_static = np.maximum(m_static, border)
    y = 618
    for txt in ("No importa", "lo lento que vayas,", "mientras no te"):
        bx = place(m_static, text_mask(txt, 96), W / 2, y)
        y += 140
    st.kw_box = place(m_kw, text_mask("detengas.", 150), W / 2, y + 6)
    place(m_sig, text_mask("— atribuida a Confucio", 56), W / 2, 1360)

    st.lit_hook, st.un_hook, st.L_hook = emission(m_hook, PINK)
    st.lit_cyan, _, st.L_cyan = emission(m_static, CYAN)
    st.lit_sig, _, st.L_sig = emission(m_sig, VIOLET)
    st.lit_kw, st.un_kw, st.L_kw = emission(m_kw, PINK)
    st.E_static = st.lit_hook + st.lit_cyan + st.lit_sig * 0.85
    st.L_static = st.L_hook * 0.9 + st.L_cyan + st.L_sig * 0.5
    st.alb, st.wet = build_wall()
    # night ambient: faint blue from above (street light far away)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    st.amb = np.array([0.05, 0.06, 0.09], np.float32)[None, None, :] * (1.1 - 0.5 * yy) * np.ones((1, W, 1), np.float32)
    # cable + transformer box (dark, catch light)
    cab = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(cab)
    d.line([(940, 1302), (944, 1400), (960, 1446)], fill=255, width=5)
    d.rectangle([900, 1420, 1010, 1490], fill=255)
    st.cable = np.array(cab, np.float32) / 255
    # rain drops
    rng = np.random.default_rng(11)
    nd = 430
    st.drops = dict(
        x0=rng.uniform(-200, W + 40, nd), k=rng.integers(9, 15, nd), ph=rng.uniform(0, RAIN_SPAN, nd),
        alpha=rng.uniform(0.16, 0.55, nd), wd=rng.choice([1, 1, 2], nd), yg=rng.uniform(GROUND + 25, H - 10, nd),
        depth=rng.uniform(0, 1, nd))
    return st


# ------------------------------------------------------------ per-frame
ST = None
YY = XX = None


def init():
    global ST, YY, XX
    ST = build()
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def rain_layer(a):
    d = ST.drops
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    rip = Image.new("L", (W, H), 0)
    drp = ImageDraw.Draw(rip)
    slant = 0.12
    for j in range(len(d["x0"])):
        v = d["k"][j] * RAIN_SPAN / LOOP
        yh = (d["ph"][j] + v * a) % RAIN_SPAN - 300  # head
        ln = 0.017 * v * (0.6 + 0.4 * d["depth"][j])
        yg = d["yg"][j]
        y0, y1 = yh - ln, min(yh, yg)
        if y1 > y0:
            x0 = d["x0"][j] + slant * y0
            x1 = d["x0"][j] + slant * y1
            dr.line([(x0, y0), (x1, y1)], fill=int(255 * d["alpha"][j]), width=int(d["wd"][j]))
        # ripple where the drop meets the puddle (periodic by construction)
        period = RAIN_SPAN / v
        ac = ((yg + 300 - d["ph"][j]) / v) % period
        age = (a - ac) % period
        if age < 0.55:
            r = 4 + 40 * age
            cx = d["x0"][j] + slant * yg
            al = int(200 * (1 - age / 0.55) ** 1.5)
            drp.ellipse([cx - r, yg - r * 0.28, cx + r, yg + r * 0.28], outline=al, width=2)
    R = np.array(im, np.float32) / 255
    Rp = np.array(rip, np.float32) / 255
    return blur_f(R, 0.6), blur_f(Rp, 0.8)


def tonemap(x):
    return 1.0 - np.exp(-1.35 * x)


def render_frame(i):
    a = a_time(i)
    I = kw_intensity(a)
    sh = hum_shimmer(a)
    st = ST
    Ilit = min(I, 1.3)
    kw_e = st.un_kw * max(0.0, 1 - min(I, 1)) + st.lit_kw * Ilit
    L = st.L_static * sh + st.L_kw * Ilit
    # lit wall + wet specular
    light = st.amb + L
    img = st.alb * light * 2.2 + (st.wet[..., None] * 0.55) * L * 0.35
    cab = st.cable[..., None]
    img = img * (1 - cab) + cab * (0.02 + 0.25 * L)
    E = st.E_static * sh + kw_e
    img = img + E
    # rain: drops catch neon light
    R, Rp = rain_layer(a)
    img = img + R[..., None] * (np.array([0.10, 0.11, 0.14], np.float32) + 1.6 * L)
    # puddle reflection of everything above the curb (mirrored about GROUND, rippling)
    hgt = H - GROUND
    ys = np.arange(hgt, dtype=np.float32)
    src_y = GROUND - 12 - ys * 1.0
    wob = (2.5 * np.sin(2 * math.pi * (ys * 0.045) + 2 * math.pi * 5 * a / LOOP)
           + 1.5 * np.sin(2 * math.pi * (ys * 0.11) - 2 * math.pi * 9 * a / LOOP))
    xs = (np.arange(W, dtype=np.float32)[None, :] + wob[:, None] * (0.4 + ys[:, None] / hgt))
    xi = np.clip(xs.round().astype(np.int32), 0, W - 1)
    yi = np.clip(src_y.round().astype(np.int32), 0, GROUND - 1)[:, None].repeat(W, 1)
    src = img[GROUND - hgt - 20:GROUND].copy()
    src = np.stack([blur_f(src[..., c], 3.5) for c in range(3)], -1)
    src = 0.5 * src + 0.5 * np.concatenate([src[:6], src[:-6]], 0)
    refl = src[np.clip(yi - (GROUND - hgt - 20), 0, src.shape[0] - 1), xi]
    fade = (0.40 * (1 - ys / hgt) + 0.08)[:, None, None]
    refl = refl * fade
    # ripples brighten the reflection a little
    refl = refl * (1 + 1.8 * Rp[GROUND:, :, None]) + Rp[GROUND:, :, None] * 0.05
    img[GROUND:] = img[GROUND:] * 0.5 + refl
    out = tonemap(img)
    # vignette + periodic film grain (frame 359 uses the same grain as frame 0)
    vig = 1 - 0.28 * (((XX - W / 2) / (W * 0.7)) ** 2 + ((YY - H * 0.45) / (H * 0.7)) ** 2)
    g = np.random.default_rng(1000 + (int(round(a * FPS)) % 24)).normal(0, 0.012, (H // 2, W // 2)).astype(np.float32)
    g = g.repeat(2, 0).repeat(2, 1)
    out = out * vig[..., None] + g[..., None]
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


def main(out, frames_dir):
    import multiprocessing as mp
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "slow", "-qp", "16", "-pix_fmt", "yuv420p", "-g", "30",
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)", "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0",
           "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.Pool(4, initializer=init) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            ff.stdin.write(buf)
            if i in (0, 30, 45, 78, 90, 150, 359):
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
