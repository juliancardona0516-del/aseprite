#!/usr/bin/env python3
"""Alquimia Visual #07 - "Poco a poco se anda lejos." Low-poly isometric island.
1080x1920, 30 fps, 12 s (360 frames), perfect loop.

Frame i shows scene time a = (i % 359) * 12 / 359, so frame 359 is rendered at a = 0 and is identical to
frame 0. Everything is periodic in 12 s (integer cycles), and every event of the story is finished before
the cycle closes.

Story: a tiny traveller stands on a small floating rock. A path of wooden tiles is built over the void,
one piece at a time: each tile drops in, bounces and settles a moment before his foot reaches it. He
crosses to the big island, goes into the little house with the lit window; the tiles then sink away
softly, and a new traveller drops onto the starting rock.
usage: render_07.py out.mp4 frames_dir   |   render_07.py --still i [i ...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts", "fr", "package", "files")
F600 = os.path.join(FONTS, "fredoka-latin-600-normal.woff")
F500 = os.path.join(FONTS, "fredoka-latin-500-normal.woff")

W, H, FPS, NF, LOOP = 1080, 1920, 30, 360, 12.0
TAU = 2 * math.pi
HZ = 1600                      # sea horizon
S, CX, CY = 64.0, 540.0, 1180.0
RY0, RY1 = 720, 1640           # rows of the island layer


def a_of(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def sm(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def smv(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def lerp(p, q, t):
    return p + (q - p) * t


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def shift_x(arr, dx):
    i = math.floor(dx)
    f = dx - i
    w = arr.shape[1]
    idx = np.clip(np.arange(w) - i, 0, w - 1)
    idx2 = np.clip(np.arange(w) - i - 1, 0, w - 1)
    return arr[:, idx] * (1 - f) + arr[:, idx2] * f


def shift_y(arr, dy):
    i = math.floor(dy)
    f = dy - i
    h = arr.shape[0]
    idx = np.clip(np.arange(h) - i, 0, h - 1)
    idx2 = np.clip(np.arange(h) - i - 1, 0, h - 1)
    return arr[idx] * (1 - f) + arr[idx2] * f


def blur(a, sigma):
    a = np.asarray(a, np.float32)
    pad = int(3 * sigma) + 2
    p = np.pad(a, pad, mode="edge")
    ky = np.fft.fftfreq(p.shape[0])[:, None]
    kx = np.fft.rfftfreq(p.shape[1])[None, :]
    G = np.exp(-2 * (math.pi ** 2) * (sigma ** 2) * (kx ** 2 + ky ** 2))
    return np.fft.irfft2(np.fft.rfft2(p) * G, s=p.shape)[pad:-pad, pad:-pad].astype(np.float32)


class Layer:
    """2x supersampled drawing -> premultiplied RGB + alpha at 1x, rows y0..y1."""

    def __init__(self, y0=0, y1=H, x0=0, x1=W):
        self.y0, self.y1, self.x0, self.x1 = y0, y1, x0, x1
        self.w, self.h = x1 - x0, y1 - y0
        self.rgb = Image.new("RGB", (self.w * 2, self.h * 2), 0)
        self.a = Image.new("L", (self.w * 2, self.h * 2), 0)
        self.dr = ImageDraw.Draw(self.rgb)
        self.da = ImageDraw.Draw(self.a)

    def P(self, pts):
        return [((x - self.x0) * 2, (y - self.y0) * 2) for x, y in pts]

    @staticmethod
    def C(col):
        return tuple(int(np.clip(c, 0, 1) * 255 + 0.5) for c in col)

    def poly(self, pts, col):
        q = self.P(pts)
        self.dr.polygon(q, fill=self.C(col), outline=self.C(col))
        self.da.polygon(q, fill=255, outline=255)

    def line(self, pts, col, w):
        q = self.P(pts)
        self.dr.line(q, fill=self.C(col), width=max(1, int(round(w * 2))), joint="curve")
        self.da.line(q, fill=255, width=max(1, int(round(w * 2))), joint="curve")
        r = w
        for p in (q[0], q[-1]):
            self.dr.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=self.C(col))
            self.da.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)

    def ellipse(self, cx, cy, rx, ry, col):
        box = [(cx - rx - self.x0) * 2, (cy - ry - self.y0) * 2, (cx + rx - self.x0) * 2, (cy + ry - self.y0) * 2]
        self.dr.ellipse(box, fill=self.C(col))
        self.da.ellipse(box, fill=255)

    def done(self):
        rgb = np.asarray(self.rgb, np.float32) / 255.0
        rgb = rgb.reshape(self.h, 2, self.w, 2, 3).mean(axis=(1, 3))
        a = (np.asarray(self.a, np.float32) / 255.0).reshape(self.h, 2, self.w, 2).mean(axis=(1, 3))
        return rgb.astype(np.float32), a.astype(np.float32)


def over(img, rgb, a, y0, x0=0, alpha=1.0):
    y1, x1 = y0 + a.shape[0], x0 + a.shape[1]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - alpha * a[..., None]) + alpha * rgb


class State:
    pass


ST = State()

# ------------------------------------------------------------------ light
V = nrm((1, 1, 1))
LDIR = nrm((0.80, -0.30, 0.62))


def cyc(a):
    """0 = pastel sunset (a = 3 s), 1 = lilac dusk (a = 9 s, the traveller is home)."""
    return 0.5 - 0.5 * math.cos(TAU * (a - 3.0) / LOOP)


def lightp(c):
    lcol = lerp(np.array((1.05, 0.86, 0.70)), np.array((0.92, 0.74, 0.86)), c) * lerp(0.92, 0.70, c)
    amb = lerp(np.array((0.50, 0.42, 0.52)), np.array((0.44, 0.38, 0.54)), c)
    fill = lerp(np.array((0.10, 0.08, 0.10)), np.array((0.06, 0.06, 0.12)), c)
    return lcol, amb, fill


# ------------------------------------------------------------------ geometry
def proj(P, ox=0.0, oy=0.0):
    P = np.asarray(P, float)
    return np.stack([CX + ox + (P[..., 0] - P[..., 1]) * S * 0.8660254,
                     CY + oy + (P[..., 0] + P[..., 1]) * S * 0.5 - P[..., 2] * S], -1)


def face(pts, alb, hint=None, tag=None):
    P = np.array(pts, float)
    n = np.cross(P[1] - P[0], P[2] - P[0])
    if np.linalg.norm(n) < 1e-9:
        n = np.array((0, 0, 1.0))
    n = n / np.linalg.norm(n)
    if hint is not None and np.dot(n, P.mean(0) - np.asarray(hint, float)) < 0:
        n = -n
    return {"P": P, "n": n, "alb": np.array(alb, float), "tag": tag, "d": float(P.mean(0).sum())}


def strip(inner, outer):
    """Triangulate between two closed rings given as lists of (angle, vertex) sorted by angle."""
    tris = []
    ni, no = len(inner), len(outer)
    i = o = 0
    while i < ni or o < no:
        ai = inner[(i + 1) % ni][0] + (TAU if i + 1 >= ni else 0)
        ao = outer[(o + 1) % no][0] + (TAU if o + 1 >= no else 0)
        if o < no and (i >= ni or ao < ai):
            tris.append((inner[i % ni][1], outer[o % no][1], outer[(o + 1) % no][1]))
            o += 1
        else:
            tris.append((inner[i % ni][1], outer[o % no][1], inner[(i + 1) % ni][1]))
            i += 1
    return tris


def jit(col, rng, k=0.05):
    return np.clip(np.array(col) * (1 + rng.uniform(-k, k)), 0, 1)


GRASS = (0.50, 0.80, 0.44)
GRASS2 = (0.62, 0.86, 0.48)
DIRT = (0.80, 0.58, 0.46)
ROCK_T = (0.70, 0.55, 0.60)
ROCK_B = (0.42, 0.34, 0.52)


def chunk(C, R, dd, rng, counts=(1, 7, 13, 21), rim_n=None):
    ph1, ph2 = rng.uniform(0, TAU, 2)
    Rf = lambda th: R * (1 + 0.035 * math.sin(3 * th + ph1) + 0.025 * math.sin(5 * th + ph2))
    fr = [0.0, 0.36, 0.70, 1.0]
    rings = []
    for j, n in enumerate(counts):
        if n == 1:
            rings.append([(0.0, np.array((C[0], C[1], 0.10)))])
            continue
        off = rng.uniform(0, TAU / n)
        angs = sorted((off + TAU * (k + rng.uniform(-0.22, 0.22)) / n) % TAU for k in range(n))
        last = j == len(counts) - 1
        ring = []
        for th in angs:
            r = fr[j] * Rf(th) * (1 if last else 1 + rng.uniform(-0.06, 0.06))
            z = 0.10 * (1 - fr[j] ** 2) + (0 if last else rng.uniform(-0.05, 0.05))
            ring.append((th, np.array((C[0] + r * math.cos(th), C[1] + r * math.sin(th), z))))
        rings.append(ring)
    faces = []
    hint_top = (C[0], C[1], -100)
    c0 = rings[0][0][1]
    r1 = rings[1]
    for k in range(len(r1)):
        alb = jit(GRASS2 if rng.random() < 0.25 else GRASS, rng)
        faces.append(face([c0, r1[k][1], r1[(k + 1) % len(r1)][1]], alb, hint_top, "top"))
    for j in range(1, len(rings) - 1):
        for tri in strip(rings[j], rings[j + 1]):
            alb = jit(GRASS2 if rng.random() < 0.25 else GRASS, rng)
            faces.append(face(list(tri), alb, hint_top, "top"))
    # rim (dirt) and underside (rock)
    outer = rings[-1]
    low = []
    for th, p in outer:
        r = math.hypot(p[0] - C[0], p[1] - C[1]) * 0.95
        low.append((th, np.array((C[0] + r * math.cos(th), C[1] + r * math.sin(th), -0.42 * dd + rng.uniform(-0.07, 0.05)))))
    n = len(outer)
    for k in range(n):
        p0, p1 = outer[k][1], outer[(k + 1) % n][1]
        q0, q1 = low[k][1], low[(k + 1) % n][1]
        hint = (C[0], C[1], (p0[2] + q0[2]) / 2)
        faces.append(face([p0, p1, q1], jit(DIRT, rng), hint, "rim"))
        faces.append(face([p0, q1, q0], jit(DIRT, rng, 0.07), hint, "rim"))
    prev = low
    spec = [(0.78, -1.05, 15), (0.52, -1.85, 10), (0.27, -2.6, 6)]
    for fr_, z, cnt in spec:
        off = rng.uniform(0, TAU / cnt)
        ring = []
        for k in range(cnt):
            th = (off + TAU * (k + rng.uniform(-0.2, 0.2)) / cnt) % TAU
            r = R * fr_ * (1 + rng.uniform(-0.08, 0.08))
            ring.append((th, np.array((C[0] + r * math.cos(th), C[1] + r * math.sin(th), z * dd + rng.uniform(-0.12, 0.12)))))
        ring.sort(key=lambda e: e[0])
        for tri in strip(prev, ring):
            P = [np.asarray(v) for v in tri]
            zc = sum(v[2] for v in P) / 3
            k_ = min(1, max(0, -zc / (2.8 * dd)))
            alb = jit(lerp(np.array(ROCK_T), np.array(ROCK_B), k_), rng, 0.07)
            faces.append(face(P, alb, (C[0], C[1], zc + 0.9), "under"))
        prev = ring
    tip = np.array((C[0] + 0.15, C[1] - 0.1, -3.4 * dd))
    for k in range(len(prev)):
        P = [prev[k][1], prev[(k + 1) % len(prev)][1], tip]
        zc = sum(v[2] for v in P) / 3
        faces.append(face(P, jit(ROCK_B, rng, 0.06), (C[0], C[1], zc + 0.9), "under"))
    faces.sort(key=lambda f: f["d"])
    return faces


def box(cx, cy, z0, sx, sy, sz, alb, rng=None, tags=None):
    x0, x1, y0, y1, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0 + sz
    c = (cx, cy, z0 + sz / 2)
    al = lambda k: jit(alb, rng, k) if rng is not None else alb
    fs = [face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], al(0.02), c, "top"),
          face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], al(0.02), c),
          face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], al(0.02), c),
          face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], al(0.02), c),
          face([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], al(0.02), c)]
    return fs


def tree(x, y, h, r, rng):
    fs = box(x, y, 0.0, 0.14, 0.14, 0.34 * h, (0.52, 0.36, 0.30))
    off = rng.uniform(0, TAU)
    for (zb, za, rr, col) in ((0.24 * h, 0.78 * h, r, (0.36, 0.64, 0.48)), (0.52 * h, h, r * 0.68, (0.44, 0.72, 0.52))):
        n = 6
        ring = [np.array((x + rr * math.cos(off + TAU * k / n), y + rr * math.sin(off + TAU * k / n), zb)) for k in range(n)]
        apex = np.array((x + 0.02, y - 0.02, za))
        for k in range(n):
            P = [ring[k], ring[(k + 1) % n], apex]
            zc = sum(p[2] for p in P) / 3
            fs.append(face(P, jit(col, rng, 0.06), (x, y, zc - 0.35)))
        off += 0.5
    return fs


def boulder(x, y, s, rng, col=(0.74, 0.66, 0.74)):
    n = 5
    off = rng.uniform(0, TAU)
    b = [np.array((x + s * math.cos(off + TAU * k / n), y + s * math.sin(off + TAU * k / n), 0.0)) for k in range(n)]
    t = [np.array((x + 0.62 * s * math.cos(off + TAU * (k + 0.5) / n), y + 0.62 * s * math.sin(off + TAU * (k + 0.5) / n), 0.62 * s))
         for k in range(n)]
    c = (x, y, 0.3 * s)
    fs = []
    for k in range(n):
        fs.append(face([b[k], b[(k + 1) % n], t[k]], jit(col, rng), c))
        fs.append(face([b[(k + 1) % n], t[(k + 1) % n], t[k]], jit(col, rng), c))
    fs.append(face(t, jit(col, rng), c))
    return fs


def house(cx, cy, door_x, rng):
    sx, sy, sz = 1.25, 1.0, 0.92
    x0, x1, y0, y1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2
    WALL = (0.97, 0.88, 0.76)
    fs = box(cx, cy, 0.0, sx, sy, sz, WALL)
    fs = [f for f in fs if f["tag"] != "top"]
    zr = sz + 0.62
    o = 0.13
    ROOF = (0.93, 0.47, 0.43)
    ROOF2 = (0.86, 0.40, 0.40)
    c = (cx, cy, sz)
    fs.append(face([(x0 - o, y1 + o, sz - 0.08), (x1 + o, y1 + o, sz - 0.08), (x1 + o, cy, zr), (x0 - o, cy, zr)], ROOF, c, "roof"))
    fs.append(face([(x0 - o, y0 - o, sz - 0.08), (x1 + o, y0 - o, sz - 0.08), (x1 + o, cy, zr), (x0 - o, cy, zr)], ROOF2, c, "roof"))
    fs.append(face([(x1, y0, sz), (x1, y1, sz), (x1, cy, zr - 0.02)], WALL, (cx, cy, sz + 0.2)))
    # roof edge strip on the +X end (thickness)
    fs.append(face([(x1 + o, y1 + o, sz - 0.08), (x1 + o, cy, zr), (x1 + o, cy, zr - 0.1), (x1 + o, y1 + o, sz - 0.18)], (0.70, 0.32, 0.34),
                   (cx, cy, sz)))
    fs.append(face([(x0 - o, y1 + o, sz - 0.18), (x1 + o, y1 + o, sz - 0.18), (x1 + o, y1 + o, sz - 0.08), (x0 - o, y1 + o, sz - 0.08)],
                   (0.70, 0.32, 0.34), (cx, cy, sz)))
    # chimney on the back slope
    for f in box(cx - 0.32, cy - 0.26, sz + 0.2, 0.2, 0.2, 0.62, (0.80, 0.58, 0.54)):
        fs.append(f)
    # door (+Y face) and windows
    e = 0.012
    fs.append(face([(door_x - 0.18, y1 + e, 0.0), (door_x + 0.18, y1 + e, 0.0), (door_x + 0.18, y1 + e, 0.58), (door_x - 0.18, y1 + e, 0.58)],
                   (0.45, 0.30, 0.26), (cx, cy, 0.3), "door"))
    wx = cx - 0.33
    fs.append(face([(wx - 0.17, y1 + e, 0.36), (wx + 0.17, y1 + e, 0.36), (wx + 0.17, y1 + e, 0.66), (wx - 0.17, y1 + e, 0.66)],
                   (0.3, 0.3, 0.3), (cx, cy, 0.3), "window"))
    for (ya, yb) in ((cy - 0.3, cy - 0.02), (cy + 0.06, cy + 0.34)):
        fs.append(face([(x1 + e, ya, 0.34), (x1 + e, yb, 0.34), (x1 + e, yb, 0.66), (x1 + e, ya, 0.66)], (0.3, 0.3, 0.3), (cx, cy, 0.3),
                       "window"))
    return fs


def tile_faces(alb, sx=0.58, sy=0.58, h=0.13, rng=None):
    fs = box(0, 0, -h, sx, sy, h, alb, rng)
    return fs


# ------------------------------------------------------------------ scene layout
U = nrm((-1.0, -0.9))
PU = np.array((-U[1], U[0]))            # lateral (points to screen right)
F_C = np.array((4.0, 3.5))
R_F = 1.2
NT = 7
S_TILE = [R_F + 0.32 + 0.70 * k for k in range(NT)]
S_STEP = S_TILE[-1] + 0.70
R_B = 3.3
B_C = F_C + U * (S_TILE[-1] + 0.4 + R_B)


def lat(s):
    return 0.55 * math.sin(math.pi * (s - 0.35) / (S_STEP - 0.35))


def onpath(s):
    return F_C + U * s + PU * lat(s)


S0 = F_C + U * 0.35
TILES = [onpath(s) for s in S_TILE]
STEP = F_C + U * S_STEP
DOOR = STEP + np.array((0.0, -0.32))
HOUSE_C = np.array((DOOR[0] - 0.24, DOOR[1] - 0.5 + 0.32))
HOUSE_C = np.array((DOOR[0] - 0.24, STEP[1] - 0.32 - 0.5))
DOOR_Z = 0.0

# timeline
T_DEP = 0.9
DT = 0.95
TA = [T_DEP + DT * (k + 1) for k in range(NT)]          # traveller reaches tile k (centre)
FALL0 = [t - 1.02 for t in TA]                          # tile starts falling
FALL_D = 0.40
G = 2 * 3.0 / FALL_D ** 2
BOUNCE_H = 0.12
BOUNCE_D = 2 * math.sqrt(2 * BOUNCE_H / G)
LAND1 = [f + FALL_D for f in FALL0]
LAND2 = [l + BOUNCE_D for l in LAND1]
V_WALK = 0.80
T_STEP = TA[-1] + float(np.linalg.norm(STEP - TILES[-1])) / V_WALK
T_IN0 = T_STEP + 0.30
T_IN1 = T_IN0 + 0.45
SINK0 = [9.35 + 0.15 * (NT - 1 - k) for k in range(NT)]   # last tile sinks first, back toward the start
SINK_D = 1.05
NEW0 = 11.05                                             # new traveller drops onto the start rock
NEW_D = 0.34
NEW_LAND = NEW0 + NEW_D


def events():
    """Times (scene seconds) of the sounds: (time, kind, strength)."""
    ev = []
    for k in range(NT):
        ev.append((LAND1[k], "knock", 1.0))
        ev.append((LAND2[k], "knock", 0.42))
    ev.append((T_IN0 - 0.25, "door", 0.6))
    ev.append((T_IN1 + 0.35, "door", 0.45))
    for k in range(NT):
        ev.append((SINK0[k], "sink", 1.0))
    ev.append((NEW_LAND, "thump", 1.0))
    return ev


def tile_state(k, a):
    """(dz, alpha, squash) of tile k at scene time a, or None if not there."""
    if a < FALL0[k]:
        return None
    if a < LAND1[k]:
        tau = a - FALL0[k]
        dz = 3.0 - 0.5 * G * tau * tau
        return dz, sm(tau / 0.14), 0.0
    if a < LAND2[k]:
        tau = a - LAND1[k]
        dz = BOUNCE_H * 4 * (tau / BOUNCE_D) * (1 - tau / BOUNCE_D)
        return dz, 1.0, 0.0
    if a < SINK0[k]:
        tau = a - LAND2[k]
        sq = 0.10 * math.exp(-tau * 9) * math.sin(tau * 30) if tau < 0.6 else 0.0
        return 0.0, 1.0, sq
    tau = (a - SINK0[k]) / SINK_D
    if tau >= 1:
        return None
    e = sm(tau)
    return -1.1 * e * e, 1 - e, 0.0


def traveller(a):
    """(pos xy, z, alpha, walking, phase, facing, which)"""
    pts = [S0] + TILES + [STEP, DOOR]
    times = [T_DEP] + TA + [T_STEP, T_IN1]
    if a < T_DEP or a >= NEW0:
        if a >= NEW0:
            tau = a - NEW0
            if tau < NEW_D:
                z = 1.6 * (1 - (tau / NEW_D) ** 2)
                al = sm(tau / 0.12)
            else:
                t2 = tau - NEW_D
                z = 0.10 * max(0.0, math.sin(math.pi * t2 / 0.16)) if t2 < 0.16 else 0.0
                al = 1.0
            return S0, 0.08 + z, al, 0.0, 0.0, -1
        return S0, 0.08, 1.0, 0.0, 0.0, -1
    if a >= T_IN1:
        return None
    # walking segments; pause on the step before going in
    if T_STEP <= a < T_IN0:
        return STEP, 0.06, 1.0, 0.0, 0.0, -1
    if a >= T_IN0:
        u = (a - T_IN0) / (T_IN1 - T_IN0)
        p = STEP + (DOOR - STEP) * u
        dist = u * float(np.linalg.norm(DOOR - STEP))
        return p, 0.04, 1 - sm(u * 1.15), 1.0, math.pi * dist / 0.30, -1
    for k in range(len(times) - 1):
        if times[k] <= a < times[k + 1]:
            u = (a - times[k]) / (times[k + 1] - times[k])
            p = pts[k] + (pts[k + 1] - pts[k]) * u
            dtot = 0.0
            for j in range(k):
                dtot += float(np.linalg.norm(pts[j + 1] - pts[j]))
            dtot += u * float(np.linalg.norm(pts[k + 1] - pts[k]))
            d = proj(np.array((pts[k + 1][0], pts[k + 1][1], 0))) - proj(np.array((pts[k][0], pts[k][1], 0)))
            fc = -1 if d[0] < 6 else 1
            return p, 0.08, 1.0, 1.0, math.pi * dtot / 0.30, fc
    return None


def door_open(a):
    return sm((a - (T_IN0 - 0.35)) / 0.3) * (1 - sm((a - (T_IN1 + 0.15)) / 0.35))


def window_glow(a):
    up = sm((a - (T_IN1 - 0.1)) / 0.7)
    down = sm((a - 10.2) / 1.6)
    return 0.62 + 0.38 * up * (1 - down)


# ------------------------------------------------------------------ static builds
def build_world(rng):
    ST.chunkB = chunk(B_C, R_B, 1.0, rng, counts=(1, 8, 15, 24))
    ST.chunkF = chunk(F_C, R_F, 0.62, rng, counts=(1, 5, 9, 12))
    objsB = []
    bt = [((-0.5, -1.6), 1.55, 0.46), ((-1.9, 0.3), 1.25, 0.40), ((1.5, -1.1), 1.05, 0.36), ((0.15, 1.75), 0.85, 0.30),
          ((-1.4, -0.9), 0.95, 0.32), ((0.8, -2.4), 1.2, 0.38)]
    for (dx, dy), h, r in bt:
        p = B_C + np.array((dx, dy))
        objsB.append((p[0] + p[1], tree(p[0], p[1], h, r, rng)))
    for (dx, dy), s in (((-1.25, 1.95), 0.20), ((2.1, -0.15), 0.16), ((-2.3, -1.3), 0.22)):
        p = B_C + np.array((dx, dy))
        objsB.append((p[0] + p[1], boulder(p[0], p[1], s, rng)))
    objsB.append((HOUSE_C[0] + HOUSE_C[1], house(HOUSE_C[0], HOUSE_C[1], DOOR[0], rng)))
    st = box(STEP[0], STEP[1], -0.04, 0.46, 0.34, 0.10, (0.80, 0.74, 0.80))
    objsB.append((STEP[0] + STEP[1] + 0.5, st))
    ST.objsB = objsB
    objsF = []
    p = F_C + np.array((0.48, -0.52))
    objsF.append((p[0] + p[1], tree(p[0], p[1], 0.95, 0.30, rng)))
    p = F_C + np.array((-0.55, 0.45))
    objsF.append((p[0] + p[1], boulder(p[0], p[1], 0.17, rng)))
    pl = box(S0[0], S0[1], -0.04, 0.66, 0.66, 0.12, (0.86, 0.62, 0.42))
    objsF.append((S0[0] + S0[1] - 0.2, pl))
    ST.objsF = objsF
    ST.front_edge = float((F_C + U * R_F).sum())
    ST.tile = tile_faces((0.88, 0.63, 0.42))
    # small floating fragments (mid layer)
    ST.frags = []
    for (x, y, z, s, per, ph) in ((6.6, -1.4, 1.1, 0.30, 1, 0.3), (-5.4, 1.6, 0.6, 0.36, 1, 2.1), (2.4, -5.4, 2.2, 0.22, 2, 4.0),
                                  (-1.2, 5.9, -0.6, 0.26, 2, 1.2)):
        fs = []
        n = 5
        ring = [np.array((x + s * math.cos(TAU * k / n + ph), y + s * math.sin(TAU * k / n + ph), z)) for k in range(n)]
        tip = np.array((x, y, z - 1.6 * s))
        top = np.array((x, y, z + 0.12 * s))
        for k in range(n):
            fs.append(face([ring[k], ring[(k + 1) % n], tip], jit(ROCK_T, rng), (x, y, z - 0.5 * s), "under"))
            fs.append(face([ring[k], ring[(k + 1) % n], top], jit(GRASS, rng), (x, y, z - 1), "top"))
        ST.frags.append((x + y + z, fs, per, ph))


def shade(f, lp, a):
    lcol, amb, fill = lp
    n = f["n"]
    d = max(0.0, float(np.dot(n, LDIR)))
    col = f["alb"] * (amb + d * lcol) + fill * max(0.0, n[2])
    tag = f["tag"]
    if tag == "window":
        g = window_glow(a)
        col = np.array((1.0, 0.80, 0.42)) * (0.55 + 0.5 * g)
    elif tag == "door":
        o = door_open(a)
        col = col * (1 - o) + np.array((1.0, 0.82, 0.50)) * o
    return col


def draw_faces(L, faces, lp, a, ox, oy, off=(0, 0, 0), sq=0.0):
    for f in faces:
        if float(np.dot(f["n"], V)) <= 0.02:
            continue
        P = f["P"]
        if sq:
            P = P * np.array((1 + sq * 0.5, 1 + sq * 0.5, 1 - sq))
        q = proj(P + np.asarray(off, float), ox, oy)
        L.poly([tuple(v) for v in q], shade(f, lp, a))


def draw_tile(L, k, st, lp, a, ox, oy):
    dz, al, sq = st
    p = TILES[k]
    draw_faces(L, ST.tile, lp, a, ox, oy, (p[0], p[1], 0.04 + dz), sq)
    # plank seams
    for yy in (-0.1, 0.1):
        P = np.array(((p[0] - 0.27, p[1] + yy, 0.042 + dz), (p[0] + 0.27, p[1] + yy, 0.042 + dz)))
        q = proj(P, ox, oy)
        lcol, amb, fill = lp
        L.line([tuple(v) for v in q], np.array((0.62, 0.40, 0.30)) * (amb + 0.6 * lcol), 0.7)


def draw_traveller(L, x, y, face_, ph, walk, idle_t):
    col = (0.20, 0.13, 0.25)
    f = face_
    br = 0.5 * math.sin(TAU * 3 * idle_t / LOOP) * (1 - walk)
    bob = -1.5 * abs(math.sin(ph)) * walk + br
    L.ellipse(x, y + 1, 7.5, 2.4, (0.16, 0.10, 0.20))
    hip = (x, y - 14 + bob)
    for sgn in (1, -1):
        fx = x + f * 6.5 * walk * math.sin(ph) * sgn
        fy = y - 2.5 * walk * max(0.0, math.cos(ph) * sgn)
        L.line([hip, (fx, fy)], col, 1.9)
    lean = f * 1.6 * walk
    L.poly([(x - 4.6, y - 13 + bob), (x + 4.6, y - 13 + bob), (x + 4.0 + lean, y - 29 + bob), (x - 4.0 + lean, y - 29 + bob)], col)
    L.poly([(x - f * 2.5 + lean, y - 29 + bob), (x - f * 10.5 + lean, y - 27.5 + bob), (x - f * 10 + lean * 0.5, y - 15 + bob),
            (x - f * 3.0, y - 15 + bob)], col)
    L.ellipse(x - f * 6.5 + lean, y - 30 + bob, 4.2, 2.6, col)
    hx, hy = x + f * 1.2 + lean, y - 34.5 + bob
    L.ellipse(hx, hy, 4.8, 5.0, col)
    L.line([(hx - 8, hy - 3.6), (hx + 8, hy - 3.6)], col, 1.3)
    L.poly([(hx - 4.2, hy - 3.6), (hx + 4.2, hy - 3.6), (hx + 2.4, hy - 9.5), (hx - 2.0, hy - 9.0)], col)
    sw = 1.8 * walk * math.sin(ph)
    hand = (x + f * 7.0 + lean, y - 21 + bob)
    L.line([(x + f * 1.5 + lean, y - 26 + bob), hand], col, 1.5)
    L.line([(hand[0] + f * 0.5 - sw * 0.3, y - 38 + bob), (hand[0] + f * 2.5 + sw, y + 0.5)], col, 0.95)


# ------------------------------------------------------------------ sky, sea, clouds, text
SKY = [(0, (0.24, 0.24, 0.48), (0.13, 0.13, 0.31)),
       (560, (0.44, 0.39, 0.67), (0.27, 0.24, 0.50)),
       (1000, (0.84, 0.64, 0.80), (0.53, 0.41, 0.64)),
       (1340, (1.0, 0.78, 0.73), (0.82, 0.56, 0.64)),
       (HZ, (1.0, 0.89, 0.75), (0.97, 0.71, 0.62))]


def sky_col(y, c):
    ys = [s[0] for s in SKY]
    out = []
    for ch in range(3):
        v0 = np.interp(y, ys, [s[1][ch] for s in SKY])
        v1 = np.interp(y, ys, [s[2][ch] for s in SKY])
        out.append(v0 + (v1 - v0) * c)
    return np.stack(out, -1)


def build_sky(rng):
    # facet mesh over the sky
    xs = np.linspace(0, W, 8)
    ys = np.concatenate([np.linspace(0, HZ, 13)])
    pts = np.zeros((len(ys), len(xs), 2))
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            jx = 0 if i in (0, len(xs) - 1) else rng.uniform(-48, 48)
            jy = 0 if j in (0, len(ys) - 1) else rng.uniform(-38, 38)
            pts[j, i] = (x + jx, y + jy)
    tris = []
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            a_, b_, c_, d_ = pts[j, i], pts[j, i + 1], pts[j + 1, i + 1], pts[j + 1, i]
            if (i + j) % 2:
                tris += [(a_, b_, c_), (a_, c_, d_)]
            else:
                tris += [(a_, b_, d_), (b_, c_, d_)]
    ST.sky_tris = [(t, float(np.mean([p[1] for p in t])), rng.uniform(-1, 1)) for t in tris]
    # smooth gradient underlay (so the facets are gentle) and sun glow
    yy, xx = np.mgrid[0:HZ + 40, 0:W].astype(np.float32)
    ST.sun_x = 862.0
    ST.glow_d = np.sqrt((xx - ST.sun_x) ** 2 + ((yy - HZ) * 1.5) ** 2).astype(np.float32)
    # stars
    n = 90
    ST.stars = np.stack([rng.uniform(20, W - 20, n), rng.uniform(20, 1120, n) ** 1.0, rng.uniform(0.4, 1.0, n), rng.integers(1, 4, n),
                         rng.uniform(0, TAU, n)], -1)
    ST.stars = ST.stars[(ST.stars[:, 1] < 260) | (ST.stars[:, 1] > 600) | (np.abs(ST.stars[:, 0] - 540) > 380)]
    k = np.arange(-6, 7, dtype=np.float32)
    g = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * 1.1 ** 2))
    g2 = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * 3.2 ** 2))
    ST.spr_star = (g + 0.18 * g2).astype(np.float32)
    k = np.arange(-12, 13, dtype=np.float32)
    ST.spr_mote = (np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * 1.6 ** 2)) +
                   0.35 * np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * 5.0 ** 2))).astype(np.float32)
    k = np.arange(-90, 91, dtype=np.float32)
    ST.spr_glow = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * 34.0 ** 2)).astype(np.float32)


def build_sea(rng):
    rows = [HZ]
    y = HZ
    step = 7.0
    while y < H:
        y += step
        rows.append(min(y, H + 30))
        step *= 1.32
    ST.sea_rows = rows
    tris = []
    prev = None
    for j, y in enumerate(rows):
        v = (y - HZ) / (H - HZ)
        n = 9 + int(4 * (1 - v))
        span = W * (1.0 + 1.2 * v)
        xs = np.linspace(540 - span / 2 - 60, 540 + span / 2 + 60, n + 1)
        jx = rng.uniform(-0.3, 0.3, n + 1) * (span / n)
        jx[0] = jx[-1] = 0
        row = np.stack([xs + jx, np.full(n + 1, y)], -1)
        if prev is not None:
            pi_ = oi = 0
            while pi_ < len(prev) - 1 or oi < len(row) - 1:
                if oi < len(row) - 1 and (pi_ >= len(prev) - 1 or row[oi + 1][0] < prev[pi_ + 1][0]):
                    tris.append((prev[pi_], row[oi], row[oi + 1]))
                    oi += 1
                else:
                    tris.append((prev[pi_], row[oi], prev[pi_ + 1]))
                    pi_ += 1
        prev = row
    ST.sea_tris = [(t, float(np.mean([p[0] for p in t])), float(np.mean([p[1] for p in t])), rng.uniform(-1, 1), rng.integers(1, 4),
                    rng.uniform(0, TAU)) for t in tris]


def build_cloud(rng, w, h, n):
    L = Layer(0, h + 20, 0, w + 40)
    puffs = []
    for k in range(n):
        cx = 20 + w * (0.12 + 0.76 * k / max(1, n - 1)) + rng.uniform(-10, 10)
        r = h * (0.32 + 0.30 * math.sin(math.pi * (k + 0.5) / n)) * rng.uniform(0.85, 1.1)
        cy = h + 10 - r * 0.55
        puffs.append((cx, cy, r))
    ld = nrm((0.6, -0.8))
    for cx, cy, r in puffs:
        m = 7
        off = rng.uniform(0, TAU)
        ring = [(cx + r * math.cos(off + TAU * k / m) * rng.uniform(0.9, 1.05), cy + r * math.sin(off + TAU * k / m) * rng.uniform(0.9, 1.05))
                for k in range(m)]
        ctr = (cx + r * 0.1, cy - r * 0.1)
        for k in range(m):
            p0, p1 = ring[k], ring[(k + 1) % m]
            mid = ((p0[0] + p1[0]) / 2 - cx, (p0[1] + p1[1]) / 2 - cy)
            d = nrm(mid)
            b = 0.95 + 0.07 * float(np.dot(d, ld))
            col = np.array((1.0, 0.94, 0.95)) * b
            L.poly([ctr, p0, p1], col)
    # flat base
    L.poly([(20 + w * 0.05, h + 10), (20 + w * 0.95, h + 10), (20 + w * 0.92, h + 18), (20 + w * 0.08, h + 18)], (0.90, 0.84, 0.92))
    rgb, a = L.done()
    # clip everything under the base line
    a[h + 11:] = 0
    rgb[h + 11:] = 0
    return rgb, a


def build_clouds(rng):
    ST.clouds_far = [(build_cloud(rng, 300, 70, 5), 60, 1500), (build_cloud(rng, 250, 58, 4), 760, 1528),
                     (build_cloud(rng, 180, 40, 4), 380, 1560)]
    ST.clouds_fg = [(build_cloud(rng, 520, 150, 6), -150, 1760), (build_cloud(rng, 430, 130, 5), 760, 1800)]
    ST.clouds_mid = [(build_cloud(rng, 210, 52, 4), -40, 770), (build_cloud(rng, 230, 56, 4), 860, 690)]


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
    return (np.asarray(im, np.float32) / 255).reshape(H, 2, W, 2).mean(axis=(1, 3))[:700].copy()


def build_text():
    hook = text_mask("COMO DECÍA MI ABUELO", F600, 50, 540, 196, track=4)
    l1 = text_mask("Poco a poco", F600, 100, 540, 372)
    l2 = text_mask("se anda lejos.", F600, 100, 540, 486)
    sig = text_mask("— refrán popular", F500, 38, 540, 568)
    ST.t_hook, ST.t_phrase, ST.t_sig = hook, np.maximum(l1, l2), sig
    allm = np.maximum(np.maximum(hook, ST.t_phrase), sig)
    ST.t_shadow = shift_y(blur(allm, 5.0), 5) * 0.55
    ST.t_shadow2 = blur(allm, 22.0) * 0.30
    # little rhombus ornaments beside the hook
    L = Layer(0, 700)
    for x in (540 - 352, 540 + 352):
        L.poly([(x, 168), (x + 9, 180), (x, 192), (x - 9, 180)], (1, 1, 1))
    _, ST.t_orn = L.done()
    ST.t_orn = ST.t_orn


def init():
    rng = np.random.default_rng(707)
    build_world(rng)
    build_sky(rng)
    build_sea(rng)
    build_clouds(rng)
    build_text()
    ST.motes = rng.uniform(0, 1, (34, 6))


# ------------------------------------------------------------------ frame
def splat(img, x, y, spr, col, amp):
    r = spr.shape[0] // 2
    xi, yi = int(round(x)), int(round(y))
    x0, x1, y0, y1 = xi - r, xi + r + 1, yi - r, yi + r + 1
    if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
        return
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = spr.shape[1] - max(0, x1 - W), spr.shape[0] - max(0, y1 - H)
    img[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] += spr[sy0:sy1, sx0:sx1, None] * (np.asarray(col, np.float32) * amp)


def tint_sprite(img, spr, x, y, tint, alpha=1.0, haze=None, hz=0.0):
    rgb, a = spr
    xi = int(math.floor(x))
    fx = x - xi
    rgb = shift_x(rgb, fx)
    a = shift_x(a, fx)
    h, w = a.shape
    x0, x1 = xi, xi + w
    y0 = int(round(y))
    cx0, cx1 = max(0, x0), min(W, x1)
    if cx1 <= cx0:
        return
    rgb = rgb[:, cx0 - x0:cx1 - x0] * np.asarray(tint, np.float32)
    a = a[:, cx0 - x0:cx1 - x0]
    if haze is not None:
        rgb = rgb * (1 - hz) + haze * a[..., None] * hz
    y1 = min(H, y0 + h)
    rgb, a = rgb[:y1 - y0], a[:y1 - y0]
    img[y0:y1, cx0:cx1] = img[y0:y1, cx0:cx1] * (1 - alpha * a[..., None]) + alpha * rgb


def render_frame(i):
    a = a_of(i)
    c = cyc(a)
    cam = math.sin(TAU * a / LOOP)
    lp = lightp(c)
    lcol = lp[0]
    img = np.zeros((H, W, 3), np.float32)
    # ---------------- sky (faceted)
    L = Layer(0, HZ + 2)
    sh = 2.0 * cam
    for t, yc, var in ST.sky_tris:
        col = sky_col(yc, c) * (1 + 0.035 * var)
        L.poly([(p[0] + sh, p[1]) for p in t], col)
    rgb, _ = L.done()
    img[:HZ + 2] = rgb
    # warm glow of the setting sun
    sun_y = HZ - 150 + 80 * c
    gl = np.exp(-(ST.glow_d / (420 - 80 * c)) ** 2)[..., None] * np.array((0.24, 0.11, 0.02), np.float32) * (1.0 - 0.40 * c)
    img[:HZ + 40] += gl[:min(HZ + 40, H)]
    # stars
    sa = sm((c - 0.32) / 0.5)
    if sa > 0.01:
        for x, y, b, per, ph in ST.stars:
            tw = 0.65 + 0.35 * math.sin(TAU * per * a / LOOP + ph)
            if y < sun_y - 200:
                splat(img, x + 1.0 * cam, y, ST.spr_star, (1.0, 0.95, 0.9), 0.55 * sa * b * tw * (1 - y / 1300))
    # sun disc (faceted)
    Ls = Layer(int(sun_y) - 70, int(sun_y) + 70, int(ST.sun_x) - 70, int(ST.sun_x) + 70)
    m = 12
    sx_ = ST.sun_x + 2.0 * cam
    pts = [(sx_ + 50 * math.cos(TAU * k / m + 0.2), sun_y + 50 * math.sin(TAU * k / m + 0.2)) for k in range(m)]
    for k in range(m):
        b = 0.97 + 0.03 * math.cos(TAU * k / m - 0.8)
        Ls.poly([(sx_, sun_y), pts[k], pts[(k + 1) % m]], np.array((1.0, 0.80, 0.56)) * b - np.array((0, 0.08, 0.02)) * c)
    rgb, al = Ls.done()
    over(img, rgb, al, Ls.y0, Ls.x0)
    # far clouds on the horizon
    tint = lerp(np.array((1.02, 0.92, 0.90)), np.array((0.86, 0.70, 0.84)), c)
    haze = sky_col(np.array([HZ - 40.0]), c)[0]
    for k, (spr, x, y) in enumerate(ST.clouds_far):
        tint_sprite(img, spr, x + 4.0 * cam + 10 * math.sin(TAU * a / LOOP + k), y, tint, 1.0, haze, 0.35)
    # ---------------- sea (faceted, calm)
    Lz = Layer(HZ, H)
    near = np.array((0.42, 0.48, 0.78)) * (1 - 0.22 * c)
    hor = sky_col(np.array([HZ - 10.0]), c)[0] * np.array((0.96, 0.93, 0.98))
    for t, xc, yc, var, per, ph in ST.sea_tris:
        v = (yc - HZ) / (H - HZ)
        col = hor * (1 - min(1, v * 1.6)) + near * min(1, v * 1.6)
        col = col * (1 + 0.05 * var + 0.045 * math.sin(TAU * per * a / LOOP + ph))
        gx = math.exp(-((xc - ST.sun_x - 2 * cam) / (60 + 160 * v)) ** 2)
        col = col + np.array((0.30, 0.20, 0.08)) * gx * (1 - 0.5 * c) * (0.6 + 0.4 * math.sin(TAU * (per + 1) * a / LOOP + ph * 2)) * \
            (1.2 - v)
        Lz.poly([(p[0] + 6 * cam * (0.3 + v), p[1]) for p in t], col)
    rgb, _ = Lz.done()
    img[HZ:] = rgb
    # mid clouds and fragments (between sky and island)
    tint_m = lerp(np.array((1.02, 0.90, 0.90)), np.array((0.80, 0.68, 0.86)), c)
    hz_m = sky_col(np.array([800.0]), c)[0]
    for k, (spr, x, y) in enumerate(ST.clouds_mid):
        tint_sprite(img, spr, x + 7 * cam + 14 * math.sin(TAU * a / LOOP + 2 * k), y, tint_m, 0.92, hz_m, 0.25)
    # ---------------- island layer (depth sorted)
    ox = 14.0 * cam
    oy = 6.0 * math.sin(TAU * 2 * a / LOOP + 0.4)
    items = []          # (group, key, kind, payload, alpha)
    for key, fs, per, ph in ST.frags:
        bob = 0.10 * math.sin(TAU * per * a / LOOP + ph)
        items.append((0, key, "faces", (fs, (0, 0, bob), -2.0 * cam), 1.0))
    items.append((1, -99, "faces", (ST.chunkB, (0, 0, 0), 0.0), 1.0))
    for key, fs in ST.objsB:
        items.append((2, key, "faces", (fs, (0, 0, 0), 0.0), 1.0))
    for k in range(NT):
        st = tile_state(k, a)
        if st is not None:
            items.append((2, float(TILES[k].sum()), "tile", (k, st), st[1]))
    items.append((3, -99, "faces", (ST.chunkF, (0, 0, 0), 0.0), 1.0))
    for key, fs in ST.objsF:
        items.append((4, key, "faces", (fs, (0, 0, 0), 0.0), 1.0))
    tr = traveller(a)
    if tr is not None:
        p, z, al, walk, ph, fc = tr
        key = float(p.sum()) + 0.05
        grp = 4 if key > ST.front_edge - 0.25 else 2
        items.append((grp, key, "trav", tr, al))
    items.sort(key=lambda e: (e[0], e[1]))

    def draw_item(L, it):
        kind, pl = it[2], it[3]
        if kind == "faces":
            fs, off, dox = pl
            draw_faces(L, fs, lp, a, ox + dox, oy, off)
        elif kind == "tile":
            draw_tile(L, pl[0], pl[1], lp, a, ox, oy)
        else:
            p, z, al, walk, ph, fc = pl
            q = proj(np.array((p[0], p[1], z)), ox, oy)
            draw_traveller(L, float(q[0]), float(q[1]), fc, ph, walk, a)

    L = Layer(RY0, RY1)
    dirty = False
    for it in items:
        if it[4] >= 0.999:
            draw_item(L, it)
            dirty = True
        elif it[4] > 0.003:
            if dirty:
                rgb, al = L.done()
                over(img, rgb, al, RY0)
                L = Layer(RY0, RY1)
                dirty = False
            L2 = Layer(RY0, RY1)
            draw_item(L2, it)
            rgb, al = L2.done()
            over(img, rgb, al, RY0, 0, it[4])
    if dirty:
        rgb, al = L.done()
        over(img, rgb, al, RY0)
    # ---------------- lights of the house
    wg = window_glow(a)
    for P, amp in (((HOUSE_C[0] - 0.33, HOUSE_C[1] + 0.5, 0.5), 0.16 * wg), ((HOUSE_C[0] + 0.625, HOUSE_C[1], 0.5), 0.16 * wg),
                   ((DOOR[0], DOOR[1], 0.3), 0.30 * door_open(a))):
        q = proj(np.array(P), ox, oy)
        splat(img, q[0], q[1], ST.spr_glow, (1.0, 0.72, 0.36), amp * (0.7 + 0.6 * c))
    # ---------------- particles: motes / fireflies, landing dust, sparks of sinking tiles
    for k, (u, v, w_, p1, p2, s) in enumerate(ST.motes):
        n1, n2 = 1 + int(w_ * 2.99), 1 + int(s * 1.99)
        x = 260 + 560 * u + 40 * math.sin(TAU * n1 * a / LOOP + p1 * TAU) + ox
        y = 830 + 560 * v + 26 * math.sin(TAU * n2 * a / LOOP + p2 * TAU) + oy
        tw = 0.5 + 0.5 * math.sin(TAU * (n1 + n2) * a / LOOP + p2 * 7)
        splat(img, x, y, ST.spr_mote, (1.0, 0.86, 0.52), (0.10 + 0.32 * c) * (0.3 + 0.7 * tw) * (0.5 + s * 0.5))
    Ld = Layer(RY0, RY1)
    any_d = False
    for k in range(NT):
        for land, strength in ((LAND1[k], 1.0), (LAND2[k], 0.5)):
            tau = a - land
            if 0 <= tau < 0.55:
                any_d = True
                e = 1 - math.exp(-tau * 7)
                for j in range(7):
                    ang = TAU * j / 7 + k
                    r = 0.30 + 0.42 * e * strength
                    P = np.array((TILES[k][0] + r * math.cos(ang), TILES[k][1] + r * math.sin(ang), 0.05 + 0.25 * e * strength))
                    q = proj(P, ox, oy)
                    rad = (2.6 + 2.0 * e) * (1 - tau / 0.55) * strength ** 0.5
                    Ld.ellipse(q[0], q[1], rad, rad * 0.8, (1, 0.96, 0.9))
        if SINK0[k] <= a < SINK0[k] + SINK_D + 0.5:
            tau = (a - SINK0[k]) / (SINK_D + 0.5)
            for j in range(4):
                P = np.array((TILES[k][0] + 0.22 * math.cos(j * 1.7 + k), TILES[k][1] + 0.22 * math.sin(j * 1.7 + k), 0.1))
                q = proj(P, ox, oy)
                splat(img, q[0] + 6 * math.sin(tau * 6 + j), q[1] - 70 * tau - 10 * j * tau, ST.spr_mote, (1.0, 0.82, 0.48),
                      0.55 * math.sin(math.pi * tau))
    if any_d:
        rgb, al = Ld.done()
        dust = (np.array((0.98, 0.92, 0.86)) * (0.75 + 0.25 * lcol / max(lcol))).astype(np.float32)
        img[RY0:RY1] = img[RY0:RY1] * (1 - 0.55 * al[..., None]) + 0.55 * al[..., None] * dust
    # ---------------- foreground clouds (fast parallax)
    tint_f = lerp(np.array((1.04, 0.94, 0.94)), np.array((0.84, 0.74, 0.92)), c)
    for k, (spr, x, y) in enumerate(ST.clouds_fg):
        tint_sprite(img, spr, x + 30 * cam + 12 * math.sin(TAU * 2 * a / LOOP + k * 2), y + 4 * math.sin(TAU * a / LOOP + k), tint_f, 0.97)
    # ---------------- text (receives the ambient light)
    reg = img[:700]
    reg *= (1 - ST.t_shadow2[..., None])
    reg[:] = reg * (1 - ST.t_shadow[..., None]) + np.array((0.12, 0.08, 0.20), np.float32) * ST.t_shadow[..., None]
    cream = lerp(np.array((1.0, 0.95, 0.86)), np.array((0.95, 0.92, 1.0)), c)
    warm = lerp(np.array((1.0, 0.80, 0.62)), np.array((0.98, 0.78, 0.86)), c)
    for m, col in ((ST.t_phrase, cream), (ST.t_hook, warm), (ST.t_sig, cream * 0.92), (ST.t_orn[:700], warm)):
        reg[:] = reg * (1 - m[..., None]) + col.astype(np.float32) * m[..., None]
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def worker(i):
    return i, render_frame(i).tobytes()


def main():
    init()
    if sys.argv[1] == "--still":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, "stills", f"still_{i:03d}.png"))
        return
    if sys.argv[1] == "--events":
        for e in sorted(events()):
            print(f"{e[0]:.4f} {e[1]} {e[2]:.2f}")
        return
    out, frames_dir = sys.argv[1], sys.argv[2]
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "18", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)",
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 60, 150, 250, 280, 320, 358, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
