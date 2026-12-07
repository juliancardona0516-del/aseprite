// Pixel Quest · El nido — pixel art drawn in code: the knight's working poses (built from the canon sprite,
// shield slung on his back so an arm is free), two robins, the nest in stages, a heart, autumn textures.
import { PX, ramp, h2, fbm, mulberry, hex } from './lib/px.js';
import { atlas } from './art.js';

// —— Knight: the canon sprite (experiments/characters/png/04-caballero/de-pie.png) as a character map ——
const KC = { a: '#1a1228', b: '#e0483a', c: '#8f2438', d: '#cfd0ea', e: '#9a9ccc', f: '#5c62ae', g: '#2a62e0', h: '#f4c542', k: '#5a3418', l: '#9a6430', o: '#f08a24', r: '#ff6a50' };
const CANON = [
  '.........................', '.........................', '........a................', '.......abaa..............', '......abbbba.............',
  '......abbbba.............', '.....abbabbba............', '.....aba.aabaa...........', '....abcaaaabbbaaa........', '....acaaddddbbddda.......',
  '...aba.aeeeeeeeeea.......', '...acaaedddeeeeeeea......', '....a.aedddeeeeffea......', '......aedddeeeeffea......', '......aedddeeeeffea......',
  '......aedddeaaaaaaa......', '......aedddeeeeffea......', '......aedddeeeafaea......', '......aedddeeeeffea......', '......aeeeeeeeeffea......',
  '.......afffffffffa.......',
  // from here the shield is taken off the front (it hangs on his back, drawn below) so the torso shows
  '...aaaaeeeeeeeeeffa......', '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......',
  '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......', '..acbbceeeeeeeeeffa......',
  '..acbbchhhhhhhhhhfa......', '..acbbceeeeeeeeeffa......', '..acbbccaaaeeeaaaaa......', '..acbbcca.aeeea..........', '..acbbcca.aeeea..........',
  '..acbbcca.aeeea..........', '..acbbcca.aeeea..........', '..accccca.aeeea..........', '..accccca.aeeea..........', '..accccca.aeeea..........',
  '..accccca.affffa.........', '...aaaaa..affffa.........', '...........aaaa..........',
];
const BACK_SHIELD = ['aaaaaaa', 'adgggda', 'adghgda', 'adhhhda', 'adghgda', 'adghgda', 'adgggda', '.adgda.', '..ada..', '...a...'];
export const KN = { W: 32, H: 60, base: 50, cx: 12.5 };   // base = feet / seat row; cx = body centre column
// arm polylines (canon coords, shoulder first) + where the hand is
const ARMS = {
  idle: [[14, 22], [15, 26], [15, 30]], fwd: [[14, 22], [17, 24], [21, 24]], up: [[14, 22], [17, 18], [19, 13]],
  hold: [[14, 22], [15, 26], [18, 27]], helm: [[14, 22], [18, 17], [14, 9]], lap: [[14, 22], [15, 26], [18, 28]],
};
function grid(w, h) { return [...Array(h)].map(() => Array(w).fill('.')); }
function stamp(G, rows, x0, y0, opaqueOnly = true) { rows.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.' || !opaqueOnly) { const y = y0 + j, x = x0 + i; if (G[y] && x >= 0 && x < G[y].length) G[y][x] = ch; } })); }
function arm(G, pts, y0) {   // two passes: dark outline blob, then a 2-px armour stroke with a highlight on top
  const P = []; for (let s = 0; s + 1 < pts.length; s++) { const [ax, ay] = pts[s], [bx, by] = pts[s + 1], n = Math.max(Math.abs(bx - ax), Math.abs(by - ay)) * 2; for (let i = 0; i <= n; i++) P.push([Math.round(ax + (bx - ax) * i / n), Math.round(ay + (by - ay) * i / n) + y0]); }
  const put = (x, y, c) => { if (G[y] && x >= 0 && x < G[y].length) G[y][x] = c; };
  for (const [x, y] of P) for (let j = -1; j <= 2; j++) for (let i = -1; i <= 2; i++) put(x + i, y + j, 'a');
  for (const [x, y] of P) { put(x, y, 'd'); put(x + 1, y, 'e'); put(x, y + 1, 'e'); put(x + 1, y + 1, 'f'); }
  const [hx, hy] = P[P.length - 1]; put(hx, hy, 'f'); put(hx + 1, hy, 'f'); put(hx, hy + 1, 'f'); put(hx + 1, hy + 1, 'a');
  return [hx, hy];
}
function held(G, item, hx, hy) {
  const put = (x, y, c) => { if (G[y] && x >= 0 && x < G[y].length) G[y][x] = c; };
  if (item === 'twig') { for (let i = -2; i <= 4; i++) put(hx + i, hy - Math.round(i * .6) + 1, i % 2 ? 'k' : 'l'); put(hx + 5, hy - 2, 'o'); put(hx + 4, hy - 3, 'o'); put(hx - 2, hy + 3, 'k'); }
  if (item === 'tuft') { [[0, -1, 'b'], [1, -1, 'r'], [2, -2, 'b'], [-1, 0, 'c'], [2, -1, 'b'], [1, -2, 'r'], [3, -3, 'b']].forEach(([i, j, c]) => put(hx + i, hy + j, c)); }
}
function knightGrid(pose, item) {
  const { W, H } = KN, G = grid(W, H);
  if (pose === 'sit') {
    const y0 = 16; stamp(G, CANON.slice(0, 34), 0, y0); stamp(G, BACK_SHIELD, 0, 22 + y0);
    stamp(G, ['..acbbcca', '..acbbcca', '..accccca', '..accccca', '...aaaaa.'], 0, 50);                 // the cape hangs behind the branch
    const put = (x, y, c) => { if (G[y] && x >= 0 && x < W) G[y][x] = c; };
    for (let y = 45; y <= 50; y++) for (let x = 9; x <= 21; x++) put(x, y, 'a');                    // thigh, forward along the branch
    for (let y = 46; y <= 49; y++) for (let x = 10; x <= 20; x++) put(x, y, y === 46 ? 'd' : y === 49 ? 'f' : 'e');
    for (let y = 50; y <= 57; y++) for (let x = 17; x <= 22; x++) put(x, y, 'a');                   // shin dangling
    for (let y = 50; y <= 54; y++) for (let x = 18; x <= 20; x++) put(x, y, x === 18 ? 'd' : 'e');
    for (let y = 54; y <= 56; y++) for (let x = 18; x <= 21; x++) put(x, y, 'f');
    const [hx, hy] = arm(G, ARMS.lap, y0); held(G, item, hx, hy);
    return G;
  }
  const y0 = KN.base - 44; stamp(G, CANON, 0, y0); stamp(G, BACK_SHIELD, 0, 22 + y0);
  const [hx, hy] = arm(G, ARMS[pose], y0); held(G, item, hx, hy);
  return G;
}
const toCanvas = (G, pal) => { const P = new PX(G[0].length, G.length); G.forEach((r, y) => r.forEach((ch, x) => { if (ch !== '.') P.set(x, y, pal[ch]); })); return P.done(); };
// Hand position of a pose (sprite px, relative to the anchor: +x right, +y up), for things held in the hand
export function handOf(pose) {
  const pts = ARMS[pose === 'sit' ? 'lap' : pose], [x, y] = pts[pts.length - 1], y0 = pose === 'sit' ? 16 : KN.base - 44;
  return [x + .5 - KN.cx, KN.base - (y + y0) - .5];
}
export const POSES = ['idle', 'fwd', 'fwd:twig', 'fwd:tuft', 'up', 'up:twig', 'hold', 'hold:twig', 'hold:tuft', 'helm', 'sit'];
export function knightAtlas() { return atlas(POSES.map(p => { const [pose, item] = p.split(':'); return toCanvas(knightGrid(pose, item), KC); })); }

// —— Robins (10 × 8, facing right): sit, chirp, wings up, wings down ——
const BC = { a: '#1c1418', b: '#6e4c3c', w: '#4a3028', o: '#f2782a', c: '#f6dcbc', y: '#f4c542', k: '#0c0808', s: '#9a7058' };
const BIRD = {
  sit: ['.....aaa..', '....absba.', '..aaabkbyy', '.abbwbooa.', 'abwwwoooa.', '.awwwocca.', '..aaacca..', '....a.a...'],
  chirp: ['.....aaay.', '....absby.', '..aaabkby.', '.abbwbooa.', 'abwwwoooa.', '.awwwocca.', '..aaacca..', '....a.a...'],
  up: ['..aw......', '..aww.aaa.', '...awabsba', '..aawabkyy', '.abbbbooa.', 'abbbbooca.', '.aaaacca..', '..........'],
  down: ['.....aaa..', '....absba.', '..aaabkbyy', '.abbbbooa.', 'abbwwwoca.', '.aawwwaa..', '...awwa...', '....aa....'],
};
export const BIRD_FR = ['sit', 'chirp', 'up', 'down'];
export function birdAtlas(tint = 0) {
  const pal = { ...BC }; if (tint) { pal.b = '#80604a'; pal.o = '#ff8c3c'; }
  return atlas(BIRD_FR.map(k => toCanvas(BIRD[k].map(r => [...r]), pal)));
}

// —— The nest (20 × 12): a woven bowl seen from a little above (dark inside, rim, twig streaks, stray twigs).
// Stage 0 = the broken one (a low, torn dish), each stage weaves it higher, 6 = lined with the red tuft from the plume.
// back = everything; front = the near wall only, drawn over the birds sitting in it ==
export const NEST = { W: 20, H: 12, stages: 7, seat: 6.5 };
export function nestAtlases() {
  const { W, H } = NEST, cx = 9.5, T = ramp(['#24120a', '#3e2210', '#5e3618', '#7e4c22', '#a06630', '#c08444', '#dca464'], .25);
  const top = [8.2, 7.2, 6.2, 5.2, 4.0, 3.2, 3.2];                      // the wall grows upwards stage by stage
  const inBowl = (x, y, k) => { const dx = (x + .5 - cx) / 9.4, dy = (y + .5 - 3.6) / 7.6; return y + .5 >= top[k] - (1 - dx * dx) * 1.2 && dx * dx + dy * dy <= 1 && y < H - 1 + (Math.abs(dx) < .5 ? 1 : 0); };
  const inside = (x, y) => { const dx = (x + .5 - cx) / 7.2, dy = (y + .5 - 4.4) / 1.9; return dx * dx + dy * dy <= 1; };
  const strays = [[2, 4, -1, -2], [16, 3, 2, -2], [5, 3, -2, -1], [13, 2, 1, -2], [18, 6, 2, 0], [1, 7, -2, 1], [10, 2, 0, -2]];
  const make = (k, front) => {
    const P = new PX(W, H), rim = k >= 4;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!inBowl(x, y, k)) continue;
      if (k === 0 && x > 12 && y < 9 - (x - 12) * .2) continue;          // the torn side
      if (k === 0 && (x === 6 || x === 7) && y === 8) continue;            // a hole
      const inner = rim && inside(x, y);
      if (front && (inner || y < 5)) continue;
      if (inner) { const v = .05 + (y - 3) * .05 + h2(x, y, 4) * .08; P.set(x, y, k === 6 && y <= 4 ? (h2(x, 1, 7) > .45 ? '#e0483a' : '#ff6a50') : T(v, x, y)); continue; }
      const streak = Math.sin(y * 2.1 + Math.sin(x * .9 + y) * 1.3), n = h2(x >> 1, y, 9);
      P.set(x, y, T(.42 + streak * .22 + (n - .5) * .3 - (y > 8 ? .15 : 0) + (y <= top[k] + .5 ? .18 : 0), x, y));
    }
    if (!front && k === 6) { P.set(7, 3, '#fff2e6'); P.set(12, 4, '#fff2e6'); P.set(9, 3, '#8f2438'); }
    if (!front && k >= 5) strays.forEach(([x, y, dx, dy], i) => { P.line(x, y, x + dx, y + dy, T(.55 + (i % 3) * .12, x, y)); });
    if (!front && k >= 2 && k < 5) strays.slice(0, k).forEach(([x, y, dx, dy], i) => { const yy = Math.max(y, top[k] | 0); P.line(x, yy, x + dx, yy + dy, T(.6, x, y)); });
    P.outline(.4, [20, 10, 8]);
    return P.done();
  };
  return { back: atlas([...Array(7)].map((_, k) => make(k, false))), front: atlas([...Array(7)].map((_, k) => make(k, true))) };
}

// —— Small pixel things ——
export function heartCanvas(col = '#ff4a5e') {
  const P = new PX(9, 8); ['.aa...aa.', 'abba.abba', 'abbbabbba', 'abbbbbbba', '.abbbbba.', '..abbba..', '...aba...', '....a....'].forEach((r, y) => [...r].forEach((ch, x) => { if (ch === 'a') P.set(x, y, '#5a0f22'); if (ch === 'b') P.set(x, y, x < 3 && y < 3 ? '#ffb0b8' : col); }));
  return P.done();
}
export function leafCanvas(seed, cols) {   // one falling leaf, 5 × 4
  const P = new PX(5, 4), c = cols[seed % cols.length]; ['.aa..', 'abba.', '.abba', '..a..'].forEach((r, y) => [...r].forEach((ch, x) => { if (ch === 'b') P.set(x, y, c); if (ch === 'a') P.set(x, y, mixDark(c)); }));
  return P.done();
}
const mixDark = c => { const v = hex(c); return [v[0] * .6 | 0, v[1] * .45 | 0, v[2] * .45 | 0]; };

// Bark lit by the sunset (warm), with grooves
export function autumnBark(w = 64, h = 128, seed = 3) {
  const P = new PX(w, h), R = ramp(['#1a0c10', '#2c1416', '#42201c', '#5a3024', '#74422c', '#90573a', '#a86c44'], .35);
  P.fill((x, y) => {
    const n = fbm(x * .35, y * .045, seed, 4), groove = Math.abs(Math.sin(x * .9 + fbm(x * .1, y * .03, seed + 2) * 5));
    let v = .3 + n * .55 - (groove < .18 ? .25 : 0) + (groove > .9 ? .1 : 0);
    return R(v, x, y);
  });
  return P.done();
}
// Ground of grass under a carpet of fallen leaves
export function leafGround(w, h, seed = 5) {
  const P = new PX(w, h), G = ramp(['#2a1a1a', '#3c2a22', '#4e3a26', '#62502e'], .35), L = ramp(['#5a1a14', '#8a2c18', '#b8461c', '#e0702a', '#f49a3a', '#ffc25a'], .3);
  P.fill((x, y) => { const n = fbm(x * .05, y * .05, seed, 4), m = fbm(x * .2, y * .2, seed + 3, 3); if (n + (h2(x >> 1, y >> 1, seed) - .5) * .3 > .46) return L(m * 1.1 + h2(x, y, seed + 1) * .2, x, y); return G(n * 1.2, x, y); });
  return P.done();
}
