// =====================================================================
// La ruta a la Luna Roja — 25 s, 9:16. Built on YouTube Studio's advice: a hook in the first two seconds (the red-moon
// rift and a question, from frame 0), a story a newcomer can follow (the goal in one line, the map with four big labels),
// and a question at the end to comment on. The new party, with the rōnin, plans the route: a pixel map with four
// villages (desert, lagoon, great empire, snowy elf mountains, where the key to the red-moon dimension is).
// Sound effects (and an optional chiptune track). Loads journey.js, pendant.js (rōnin, gem) and kingdom.js (text, bubbles).
// =====================================================================
const RT_DUR = 25;
// ---------------------------------------------------------------- PLAN AS DATA
const RT = {
  hook: [0, 2.0], camp: [2.0, 5.0], toMap: [5.0, 5.6], overview: [5.6, 6.8],
  stops: [                                                            // the route, village by village (map coordinates), and when the camera is on each
    { n: 1, name: 'EL DESIERTO', x: 74, y: 376, at: [6.8, 9.0] },
    { n: 2, name: 'LA LAGUNA', x: 206, y: 352, at: [9.0, 11.2] },
    { n: 3, name: 'EL GRAN IMPERIO', x: 136, y: 238, at: [11.2, 13.4] },
    { n: 4, name: 'MONTES DE LOS ELFOS', x: 84, y: 128, at: [13.4, 16.2], key: 14.8 },
  ],
  start: { x: 140, y: 452 }, moon: { x: 214, y: 66 }, rift: [16.2, 17.6],
  back: [17.6, 20.0], go: 18.6, cta: [20.0, 25.0],
  say: [{ who: 'ronin', s: 'PARA LLEGAR A LA LUNA ROJA', s2: 'NECESITAMOS LA LLAVE...', at: 2.6, to: 4.9 }, { who: 'hero', s: '¡EN MARCHA!', at: 18.6, to: 20.0 }],
};
const CAMP_FEET = 420;

// ---------------------------------------------------------------- the map (built once): parchment, four regions, the rift
const RTL = {};
function buildRoute() {
  const L = layer(PW, PH);
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) {          // parchment: warm, stained, darker at the edges
    const e = Math.min(x, PW - 1 - x, y, PH - 1 - y), n = vnoise(x * .04, y * .04, 201) * .6 + vnoise(x * .15, y * .15, 202) * .4;
    L.d[y * PW + x] = e < 3 ? 21 : e < 10 + n * 8 ? (bay(x, y) < .5 ? 22 : 23) : n > .68 ? 23 : 24;
  }
  const blobR = (cx, cy, rx, ry, R, seed) => { for (let y = -ry; y <= ry; y++) for (let x = -rx; x <= rx; x++) { const d = (x / rx) ** 2 + (y / ry) ** 2 + (vnoise((cx + x) * .08, (cy + y) * .08, seed) - .5) * .5; if (d < 1) lp(L, cx + x, cy + y, ramp(R, 1 - d + (hash(cx + x, cy + y, seed) - .5) * .2, cx + x, cy + y)); } };
  // 1. desert: dunes, pyramids, an oasis
  blobR(74, 382, 58, 46, [23, 24, 41], 211);
  for (let k = 0; k < 6; k++) { const x0 = 30 + k * 16, y0 = 368 + (k % 2) * 18; for (let i = 0; i < 14; i++) lp(L, x0 + i, y0 + Math.round(Math.sin(i / 14 * Math.PI) * -4), 22); }
  for (const [x, y, s] of [[60, 372, 10], [80, 366, 7]]) for (let j = 0; j < s; j++) { lr(L, x - j, y - s + j, j * 2 + 1, 1, j % 3 ? 24 : 23); lp(L, x + j, y - s + j, 22); }
  blobR(96, 396, 9, 5, [27, 3, 4], 212); lr(L, 92, 388, 2, 6, 15); lr(L, 100, 389, 2, 5, 15); lp(L, 91, 387, 17); lp(L, 101, 388, 17);
  // 2. lagoon: water, stilt houses, reeds
  blobR(206, 356, 50, 34, [1, 2, 3, 27], 221);
  for (const [x, y] of [[192, 346], [214, 362], [226, 344]]) { lr(L, x - 5, y - 5, 10, 5, 22); lr(L, x - 6, y - 7, 12, 2, 31); lp(L, x - 4, y, 21); lp(L, x + 4, y, 21); }
  for (let k = 0; k < 14; k++) { const x = 160 + hash(k, 1, 223) * 92, y = 330 + hash(k, 2, 223) * 52; if (L.d[Math.round(y) * PW + Math.round(x)] === 24) { lp(L, x, y, 16); lp(L, x, y - 1, 17); } }
  // 3. the great empire: walls, towers with red roofs, a golden-domed palace
  blobR(136, 242, 52, 34, [12, 13, 13], 231);
  for (let a = 0; a < 140; a++) { const t = a / 140 * TAU; lp(L, 136 + Math.cos(t) * 46, 244 + Math.sin(t) * 28, 11); lp(L, 136 + Math.cos(t) * 45, 244 + Math.sin(t) * 27, 10); }
  for (const [x, y] of [[96, 236], [176, 236], [110, 262], [162, 262], [136, 272]]) { lr(L, x - 3, y - 8, 6, 9, 12); lr(L, x - 4, y - 11, 8, 3, 31); lp(L, x, y - 12, 32); }
  lr(L, 124, 226, 24, 16, 6); lr(L, 124, 226, 24, 1, 13); for (let j = 0; j < 8; j++) lr(L, 136 - j, 218 + j, j * 2 + 1, 1, j < 3 ? 41 : 35); lp(L, 136, 216, 35); lr(L, 133, 234, 6, 8, 21);
  // 4. the snowy mountains of the elves: peaks, pines, round houses with green roofs
  for (const [x, y, h, w] of [[40, 150, 58, 34], [84, 120, 70, 40], [132, 146, 52, 30], [60, 172, 34, 22], [114, 176, 30, 20]]) for (let j = 0; j < h; j++) { const hw = j / h * w; for (let i = -hw; i <= hw; i++) lp(L, x + i, y - h + j, j < h * .35 ? (i < 0 ? 6 : 7) : i < -hw * .2 ? 12 : 10); }
  for (let k = 0; k < 18; k++) { const x = 24 + hash(k, 1, 241) * 130, y = 160 + hash(k, 2, 241) * 26; for (let j = 0; j < 7; j++) lr(L, x - (j >> 1), y - 7 + j, (j >> 1) * 2 + 1, 1, j < 2 ? 6 : 25); lp(L, x, y + 1, 21); }
  for (const [x, y] of [[72, 140], [92, 146], [82, 156]]) { lr(L, x - 4, y - 3, 8, 4, 22); lr(L, x - 5, y - 6, 10, 3, 16); lr(L, x - 3, y - 7, 6, 1, 17); lp(L, x, y - 1, 40); }
  // the red-moon rift, beyond the mountains
  for (let y = -40; y <= 40; y++) for (let x = -44; x <= 44; x++) { const d = Math.hypot(x / 44, y / 40); if (d < 1) lp(L, RT.moon.x + x, RT.moon.y + y, d > .86 ? 30 : ramp([34, 33, 34, 20], 1 - d + Math.sin(Math.atan2(y, x) * 5 + d * 9) * .15, x, y)); }
  for (let y = -16; y <= 16; y++) for (let x = -16; x <= 16; x++) if (x * x + y * y <= 256) lp(L, RT.moon.x + x, RT.moon.y - 4 + y, (x + y) < -8 ? 31 : x * x + y * y > 196 ? 32 : 31);
  for (const [x, w, h] of [[-12, 5, 16], [-5, 10, 22], [7, 6, 14]]) { lr(L, RT.moon.x + x, RT.moon.y + 12 - h, w, h, 30); lp(L, RT.moon.x + x + (w >> 1), RT.moon.y + 11 - h, 30); }
  lr(L, RT.moon.x - 14, RT.moon.y + 12, 30, 3, 30);
  // the camp, a compass rose, a few drawn waves and ink trees
  lr(L, RT.start.x - 4, RT.start.y - 3, 9, 4, 22); lp(L, RT.start.x, RT.start.y - 5, 39); lp(L, RT.start.x, RT.start.y - 4, 40);
  { const cx = 236, cy = 440; for (let k = 0; k < 12; k++) { lp(L, cx, cy - k, 21); lp(L, cx, cy + k * .6, 21); lp(L, cx + k * .6, cy, 21); lp(L, cx - k * .6, cy, 21); } lr(L, cx - 1, cy - 14, 3, 3, 31); }
  for (let k = 0; k < 10; k++) { const x = 12 + hash(k, 3, 251) * 240, y = 300 + hash(k, 4, 251) * 140; if (L.d[Math.round(y) * PW + Math.round(x)] === 24) { lp(L, x, y, 15); lp(L, x - 1, y + 1, 15); lp(L, x + 1, y + 1, 15); lp(L, x, y + 2, 21); } }
  RTL.map = L;
  RTL.ronin = { front: ronin('front'), hold: ronin('hold'), nod: ronin('nod') };
}

// ---------------------------------------------------------------- the route: a dotted ink line drawn stop by stop, the party marker moving on it
const PATH = [RT.start, ...RT.stops, RT.moon];
function pathPoint(i, p) { const a = PATH[i], b = PATH[i + 1], mx = (a.x + b.x) / 2 + (b.y - a.y) * .18, my = (a.y + b.y) / 2 - (b.x - a.x) * .18, q = 1 - p; return { x: q * q * a.x + 2 * q * p * mx + p * p * b.x, y: q * q * a.y + 2 * q * p * my + p * p * b.y }; }
function legProgress(i, t) { const s = i < RT.stops.length ? RT.stops[i].at[0] : RT.rift[0]; return seg(t, s, s + 1.1); }
function drawRoute(t) {
  for (let i = 0; i < PATH.length - 1; i++) { const p = legProgress(i, t); if (p <= 0) continue;
    for (let k = 0; k <= 60 * p; k++) { if (k % 4 > 1) continue; const q = pathPoint(i, k / 60); scr.pset(q.x, q.y, i === PATH.length - 2 ? 32 : 31); scr.pset(q.x + 1, q.y, i === PATH.length - 2 ? 32 : 31); } }
  let li = 0; for (let i = 0; i < PATH.length - 1; i++) if (legProgress(i, t) > 0) li = i;
  const m = pathPoint(li, legProgress(li, t));                       // the party: a little straw hat with a flag
  scr.rect(m.x - 4, m.y - 2, 9, 1, 24).rect(m.x - 2, m.y - 4, 5, 2, 23).rect(m.x - 1, m.y - 5, 3, 1, 24); scr.rect(m.x + 4, m.y - 11, 1, 9, 21).rect(m.x + 5, m.y - 11, 4, 3, 31);
  RT.stops.forEach(s => { const lt = t - s.at[0] - 1.0; if (lt < 0) return; const r = lt < .25 ? Math.round(3 + lt * 16) : 6 + (cyc(t * 3, 2) ? 1 : 0);
    scr.circ(s.x, s.y, r + 1, 30).circ(s.x, s.y, r, 31); scr.text(s.x, s.y - 2, String(s.n), 6, { align: 'center' }); });
}
function label(s, t) {                                               // a banner with the village's name, typed
  const lt = t - s.at[0] - .9; if (lt < 0) return; const n = Math.ceil(ACCENTS(s.name).length * clamp(lt / .5)), w = Pixel.textWidth(s.name, 1) + 16, x0 = Math.round(clamp(s.x - w / 2, 4, PW - w - 4)), y0 = s.y + 18;
  scr.rect(x0 - 1, y0 - 1, w + 2, 13, 30).rect(x0, y0, w, 11, 41).rect(x0, y0 + 10, w, 1, 23); scr.tri(x0 - 6, y0 + 5, x0, y0, x0, y0 + 10, 31); scr.tri(x0 + w + 5, y0 + 5, x0 + w - 1, y0, x0 + w - 1, y0 + 10, 31);
  say(x0 + 8, y0 + 3, s.name, 30, { scale: 1, n });
}
function keyGlow(t) {                                                // the key, at the elves
  const s = RT.stops[3], lt = t - s.key; if (lt < 0 || t >= RT.back[0]) return;
  const kx = s.x + 20, ky = s.y - 22, b = Math.min(1, lt * 3);
  scr.dither(.35 * b).circ(kx, ky, 12 + Math.sin(t * 5) * 2, 40).dither(); scr.circ(kx - 3, ky, 4, 35).circ(kx - 3, ky, 2, 24); scr.rect(kx + 1, ky - 1, 9, 2, 35).rect(kx + 6, ky + 1, 2, 3, 35).rect(kx + 9, ky + 1, 1, 2, 35); scr.pset(kx - 4, ky - 1, 42);
  if (lt < .9) for (let k = 0; k < 10; k++) { const a = k * TAU / 10 + lt * 2, r = 6 + lt * 26; scr.dither(1 - lt / .9).pset(kx + Math.cos(a) * r, ky + Math.sin(a) * r, 42).dither(); }
  if (lt > .4) { scr.rect(kx - 22, ky - 22, 46, 11, 30).rect(kx - 21, ky - 21, 44, 9, 40); say(kx + 1, ky - 19, '¡LA LLAVE!', 30, { scale: 1, align: 'center' }); }
}
function sceneMap(t) {
  scr.px.set(RTL.map.d.map(v => v === 255 ? 24 : v));
  const sw = (t * .8) % TAU; for (let k = 0; k < 24; k++) { const a = sw + k * TAU / 24, r = 24 + (k % 3) * 8; scr.pset(RT.moon.x + Math.cos(a) * r, RT.moon.y + Math.sin(a) * r * .9, k % 2 ? 33 : 32); }   // the rift turns
  drawRoute(t); RT.stops.forEach(s => label(s, t)); keyGlow(t);
  if (t >= RT.overview[0] && t < RT.stops[0].at[0] + .8) { scr.rect(28, 12, 214, 17, 30).rect(29, 13, 212, 15, 41); say(PW / 2, 18, 'RUTA A LA LUNA ROJA', 31, { scale: 1, align: 'center', n: Math.ceil(19 * seg(t, RT.overview[0], RT.overview[0] + .6)) }); }
  if (t >= RT.rift[0] + .6 && t < RT.back[0]) { const b = cyc(t * 4, 2); scr.rect(RT.moon.x - 54, RT.moon.y + 46, 108, 12, 30).rect(RT.moon.x - 53, RT.moon.y + 47, 106, 10, b ? 31 : 32); say(RT.moon.x, RT.moon.y + 50, 'DIMENSI^ON LUNA ROJA', 42, { scale: 1, align: 'center' }); }
}

// ---------------------------------------------------------------- the hook: the red-moon rift, a question, from frame 0
function sceneHook(t) {
  const px = scr.px, cx = PW / 2, cy = 210;
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) { const dx = x - cx, dy = (y - cy) * .8, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
    const v = Math.sin(a * 3 + d * .06 - t * 4) * .5 + .5 + vnoise(x * .03, y * .03 + t, 261) * .4 - d / 300;
    px[y * PW + x] = d < 58 ? 31 : v > .95 ? 31 : v > .7 ? 32 : v > .45 ? 33 : v > .25 ? 34 : 20; }
  for (let y = -58; y <= 58; y++) for (let x = -58; x <= 58; x++) { const d = Math.hypot(x, y); if (d > 58) continue; scr.pset(cx + x, cy + y, (x + y) < -40 ? 31 : d > 52 ? 32 : vnoise((cx + x) * .1, (cy + y) * .1, 262) > .64 ? 32 : 31); }
  for (const [x, w, h] of [[-38, 14, 44], [-20, 26, 62], [10, 16, 40], [28, 10, 30]]) { scr.rect(cx + x, cy + 40 - h, w, h, 30); scr.tri(cx + x, cy + 40 - h, cx + x + w, cy + 40 - h, cx + x + w / 2, cy + 40 - h - 10, 30); }
  scr.rect(cx - 50, cy + 40, 100, 8, 30);
  for (let k = 0; k < 30; k++) { const a = k * 2.4 + t * 3, r = 70 + ((k * 37 + t * 60) % 120); scr.pset(cx + Math.cos(a) * r, cy + Math.sin(a) * r * .8, k % 3 ? 31 : 40); }
  const pop = 1 + Math.max(0, 1 - t * 4) * 0;                        // the words are there from the very first frame
  say(cx, 64, '¿C^OMO ENTRAR', 41, { scale: 3, align: 'center', outline: 30 }); say(cx, 92, 'A LA LUNA ROJA?', 41, { scale: 3, align: 'center', outline: 30 });
  if (t > .8) say(cx, 330, '4 ALDEAS. 1 LLAVE.', 6, { scale: 2, align: 'center', outline: 30, n: Math.ceil(18 * seg(t, .8, 1.4)) });
}

// ---------------------------------------------------------------- the camp: night, a fire, the party around the map
const CAMP_PARTY = [['healer', 64], ['mage', 81], ['hero', 99], ['archer', 166], ['knight', 179]];   // all six in the close shot (x 48..183), round the rock
const CAMP_VIEW = { k: 2, x: 52, y: 236 }, ROCK = 124, RONIN_X = 149;
function sceneCamp(t) {
  const px = scr.px; for (let y = 0; y < PH; y++) { const v = y / PH * 2.6; for (let x = 0; x < PW; x++) px[y * PW + x] = v + bay(x, y) > 1.8 ? 1 : 0; }
  const r = Pixel.mulberry32(271); for (let i = 0; i < 60; i++) { const x = Math.floor(r() * PW), y = Math.floor(r() * 260), tw = cyc(t * 2 + r() * 9, 5); if (tw) scr.pset(x, y, 42); }
  scr.dither(.4).circ(214, 80, 30, 32).dither(); scr.circ(214, 80, 20, 31).circ(209, 76, 6, 32);      // the red moon, already watching
  for (let x = 0; x < PW; x++) { const top = 300 + Math.sin(x * .03) * 14 + vnoise(x * .05, 0, 272) * 20; for (let y = Math.round(top); y < PH; y++) px[y * PW + x] = y < top + 3 ? 26 : ramp([14, 14, 15], .6 - (y - top) / 200 + (hash(x, y, 273) - .5) * .3, x, y); }
  scr.dither(.3).elli(ROCK - 70, CAMP_FEET - 40, 140, 70, 39).dither();                                         // firelight
  for (let k = -6; k <= 6; k++) { const h = (1 - Math.abs(k) / 7) * 18 * (.6 + .6 * vnoise(k * .4, t * 7, 274)); for (let j = 0; j < h; j++) scr.pset(ROCK + 6 + k + Math.round(Math.sin(j * .4 + t * 9) * j / 9), CAMP_FEET - 34 - j, j / h < .3 ? 42 : j / h < .55 ? 40 : j / h < .8 ? 39 : 31); }   // the fire, behind the rock
  scr.rect(ROCK - 3, CAMP_FEET - 34, 18, 3, 22);
  scr.elli(ROCK - 22, CAMP_FEET - 14, 44, 16, 11).elli(ROCK - 20, CAMP_FEET - 16, 40, 12, 12);                  // the flat rock
  scr.rect(ROCK - 16, CAMP_FEET - 22, 32, 9, 24).rect(ROCK - 16, CAMP_FEET - 22, 32, 1, 23).rect(ROCK - 10, CAMP_FEET - 18, 5, 2, 31).rect(ROCK + 2, CAMP_FEET - 20, 4, 3, 16).rect(ROCK + 10, CAMP_FEET - 21, 3, 3, 6);   // the map on it
  CAMP_PARTY.forEach(([k, x], i) => { const cheer = t >= RT.go && k === 'hero'; shadow(x, CAMP_FEET, 8); blit(cheer ? SPR.hero.cheer : SPR[k].stand, x - (x > 140 ? SW - 1 - SX : SX), CAMP_FEET - SFY - (t >= RT.go ? cyc(t * 3 + i, 2) : 0), x > 140); });
  const rx = RONIN_X, pose = t >= RT.back[0] ? 'front' : 'hold'; shadow(rx, CAMP_FEET, 9); blit(RTL.ronin[pose], rx - RX, CAMP_FEET - RF);
  glow(rx, CAMP_FEET - 22, 4 + Math.sin(t * 3), .6); gemSmall(rx, CAMP_FEET - 22);
  RT.say.forEach(b => { if (t < b.at || t >= b.to) return; const n = Math.ceil(ACCENTS(b.s).length * seg(t, b.at, b.at + .6)), x = b.who === 'ronin' ? rx : 98, cx = CAMP_VIEW.x + 67;   // bubbles centred in the shot, tails towards the speaker
    if (b.s2) { bubbleN(cx, CAMP_FEET - 78, b.s, n); if (t > b.at + .9) bubbleN(cx, CAMP_FEET - 60, b.s2, Math.ceil(ACCENTS(b.s2).length * seg(t, b.at + .9, b.at + 1.5))); }
    else bubbleN(x + 4, CAMP_FEET - 58, b.s, n); });
}

// ---------------------------------------------------------------- the question at the end
function sceneCTA(t) {
  sceneMap(Math.max(t, RT.rift[1] - .01));
  const px = scr.px; for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) if (B8(x >> 1, y >> 1) < .45) px[y * PW + x] = 30;
  RT.stops.forEach((s, i) => { const lt = t - RT.cta[0] - .3 - i * .25; if (lt < 0) return; const r = 10 + (cyc(t * 2 + i, 2) ? 1 : 0); scr.circ(s.x, s.y, r + 2, 30).circ(s.x, s.y, r, [39, 3, 35, 6][i]); say(s.x, s.y - 4, String(s.n), 30, { scale: 2, align: 'center' }); });
  const a = seg(t, RT.cta[0], RT.cta[0] + .8);
  for (let y = 8; y < 66; y++) for (let x = 0; x < PW; x++) if (y < 62 || B8(x >> 1, y >> 1) < (66 - y) / 4) px[y * PW + x] = 30;   // a dark band behind the question
  scr.rect(0, 62, PW, 1, 31);
  say(PW / 2, 20, '¿QU^E ALDEA', 41, { scale: 3, align: 'center', outline: 30, n: Math.ceil(10 * a) });
  say(PW / 2, 46, 'VISITAR^IAS PRIMERO?', 41, { scale: 2, align: 'center', outline: 30, n: Math.ceil(20 * seg(t, RT.cta[0] + .4, RT.cta[0] + 1.2)) });
  if (t >= RT.cta[0] + 1.6) { const b = cyc(t * 2, 2); scr.rect(36, 420, 198, 26, 30).rect(38, 422, 194, 22, b ? 31 : 32); say(PW / 2, 428, 'COMENTA 1, 2, 3 O 4', 6, { scale: 2, align: 'center' }); }
  if (t >= RT.cta[0] + 2.4) say(PW / 2, 456, 'S^IGUENOS: SE VIENE LA PARTE 4', 41, { scale: 1, align: 'center', outline: 30 });
}

// ---------------------------------------------------------------- frame
const rtA = new Uint8Array(PW * PH);
function rtDraw(t, ctx) {
  scr.reset();
  let view = { k: 1 };
  if (t < RT.hook[1]) sceneHook(t);
  else if (t < RT.toMap[0]) { sceneCamp(t); view = CAMP_VIEW; }
  else if (t < RT.toMap[1]) { sceneCamp(t); rtA.set(scr.px); scr.reset(); sceneMap(t); const p = seg(t, ...RT.toMap), px = scr.px; for (let i = 0; i < px.length; i++) if (B8(i % PW >> 1, (i / PW | 0) >> 1) > p) px[i] = rtA[i]; }
  else if (t < RT.back[0]) { sceneMap(t); const s = RT.stops.find(q => t >= q.at[0] && t < q.at[1]); if (s) { const p = inOutSine(seg(t, s.at[0], s.at[0] + .7)), prev = RT.stops[s.n - 2] || RT.start; view = { k: 2, x: lerp(prev.x, s.x, p) - 67, y: lerp(prev.y, s.y, p) - 120 }; } }
  else if (t < RT.cta[0]) { sceneCamp(t); view = CAMP_VIEW; }
  else sceneCTA(t);
  for (const c of [RT.hook[1], RT.back[0], RT.cta[0]]) { const lt = t - c; if (lt >= 0 && lt < .12) { const px = scr.px; for (let i = 0; i < px.length; i++) if (B8(i % PW >> 1, (i / PW | 0) >> 1) < .5 - lt * 4) px[i] = 42; } }
  const c = scr.render({ palette: PALETTE }); ctx.imageSmoothingEnabled = false;
  if (view.k === 1) ctx.drawImage(c, 0, 0, PW, PH, 0, 0, W, H);
  else { const cw = PW / view.k, ch = PH / view.k; ctx.drawImage(c, Math.round(clamp(view.x, 0, PW - cw)), Math.round(clamp(view.y, 0, PH - ch)), cw, ch, 0, 0, W, H); }
}

// ---------------------------------------------------------------- sound effects, and an optional chiptune track
function rtAudio(ac, out, t0 = 0) {
  { const g = ac.createGain(); g.gain.value = 2.6; g.connect(out); out = g; }
  const at = x => t0 + x, r = Pixel.mulberry32(53);
  const nb = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), nd = nb.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = r() * 2 - 1;
  const noise = (t, dur, f0, f1, gain, type = 'bandpass', q = 1) => { const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = nb; s.loop = true; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(f0, at(t)); f.frequency.exponentialRampToValueAtTime(f1, at(t + dur)); g.gain.setValueAtTime(.0001, at(t)); g.gain.linearRampToValueAtTime(gain, at(t + Math.min(.03, dur * .3))); g.gain.exponentialRampToValueAtTime(.0005, at(t + dur)); s.connect(f).connect(g).connect(out); s.start(at(t), r() * 1.5); s.stop(at(t + dur + .05)); };
  const tone = (t, dur, f0, f1, gain, type = 'square') => { const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f0, at(t)); o.frequency.exponentialRampToValueAtTime(f1, at(t + dur)); g.gain.setValueAtTime(.0001, at(t)); g.gain.linearRampToValueAtTime(gain, at(t + .01)); g.gain.exponentialRampToValueAtTime(.0005, at(t + dur)); o.connect(g).connect(out); o.start(at(t)); o.stop(at(t + dur + .05)); };
  noise(0, 1.8, 200, 1800, .12, 'bandpass', .7); tone(0, 1.6, 60, 40, .2, 'sine'); tone(0, .6, 220, 110, .06, 'sawtooth');            // the rift opens at once
  for (let k = 0; k < 18; k++) tone(.8 + k * (.6 / 18), .03, 1500 + (k % 3) * 120, 1300, .03);                                      // "4 aldeas. 1 llave."
  noise(RT.hook[1] - .1, .3, 2000, 6000, .06);
  for (let t = RT.camp[0]; t < RT.toMap[1]; t += .08 + r() * .2) noise(t, .03, 2500 + r() * 2000, 1400, .02 + r() * .02, 'bandpass', 4);   // the fire
  for (let t = RT.back[0]; t < RT.cta[0]; t += .08 + r() * .2) noise(t, .03, 2500 + r() * 2000, 1400, .02 + r() * .02, 'bandpass', 4);
  RT.say.forEach(b => { const n = ACCENTS(b.s + (b.s2 || '')).length; for (let k = 0; k < n; k += 2) tone(b.at + k * (1.4 / n), .03, b.who === 'hero' ? 900 : 600, b.who === 'hero' ? 800 : 520, .035); });
  noise(RT.toMap[0], .6, 800, 3000, .08, 'bandpass', 1.5); Chip.sfx.select(ac, at(RT.toMap[1]), out, { gain: .12 });               // the map unrolls
  RT.stops.forEach((s, i) => { for (let k = 0; k < 12; k++) noise(s.at[0] + k * .09, .03, 3000, 2000, .015, 'bandpass', 3);           // the pen draws the route
    Chip.sfx.coin(ac, at(s.at[0] + 1.0), out, { gain: .14, pitch: 1 + i * .12 }); for (let k = 0; k < ACCENTS(s.name).length; k += 2) tone(s.at[0] + .9 + k * .5 / ACCENTS(s.name).length, .025, 1400, 1200, .02); });
  Chip.sfx.powerup(ac, at(RT.stops[3].key), out, { gain: .2 }); [1568, 2093, 2637].forEach((f, i) => tone(RT.stops[3].key + .2 + i * .1, .8, f, f, .03, 'triangle'));   // the key
  noise(RT.rift[0], 1.4, 150, 900, .08, 'lowpass'); tone(RT.rift[0] + .6, 1.0, 110, 55, .08, 'sawtooth');                           // the rift
  noise(RT.back[0] - .1, .3, 2000, 6000, .06); Chip.sfx.powerup(ac, at(RT.go), out, { gain: .18 });                                   // ¡en marcha!
  noise(RT.cta[0] - .1, .3, 2000, 6000, .06); [523, 659, 784].forEach((f, i) => tone(RT.cta[0] + i * .12, .4, f, f, .035, 'triangle'));
  RT.stops.forEach((s, i) => Chip.sfx.blip(ac, at(RT.cta[0] + .3 + i * .25), out, { gain: .12, pitch: 1 + i * .15 }));
  Chip.sfx.select(ac, at(RT.cta[0] + 1.6), out, { gain: .12 });
}
const RT_ENV = '@ENV1 { 115, 16, 0 } @ENV3 { 60, 5, 0 } @ENV4 { 127, 60, 85 } @ENV5 { 110, 10, 30 } @ENV6 { 30, 96, 100 } @VIB1 { 24, 12, 25 } @ENV0 @VIB0';
const RT_DRUM = 'O1 C16 R16 O8 V40 C16 R16 O5 V100 C16 R16 O8 V40 C16 R16 O1 V100 C16 O1 C16 O8 V40 C16 R16 O5 V100 C16 R16 O8 V40 C16 C16 V100';
const RT_MUSIC = [
  { at: 0, bpm: 120, tracks: [{ gain: .3, mml: '@0 O1 L1 Q100 @ENV4 A' }, { gain: .14, mml: '@2 O4 L16 Q80 V60 [A >C E A< E C]4' }] },                                         // the hook: tension
  { at: 2.0, bpm: 90, tracks: [{ gain: .24, mml: '@0 O2 L2 Q95 A F G E' }, { gain: .1, pan: -.3, mml: '@2 O4 L8 Q70 V50 @ENV5 [A >C E C<]2 [F A >C< A]1' }] },               // the camp: a quiet plan
  { at: 5.6, bpm: 120, tracks: [                                                                                                                                         // the map: an adventurous march
    { gain: .3, mml: '@0 O2 L8 Q70 [C C G G A A G G | F F >C C< G G D D]3' },
    { gain: .18, mml: '@1 O5 L8 Q85 @ENV4 [C4 E G >C4< B A | G4 F E D2 | E4 G >C D4 C< B | A4 G F G2]1 | [C4 E G >C4< B A | G4 F E D2]1' },
    { gain: .16, pan: .3, mml: `@3 @ENV3 L16 Q40 [ ${RT_DRUM} ]6` },
  ] },
  { at: 17.6, bpm: 120, tracks: [{ gain: .3, mml: '@0 O2 L8 Q75 C C G G A A G G | Q100 C2' }, { gain: .2, mml: '@1 O5 L8 Q85 @ENV4 C C C G4 E G >C | Q100 C2' }, { gain: .16, pan: .3, mml: `@3 @ENV3 L16 Q40 ${RT_DRUM}` }] },
  { at: 20.0, bpm: 96, tracks: [{ gain: .24, mml: '@0 O2 L2 Q95 C <A> F G' }, { gain: .1, pan: -.3, mml: '@2 O4 L16 Q80 V50 @ENV5 [C E G E]2 [C E A E]2 [C F A F]2 [D G B G]2' }] },   // the question
];
function rtMusic(ac, out, t0 = 0) { const g = ac.createGain(); g.gain.value = .35; g.connect(out); for (const s of RT_MUSIC) Chip.play(ac, t0 + s.at, g, s.tracks, { prefix: `T${s.bpm} ${RT_ENV}` }); }
window.__renderAudio = async () => {                                 // ?audio=music | sfx | mix   (default: sound effects only)
  const sr = 48000, oac = new OfflineAudioContext(2, Math.ceil(sr * RT_DUR), sr), part = new URLSearchParams(location.search).get('audio') || 'sfx', m = master(oac);
  if (part !== 'music') rtAudio(oac, m); if (part !== 'sfx') rtMusic(oac, m);
  return encodeWavBase64(await oac.startRendering());
};
