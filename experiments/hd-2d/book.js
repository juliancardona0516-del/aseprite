// The series' book transition (as in «La noche del fénix»): the last close-up becomes the illustration of a page in a
// red book, and the quote is typed below it in the 3x5 pixel font, with the author and a beating heart. Drawn in a
// 270x480 "book space" (x4 = 1080x1920). The font is the one of the motion-kit pixel runtime (MIT, see CREDITS).
import { clamp, seg } from './lib/lib.js';

export const PW = 270, PH = 480, BK = { x: 64, y: 40, w: 134, h: 152 };   // page; the illustration's hole
const FONT_ROWS = {
  A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100',
  G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111',
  M: '101111111101101', N: '111101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101',
  S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101',
  Y: '101101010010010', Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '111001111100111',
  ' ': '000000000000000', '.': '000000000000010', ',': '000000000010100', ':': '000010000010000', ';': '000010000010100', '-': '000000111000000', '"': '101101000000000',
};
const C = { ink: '#2b1e33', ink2: '#4f3a40', brown: '#7a5845', tan: '#a8805a', sand: '#d2b07a', red: '#e0483a', dred: '#8f2438', purple: '#8a4fd0', dpurple: '#4a2380',
  gold: '#f4c542', pink: '#ff8fc0', orange: '#ff9a3a', yellow: '#ffe46a', paper: '#f7e08a', white: '#fffbe8' };
const B8 = (() => { const m = [[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25], [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]; return (x, y) => (m[y & 7][x & 7] + .5) / 64; })();
export const bayer8 = B8;
const hsh = (a, b, s) => { let h = (a * 374761393 + b * 668265263 + s * 982451653) | 0; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

// Parse a line: ^ = acute on the next letter, % = tilde (Ñ), {word} = highlighted (its own colour)
function parse(s) { const out = []; let nh = 0, inside = 0, acc = 0, til = 0;
  for (const ch of s) { if (ch === '{') { inside = ++nh; continue; } if (ch === '}') { inside = 0; continue; } if (ch === '^') { acc = 1; continue; } if (ch === '%') { til = 1; continue; }
    out.push({ ch, acc, til, hl: inside }); acc = til = 0; }
  return out; }

export function makeBook(QUOTE, T) {
  const cv = document.createElement('canvas'); cv.width = PW; cv.height = PH; const g = cv.getContext('2d'); const img = g.createImageData(PW, PH), D = img.data;
  const hole = new Uint8Array(PW * PH);
  let dith = 1;
  const pset = (x, y, col) => { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= PW || y >= PH) return; if (dith < 1 && B8(x, y) >= dith) return; const i = (y * PW + x) * 4, c = typeof col === 'string' ? hexc(col) : col; D[i] = c[0]; D[i + 1] = c[1]; D[i + 2] = c[2]; D[i + 3] = 255; };
  const rect = (x, y, w, h, col) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) pset(x + i, y + j, col); };
  const glyph = (x, y, ch, col, sc) => { const r = FONT_ROWS[ch]; if (!r) return; for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (r[j * 3 + i] === '1') rect(x + i * sc, y + j * sc, sc, sc, col); };
  const lineW = (n, sc) => n ? (n * 4 - 1) * sc : 0;
  function typeLine(cx, y, s, sc, n, cols) {           // centred, the first n glyphs; returns glyph boxes of highlighted words
    const G = parse(s), x0 = Math.round(cx - lineW(G.length, sc) / 2), boxes = [];
    G.forEach((gl, i) => { if (i >= n) return; const x = x0 + i * 4 * sc, col = gl.hl ? cols[gl.hl - 1] : C.ink;
      if (gl.hl) glyph(x + 1, y + 1, gl.ch, cols[gl.hl + 1], sc);                         // a drop shadow under highlighted words
      glyph(x, y, gl.ch, col, sc);
      if (gl.acc) { rect(x + 2 * sc, y - 3 * sc, sc, sc, col); rect(x + sc, y - 2 * sc, sc, sc, col); }
      if (gl.til) { rect(x, y - 3 * sc, 2 * sc, sc, col); rect(x + 2 * sc, y - 2 * sc, sc, sc, col); rect(x - sc, y - 2 * sc, sc, sc, col); }
      if (gl.hl) boxes.push({ hl: gl.hl, x, y, w: 3 * sc, h: 5 * sc }); });
    return { x0, w: lineW(G.length, sc), len: G.length, boxes };
  }
  const heart = (x, y, s, c = C.red) => ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'].forEach((row, j) => [...row].forEach((ch, i) => { if (ch === '#') rect(x + (i - 3) * s, y + j * s, s, s, c); }));
  const star = (x, y, r, c) => { rect(x, y - r, 1, r * 2 + 1, c); rect(x - r, y, r * 2 + 1, 1, c); pset(x, y, C.white); };

  function draw(t) {
    D.fill(0); dith = 1;
    for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) pset(x, y, (x % 64 === 0 || y % 16 === 0) ? C.ink : C.ink2);    // the table
    rect(10, 16, 250, 452, C.ink); rect(12, 18, 246, 448, C.dred); rect(14, 20, 242, 444, C.red); rect(14, 20, 242, 2, C.pink); rect(18, 24, 234, 436, C.dred);   // the red cover
    for (const [cx, cy] of [[16, 22], [246, 22], [16, 456], [246, 456]]) { rect(cx, cy, 8, 6, C.gold); rect(cx + 2, cy + 2, 4, 2, C.paper); }
    for (let i = 0; i < 8; i++) rect(22 + i, 28 + i, 222, 426, i % 2 ? C.tan : C.sand);                                                        // page edges
    rect(22, 28, 218, 422, C.paper);
    for (let y = 28; y < 450; y++) for (let x = 22; x < 240; x++) { const e = Math.min(x - 22, 239 - x, y - 28, 449 - y); if ((e < 10 && B8(x, y) > e / 10) || hsh(x >> 1, y >> 1, 4) > .985) pset(x, y, C.sand); }
    rect(BK.x - 4, BK.y - 4, BK.w + 8, BK.h + 8, C.ink2); rect(BK.x - 3, BK.y - 3, BK.w + 6, BK.h + 6, C.gold); rect(BK.x - 1, BK.y - 1, BK.w + 2, BK.h + 2, C.ink);
    for (let y = 0; y < BK.h; y++) for (let x = 0; x < BK.w; x++) { const i = ((BK.y + y) * PW + BK.x + x); hole[i] = 1; D[i * 4 + 3] = 0; }
    for (const [cx, cy] of [[BK.x - 5, BK.y - 5], [BK.x + BK.w - 1, BK.y - 5], [BK.x - 5, BK.y + BK.h - 1], [BK.x + BK.w - 1, BK.y + BK.h - 1]]) { rect(cx, cy, 6, 6, C.gold); rect(cx + 2, cy + 2, 2, 2, C.red); }
    // the words, typed
    const cols = [C.red, C.purple, C.dred, C.dpurple];          // highlight colours (+ their shadows)
    let y = 214, hl = [], done = 0; const L = QUOTE.lines;
    L.forEach((ln, i) => { const t0 = T.lineStart + i * T.lineEvery, a = seg(t, t0, t0 + .62), len = parse(ln.s).length, n = Math.ceil(len * a);
      if (i === L.length - 1) y += 5;
      if (i === 0 && a > 0) { const G = parse(ln.s), x0 = Math.round(131 - lineW(G.length, ln.sc) / 2); glyph(x0 - 9, y, '"', C.ink, ln.sc); }
      if (a > 0) { const r = typeLine(131, y, ln.s, ln.sc, n, cols); hl = hl.concat(r.boxes); if (a >= 1) done++; }
      y += ln.sc * 5 + 7; });
    // the highlighted words come alive once the line is typed: little hearts rise from AMOR, stars twinkle around SUEÑOS
    if (done === L.length) {
      const tA = T.lineStart + L.length * T.lineEvery, w = t - tA;
      const amor = hl.filter(b => b.hl === 1), sue = hl.filter(b => b.hl === 2);
      if (amor.length) { const x0 = amor[0].x, x1 = amor[amor.length - 1].x + amor[0].w, yt = amor[0].y;
        for (let k = 0; k < 4; k++) { const per = 1.6, p = ((w + k * .4) % per) / per; if (w < k * .4) continue; dith = 1 - p * .9; heart(x0 + (x1 - x0) * (.15 + .23 * k) + Math.sin(p * 6 + k) * 3, yt - 8 - p * 22, 1, k % 2 ? C.pink : C.red); dith = 1; }
        rect(x0, yt + 17, x1 - x0, 1, C.red); }
      if (sue.length) { const x0 = sue[0].x, x1 = sue[sue.length - 1].x + sue[0].w, yt = sue[0].y;
        for (let k = 0; k < 6; k++) { const ph = (w * 1.7 + k * .37) % 1, r = ph < .5 ? (ph < .25 ? 1 : 2) : ph < .75 ? 1 : 0; if (w < .1 * k || r === 0) continue;
          star(Math.round(x0 - 6 + hsh(k, 1, 9) * (x1 - x0 + 12)), Math.round(yt - 6 + (k % 2 ? 22 : 0) + hsh(k, 2, 9) * 4), r, k % 2 ? C.gold : C.purple); }
        rect(x0, yt + 17, x1 - x0, 1, C.purple); }
    }
    const ta = T.lineStart + L.length * T.lineEvery + .35, aa = seg(t, ta, ta + .5);
    if (aa > 0) { dith = aa; const n = QUOTE.author.length, x0 = Math.round(131 - lineW(n, 2) / 2); [...QUOTE.author].forEach((ch, i) => glyph(x0 + i * 8, 322, ch, C.brown, 2)); dith = 1; }
    if (aa >= 1) { const beat = (t % 1) < .2 ? 3 : 2; heart(131, 348 - (beat - 2) * 2, beat); rect(70, 354, 40, 1, C.ink2); rect(152, 354, 40, 1, C.ink2); rect(62, 352, 3, 3, C.orange); rect(200, 352, 3, 3, C.gold); }
    { const n = QUOTE.page.length, x0 = Math.round(131 - lineW(n, 1) / 2); [...QUOTE.page].forEach((ch, i) => glyph(x0 + i * 4, 436, ch, C.brown, 1)); }
    for (let j = 0; j < 96; j++) { const x = 229 + Math.round(Math.sin(j * .07 + t * 1.5) * (j / 60)); rect(x, 22 + j, 8, 1, j % 12 < 6 ? C.red : C.dred); }   // ribbon (the plume's red)
    { const x = 229 + Math.round(Math.sin(96 * .07 + t * 1.5) * 1.6); rect(x + 1, 118, 6, 4, C.orange); rect(x + 2, 122, 4, 2, C.gold); rect(x + 3, 124, 2, 2, C.brown); }      // with a little autumn leaf
    for (let i = 0; i < 14; i++) { const per = 4 + hsh(i, 1, 81) * 3, p = ((t + hsh(i, 2, 81) * per) % per) / per, x = 30 + hsh(i, 3, 81) * 200 + Math.sin(p * 6 + i) * 8, yy = 30 + p * 420;   // falling leaves over the page
      if (!hole[Math.round(yy) * PW + Math.round(x)]) { const c = [C.orange, C.red, C.gold, C.brown][i % 4]; rect(x, yy, 2, 1, c); pset(x + (i % 2 ? 2 : -1), yy + 1, c); } }
    g.putImageData(img, 0, 0); return cv;
  }
  return { draw };
}
const _hc = {}; function hexc(c) { return _hc[c] ?? (_hc[c] = [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)]); }
