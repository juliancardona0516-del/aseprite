// rpg.js — 16-bit RPG engine for vertical Shorts: an indexed 180×320 framebuffer (×6 = 1080×1920), lookup-table palettes,
// Bayer dither, mosaic, a variable-width pixel font with Spanish accents, and RPG windows (dialog, battle log, menus, bars).
// Adapted from the Lemo-Opuscar "16-bit Pixel RPG" demo engine (px.js, font.js, ui.js), MIT License,
// see LICENSE-lemo-opuscar-engine and CREDITS.
// Changes: classic script (opens from file://), portrait 180×320 frame, Pixel Quest palette slots, luminance-mapped
// collapse tables, Spanish glyphs (á é í ó ú ñ ¡ ¿ Á É Í Ó Ú Ñ Ō), vertical layouts for every window.
'use strict';
const W = 180, H = 320, SCALE = 6, T = 255;

// —— Palette: ENDESGA-32 (0–31) + protected slots (32+) that no palette effect touches ——
const HEX = [
  '#be4a2f', '#d77643', '#ead4aa', '#e4a672', '#b86f50', '#733e39', '#3e2731', '#a22633',
  '#e43b44', '#f77622', '#feae34', '#fee761', '#63c74d', '#3e8948', '#265c42', '#193c3e',
  '#124e89', '#0099db', '#2ce8f5', '#ffffff', '#c0cbdc', '#8b9bb4', '#5a6988', '#3a4466',
  '#262b44', '#181425', '#ff0044', '#68386c', '#b55088', '#f6757a', '#e8b796', '#c28569',
  // 32–35 the rōnin's pendant (deep, blue, cyan, spark)   36–38 the Red Moon (dark, red, light)
  '#124e89', '#0099db', '#2ce8f5', '#ffffff', '#a22633', '#e43b44', '#f6757a',
  // 39–44 Pixel Quest extras (not protected): the mage's violet, Lyra's pink
  '#4a2380', '#8a4fd0', '#b98ae8', '#c9508a', '#ff8fc0', '#ffc2dc',
];
const C = {
  rust: 0, clay: 1, sand: 2, tan: 3, brown: 4, dbrown: 5, umber: 6, crimson: 7, red: 8, orange: 9, amber: 10, yellow: 11,
  lime: 12, green: 13, dgreen: 14, teal: 15, navy: 16, blue: 17, cyan: 18, white: 19, silver: 20, steel: 21, slate: 22,
  dslate: 23, night: 24, ink: 25, hot: 26, plum: 27, rose: 28, pink: 29, skin: 30, skinS: 31,
  pd: 32, pb: 33, pc: 34, pw: 35, md: 36, mr: 37, ml: 38,
  vd: 39, vm: 40, vl: 41, kd: 42, km: 43, kl: 44,
};
const NPAL = HEX.length;
const PROTECT = new Set([32, 33, 34, 35, 36, 37, 38]);
const rgbOf = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const RGB = HEX.map(rgbOf);
const lum = ([r, g, b]) => .299 * r + .587 * g + .114 * b;
const pack = ([r, g, b]) => ((255 << 24) | (b << 16) | (g << 8) | r) >>> 0;
function lutFrom(fn) { const L = new Uint32Array(256); for (let i = 0; i < NPAL; i++) L[i] = pack(fn(i)); return L; }
function nearest(c, set) {
  let best = set[0], bd = 1e9;
  for (const s of set) { const d = (c[0] - s[0]) ** 2 * .3 + (c[1] - s[1]) ** 2 * .59 + (c[2] - s[2]) ** 2 * .11; if (d < bd) { bd = d; best = s; } }
  return best;
}
// Map onto a ramp by luminance with a gamma (never by rank: rank mapping crushes a scene to black)
const byLum = (ramp, g = .8) => lutFrom(i => PROTECT.has(i) ? RGB[i] : rgbOf(ramp[Math.min(ramp.length - 1, Math.floor(Math.pow(lum(RGB[i]) / 255, g) * ramp.length))]));

const LUT = {};
LUT.full = lutFrom(i => RGB[i]);
// Collapse steps toward despair: 16 and 8 colour subsets that keep the warm hues, then 4 blue-greys; the pendant stays blue
const SUB16 = [25, 24, 23, 22, 21, 19, 16, 17, 7, 8, 9, 10, 3, 2, 27, 5].map(i => RGB[i]);
const SUB8 = [25, 23, 21, 19, 7, 9, 3, 27].map(i => RGB[i]);
LUT.c16 = lutFrom(i => PROTECT.has(i) ? RGB[i] : nearest(RGB[i], SUB16));
LUT.c8 = lutFrom(i => PROTECT.has(i) ? RGB[i] : nearest(RGB[i], SUB8));
LUT.c4 = byLum(['#16152a', '#3a3f60', '#7c86a8', '#c9cfe4']);
// The memory: 4 olive shades by fixed luminance thresholds; draw it with GBI (ink/slate/steel/white) to land on each shade
const GB4 = ['#1f2a1c', '#4b5e3a', '#93a263', '#d6dba6'];
const GBI = [25, 22, 21, 19];
LUT.gb4 = lutFrom(i => { if (PROTECT.has(i)) return RGB[i]; const l = lum(RGB[i]); return rgbOf(GB4[l < 60 ? 0 : l < 115 ? 1 : l < 175 ? 2 : 3]); });
// Fades by palette steps (4 levels), never alpha
function stepLut(L, f, toWhite) {
  const q = Math.round(f * 4) / 4, O = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    const v = L[i]; if (!v) continue;
    const r = v & 255, g = v >> 8 & 255, b = v >> 16 & 255, k = toWhite ? 255 : 0;
    O[i] = pack([r + (k - r) * q | 0, g + (k - g) * q | 0, b + (k - b) * q | 0]);
  }
  return O;
}
const darken = (L, f) => stepLut(L, f, false), whiten = (L, f) => stepLut(L, f, true);
// Index lighting: one step along each ramp (light from the upper left; glows are Bayer-thresholded rings)
const LIGHT = new Uint8Array(256).map((_, i) => i), DARK = new Uint8Array(256).map((_, i) => i);
[[25, 24, 23, 22, 21, 20, 19], [5, 4, 3, 2, 19], [6, 5, 0, 1, 3, 2], [7, 8, 9, 10, 11, 19], [15, 14, 13, 12, 11], [16, 17, 18, 19],
 [27, 28, 29, 30, 2], [31, 30, 2, 19], [32, 33, 34, 35], [36, 37, 38, 19], [39, 40, 41, 19], [42, 43, 44, 19]].forEach(r => r.forEach((c, k) => { if (k < r.length - 1) LIGHT[c] = r[k + 1]; if (k > 0) DARK[c] = r[k - 1]; }));

// —— Dither & helpers ——
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const bayer = (x, y) => (B4[(y & 3) * 4 + (x & 3)] + .5) / 16;
function hash(x, y = 0, z = 0) { let h = (x * 374761393 + y * 668265263 + z * 2147483647) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const lerp = (a, b, t) => a + (b - a) * t;
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const eo = t => 1 - (1 - t) * (1 - t);
const mod = (n, m) => ((n % m) + m) % m;

// —— Framebuffer of palette indices ——
class FB {
  constructor(w = W, h = H) { this.w = w; this.h = h; this.d = new Uint8Array(w * h).fill(T); }
  clear(c = T) { this.d.fill(c); }
  px(x, y, c) { x = Math.round(x); y = Math.round(y); if (x < 0 || y < 0 || x >= this.w || y >= this.h || c === T || c === undefined) return; this.d[y * this.w + x] = c; }
  get(x, y) { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= this.w || y >= this.h) return T; return this.d[y * this.w + x]; }
  rect(x, y, w, h, c) { x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.px(x + i, y + j, c); }
  hline(x0, x1, y, c) { for (let x = Math.round(x0); x <= Math.round(x1); x++) this.px(x, y, c); }
  vline(x, y0, y1, c) { for (let y = Math.round(y0); y <= Math.round(y1); y++) this.px(x, y, c); }
  line(x0, y0, x1, y1, c) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1; let e = dx + dy;
    for (;;) { this.px(x0, y0, c); if (x0 === x1 && y0 === y1) break; const e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
  }
  disc(cx, cy, r, c) { for (let y = Math.floor(-r); y <= r; y++) for (let x = Math.floor(-r); x <= r; x++) if (x * x + y * y <= r * r + r * .8) this.px(cx + x, cy + y, c); }
  // Ellipse with 3-tone shading lit from the upper left: ramp = [dark, mid, light]
  oval(cx, cy, rx, ry, ramp) {
    for (let y = Math.floor(-ry); y <= ry; y++) for (let x = Math.floor(-rx); x <= rx; x++) {
      const u = x / rx, v = y / ry; if (u * u + v * v > 1.02) continue;
      const l = -u * .7 - v * .7; this.px(cx + x, cy + y, l > .45 ? ramp[2] : l < -.35 ? ramp[0] : ramp[1]);
    }
  }
  gradV(x0, y0, w, h, cols) {
    const n = cols.length - 1;
    for (let y = 0; y < h; y++) {
      const v = y / Math.max(1, h - 1) * n, b = Math.min(n - 1, Math.floor(v)), f = v - b;
      for (let x = 0; x < w; x++) this.px(x0 + x, y0 + y, cols[bayer(x0 + x, y0 + y) < f ? b + 1 : b]);
    }
  }
  blit(src, dx, dy, flip = false, map = null) {
    dx = Math.round(dx); dy = Math.round(dy);
    for (let y = 0; y < src.h; y++) for (let x = 0; x < src.w; x++) {
      let c = src.d[y * src.w + (flip ? src.w - 1 - x : x)]; if (c === T) continue;
      if (map) { c = map[c]; if (c === undefined || c === T) continue; }
      this.px(dx + x, dy + y, c);
    }
  }
  blit2x(src, dx = 0, dy = 0) { for (let y = 0; y < src.h; y++) for (let x = 0; x < src.w; x++) { const c = src.d[y * src.w + x]; if (c !== T) this.rect(dx + x * 2, dy + y * 2, 2, 2, c); } }
  // Global 1-px ink outline around everything drawn in this buffer
  outline(c = C.ink) {
    const s = this.d.slice(), w = this.w, h = this.h;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (s[y * w + x] !== T) continue;
      if ((x > 0 && s[y * w + x - 1] !== T) || (x < w - 1 && s[y * w + x + 1] !== T) || (y > 0 && s[(y - 1) * w + x] !== T) || (y < h - 1 && s[(y + 1) * w + x] !== T)) this.d[y * w + x] = c;
    }
    return this;
  }
}
function sprFromRows(rows, map) {
  const h = rows.length, w = Math.max(...rows.map(r => r.length)), d = new Uint8Array(w * h).fill(T);
  rows.forEach((r, y) => { for (let x = 0; x < r.length; x++) { const ch = r[x]; if (ch === '.' || ch === ' ') continue; const c = map[ch]; if (c === undefined) throw new Error('sprite char ' + ch); d[y * w + x] = c; } });
  return { w, h, d };
}

// —— Output: index → RGB through a lookup table (or two tables and a per-pixel choice), then ×6 nearest ——
function makeOut(canvas) {
  const lo = document.createElement('canvas'); lo.width = W; lo.height = H;
  const g = lo.getContext('2d'); const img = g.createImageData(W, H); const u32 = new Uint32Array(img.data.buffer);
  const o = canvas.getContext('2d'); o.imageSmoothingEnabled = false;
  return {
    u32,
    present(fb, lut, lutB = null, pick = null) {
      const d = fb.d;
      if (!lutB) for (let i = 0; i < d.length; i++) u32[i] = lut[d[i] === T ? C.ink : d[i]];
      else for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) u32[i] = (pick(x, y) ? lutB : lut)[d[i] === T ? C.ink : d[i]];
    },
    mosaic(n) {
      if (n <= 1) return; const src = u32.slice(), ox = (W / 2) % n, oy = (H / 2) % n;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const bx = Math.max(0, Math.floor((x - ox) / n) * n + ox), by = Math.max(0, Math.floor((y - oy) / n) * n + oy);
        u32[y * W + x] = src[Math.min(H - 1, by) * W + Math.min(W - 1, bx)];
      }
    },
    show() { g.putImageData(img, 0, 0); o.drawImage(lo, 0, 0, W * SCALE, H * SCALE); },
  };
}

// —— Font: original variable-width pixel font (cap 7, x-height 5, descender 2) + Spanish glyphs ——
const G = {};
const def = (ch, ...rows) => { G[ch] = { r: rows, oy: 0 }; };
const defUp = (ch, ...rows) => { G[ch] = { r: rows, oy: -2 }; };            // uppercase with an accent above the cap line
def('A', '.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#');
def('B', '####.', '#...#', '#...#', '####.', '#...#', '#...#', '####.');
def('C', '.###.', '#...#', '#....', '#....', '#....', '#...#', '.###.');
def('D', '####.', '#...#', '#...#', '#...#', '#...#', '#...#', '####.');
def('E', '#####', '#....', '#....', '####.', '#....', '#....', '#####');
def('F', '#####', '#....', '#....', '####.', '#....', '#....', '#....');
def('G', '.###.', '#...#', '#....', '#.###', '#...#', '#...#', '.####');
def('H', '#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#');
def('I', '###', '.#.', '.#.', '.#.', '.#.', '.#.', '###');
def('J', '..###', '...#.', '...#.', '...#.', '...#.', '#..#.', '.##..');
def('K', '#...#', '#..#.', '#.#..', '##...', '#.#..', '#..#.', '#...#');
def('L', '#....', '#....', '#....', '#....', '#....', '#....', '#####');
def('M', '#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#');
def('N', '#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#', '#...#');
def('O', '.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.');
def('P', '####.', '#...#', '#...#', '####.', '#....', '#....', '#....');
def('Q', '.###.', '#...#', '#...#', '#...#', '#.#.#', '#..#.', '.##.#');
def('R', '####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#');
def('S', '.####', '#....', '#....', '.###.', '....#', '....#', '####.');
def('T', '#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..');
def('U', '#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.');
def('V', '#...#', '#...#', '#...#', '#...#', '#...#', '.#.#.', '..#..');
def('W', '#...#', '#...#', '#...#', '#.#.#', '#.#.#', '##.##', '#...#');
def('X', '#...#', '#...#', '.#.#.', '..#..', '.#.#.', '#...#', '#...#');
def('Y', '#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..');
def('Z', '#####', '....#', '...#.', '..#..', '.#...', '#....', '#####');
def('a', '....', '....', '.##.', '...#', '.###', '#..#', '.###');
def('b', '#...', '#...', '###.', '#..#', '#..#', '#..#', '###.');
def('c', '...', '...', '.##', '#..', '#..', '#..', '.##');
def('d', '...#', '...#', '.###', '#..#', '#..#', '#..#', '.###');
def('e', '....', '....', '.##.', '#..#', '####', '#...', '.###');
def('f', '..#', '.#.', '###', '.#.', '.#.', '.#.', '.#.');
def('g', '....', '....', '.###', '#..#', '#..#', '#..#', '.###', '...#', '.##.');
def('h', '#...', '#...', '###.', '#..#', '#..#', '#..#', '#..#');
def('i', '#', '.', '#', '#', '#', '#', '#');
def('j', '..#', '...', '..#', '..#', '..#', '..#', '..#', '#.#', '.#.');
def('k', '#...', '#...', '#..#', '#.#.', '##..', '#.#.', '#..#');
def('l', '#.', '#.', '#.', '#.', '#.', '#.', '.#');
def('m', '.....', '.....', '##.#.', '#.#.#', '#.#.#', '#.#.#', '#.#.#');
def('n', '....', '....', '###.', '#..#', '#..#', '#..#', '#..#');
def('o', '....', '....', '.##.', '#..#', '#..#', '#..#', '.##.');
def('p', '....', '....', '###.', '#..#', '#..#', '#..#', '###.', '#...', '#...');
def('q', '....', '....', '.###', '#..#', '#..#', '#..#', '.###', '...#', '...#');
def('r', '...', '...', '#.#', '##.', '#..', '#..', '#..');
def('s', '...', '...', '.##', '#..', '.#.', '..#', '##.');
def('t', '.#.', '.#.', '###', '.#.', '.#.', '.#.', '..#');
def('u', '....', '....', '#..#', '#..#', '#..#', '#..#', '.###');
def('v', '.....', '.....', '#...#', '#...#', '#...#', '.#.#.', '..#..');
def('w', '.....', '.....', '#...#', '#...#', '#.#.#', '#.#.#', '.#.#.');
def('x', '....', '....', '#..#', '#..#', '.##.', '#..#', '#..#');
def('y', '....', '....', '#..#', '#..#', '#..#', '#..#', '.###', '...#', '.##.');
def('z', '....', '....', '####', '...#', '.##.', '#...', '####');
// Spanish
def('á', '..#.', '.#..', '.##.', '...#', '.###', '#..#', '.###');
def('é', '..#.', '.#..', '.##.', '#..#', '####', '#...', '.###');
G['í'] = { r: ['..#', '.#.', '...', '.#.', '.#.', '.#.', '.#.', '.#.'], oy: -1 };   // accent lifted one row so it never fuses with the stem
def('ó', '..#.', '.#..', '.##.', '#..#', '#..#', '#..#', '.##.');
def('ú', '..#.', '.#..', '#..#', '#..#', '#..#', '#..#', '.###');
def('ñ', '.#.#', '#.#.', '###.', '#..#', '#..#', '#..#', '#..#');
defUp('Á', '...#.', '..#..', '.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#');
defUp('É', '...#.', '..#..', '#####', '#....', '#....', '####.', '#....', '#....', '#####');
defUp('Í', '..#', '.#.', '###', '.#.', '.#.', '.#.', '.#.', '.#.', '###');
defUp('Ó', '...#.', '..#..', '.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.');
defUp('Ú', '...#.', '..#..', '#...#', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.');
defUp('Ñ', '.##.#', '#..#.', '#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#', '#...#');
defUp('Ō', '.###.', '.....', '.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.');
def('¡', '#', '.', '#', '#', '#', '#', '#', '#');
def('¿', '..#..', '.....', '..#..', '.##..', '#....', '#...#', '.###.');
def('0', '.###.', '#...#', '#..##', '#.#.#', '##..#', '#...#', '.###.');
def('1', '.#.', '##.', '.#.', '.#.', '.#.', '.#.', '###');
def('2', '.###.', '#...#', '....#', '...#.', '..#..', '.#...', '#####');
def('3', '####.', '....#', '....#', '.###.', '....#', '....#', '####.');
def('4', '...#.', '..##.', '.#.#.', '#..#.', '#####', '...#.', '...#.');
def('5', '#####', '#....', '####.', '....#', '....#', '#...#', '.###.');
def('6', '.###.', '#....', '#....', '####.', '#...#', '#...#', '.###.');
def('7', '#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...');
def('8', '.###.', '#...#', '#...#', '.###.', '#...#', '#...#', '.###.');
def('9', '.###.', '#...#', '#...#', '.####', '....#', '....#', '.###.');
def('.', '.', '.', '.', '.', '.', '.', '#');
def(',', '..', '..', '..', '..', '..', '.#', '.#', '#.');
def('!', '#', '#', '#', '#', '#', '.', '#');
def('?', '.###.', '#...#', '....#', '..##.', '..#..', '.....', '..#..');
def("'", '#', '#', '.', '.', '.', '.', '.');
def('-', '...', '...', '...', '###', '...', '...', '...');
def(':', '.', '.', '#', '.', '.', '.', '#');
def('/', '....#', '...#.', '...#.', '..#..', '.#...', '.#...', '#....');
def('(', '.#', '#.', '#.', '#.', '#.', '#.', '.#');
def(')', '#.', '.#', '.#', '.#', '.#', '.#', '#.');
def('+', '...', '...', '.#.', '###', '.#.', '...', '...');
def('×', '.....', '.....', '#...#', '.#.#.', '..#..', '.#.#.', '#...#');
def('·', '.', '.', '.', '#', '.', '.', '.');
def('▶', '#...', '##..', '###.', '####', '###.', '##..', '#...');
def('▼', '.....', '.....', '#####', '.###.', '..#..', '.....', '.....');
def('✓', '.....', '....#', '....#', '...#.', '#.#..', '.#...', '.....');
def('♥', '.....', '##.##', '#####', '#####', '.###.', '..#..', '.....');
def(' ', '..', '..', '..', '..', '..', '..', '..');

const glyph = ch => G[ch] || G['?'];
function textW(s, sc = 1) { let w = 0; for (const ch of s) w += (glyph(ch).r[0].length + 1) * sc; return Math.max(0, w - sc); }
function text(fb, s, x0, y0, col, shadow = null, sc = 1) {
  let x = x0;
  for (const ch of s) {
    const g = glyph(ch), rows = g.r, oy = g.oy * sc;
    if (shadow !== null) for (let y = 0; y < rows.length; y++) for (let b = 0; b < rows[y].length; b++) if (rows[y][b] === '#') fb.rect(x + b * sc + 1, y0 + oy + y * sc + 1, sc, sc, shadow);
    for (let y = 0; y < rows.length; y++) for (let b = 0; b < rows[y].length; b++) if (rows[y][b] === '#') fb.rect(x + b * sc, y0 + oy + y * sc, sc, sc, typeof col === 'function' ? col(y + g.oy, b) : col);
    x += (rows[0].length + 1) * sc;
  }
  return x;
}
function textOutlined(fb, s, x0, y0, col, outline, sc = 2) {
  for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1], [0, 2], [1, 2], [-1, 2]]) text(fb, s, x0 + dx, y0 + dy, outline, null, sc);
  return text(fb, s, x0, y0, col, null, sc);
}
function wrap(s, maxW) {
  const out = [];
  for (const para of s.split('\n')) {
    let cur = '';
    for (const w of para.split(' ')) { const t = cur ? cur + ' ' + w : w; if (textW(t) > maxW && cur) { out.push(cur); cur = w; } else cur = t; }
    out.push(cur);
  }
  return out;
}

// —— Windows ——
// skin 'snes': blue gradient, ink/white/silver border.  'gb': light box with a dark frame (4-colour era, indices GBI)
function win(fb, x, y, w, h, skin = 'snes') {
  if (skin === 'gb') {
    const [K, D, , Wt] = GBI;
    fb.rect(x + 1, y, w - 2, h, K); fb.rect(x, y + 1, w, h - 2, K);
    fb.rect(x + 1, y + 1, w - 2, h - 2, D); fb.rect(x + 2, y + 2, w - 4, h - 4, Wt); return;
  }
  fb.rect(x + 2, y, w - 4, h, C.ink); fb.rect(x, y + 2, w, h - 4, C.ink); fb.rect(x + 1, y + 1, w - 2, h - 2, C.ink);
  fb.rect(x + 2, y + 1, w - 4, h - 2, C.white); fb.rect(x + 1, y + 2, w - 2, h - 4, C.white);
  fb.rect(x + 2, y + 2, w - 4, h - 4, C.silver);
  fb.gradV(x + 3, y + 3, w - 6, h - 6, [C.blue, C.navy, C.navy, C.night]);
  fb.hline(x + 3, x + w - 4, y + 3, C.blue);
}
// Typed text inside a box; returns {n, total} so sound can follow the typing
function typed(fb, s, x, y, maxW, t, cps, col, sh, lineH = 12) {
  const n = Math.max(0, Math.floor(t * cps)), lines = wrap(s, maxW); let used = 0;
  lines.forEach((ln, i) => { text(fb, ln.slice(0, Math.max(0, n - used)), x, y + i * lineH, col, sh); used += ln.length + 1; });
  return { n: Math.min(n, s.length), total: s.length, lines: lines.length };
}
const HAND = sprFromRows([
  '.kk......',
  'kwwk.....',
  'kwwwkkkk.',
  'kwwwwwwwk',
  'kwwwwkkk.',
  'kwwwwk...',
  '.kkkk....',
], { k: C.ink, w: C.white });
function hand(fb, x, y, t, bob = true) { fb.blit(HAND, x + (bob && Math.floor(t * 4) % 2 ? 1 : 0), y); }
function bar(fb, x, y, w, f, c1, c2) {
  fb.rect(x - 1, y, w + 2, 5, C.ink); fb.rect(x, y + 1, w, 3, C.night);
  const fw = Math.round(w * clamp(f, 0, 1)); fb.rect(x, y + 1, fw, 1, c1); fb.rect(x, y + 2, fw, 2, c2);
}
