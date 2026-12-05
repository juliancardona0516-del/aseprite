// Pixel Quest · Rumbo al desierto — pixel art drawn in code: the three mounts (stone golem, three-horned
// winged goat, turquoise kappa hippo), the party loaded from the canon sprites, and atlas billboards.
// All mounts face right (+x), like the canon sprites.
import * as THREE from 'three';
import { PX, ramp, hex, h2, fbm, mulberry, texOf, billboard } from './lib/px.js';

export const SPX = 1 / 30;   // sprite pixel → metres

// —— Atlas: n same-size frames side by side → one texture; frame(i) moves the offset ——
export function atlas(frames, ems) {
  const w = Math.max(...frames.map(f => f.width)), h = Math.max(...frames.map(f => f.height)), n = frames.length;
  const join = list => { const c = document.createElement('canvas'); c.width = w * n; c.height = h; const g = c.getContext('2d'); list.forEach((f, i) => g.drawImage(f, i * w + ((w - f.width) >> 1), h - f.height)); return c; };
  return { c: join(frames), e: ems ? join(ems) : null, n, w, h };
}
// Billboard from an atlas; o.ay = anchor height (0 = bottom edge); returns the mesh with userData.frame(i)
export function atlasBoard(A, o = {}) {
  const t = texOf(A.c); t.repeat.set(1 / A.n, 1);
  const e = A.e ? texOf(A.e) : null; if (e) e.repeat.set(1 / A.n, 1);
  const m = billboard(t, A.w * SPX, A.h * SPX, { ...o, em: e });
  m.userData.frame = i => { t.offset.x = (i % A.n) / A.n; if (e) e.offset.x = t.offset.x; };
  m.userData.px = (x, y) => new THREE.Vector3((x - A.w / 2) * SPX, (A.h - y) * SPX - (o.ay ?? 0) * A.h * SPX, 0);   // sprite pixel → local metres
  return m;
}

// —— Shared shading ——
const STONE = ramp(['#121219', '#1f2029', '#30323c', '#444650', '#5a5d65', '#74767c', '#929293'], .3);
const MOSS = ramp(['#0b170e', '#152a17', '#21421f', '#31602c', '#467e38', '#629c46'], .3);
const RUNE = ramp(['#1a6a7c', '#3cc2d6', '#9cf4ff', '#eaffff'], .3);
// Lit blob: shades by its own normal (light from the upper left) + noise + a dark rim → reads as a separate rock
function rockBlob(P, cx, cy, rx, ry, o = {}) {
  const R = o.ramp ?? STONE, s = o.seed ?? 1, k = o.k ?? 0;
  if (o.ring) P.ellipse(cx, cy, rx + 1.6, ry + 1.6, '#0b0a11');
  P.ellipse(cx, cy, rx, ry, (x, y, dx, dy) => {
    const d = Math.hypot(dx, dy); let v = .5 + (-dx * .45 - dy * .7) * .32 + (fbm(x * .18, y * .18, s) - .5) * .35 + k;
    if (d > .86) v -= .22; if (Math.abs(fbm(x * .09, y * .09, s + 4) - .5) < .018) v -= .3; if (h2(x, y, s) > .96) v += .15;
    return R(v, x, y);
  });
}

// ══════════════ GOLEM (150 × 128, 4-frame heavy walk) ══════════════
export const GOLEM = { W: 150, H: 128, top: null, lantern: [22, 10], eye: [131, 64], orbAt: null };
export function golemAtlas() {
  const { W, H } = GOLEM, frames = [], ems = [];
  const nearLegX = [98, 76, 54, 76], farLegX = [54, 76, 98, 76], nearLift = [0, 0, 0, 7], farLift = [0, 7, 0, 0], bob = [1, -1, 1, -1], swing = [7, 0, -7, 0];
  for (let f = 0; f < 4; f++) {
    const P = new PX(W, H), E = new PX(W, H), b = bob[f];
    const leg = (x, lift, k) => { rockBlob(P, x, 104 - lift / 2 + b * .3, 12, 15, { seed: 3, k }); P.rect(x - 14, 118 - lift, 28, 6, STONE(.25 + k, x, 0)); P.rect(x - 13, 118 - lift, 26, 1, STONE(.55 + k, x, 1)); };
    const arm = (sx, sy, sw, k, rune) => {
      rockBlob(P, sx, sy + b, 14, 13, { seed: 7, k, ring: 1 }); rockBlob(P, sx + sw * .5 + 4, sy + 28 + b, 11, 14, { seed: 8, k, ring: 1 }); rockBlob(P, sx + sw + 8, sy + 52 + b, 14, 12, { seed: 9, k: k + .06, ring: 1 });
      if (rune) for (let j = 0; j < 14; j++) { const x = sx + sw * .5 + 4 + (j % 5 === 0 ? 1 : 0), y = sy + 20 + j + b; const c = RUNE(.55 + (j % 4 === 0 ? .3 : 0), x, y); P.set(x, y, c); E.set(x, y, c); }
    };
    arm(96, 58, -swing[f], -.2, false);                 // far arm (darker, behind)
    leg(farLegX[f], farLift[f], -.18);
    // Torso: three boulders
    rockBlob(P, 40, 74 + b, 32, 28, { seed: 11 }); rockBlob(P, 70, 68 + b, 50, 34, { seed: 12 }); rockBlob(P, 98, 56 + b, 30, 24, { seed: 13, k: .04 });
    rockBlob(P, nearLegX[f], 100 - nearLift[f] / 2 + b * .3, 13.5, 13, { seed: 3, ring: 1 }); leg(nearLegX[f], nearLift[f], .04);
    // Head (hunched forward) + brow + jaw
    rockBlob(P, 133, 64 + b, 17, 15, { seed: 21, k: .08, ring: 1 }); rockBlob(P, 135, 77 + b, 12, 5, { seed: 22, k: -.08, ring: 1 });
    P.ellipse(135, 55 + b, 16, 4.5, (x, y, dx, dy) => STONE(.72 - dy * .3, x, y));
    P.rect(130, 59 + b, 12, 5, '#07060c');
    for (let x = 131; x <= 141; x++) for (let y = 60; y <= 62; y++) { const c = RUNE(x > 137 ? .99 : x > 133 ? .85 : .6, x, y); P.set(x, y + b, c); E.set(x, y + b, c); }
    for (let x = 131; x <= 140; x += 3) { P.set(x, 78 + b, '#07060c'); P.set(x + 1, 79 + b, '#07060c'); }
    // Runes on the torso (glyphs: ring + strokes)
    for (let a = 0; a < 40; a++) { const th = a / 40 * Math.PI * 2, x = Math.round(68 + Math.cos(th) * 7), y = Math.round(70 + b + Math.sin(th) * 6); if (a % 10 < 8) { const c = RUNE(.7, x, y); P.set(x, y, c); E.set(x, y, c); } }
    [[68, 66, 68, 74], [64, 70, 72, 70], [44, 62, 44, 80], [44, 66, 48, 70], [92, 54, 92, 66], [92, 60, 96, 56]].forEach(([x0, y0, x1, y1]) => { for (let i = 0; i <= 18; i++) { const x = Math.round(x0 + (x1 - x0) * i / 18), y = Math.round(y0 + (y1 - y0) * i / 18) + b; const c = RUNE(.6, x, y); P.set(x, y, c); E.set(x, y, c); } });
    arm(104, 60, swing[f], 0, true);                     // near arm (in front)
    // Moss on top: a band below the top edge, drips, grass blades sticking up
    const top = new Int16Array(W).fill(-1);
    for (let x = 0; x < W; x++) for (let y = 0; y < 100; y++) if (P.get(x, y)) { top[x] = y; break; }
    for (let x = 0; x < W; x++) {
      if (top[x] < 0 || x > 140) continue; const t0 = top[x], depth = 4 + Math.round(fbm(x * .2, 0, 5) * 6) + (h2(x, 0, 2) > .8 ? 3 : 0);
      for (let y = t0; y < t0 + depth; y++) if (P.get(x, y)) P.set(x, y, MOSS(.75 - (y - t0) / depth * .5 + (h2(x, y, 3) - .5) * .25, x, y));
      if (h2(x, 1, 7) > .55) { const hh = 1 + Math.floor(h2(x, 2, 7) * 4); for (let j = 1; j <= hh; j++) P.set(x, t0 - j, MOSS(.55 + j * .1, x, j)); }
      if (h2(x, 3, 9) > .965) { P.set(x, t0 - 3, '#f2e6ff'); P.set(x, t0 - 2, MOSS(.5, x, 0)); }
    }
    // Lantern post on the back (warm practical)
    const lx = GOLEM.lantern[0], ly = GOLEM.lantern[1] + b;
    for (let y = ly; y < top[lx] + 4; y++) { P.set(lx, y, '#3a2416'); P.set(lx + 1, y, '#5a3a22'); }
    P.rect(lx - 2, ly, 7, 1, '#6a4a2a');
    const LA = ramp(['#ff8a1c', '#ffc14a', '#ffe79a', '#fffbe6'], .3);
    for (let j = 1; j <= 6; j++) for (let i = 0; i < 5; i++) { const x = lx + 2 + i - 2, y = ly + 1 + j; const edge = i === 0 || i === 4 || j === 1 || j === 6; const c = edge ? hex('#7a5a24') : LA(.9 - Math.abs(i - 2) * .2, x, y); P.set(x, y, c); if (!edge) E.set(x, y, c); }
    // Glowing mushroom cluster on the rump
    [[18, 0], [24, 1]].forEach(([mx, k]) => { const ty = top[mx]; for (let i = -2; i <= 2; i++) { const c = RUNE(.65 - Math.abs(i) * .1, mx + i, ty - 2); P.set(mx + i, ty - 3 - k, c); E.set(mx + i, ty - 3 - k, c); } P.set(mx, ty - 2 - k, '#cfc8d6'); P.set(mx, ty - 1, '#cfc8d6'); });
    if (f === 0) GOLEM.top = top;
    P.outline(.35, [8, 6, 14]);
    frames.push(P.done()); ems.push(E.done());
  }
  return atlas(frames, ems);
}

// ══════════════ WINGED GOAT, 3 horns (84 × 64, 4-frame flap) — body atlas + separate near-wing atlas ══════════════
export const GOAT = { W: 84, H: 64, back: 27, riderX: 25 };
const FUR = ramp(['#5e4c40', '#94806e', '#c8b6a0', '#e8dccb', '#fbf5ea'], .3);
const GOLD = ramp(['#4a2e0c', '#8a5a1a', '#c8902e', '#f0c45a', '#fff0a8'], .3);
const PEARL = ramp(['#8a7a5a', '#c8b88a', '#efe4bc', '#fffbea'], .3);
const FEATH = ramp(['#4e4278', '#7e70b0', '#b0a4da', '#e2dcf6', '#ffffff'], .3);
function wing(P, rx, ry, angDeg, k, seed) {
  const a = angDeg * Math.PI / 180, d = [-Math.cos(a), -Math.sin(a)], n = [d[1], -d[0]], L = 34;
  for (let y = 0; y < P.h; y++) for (let x = 0; x < P.w; x++) {
    const px = x + .5 - rx, py = y + .5 - ry, al = px * d[0] + py * d[1], ac = px * n[0] + py * n[1];
    if (al < 0 || al > L) continue; const u = al / L, bow = Math.sin(u * Math.PI) * 3.2, ch = 14 * Math.pow(Math.max(0, 1 - Math.pow(u, 2.4)), .6) * (1 - u * .25) + 1;
    const a2 = ac + bow; if (a2 < 0 || a2 > ch) continue;
    const fr = (al / 3.4) % 1; if (a2 > ch * .74 && fr < .3 && u > .3) continue;        // gaps between primaries → scalloped edge
    let v = .9 - a2 / ch * .55 + (h2(x, y, seed) - .5) * .15 + k; if (a2 < 1.2) v = .99 + k; if (a2 > ch * .5 && fr > .86) v -= .22; if (a2 < ch * .5 && ((al * .7 + a2 * 1.3) | 0) % 3 === 0) v -= .1;
    P.set(x, y, FEATH(v, x, y));
  }
}
export function goatAtlas() {
  const { W, H } = GOAT, body = [], near = [], ANG = [56, 16, -34, 16], b0 = [0, 1, 2, 1];
  for (let f = 0; f < 4; f++) {
    const P = new PX(W, H), N = new PX(W, H), b = b0[f];
    wing(P, 50, 27 + b, ANG[f] + 12, -.22, 5);                                             // far wing (darker)
    const leg = (pts, k) => { for (let i = 0; i < pts.length - 1; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; for (let s = 0; s <= 8; s++) { const x = x0 + (x1 - x0) * s / 8, y = y0 + (y1 - y0) * s / 8 + b; P.rect(Math.round(x) - 1, Math.round(y), 3, 1, FUR(.5 + k - s * .02, x | 0, y | 0)); } } const [hx, hy] = pts[pts.length - 1]; P.rect(hx - 1, hy + b, 3, 2, '#2a201a'); };
    const p = f % 2 ? 1 : 0;
    leg([[50, 40], [58, 45 - p], [57, 50 - p]], -.25); leg([[26, 41], [16, 46 + p], [10, 48 + p]], -.25);      // far legs
    // Body, chest, rump, belly shading
    P.ellipse(38, 35 + b, 20, 10, (x, y, dx, dy) => FUR(.62 - dy * .35 - dx * .08 + (h2(x >> 1, y, 3) - .5) * .2, x, y));
    P.ellipse(53, 32 + b, 9, 10, (x, y, dx, dy) => FUR(.7 - dy * .3 + (h2(x, y >> 1, 4) - .5) * .2, x, y));
    P.ellipse(21, 34 + b, 9, 9, (x, y, dx, dy) => FUR(.58 - dy * .3 - dx * .1, x, y));
    for (let x = 20; x < 56; x += 3) for (let y = 30; y < 44; y += 4) if (h2(x, y, 6) > .5) P.set(x + (y % 2), y + b, FUR(.35, x, y));   // fur curls
    for (let i = 0; i < 4; i++) { P.set(14 - i * .5, 27 - i + b, FUR(.9, 0, i)); P.set(15 - i * .5, 27 - i + b, FUR(.7, 0, i)); }               // tail tuft
    leg([[52, 42], [59, 47 + p], [58, 52 + p]], 0); leg([[24, 42], [14, 47 - p], [7, 49 - p]], 0);           // near legs
    // Neck + head + snout
    P.poly([[49, 30 + b], [56, 24 + b], [62, 15 + b], [57, 12 + b], [50, 22 + b], [46, 28 + b]], (x, y) => FUR(.72 + (h2(x, y, 8) - .5) * .15, x, y));
    P.ellipse(62, 15 + b, 7, 5.5, (x, y, dx, dy) => FUR(.78 - dy * .3 - dx * .1, x, y));
    P.ellipse(68, 18 + b, 4.2, 3.6, (x, y, dx, dy) => FUR(.72 - dy * .35, x, y));
    P.set(71, 17 + b, '#3a2a2a'); P.rect(66, 20 + b, 4, 1, '#8a6a5a');
    P.rect(63, 12 + b, 2, 2, '#1a1014'); P.set(64, 12 + b, '#ffffff');                       // eye + glint
    for (let j = 0; j < 5; j++) P.rect(63 + (j >> 1), 21 + j + b, 3 - (j >> 1), 1, FUR(.45, 0, j));   // beard
    P.poly([[57, 12 + b], [52, 15 + b], [53, 17 + b], [58, 14 + b]], '#d8c0b0'); P.set(54, 15 + b, '#c08a8a');   // ear
    // Horns: two curled ram horns (far one darker) + one straight horn on the forehead
    const curl = (cx, cy, k) => { for (let s = 0; s <= 60; s++) { const u = s / 60, th = (-45 + u * 330) * Math.PI / 180, r = 4.8 - u * 2.6, x = cx + Math.cos(th) * r, y = cy - Math.sin(th) * r, wdt = 2.4 - u * 1.3; for (let i = -wdt / 2; i <= wdt / 2; i += .5) { const X = x + Math.cos(th) * i, Y = y - Math.sin(th) * i; P.set(X, Y + b, GOLD(.75 - i * .2 + k - ((s >> 2) % 2) * .15, X | 0, Y | 0)); } } };
    curl(58, 9, -.3); curl(56, 10, 0);
    for (let s = 0; s <= 12; s++) { const x = 64 + s * .62, y = 9 - s * .78, wdt = s < 8 ? 2 : 1; for (let i = 0; i < wdt; i++) P.set(x + i, y + b, PEARL(.55 + s * .03 + i * .2 - (s % 3 === 0 ? .2 : 0), x | 0, y | 0)); }
    P.set(72, -1 + 0 + b, PEARL(.99, 0, 0));
    P.outline(.4, [14, 10, 24]);
    wing(N, 53, 28 + b, ANG[f], 0, 9); N.outline(.45, [20, 14, 40]);
    body.push(P.done()); near.push(N.done());
  }
  return { body: atlas(body), wing: atlas(near) };
}

// ══════════════ TURQUOISE KAPPA HIPPO (220 × 100, 4-frame swim); water line at y = WL ══════════════
export const HIPPO = { W: 220, H: 100, WL: 74, dish: [160, 30], top: null };
const TQ = ramp(['#072a33', '#0d4a55', '#147480', '#1fa0a8', '#3ccbc6', '#7cebde', '#c8fff2'], .3);
const SHELL = ramp(['#1e200e', '#3a3c16', '#5c5a22', '#827c32', '#a8a24c', '#cdc878'], .3);
const HAIR = ramp(['#123410', '#215c18', '#368a26', '#5cb83a', '#9ae25e'], .3);
const DISH = ramp(['#7a6a4c', '#b8a67a', '#e6dab2', '#fffaf0'], .3);
const WAT = ramp(['#2a78a8', '#5ab6e2', '#a6e6ff', '#f0ffff'], .3);
export function hippoAtlas() {
  const { W, H } = HIPPO, frames = [], ems = [], hb = [0, -1, 0, 1], bb = [0, 1, 0, -1];
  for (let f = 0; f < 4; f++) {
    const P = new PX(W, H), E = new PX(W, H), b = bb[f], h = hb[f];
    const sh = (x, y, dx, dy, k = 0) => TQ(.55 - dy * .4 - dx * .12 + (fbm(x * .12, y * .12, 4) - .5) * .18 + k + (h2(x, y, 3) > .97 ? .12 : 0), x, y);
    P.ellipse(96, 72 + b, 80, 32, (x, y, dx, dy) => sh(x, y, dx, dy));                    // body
    P.ellipse(150, 66 + b, 34, 26, (x, y, dx, dy) => sh(x, y, dx, dy, .03));               // shoulders/neck
    // Head: skull + broad muzzle + nostril bumps + eye bump + ear
    P.ellipse(170, 58 + h, 25, 20, (x, y, dx, dy) => sh(x, y, dx, dy, .06));
    P.ellipse(196, 66 + h, 20, 15, (x, y, dx, dy) => sh(x, y, dx, dy, .1));
    [[200, 53], [209, 56]].forEach(([x, y]) => { P.ellipse(x, y + h, 3.5, 2.5, (X, Y, dx, dy) => sh(X, Y, dx, dy, .14)); P.rect(x, y - 1 + h, 2, 1, '#0a3036'); });
    P.ellipse(164, 44 + h, 7, 6, (x, y, dx, dy) => sh(x, y, dx, dy, .1)); P.rect(165, 43 + h, 3, 3, '#0a1416'); P.set(166, 43 + h, '#ffffff'); P.rect(163, 42 + h, 6, 1, TQ(.3, 0, 0));
    const ex = f === 1 ? -1 : 0; P.ellipse(150 + ex, 40 + h, 4, 5, (x, y, dx, dy) => sh(x, y, dx, dy, .05)); P.rect(150 + ex, 39 + h, 1, 3, '#b86a7a');
    for (let x = 180; x < 213; x++) { const u = (x - 180) / 33, y = Math.round(68 + h + Math.sin(u * Math.PI) * 2.5 - (u < .15 ? (.15 - u) * 16 : 0)); P.set(x, y, '#062026'); if (x % 7 === 3 && u > .2 && u < .9) P.set(x, y - 1, '#f4fff8'); }   // smile + teeth
    P.ellipse(204, 63 + h, 5, 3, '#e88aa0');                                               // rosy cheek
    // Kappa hat: green hair fringe + ceramic dish with water (dish water is emissive)
    const [dx0, dy0] = HIPPO.dish;
    for (let x = dx0 - 17; x <= dx0 + 17; x++) { const u = (x - dx0) / 17, base = dy0 + 3 + Math.round((1 - u * u) * -1.5) + h; const len = 3 + Math.round(h2(x, 5, 3) * 4) + (Math.abs(u) > .7 ? 3 : 0); for (let j = 0; j < len; j++) P.set(x, base + j, HAIR(.8 - j / len * .55 + (x % 3 === 0 ? -.15 : 0), x, j)); }
    P.ellipse(dx0, dy0 + h, 13, 3.8, (x, y, dx, dy) => DISH(.75 - dy * .4, x, y));
    P.ellipse(dx0, dy0 - 1 + h, 10, 2.4, (x, y, dx, dy) => { const c = WAT(.45 - dy * .3 + ((x + f * 3) % 7 === 0 ? .45 : 0), x, y); E.set(x, y, c.map(v => v * .6 | 0)); return c; });
    P.rect(dx0 - 13, dy0 + 1 + h, 27, 1, DISH(.3, 0, 0));
    // Turtle-shell saddle on the back (hex plates)
    P.ellipse(92, 46 + b, 46, 13, (x, y, dx, dy) => {
      const gy = (y - b - 33) / 8, row = Math.floor(gy), gx = (x - 46) / 13 + (row % 2) * .5, col = Math.floor(gx), fx = gx - col - .5, fy = gy - row - .5, pd = Math.max(Math.abs(fx) * 1.15, Math.abs(fy) + Math.abs(fx) * .35);
      let v = .7 - dy * .35 - dx * .12 - pd * .45 + (h2(col, row, 5) - .5) * .15; if (pd > .47) v = .12; if (dy > .7) v = .45 + (x % 5 === 0 ? -.25 : 0);
      return SHELL(v, x, y);
    });
    // Wet highlights at the waterline
    for (let x = 18; x < 216; x++) if (P.get(x, HIPPO.WL - 1) && h2(x, f, 2) > .55) P.set(x, HIPPO.WL - 1, TQ(.95, x, 0));
    if (f === 0) { HIPPO.top = new Int16Array(W).fill(-1); for (let x = 0; x < W; x++) for (let y = 0; y < H; y++) if (P.get(x, y)) { HIPPO.top[x] = y; break; } }
    P.outline(.35, [4, 14, 20]);
    frames.push(P.done()); ems.push(E.done());
  }
  return atlas(frames, ems);
}

// —— The party: canon sprites from experiments/characters/png ——
export const CAST = [
  ['heroe', '01-heroe-pelo-rojo', 'de-pie', 'camina-'], ['mago', '02-mago', 'de-pie', 'camina-'], ['arquero', '03-arquero-rubio', 'de-pie', 'camina-'],
  ['caballero', '04-caballero', 'de-pie', 'camina-'], ['lyra', '05-aventurera-pelo-rosa', 'de-pie', 'camina-'], ['ronin', '06-ronin', 'perfil-de-pie', 'perfil-corre-'],
];
const img = src => new Promise((ok, ko) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ko(new Error('no se pudo cargar ' + src)); i.src = src; });
const toCanvas = (im, rows) => { const c = document.createElement('canvas'); c.width = im.width; c.height = Math.min(im.height, rows ?? im.height); c.getContext('2d').drawImage(im, 0, 0); return c; };
export async function loadCast(base = '../characters/png/') {
  const out = {};
  for (const [id, dir, stand, walk] of CAST) {
    const s = await img(`${base}${dir}/${stand}.png`), w = await Promise.all([1, 2, 3, 4].map(i => img(`${base}${dir}/${walk}${i}.png`)));
    out[id] = { stand: s, walk: w };
  }
  return out;
}
// Rider: the standing sprite cropped below the waist (keep = rows kept), anchored at the crop line
export function rider(im, keep) {
  const c = toCanvas(im, keep);
  const m = billboard(texOf(c), c.width * SPX, c.height * SPX, { ay: 0 });
  m.userData.h = c.height; return m;
}
export function walker(ch) {
  const A = atlas(ch.walk.map(im => toCanvas(im)));
  return atlasBoard(A, { ay: 0 });
}
