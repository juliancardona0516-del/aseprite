#!/usr/bin/env python3
"""Alquimia Visual #08 - "El oro no nace brillando: lo hace el fuego."  80s cel anime + VHS tape.
1080x1920, 30 fps, 12 s (360 frames), perfect loop.

Frame i shows scene time a = (i % 359) * 12 / 359, so frame 359 is rendered at a = 0 (and with the same
VHS noise seed) and is identical to frame 0. Every motion is periodic in 12 s.

A blacksmith, in silhouette with a fire rim light, hammers a red-hot ingot at an open forge at night.
Strikes at 0.75, 1.95, 3.15, 4.35 s, then a long wind-up and the strongest blow at 6.00 s (half the loop):
the ingot turns to gold in a flash. He lifts it to show it, puts it back into the fire, pulls out a fresh
red-hot ingot and sets it on the anvil; the hammer is raised again for the first blow.
usage: render_08.py out.mp4 frames_dir | render_08.py --still i [i ...] | render_08.py --events
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "fonts", "exo", "package", "files")
F_HOOK = os.path.join(FD, "exo-2-latin-800-italic.woff")
F_PHR = os.path.join(FD, "exo-2-latin-700-normal.woff")
F_SIG = os.path.join(FD, "exo-2-latin-600-italic.woff")

W, H, FPS, NF, LOOP = 1080, 1920, 30, 360, 12.0
TAU = 2 * math.pi
GROUND = 1560

STRIKES = [(0.75, 0.55), (1.95, 0.65), (3.15, 0.75), (4.35, 0.85), (6.00, 1.6)]
T_GOLD = 6.0


def a_of(i):
    return (i % (NF - 1)) * LOOP / (NF - 1)


def sm(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lerp(p, q, t):
    return p + (q - p) * t


def cdist(a, b):
    """circular a-b in [-6, 6)"""
    return (a - b + LOOP / 2) % LOOP - LOOP / 2


def shift_x(arr, dx):
    i = math.floor(dx)
    f = dx - i
    w = arr.shape[1]
    idx = np.clip(np.arange(w) - i, 0, w - 1)
    idx2 = np.clip(np.arange(w) - i - 1, 0, w - 1)
    return arr[:, idx] * (1 - f) + arr[:, idx2] * f


def blur(a, sigma):
    a = np.asarray(a, np.float32)
    pad = int(3 * sigma) + 2
    p = np.pad(a, pad, mode="edge")
    ky = np.fft.fftfreq(p.shape[0])[:, None]
    kx = np.fft.rfftfreq(p.shape[1])[None, :]
    G = np.exp(-2 * (math.pi ** 2) * (sigma ** 2) * (kx ** 2 + ky ** 2))
    return np.fft.irfft2(np.fft.rfft2(p) * G, s=p.shape)[pad:-pad, pad:-pad].astype(np.float32)


def hblur(a, r):
    """box blur along x (radius r), edge padded"""
    k = 2 * r + 1
    p = np.pad(a, ((0, 0), (r + 1, r)), mode="edge")
    c = np.cumsum(p, axis=1)
    return ((c[:, k:] - c[:, :-k]) / k).astype(np.float32)


class Layer:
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

    def poly(self, pts, col, av=255):
        q = self.P(pts)
        self.dr.polygon(q, fill=self.C(col))
        self.da.polygon(q, fill=av)

    def line(self, pts, col, w, av=255):
        q = self.P(pts)
        self.dr.line(q, fill=self.C(col), width=max(1, int(round(w * 2))), joint="curve")
        self.da.line(q, fill=av, width=max(1, int(round(w * 2))), joint="curve")
        r = w
        for p in (q[0], q[-1]):
            self.dr.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=self.C(col))
            self.da.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=av)

    def ellipse(self, cx, cy, rx, ry, col, av=255):
        box = [(cx - rx - self.x0) * 2, (cy - ry - self.y0) * 2, (cx + rx - self.x0) * 2, (cy + ry - self.y0) * 2]
        self.dr.ellipse(box, fill=self.C(col))
        self.da.ellipse(box, fill=av)

    def done(self):
        rgb = np.asarray(self.rgb, np.float32) / 255.0
        rgb = rgb.reshape(self.h, 2, self.w, 2, 3).mean(axis=(1, 3))
        a = (np.asarray(self.a, np.float32) / 255.0).reshape(self.h, 2, self.w, 2).mean(axis=(1, 3))
        return rgb.astype(np.float32), a.astype(np.float32)


def over(img, rgb, a, y0=0, x0=0, alpha=1.0):
    y1, x1 = y0 + a.shape[0], x0 + a.shape[1]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - alpha * a[..., None]) + alpha * rgb


class State:
    pass


ST = State()

# ------------------------------------------------------------------ palette (cel)
INK = np.array((0.07, 0.04, 0.11), np.float32)       # silhouettes
SIL = np.array((0.11, 0.06, 0.16), np.float32)
SIL2 = np.array((0.16, 0.09, 0.22), np.float32)
CREAM = np.array((1.0, 0.94, 0.84), np.float32)


# ------------------------------------------------------------------ light over the cycle
def heat_hue(a):
    """0 = deep red-orange fire (loop start/end), 1 = golden fire at the big blow (6 s)."""
    return 0.5 - 0.5 * math.cos(TAU * a / LOOP)


def flash(a):
    """bright pulses of the hammer blows (decaying)"""
    f = 0.0
    for t, s in STRIKES:
        d = cdist(a, t)
        if 0 <= d < 1.5:
            f += s * math.exp(-d / (0.12 if s < 1 else 0.35))
    return f


def fire_level(a):
    fl = 0.86 + 0.06 * math.sin(TAU * 7 * a / LOOP) + 0.04 * math.sin(TAU * 17 * a / LOOP + 1.3) + 0.03 * math.sin(TAU * 29 * a / LOOP + 0.4)
    # bellows / flare when the ingot goes back into the fire
    fl += 0.22 * sm((a - 9.6) / 0.4) * (1 - sm((a - 10.4) / 0.6))
    return fl


def fire_col(a):
    h = heat_hue(a)
    return lerp(np.array((1.0, 0.36, 0.12)), np.array((1.0, 0.74, 0.30)), h).astype(np.float32)


# ------------------------------------------------------------------ the smith (poses)
def ease_in(u):
    return u * u


def ease_io(u):
    return u * u * (3 - 2 * u)


P_R = (262.0, 190.0, 78.0)       # hammer raised (angle deg, reach px, handle offset deg)
P_RH = (270.0, 204.0, 100.0)     # big wind-up
P_I = (143.0, 149.0, 17.0)       # impact
P_B = (150.0, 156.0, 10.0)       # small rebound
P_REST = (95.0, 196.0, 6.0)      # hammer hanging by the leg

# (time, pose, easing used to arrive at this key)
HKEYS = [(0.30, P_R, "io"), (0.55, P_R, "io"), (0.75, P_I, "in"), (0.90, P_B, "io"),
         (1.50, P_R, "io"), (1.75, P_R, "io"), (1.95, P_I, "in"), (2.10, P_B, "io"),
         (2.70, P_R, "io"), (2.95, P_R, "io"), (3.15, P_I, "in"), (3.30, P_B, "io"),
         (3.90, P_R, "io"), (4.15, P_R, "io"), (4.35, P_I, "in"), (4.50, P_B, "io"),
         (5.40, P_RH, "io"), (5.70, P_RH, "io"), (6.00, P_I, "in"), (6.55, (146.0, 151.0, 15.0), "io"),
         (7.25, P_REST, "io"), (11.0, P_REST, "io")]


def hammer_pose(a):
    keys = HKEYS + [(HKEYS[0][0] + LOOP, HKEYS[0][1], HKEYS[0][2])]
    t = a if a >= keys[0][0] else a + LOOP
    for k in range(len(keys) - 1):
        t0, p0, _ = keys[k]
        t1, p1, e = keys[k + 1]
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0)
            u = ease_in(u) if e == "in" else ease_io(u)
            return tuple(lerp(p0[j], p1[j], u) for j in range(3))
    return keys[0][1]


def impact_pulse(a):
    p = 0.0
    for t, s in STRIKES:
        d = cdist(a, t)
        if -0.15 < d < 0.6:
            p += min(1.0, s) * (sm((d + 0.15) / 0.15) if d < 0 else math.exp(-d / 0.18))
    return p


P_ANVIL = np.array((460.0, 1331.0))
P_SHOW = np.array((560.0, 1180.0))
P_FORGE = np.array((298.0, 1212.0))
T_LIFT0, T_LIFT1, T_HOLD1, T_TOF, T_IN, T_OUT, T_BACK = 6.9, 7.8, 8.8, 9.7, 9.78, 10.6, 11.35


def ingot(a):
    """centre, tilt (rad), visibility, kind ('red'/'gold'), heat"""
    def arc(p0, p1, u, lift):
        p = p0 + (p1 - p0) * u
        return p + np.array((0, -lift * math.sin(math.pi * u)))
    if a < T_LIFT0 or a >= T_BACK:
        pos, tilt = P_ANVIL, 0.0
    elif a < T_LIFT1:
        u = ease_io((a - T_LIFT0) / (T_LIFT1 - T_LIFT0))
        pos, tilt = arc(P_ANVIL, P_SHOW, u, 30), -0.25 * math.sin(math.pi * u)
    elif a < T_HOLD1:
        u = (a - T_LIFT1) / (T_HOLD1 - T_LIFT1)
        pos, tilt = P_SHOW + np.array((0, -6 * math.sin(math.pi * u))), 0.05 * math.sin(TAU * u)
    elif a < T_TOF:
        u = ease_io((a - T_HOLD1) / (T_TOF - T_HOLD1))
        pos, tilt = arc(P_SHOW, P_FORGE, u, 40), 0.15 * math.sin(math.pi * u)
    elif a < T_OUT:
        u = (a - T_TOF) / (T_OUT - T_TOF)
        pos, tilt = P_FORGE + np.array((10 * math.sin(TAU * u), 4 * math.sin(TAU * 2 * u))), 0.0
    else:
        u = ease_io((a - T_OUT) / (T_BACK - T_OUT))
        pos, tilt = arc(P_FORGE, P_ANVIL, u, 90), -0.2 * math.sin(math.pi * u)
    vis = 1.0
    if T_TOF - 0.15 <= a < T_OUT + 0.15:
        vis = (1 - sm((a - (T_TOF - 0.15)) / 0.12)) + sm((a - T_OUT) / 0.15)
    kind = "gold" if T_GOLD <= a < T_IN else "red"
    since = (a - T_OUT) % LOOP
    heat = 0.55 + 0.45 * math.exp(-since / 1.6)
    for t, s in STRIKES:
        d = cdist(a, t)
        if 0 <= d < 1.2 and s < 1:
            heat += 0.25 * s * math.exp(-d / 0.3)
    heat += 0.4 * sm((a - 5.4) / 0.6) * (a < T_GOLD)          # glowing white-hot just before the blow
    return pos, tilt, vis, kind, min(heat, 1.25)


def body_offset(a):
    ip = impact_pulse(a)
    lean = sm((a - (T_HOLD1 - 0.1)) / 0.7) * (1 - sm((a - T_OUT) / 0.7))
    show = sm((a - T_LIFT0) / 0.8) * (1 - sm((a - T_HOLD1) / 0.6))
    bx = -16 * ip - 62 * lean + 6 * show
    by = 12 * ip + 10 * lean - 4 * show
    breath = 2.0 * math.sin(TAU * 3 * a / LOOP)
    return bx, by + breath


def ik(s, h, l1, l2, bend=1):
    d = h - s
    r = max(1e-3, min(float(np.linalg.norm(d)), l1 + l2 - 1e-3))
    ang = math.atan2(d[1], d[0])
    c = (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r)
    th = math.acos(max(-1, min(1, c)))
    e = s + l1 * np.array((math.cos(ang + bend * th), math.sin(ang + bend * th)))
    return e


def rot(pts, c, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca) for x, y in pts]


def draw_smith(L, a, ox):
    """Silhouette of smith + anvil into L (colour = flat silhouette). Returns ingot draw info and hammer head pos."""
    bx, by = body_offset(a)
    bx += ox
    # ---- anvil on its stump
    sx = ox - 40
    L.poly([(430 + sx, GROUND + 8), (570 + sx, GROUND + 8), (560 + sx, 1430), (440 + sx, 1430)], SIL2)          # stump
    L.poly([(452 + sx, 1430), (548 + sx, 1430), (538 + sx, 1400), (530 + sx, 1372), (470 + sx, 1372), (462 + sx, 1400)], SIL)
    L.poly([(380 + sx, 1340), (630 + sx, 1340), (630 + sx, 1362), (600 + sx, 1376), (400 + sx, 1376), (382 + sx, 1356)], SIL)
    L.poly([(380 + sx, 1340), (300 + sx, 1344), (348 + sx, 1358), (384 + sx, 1366)], SIL)                    # horn
    L.poly([(630 + sx, 1340), (652 + sx, 1340), (652 + sx, 1352), (630 + sx, 1356)], SIL)                    # heel
    # ---- far arm (tongs) first, behind the body
    pos, tilt, vis, kind, heat = ingot(a)
    ipos = pos + np.array((ox, 0))
    tip = np.array((ipos[0] + 46 * math.cos(tilt), ipos[1] + 46 * math.sin(tilt)))
    S2 = np.array((768 + bx, 1172 + by))
    tgt = S2 + np.array((-10, 70))
    dv = tgt - tip
    dv = dv / np.linalg.norm(dv)
    hand2 = tip + dv * min(150.0, float(np.linalg.norm(tgt - tip)) - 20)
    e2 = ik(S2, hand2, 118, 118, bend=-1)
    L.line([tuple(S2), tuple(e2)], SIL, 26)
    L.line([tuple(e2), tuple(hand2)], SIL, 22)
    L.ellipse(hand2[0], hand2[1], 17, 16, SIL)
    nrm = np.array((-dv[1], dv[0]))
    for sg in (1, -1):
        L.line([tuple(hand2 + nrm * 3 * sg), tuple(tip - dv * 30 + nrm * 7 * sg), tuple(tip + nrm * 5 * sg)], INK, 3.2)
    # ---- legs
    L.poly([(700 + bx * 0.5, 1392 + by * 0.5), (772 + bx * 0.5, 1400), (716, 1500), (690, GROUND - 6), (646, GROUND - 6), (664, 1490)], SIL)
    L.poly([(628, GROUND - 22), (690, GROUND - 22), (694, GROUND + 4), (618, GROUND + 4)], INK)                # boot
    L.poly([(744 + bx * 0.5, 1398 + by * 0.5), (818 + bx * 0.5, 1398 + by * 0.5), (846, 1490), (862, GROUND - 6), (816, GROUND - 6), (786, 1500)],
           SIL)
    L.poly([(816, GROUND - 22), (872, GROUND - 22), (884, GROUND + 4), (812, GROUND + 4)], INK)
    # ---- torso + apron
    tor = [(700, 1410), (818, 1410), (826, 1300), (820, 1190), (790, 1146), (712, 1146), (680, 1180), (684, 1300)]
    L.poly([(x + bx, y + by) for x, y in tor], SIL)
    apron = [(694, 1215), (742, 1205), (748, 1450), (686, 1448)]
    L.poly([(x + bx, y + by) for x, y in apron], INK)
    # ---- head: hair bun, headband, beard
    hx, hy = 712 + bx, 1102 + by
    L.ellipse(hx, hy, 33, 36, SIL)
    L.poly([(hx - 30, hy + 4), (hx - 40, hy + 8), (hx - 31, hy + 14)], SIL)                                    # nose
    L.poly([(hx - 30, hy + 20), (hx - 12, hy + 52), (hx + 16, hy + 40), (hx - 4, hy + 26)], SIL)               # beard
    L.ellipse(hx + 34, hy - 18, 15, 13, SIL)                                                                     # bun
    L.poly([(hx + 40, hy - 18), (hx + 66, hy - 30), (hx + 58, hy - 12), (hx + 70, hy - 4), (hx + 44, hy - 6)], SIL)  # headband tails
    L.poly([(hx - 28, hy - 30), (hx + 26, hy - 40), (hx + 32, hy - 28), (hx - 30, hy - 18)], SIL)
    L.poly([(hx - 26, hy - 38), (hx - 6, hy - 48), (hx + 20, hy - 46), (hx + 10, hy - 34)], SIL)               # hair spikes
    # ---- near arm + hammer
    ang, r, dl = hammer_pose(a)
    S1 = np.array((728 + bx, 1162 + by))
    hand = S1 + r * np.array((math.cos(math.radians(ang)), math.sin(math.radians(ang))))
    e1 = ik(S1, hand, 106, 106, bend=-1 if ang < 200 else 1)
    hd = math.radians(ang + dl)
    hv = np.array((math.cos(hd), math.sin(hd)))
    head = hand + hv * 120
    L.line([tuple(hand - hv * 16), tuple(head)], SIL2, 8)
    nv = np.array((-hv[1], hv[0]))
    hp = [head + nv * 44 + hv * 19, head + nv * 44 - hv * 19, head - nv * 32 - hv * 19, head - nv * 32 + hv * 19]
    L.poly([tuple(p) for p in hp], SIL)
    L.ellipse(S1[0] + 4, S1[1] + 8, 34, 32, SIL)
    L.line([tuple(S1), tuple(e1)], SIL, 30)
    L.line([tuple(e1), tuple(hand)], SIL, 25)
    L.ellipse(hand[0], hand[1], 19, 18, SIL)
    return (ipos, tilt, vis, kind, heat), head, hv, nv


def draw_ingot(L, info, a):
    ipos, tilt, vis, kind, heat = info
    cx, cy = ipos
    w2, h_ = 46, 18
    base = [(cx - w2, cy - h_ / 2), (cx + w2, cy - h_ / 2), (cx + w2, cy + h_ / 2), (cx - w2, cy + h_ / 2)]
    top = [(cx - w2 + 6, cy - h_ / 2 - 7), (cx + w2 - 4, cy - h_ / 2 - 7), (cx + w2, cy - h_ / 2), (cx - w2, cy - h_ / 2)]
    if kind == "gold":
        d = a - T_GOLD
        wf = math.exp(-max(d, 0) / 0.08)
        body = lerp(np.array((0.95, 0.66, 0.16)), np.array((1.0, 1.0, 0.92)), wf)
        lit = lerp(np.array((1.0, 0.90, 0.48)), np.array((1.0, 1.0, 1.0)), wf)
        shade = np.array((0.72, 0.42, 0.10))
    else:
        h = heat
        body = lerp(np.array((0.50, 0.05, 0.03)), np.array((1.0, 0.24, 0.06)), min(1.0, max(0.0, (h - 0.45) / 0.55))) + np.array((0, 0.55, 0.35)) * max(0, h - 1) * 2.4
        lit = body * 1.12 + np.array((0.04, 0.10, 0.04))
        shade = body * 0.65
    L.poly(rot(base, (cx, cy), tilt), body)
    L.poly(rot(top, (cx, cy), tilt), lit)
    L.poly(rot([(cx - w2, cy + 2), (cx + w2, cy + 2), (cx + w2, cy + h_ / 2), (cx - w2, cy + h_ / 2)], (cx, cy), tilt), shade)
    if kind == "gold":
        L.poly(rot([(cx - 20, cy - 4), (cx + 24, cy - 4), (cx + 18, cy - 1), (cx - 24, cy - 1)], (cx, cy), tilt), (1, 0.98, 0.85))


# ------------------------------------------------------------------ static layers
def build_sky(rng):
    y = np.arange(H, dtype=np.float32)
    stops = [(0, (0.10, 0.05, 0.22)), (500, (0.22, 0.10, 0.40)), (900, (0.40, 0.16, 0.52)), (1150, (0.62, 0.24, 0.56)),
             (1300, (0.80, 0.36, 0.52)), (1600, (0.50, 0.20, 0.42))]
    ys = [s[0] for s in stops]
    sky = np.stack([np.interp(y, ys, [s[1][c] for s in stops]) for c in range(3)], -1).astype(np.float32)
    ST.sky = np.repeat(sky[:, None, :], W + 40, axis=1)
    # painted cloud streaks (cel, two tones)
    L = Layer(0, 1400, 0, W + 40)
    for (y0, x0, x1, h_, col) in ((880, -40, 420, 16, (0.52, 0.22, 0.58)), (920, 120, 640, 10, (0.60, 0.28, 0.60)),
                                  (1010, 560, 1120, 18, (0.70, 0.30, 0.58)), (1060, 700, 1120, 9, (0.84, 0.42, 0.60)),
                                  (1150, -40, 380, 14, (0.82, 0.36, 0.56)), (720, 640, 1120, 9, (0.36, 0.16, 0.50))):
        L.poly([(x0, y0), (x1, y0 - 4), (x1 - 40, y0 + h_), (x0 + 30, y0 + h_ + 3)], col)
        L.poly([(x0 + 40, y0 + h_ - 3), (x1 - 50, y0 + h_ - 6), (x1 - 60, y0 + h_), (x0 + 50, y0 + h_ + 2)],
               np.array(col) * 1.25 + np.array((0.05, 0.02, 0)))
    rgb, al = L.done()
    ST.sky[:1400] = ST.sky[:1400] * (1 - al[..., None]) + rgb
    # moon (big, anime) with halo
    yy, xx = np.mgrid[0:1400, 0:W + 40].astype(np.float32)
    mx, my, mr = 868.0, 800.0, 74.0
    d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    halo = np.exp(-((d - mr) / 120).clip(0) ** 2 * 1.0) * (d > mr)
    ST.sky[:1400] += halo[..., None] * np.array((0.10, 0.06, 0.12), np.float32)
    disc = np.clip(mr - d + 0.5, 0, 1)
    moon = np.array((1.0, 0.90, 0.86), np.float32)
    shade = np.clip((xx - mx + 20) / 120, 0, 1)                                  # cel terminator
    moon = moon * np.array((0.92, 0.84, 0.90), np.float32)
    mcol = moon[None, None] * (1 - 0.18 * (shade > 0.5)[..., None])
    ST.sky[:1400] = ST.sky[:1400] * (1 - disc[..., None]) + mcol * disc[..., None]
    # stars (anime 4-point glints)
    n = 70
    ST.stars = np.stack([rng.uniform(20, W + 20, n), rng.uniform(40, 1150, n), rng.uniform(0.3, 1.0, n), rng.integers(1, 5, n),
                         rng.uniform(0, TAU, n)], -1)
    keep = ~((np.abs(ST.stars[:, 0] - 868) < 110) & (np.abs(ST.stars[:, 1] - 800) < 110))
    ST.stars = ST.stars[keep]
    k = np.arange(-9, 10, dtype=np.float32)
    X, Y = np.meshgrid(k, k)
    cross = np.exp(-(X ** 2) / 0.8) * np.exp(-np.abs(Y) / 2.6) + np.exp(-(Y ** 2) / 0.8) * np.exp(-np.abs(X) / 2.6)
    ST.spr_star = (np.exp(-(X ** 2 + Y ** 2) / 2.0) + 0.6 * cross).astype(np.float32)


def static_layer(y0, y1, draw_base, draw_lit):
    L = Layer(y0, y1, 0, W + 80)
    draw_base(L)
    rgb, al = L.done()
    M = Layer(y0, y1, 0, W + 80)
    draw_lit(M)
    lrgb, lal = M.done()
    return rgb, al, lrgb[..., 0], y0


def build_far(rng):
    def base(L):
        x = np.arange(0, W + 81, 8, dtype=np.float32)
        ridge = 1250 - 70 * np.exp(-((x - 250) / 160) ** 2) - 110 * np.exp(-((x - 820) / 200) ** 2) - 18 * np.sin(x / 37) - 8 * np.sin(x / 13)
        L.poly([(0, 1500)] + list(zip(x.tolist(), ridge.tolist())) + [(W + 80, 1500)], (0.24, 0.10, 0.32))
        x2 = np.arange(0, W + 81, 8, dtype=np.float32)
        r2 = 1310 - 40 * np.exp(-((x2 - 560) / 220) ** 2) - 10 * np.sin(x2 / 29 + 1)
        L.poly([(0, 1500)] + list(zip(x2.tolist(), r2.tolist())) + [(W + 80, 1500)], (0.17, 0.07, 0.24))
        L.poly([(0, 1500), (W + 80, 1500), (W + 80, 1380), (0, 1395)], (0.12, 0.05, 0.17))
        # little castle / town on the right hill
        for (cx, w_, h_) in ((800, 26, 60), (830, 40, 34), (866, 22, 74), (900, 34, 40), (760, 30, 30)):
            gy = 1150
            L.poly([(cx - w_ / 2, gy + 20), (cx + w_ / 2, gy + 20), (cx + w_ / 2, gy - h_), (cx, gy - h_ - 16), (cx - w_ / 2, gy - h_)], (0.20, 0.08, 0.28))
    def lit(M):
        for (wx, wy) in ((796, 1118), (866, 1100), (868, 1128), (902, 1140), (830, 1150), (760, 1158), (200, 1290), (240, 1296), (610, 1286)):
            M.poly([(wx - 3, wy - 4), (wx + 3, wy - 4), (wx + 3, wy + 4), (wx - 3, wy + 4)], (1, 1, 1))
    ST.far = static_layer(1000, 1500, base, lit)


def build_mid(rng):
    def base(L):
        # ground
        L.poly([(0, 1480), (W + 80, 1470), (W + 80, H), (0, H)], (0.13, 0.06, 0.16))
        # forge: stone hearth, fire bowl, hood, chimney
        L.poly([(140, GROUND + 6), (430, GROUND + 6), (420, 1262), (150, 1262)], (0.22, 0.11, 0.22))
        for k in range(6):
            yy = 1290 + k * 44
            L.line([(150, yy), (420, yy)], (0.15, 0.07, 0.16), 2)
            for j in range(4):
                xx = 170 + j * 70 + (35 if k % 2 else 0)
                L.line([(xx, yy), (xx, yy + 44)], (0.15, 0.07, 0.16), 2)
        L.poly([(128, 1262), (442, 1262), (436, 1236), (134, 1236)], (0.26, 0.13, 0.26))
        L.poly([(170, 1238), (400, 1238), (384, 1222), (186, 1222)], (0.08, 0.03, 0.08))                         # coal bed
        L.poly([(150, 1010), (420, 1010), (360, 930), (210, 930)], (0.20, 0.09, 0.22))                           # hood
        L.poly([(140, 1010), (430, 1010), (430, 1026), (140, 1026)], (0.16, 0.07, 0.18))
        L.poly([(250, 930), (320, 930), (318, 760), (252, 760)], (0.18, 0.08, 0.20))                             # chimney
        L.poly([(242, 760), (328, 760), (328, 744), (242, 744)], (0.14, 0.06, 0.16))
        L.line([(160, 1026), (160, 1236)], (0.16, 0.07, 0.18), 7)                                                # hood posts
        L.line([(410, 1026), (410, 1236)], (0.16, 0.07, 0.18), 7)
        # water trough and bellows on the left
        L.poly([(10, GROUND + 10), (130, GROUND + 10), (126, 1470), (14, 1470)], (0.18, 0.08, 0.20))
        L.poly([(-10, 1380), (110, 1350), (140, 1400), (20, 1440)], (0.20, 0.09, 0.22))
        # tool rack right
        L.line([(980, GROUND), (980, 1180)], (0.16, 0.07, 0.18), 8)
        L.line([(940, 1190), (1060, 1190)], (0.16, 0.07, 0.18), 6)
        for k, ln in enumerate((120, 90, 140, 100)):
            x = 954 + k * 28
            L.line([(x, 1192), (x, 1192 + ln)], (0.14, 0.06, 0.16), 3)
            L.poly([(x - 8, 1192 + ln), (x + 8, 1192 + ln), (x + 6, 1192 + ln + 14), (x - 6, 1192 + ln + 14)], (0.14, 0.06, 0.16))
    def lit(M):
        M.poly([(128, 1262), (442, 1262), (436, 1236), (134, 1236)], (1, 1, 1))
        M.poly([(150, 1010), (420, 1010), (412, 999), (158, 999)], (0.8, 0.8, 0.8))
        M.poly([(150, 1026), (420, 1026), (420, 1040), (150, 1040)], (0.55, 0.55, 0.55))
        M.line([(166, 1040), (166, 1236)], (0.6, 0.6, 0.6), 2.5)
        M.line([(404, 1040), (404, 1236)], (0.6, 0.6, 0.6), 2.5)
        M.poly([(420, 1270), (430, 1270), (436, GROUND), (424, GROUND)], (0.55, 0.55, 0.55))
        # pool of fire light on the ground (hard cel ellipse, two bands)
        M.ellipse(400, 1600, 340, 62, (0.16, 0.16, 0.16))
        M.ellipse(380, 1592, 210, 36, (0.30, 0.30, 0.30))
        M.line([(984, GROUND), (984, 1190)], (0.4, 0.4, 0.4), 2)
    ST.mid = static_layer(700, H, base, lit)
    yy, xx = np.mgrid[700:H, 0:W + 80].astype(np.float32)
    ST.fglow = np.exp(-(((xx - 285) / 330) ** 2 + ((yy - 1180) / 260) ** 2)).astype(np.float32)
    ST.fglow2 = np.exp(-(((xx - 285) / 120) ** 2 + ((yy - 1170) / 120) ** 2)).astype(np.float32)


def build_fg(rng):
    def base(L):
        # tall post with chain on the right, barrel + hanging horseshoes on the left, grass tufts
        L.poly([(1004, H), (1060, H), (1052, 1060), (1010, 1060)], INK)
        L.poly([(990, 1060), (1080 + 60, 1040), (1080 + 60, 1072), (990, 1084)], INK)
        for k in range(9):
            cy = 1090 + k * 26
            L.ellipse(1032 if k % 2 else 1030, cy, 6 if k % 2 else 3, 13, INK)
        L.poly([(1022, 1330), (1046, 1330), (1052, 1350), (1016, 1350)], INK)
        L.poly([(-20, H), (170, H), (176, 1770), (160, 1700), (0, 1696), (-20, 1740)], INK)                      # barrel
        L.line([(-10, 1730), (168, 1736)], (0.13, 0.07, 0.17), 4)
        L.line([(-10, 1820), (176, 1824)], (0.13, 0.07, 0.17), 4)
        for x in (40, 90, 140):
            L.line([(x, 1696), (x - 10, 1640)], INK, 4)
        for (x0, n) in ((180, 7), (560, 5), (860, 8)):
            for j in range(n):
                x = x0 + j * 16 + rng.uniform(-5, 5)
                h_ = rng.uniform(40, 110)
                L.poly([(x - 6, H), (x + 6, H), (x + rng.uniform(-30, 30), H - h_)], INK)
        L.poly([(0, H - 40), (W + 80, H - 52), (W + 80, H), (0, H)], INK)
    def lit(M):
        M.line([(1011, H), (1012, 1064)], (0.7, 0.7, 0.7), 2.5)
        M.line([(2, 1700), (160, 1702)], (0.6, 0.6, 0.6), 2.5)
        M.line([(0, H - 40), (W + 80, H - 52)], (0.35, 0.35, 0.35), 2)
    ST.fg = static_layer(1030, H, base, lit)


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
    ST.hook = text_mask("UN ALQUIMISTA DIJO", F_HOOK, 60, 540, 196, track=5)
    lines = [text_mask(s, F_PHR, 92, 540, y) for s, y in (("El oro no nace", 352), ("brillando:", 456), ("lo hace el fuego.", 560))]
    ST.phr = np.maximum(np.maximum(lines[0], lines[1]), lines[2])
    ST.sig = text_mask("— Alquimia Visual", F_SIG, 38, 540, 628)
    allm = np.maximum(np.maximum(ST.hook, ST.phr), ST.sig)
    ST.t_out = np.clip(blur(allm, 2.2) * 3.2, 0, 1)                        # thick dark outline (anime title)
    ST.t_soft = blur(allm, 16) * 0.55
    # hook chrome gradient (80s title): pale yellow -> orange -> magenta, with a horizon line
    y = np.arange(700, dtype=np.float32)
    k = np.clip((y - 150) / 50, 0, 1)
    g = np.stack([np.interp(k, [0, 0.45, 0.55, 1], [1.0, 1.0, 1.0, 0.95]), np.interp(k, [0, 0.45, 0.55, 1], [0.97, 0.78, 0.50, 0.32]),
                  np.interp(k, [0, 0.45, 0.55, 1], [0.80, 0.40, 0.34, 0.62])], -1)
    ST.hook_grad = g[:, None, :].astype(np.float32)
    yy, xx = np.mgrid[0:700, 0:W].astype(np.float32)
    ST.t_diag = (xx + 0.55 * yy).astype(np.float32)


def init():
    rng = np.random.default_rng(808)
    build_sky(rng)
    build_far(rng)
    build_mid(rng)
    build_fg(rng)
    build_text()
    ST.embers = rng.uniform(0, 1, (40, 5))
    ST.flames = rng.uniform(0, 1, (9, 6))
    sp = []
    for k, (t, s) in enumerate(STRIKES):
        r = np.random.default_rng(900 + k)
        n = int(30 + 55 * s)
        ang = r.uniform(math.radians(200), math.radians(340), n)
        spd = r.uniform(260, 820, n) * (1.25 if s > 1 else 1.0)
        life = r.uniform(0.35, 0.95, n) * (1.3 if s > 1 else 1.0)
        sp.append((t, s, np.stack([np.cos(ang) * spd, np.sin(ang) * spd, life, r.uniform(0.6, 1.0, n)], -1)))
    ST.sparks = sp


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


def put_static(img, layer, dx, amb, fcol, I):
    rgb, al, lit, y0 = layer
    off = 40 + dx
    rgb, al, lit = shift_x(rgb, -off)[:, :W], shift_x(al, -off)[:, :W], shift_x(lit, -off)[:, :W]
    col = rgb * amb + lit[..., None] * fcol * I * al[..., None]
    y1 = y0 + al.shape[0]
    img[y0:y1] = img[y0:y1] * (1 - al[..., None]) + col


def draw_flames(L, a, ox, I, fcol):
    base_y = 1230
    for k, (u, v, w_, p1, p2, s) in enumerate(ST.flames):
        x = 190 + 190 * (k + 0.5) / len(ST.flames) + 14 * (u - 0.5) + ox
        n1, n2 = 9 + int(u * 7), 15 + int(v * 9)
        h = (70 + 70 * w_) * I * (0.8 + 0.22 * math.sin(TAU * n1 * a / LOOP + p1 * TAU) + 0.12 * math.sin(TAU * n2 * a / LOOP + p2 * TAU))
        if abs(k - 4) <= 1:
            h *= 1.35
        sway = 12 * math.sin(TAU * (n1 + 2) * a / LOOP + p2 * 7)
        for (sc, col) in ((1.0, fcol * np.array((0.95, 0.55, 0.55))), (0.7, fcol), (0.42, np.array((1.0, 0.95, 0.70)))):
            hw = 26 * sc * (0.8 + 0.4 * s)
            hh = h * sc
            L.poly([(x - hw, base_y), (x - hw * 0.6, base_y - hh * 0.45), (x + sway * sc, base_y - hh), (x + hw * 0.7, base_y - hh * 0.5),
                    (x + hw, base_y)], col)


def bloom(img):
    h4, w4 = H // 4, W // 4
    small = img.reshape(h4, 4, w4, 4, 3).mean(axis=(1, 3))
    lum = small @ np.array((0.3, 0.55, 0.15), np.float32)
    br = small * np.clip((lum - 0.62) / 0.38, 0, 1)[..., None]
    out = np.zeros_like(small)
    for c in range(3):
        out[..., c] = blur(br[..., c], 3.0) * 0.8 + blur(br[..., c], 10.0) * 1.0
    up = np.stack([np.asarray(Image.fromarray(out[..., c]).resize((W, H), Image.BILINEAR)) for c in range(3)], -1)
    return img + up * 0.85


def vhs(img, i, a):
    rng = np.random.default_rng(5000 + (i % (NF - 1)))
    R_, G_, B_ = img[..., 0], img[..., 1], img[..., 2]
    Y = 0.299 * R_ + 0.587 * G_ + 0.114 * B_
    Ic = 0.596 * R_ - 0.274 * G_ - 0.322 * B_
    Qc = 0.211 * R_ - 0.523 * G_ + 0.312 * B_
    Ic = np.roll(hblur(Ic, 5), 3, axis=1)
    Qc = np.roll(hblur(Qc, 5), 3, axis=1)
    # per-line wobble, head-switching noise at the bottom, occasional tracking band in the scene area
    yy = np.arange(H, dtype=np.float32)
    off = 0.9 * np.sin(TAU * (yy / 310 + 3 * a / LOOP)) + 0.5 * np.sin(TAU * (yy / 97 - 5 * a / LOOP))
    hs = yy > H - 14
    off[hs] += rng.uniform(4, 16, hs.sum()) * ((yy[hs] - (H - 14)) / 14)
    band_on = 2.2 <= a < 4.4
    if band_on:
        yb = 700 + (a - 2.2) / 2.2 * 1300
        k = np.exp(-((yy - yb) / 9) ** 2)
        off += k * rng.uniform(2, 7, H)
    off = np.round(off).astype(int)
    cols = (np.arange(W)[None, :] - off[:, None]) % W
    rows = np.arange(H)[:, None]
    Y, Ic, Qc = Y[rows, cols], Ic[rows, cols], Qc[rows, cols]
    # noise: grain + line noise + a few dropouts
    Y = Y + rng.normal(0, 0.022, (H, W)).astype(np.float32) + rng.normal(0, 0.006, (H, 1)).astype(np.float32)
    if band_on:
        Y += (k[:, None] * rng.uniform(0, 0.16, (H, W))).astype(np.float32)
    for _ in range(rng.integers(3, 8)):
        y0 = rng.integers(700, H - 20)
        x0 = rng.integers(0, W - 140)
        ln = rng.integers(20, 140)
        Y[y0, x0:x0 + ln] += rng.uniform(0.25, 0.6)
    Y[H - 14:] += rng.normal(0, 0.05, (14, W)).astype(np.float32)
    out = np.stack([Y + 0.956 * Ic + 0.621 * Qc, Y - 0.272 * Ic - 0.647 * Qc, Y - 1.106 * Ic + 1.703 * Qc], -1)
    # scanlines + vignette
    out *= ST.scan[:, None, None]
    out *= ST.vig[..., None]
    return out


def render_frame(i):
    a = a_of(i)
    cam = math.sin(TAU * a / LOOP)
    fl = flash(a)
    I = fire_level(a)
    fcol = fire_col(a)
    if T_GOLD <= a < T_GOLD + 1.4:
        fcol = lerp(fcol, np.array((1.0, 0.88, 0.50), np.float32), math.exp(-(a - T_GOLD) / 0.5))
    amb = np.array((1.0, 1.0, 1.0), np.float32) * (0.92 + 0.10 * fl)
    # ---- sky
    off = 20 + 2.0 * cam
    img = shift_x(ST.sky, -off)[:, :W].copy()
    for x, y, b, per, ph in ST.stars:
        tw = 0.55 + 0.45 * math.sin(TAU * per * a / LOOP + ph)
        splat(img, x - off, y, ST.spr_star, (1.0, 0.92, 1.0), 0.5 * b * tw)
    # ---- far hills with village windows
    put_static(img, ST.far, 5.0 * cam, amb * 0.95, np.array((1.0, 0.70, 0.36), np.float32), 0.85 + 0.15 * math.sin(TAU * 2 * a / LOOP))
    # ---- smoke from the chimney
    Ls = Layer(380, 800)
    for k in range(9):
        u = (2 * a / LOOP + k / 9) % 1.0
        x = 285 + 10.0 * cam + 360 * u + 14 * math.sin(TAU * (u * 1.5 + k * 0.3))
        y = 748 - 70 * u - 20 * u * u
        r = 16 + 34 * u
        col = lerp(np.array((0.42, 0.28, 0.48)), np.array((0.30, 0.18, 0.40)), u)
        Ls.ellipse(x, y, r, r * 0.8, col, av=int(190 * (1 - u) ** 2))
        Ls.ellipse(x - r * 0.25, y - r * 0.25, r * 0.55, r * 0.4, col * 1.25, av=int(190 * (1 - u) ** 2))
    rgb, al = Ls.done()
    over(img, rgb * 1.0, al, 380)
    # ---- mid: ground, forge, glow, flames
    ox_m = 10.0 * cam
    put_static(img, ST.mid, ox_m, amb, fcol, I)
    sh = int(round(40 + ox_m))
    g1 = ST.fglow[:, sh:sh + W] if sh >= 0 else ST.fglow[:, :W]
    img[700:] += (g1[..., None] * 0.32 + ST.fglow2[:, sh:sh + W][..., None] * 0.35) * fcol * I
    Lf = Layer(1000, 1260)
    draw_flames(Lf, a, ox_m, I, fcol)
    rgb, al = Lf.done()
    over(img, rgb, al, 1000)
    # embers rising from the forge
    for k, (u, v, w_, p, s) in enumerate(ST.embers):
        n = 1 + int(w_ * 2.99)
        ph = (n * a / LOOP + p) % 1.0
        x = 200 + 180 * u + 40 * math.sin(TAU * (ph * 1.3 + v)) + ox_m + 60 * ph
        y = 1200 - 520 * ph
        splat(img, x, y, ST.spr_star[6:13, 6:13], fcol * 1.2, 0.9 * (1 - ph) * (0.4 + 0.6 * s) * I)
    # ---- smith + anvil (silhouette), rim light from the forge, ingot
    ox_s = 16.0 * cam
    L = Layer(900, H)
    info, head, hv, nv = draw_smith(L, a, ox_s)
    rgb, al = L.done()
    m = al
    rimL = np.clip(m - np.roll(m, 6, axis=1), 0, 1)
    rimT = np.clip(m - np.roll(m, 4, axis=0), 0, 1)
    xs = np.arange(W, dtype=np.float32)[None, :]
    near = np.clip(1.25 - (xs - 300 - ox_m) / 700, 0.25, 1.0)
    rim = np.clip(rimL * near + 0.55 * rimT * near, 0, 1)
    rim = np.clip(rim - 0.0, 0, 1)
    col = rgb * (1 + 0.2 * fl) + rim[..., None] * fcol * min(1.5, 0.75 * I + 0.25 + 0.3 * fl) * 1.15
    img[900:] = img[900:] * (1 - m[..., None]) + col
    if info[2] > 0.01:
        Li = Layer(900, H)
        draw_ingot(Li, info, a)
        rgb, al = Li.done()
        over(img, rgb, al, 900, 0, info[2])
        ip = info[0]
        if info[3] == "gold":
            d = a - T_GOLD
            gamp = 0.55 + 1.6 * math.exp(-d / 0.3)
            splat(img, ip[0], ip[1], ST.spr_star, (1.0, 0.95, 0.7), gamp * info[2])
            # sweeping glint on the gold bar
            gx = ip[0] - 40 + 80 * ((a - T_GOLD) / 1.1 % 1.0)
            splat(img, gx, ip[1] - 8, ST.spr_star, (1, 1, 1), 1.1 * info[2])
        else:
            h = info[4]
            splat(img, ip[0], ip[1], ST.spr_star, (1.0, 0.45, 0.15), 0.25 * h * info[2])
    # ---- sparks of the blows (streaks)
    La = Image.new("L", (W * 2, H * 2), 0)
    da = ImageDraw.Draw(La)
    anyspark = False
    for t, s, P in ST.sparks:
        d = cdist(a, t)
        if not (0 <= d < 1.4):
            continue
        anyspark = True
        x0, y0 = 478 + ox_s, 1318
        for vx, vy, life, br in P:
            if d > life:
                continue
            g = 1500.0
            x = x0 + vx * d
            y = y0 + vy * d + 0.5 * g * d * d
            px = x - vx * 0.03
            py = y - (vy + g * d) * 0.03
            fade = (1 - d / life) ** 0.8
            da.line([(px * 2, py * 2), (x * 2, y * 2)], fill=int(255 * fade * br), width=3 if s > 1 else 2)
    if anyspark:
        sm_ = (np.asarray(La, np.float32) / 255).reshape(H, 2, W, 2).mean(axis=(1, 3))
        spcol = np.array((1.0, 0.62, 0.22), np.float32)
        img += sm_[..., None] * spcol * 1.6
        if 0 <= a - T_GOLD < 1.6:
            img += sm_[..., None] * np.array((0.2, 0.35, 0.2), np.float32) * math.exp(-(a - T_GOLD) / 0.6)
    # flash of the blow on the whole scene (back light)
    if fl > 0.01:
        cx, cy = 478 + ox_s, 1318
        splat(img, cx, cy, ST.spr_big, fcol, 0.22 * fl)
    # ---- foreground
    put_static(img, ST.fg, 30.0 * cam, amb, fcol, I * 0.9)
    # ---- bloom (backlit glow)
    img = bloom(img)
    # ---- text (lit by the fire; chrome hook)
    reg = img[:700]
    reg *= (1 - ST.t_soft[..., None] * 0.6)
    reg[:] = reg * (1 - ST.t_out[..., None]) + np.array((0.08, 0.03, 0.12), np.float32) * ST.t_out[..., None]
    lightc = lerp(CREAM, CREAM * 0.6 + fcol * 0.42, 0.35 + 0.25 * min(1.0, fl))
    reg[:] = reg * (1 - ST.phr[..., None]) + lightc * ST.phr[..., None]
    reg[:] = reg * (1 - ST.sig[..., None]) + (CREAM * 0.85 + fcol * 0.12) * ST.sig[..., None]
    reg[:] = reg * (1 - ST.hook[..., None]) + ST.hook_grad * (0.9 + 0.12 * fl) * ST.hook[..., None]
    # glint across the phrase at the golden blow
    d = a - T_GOLD
    if 0 <= d < 1.0:
        pos = -200 + 1700 * (d / 0.9)
        band = np.exp(-((ST.t_diag - pos) / 40) ** 2) * (1 - sm((d - 0.6) / 0.4))
        gm = np.maximum(ST.phr, ST.hook) * band
        reg += gm[..., None] * np.array((1.0, 0.85, 0.45), np.float32) * 0.9
    img = vhs(np.clip(img, 0, 1.2), i, a)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def events():
    ev = [(t, "strike", s) for t, s in STRIKES]
    ev += [(T_LIFT0, "tongs", 0.6), (T_TOF, "fire", 1.0), (T_BACK, "set", 0.7), (T_GOLD, "glint", 1.0)]
    return ev


def worker(i):
    return i, render_frame(i).tobytes()


def init_all():
    init()
    yy = np.arange(H, dtype=np.float32)
    ST.scan = (1 - 0.07 * (0.5 + 0.5 * np.cos(TAU * yy / 4))).astype(np.float32)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    ST.vig = (1 - 0.28 * (((X - 540) / 620) ** 2 + ((Y - 960) / 1150) ** 2) ** 1.6).clip(0.5, 1).astype(np.float32)
    k = np.arange(-120, 121, dtype=np.float32)
    ST.spr_big = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * 50.0 ** 2)).astype(np.float32)


def main():
    if sys.argv[1] == "--events":
        for e in sorted(events()):
            print(f"{e[0]:.4f} {e[1]} {e[2]:.2f}")
        return
    init_all()
    if sys.argv[1] == "--still":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for i in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(i)).save(os.path.join(HERE, "stills", f"still_{i:03d}.png"))
        return
    out, frames_dir = sys.argv[1], sys.argv[2]
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-qp", "26", "-pix_fmt", "yuv420p",
           "-force_key_frames", "expr:eq(n,0)+eq(n,359)",
           "-x264-params", "ipratio=1.0:pbratio=1.15:mbtree=0", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool:
        for i, buf in pool.imap(worker, range(NF), chunksize=2):
            p.stdin.write(buf)
            if i in (0, 22, 180, 200, 230, 280, 310, 358, 359):
                Image.frombytes("RGB", (W, H), buf).save(os.path.join(frames_dir, f"f{i:03d}.png"))
            if i % 60 == 0:
                print("frame", i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
