// desierto.js — Pixel Quest Adventure · «El desierto» (aldea 1/4), in the 16-bit Pixel RPG style.
// A battle already lost: the Scorpion King knocks out the party; only the rōnin stands. His menu hesitates on the
// pendant, the palette collapses, a 4-colour memory of his mother, a protected-blue match cut, colour floods back from
// the pendant, level up, LUZ DEL ROMBO, victory, the first Red Moon fragment, the world map, PARTIDA GUARDADA and a
// comment prompt. Deterministic: window.__draw(t). Sound effects only (window.__renderAudio), SRT from SUBS.
'use strict';
const DUR = 32.0;
const TL = {
  strike: .35, koBlink: 1.15, koDone: 1.7,
  menuIn: 4.4, cur: [4.75, 4.95, 5.15], sel1: 5.35, items: 5.45, curPot: 5.6, potSel: 5.85, curEter: 6.2, curPend: 6.5, desc: 6.6,
  beat1: 6.7, beat2: 7.3, c16: 6.85, c8: 7.15, c4: 7.45, mosIn: 7.6, mem: 8.0, memClear: 8.4,
  m1: 8.6, m2: 11.3, back: 14.2, r1: 14.5, flood: 16.4, floodEnd: 17.3,
  lvl: 17.3, hpFill: [17.6, 18.4], tech: 18.6, hop: 19.6, charge: 19.9, beam: 20.4, flash: 20.45, sko: 20.9, gone: 21.6,
  silence: [21.75, 22.4], victory: 22.4, revive: 22.6, stand: 23.0, frag: 23.4, land: 23.9, item: 24.0,
  mapX: 26.0, mapSw: 26.3, mapIn: 26.6, save: 26.75, saved: 27.6, cta: 28.4, ctaCur: [28.9, 29.5, 30.1, 30.7, 31.3], cont: 30.9,
};
const FOOT = 222, PEND = { x: 102, y: 189 };
const PARTY = [   // slot order left → right; the rōnin is the one who stays
  { k: 'archer', name: 'ARQUERO', x: 15, max: 96, hp0: 14, dmg: 14 },
  { k: 'mage', name: 'MAGO', x: 44, max: 84, hp0: 9, dmg: 9 },
  { k: 'hero', name: 'HÉROE', x: 73, max: 120, hp0: 22, dmg: 22 },
  { k: 'ronin', name: 'RŌNIN', x: 102, max: 96, hp0: 39, dmg: 38 },
  { k: 'lyra', name: 'LYRA', x: 131, max: 90, hp0: 12, dmg: 12 },
  { k: 'knight', name: 'CABALLERO', x: 160, max: 140, hp0: 31, dmg: 31 },
];
const STATUS_ORDER = ['hero', 'mage', 'archer', 'knight', 'lyra', 'ronin'];
const MSGS = [  // top battle-log window [from, to, text]
  [0, 1.55, '¡REY ESCORPIÓN usa AGUIJÓN!'], [1.7, 4.3, '¡Solo queda RŌNIN!'], [19.6, 20.85, '¡LUZ DEL ROMBO!'], [22.4, 23.35, '¡Victoria!'],
];
const MEM_LINES = [[TL.m1, TL.m2 - .2, 'Si un día te pierdes, busca su luz.'], [TL.m2, TL.back, 'Nunca estarás solo, mi niño.']];
const RONIN_LINE = [TL.r1, 17.0, 'Madre... guíame.'];
// Subtitles = every line of text that reads as speech or narration (burned in; exported as subtitles_es.srt)
const SUBS = [
  ...MSGS.map(([a, b, s]) => ({ a, b, s })),
  { a: TL.items, b: TL.potSel + .4, s: 'Poción ×0' }, { a: TL.potSel, b: TL.curEter, s: 'No te quedan.' }, { a: TL.desc, b: TL.mosIn, s: 'Colgante azul: un regalo de su madre.' },
  ...MEM_LINES.map(([a, b, s]) => ({ a, b, s: 'Madre: ' + s })), { a: RONIN_LINE[0], b: RONIN_LINE[1], s: 'Rōnin: ' + RONIN_LINE[2] },
  { a: TL.lvl, b: TL.hop, s: '¡RŌNIN sube al nivel 13! Nueva técnica: LUZ DEL ROMBO' },
  { a: TL.item, b: TL.mapX, s: 'Obtuviste: FRAGMENTO DE LUNA ROJA (1/4)' },
  { a: TL.save, b: TL.cta, s: 'Partida guardada · Aldea del desierto 1/4' },
  { a: TL.cta, b: DUR, s: '¿A qué aldea vamos ahora? 2 Laguna · 3 Imperio · 4 Montes élficos. ¡Comenta 2, 3 o 4!' },
];

// ———————————————————————————————————————— sprites (cached) ————————————————————————————————————————
const SPR = {};
for (const p of PARTY) SPR[p.k] = { idle: [0, 1, 2].map(f => mkFig(p.k, 'idle', f)), kneel: mkFig(p.k, 'kneel', 0) };
SPR.ronin.cast = [0, 1].map(f => mkFig('ronin', 'cast', f));
const PORT = { sad: portraitRonin('sad'), resolve: portraitRonin('resolve') };
const WHITE = new Uint8Array(256).fill(C.white); WHITE[T] = T;

// ———————————————————————————————————————— the desert (cached) ————————————————————————————————————————
const BG = (() => {
  const f = new FB();
  f.gradV(0, 0, W, 122, [C.blue, C.blue, C.cyan, C.silver, C.sand]);
  const sx = 140, sy = 38;                                                     // sun: Bayer rings of index stepping
  for (let y = 0; y < 122; y++) for (let x = 0; x < W; x++) { const d = Math.hypot(x - sx, y - sy); if (d < 30 && bayer(x, y) < (1 - d / 30) * .9) f.px(x, y, LIGHT[f.get(x, y)]); }
  f.disc(sx, sy, 7, C.yellow); f.disc(sx, sy, 5, C.white);
  const mesa = (x0, x1, top, base) => { for (let x = x0; x <= x1; x++) { const edge = Math.min(x - x0, x1 - x); const tp = top + (edge < 6 ? 6 - edge : 0) + Math.round(hash(x, 7) * 1.4); for (let y = tp; y <= base; y++) f.px(x, y, edge < 6 && x - x0 < x1 - x ? C.clay : (y - tp) % 5 === 0 ? C.rust : y < tp + 2 ? C.tan : C.clay); } };
  mesa(-8, 46, 92, 124); mesa(112, 188, 86, 124); mesa(60, 84, 104, 124);
  for (let y = 108; y < 124; y++) for (let x = 0; x < W; x++) if (bayer(x, y) < (y - 108) / 22) f.px(x, y, C.tan);   // haze over the mesas
  for (let x = 0; x < W; x++) { const top = 118 + Math.round(4 * Math.sin(x * .045) + 2 * Math.sin(x * .13 + 1)); for (let y = top; y < 140; y++) f.px(x, y, y === top ? C.sand : C.tan); }
  f.gradV(0, 132, W, 188, [C.tan, C.tan, C.sand, C.sand, C.tan]);
  for (let k = 0; k < 18; k++) { const yb = 140 + k * 10 + (k % 2) * 3, ph = hash(k, 3) * 6; for (let x = 0; x < W; x++) { const y = Math.round(yb + 2 * Math.sin(x * (.06 + k * .002) + ph)); if (hash(x, k) < .8) { f.px(x, y, DARK[f.get(x, y)] === C.brown ? C.brown : C.clay); f.px(x, y - 1, C.sand); } } }
  // a cactus, bleached bones, small stones
  const cx = 162, cy = 150; for (let y = 0; y < 18; y++) { f.px(cx, cy - y, C.green); f.px(cx + 1, cy - y, C.dgreen); f.px(cx - 1, cy - y, C.lime); }
  for (let y = 0; y < 6; y++) { f.px(cx - 4, cy - 8 - y, C.green); f.px(cx + 4, cy - 6 - y, C.dgreen); } f.hline(cx - 4, cx - 1, cy - 8, C.green); f.hline(cx + 1, cx + 4, cy - 6, C.dgreen);
  f.oval(18, 150, 4, 3, [C.steel, C.silver, C.white]); f.px(17, 150, C.ink); f.px(19, 150, C.ink);
  for (let i = 0; i < 4; i++) f.line(24 + i * 3, 147, 25 + i * 3, 153, C.silver);
  for (let i = 0; i < 26; i++) { const x = Math.floor(hash(i, 11) * W), y = 150 + Math.floor(hash(i, 12) * 160); f.px(x, y, C.brown); f.px(x + 1, y, C.tan); }
  return f;
})();

// ———————————————————————————————————————— memory: courtyard under the cherry tree (90×160, 4 shades) ————————————————————————————————————————
const MW = 90, MH = 160, MPEN = { x: 51, y: 94 };
const MEMBG = (() => {
  const f = new FB(MW, MH);
  f.gradV(0, 0, MW, 60, [GL, GW, GW]);
  f.rect(0, 52, MW, 52, GW); for (let x = 0; x < MW; x += 8) f.vline(x, 52, 103, GL); for (let y = 52; y < 104; y += 10) f.hline(0, MW, y, GL);   // shoji
  f.rect(0, 44, MW, 6, GK); f.hline(0, MW, 50, GD); for (let x = 2; x < MW; x += 6) f.px(x, 49, GD);                                              // eaves
  f.rect(0, 104, MW, 18, GD); for (let x = 0; x < MW; x += 11) f.vline(x, 104, 121, GK); f.hline(0, MW, 104, GL);                               // engawa
  f.rect(0, 122, MW, 38, GK);
  for (let y = 0; y < 106; y++) { const x = Math.round(9 + Math.sin(y * .05) * 3 - (y < 40 ? (40 - y) * .25 : 0)); f.hline(x - 2, x + 2, 106 - y, GK); }   // trunk
  f.line(10, 50, 34, 28, GK); f.line(9, 40, -4, 26, GK);
  for (let i = 0; i < 150; i++) {                                              // blossom clusters, shaded from the upper left
    const bx = Math.round(-6 + hash(i, 41) * 64), by = Math.round(2 + hash(i, 42) * 40 + Math.max(0, bx - 30) * .3), r = 2 + Math.floor(hash(i, 43) * 3);
    if (Math.hypot((bx - 22) / 34, (by - 22) / 24) > 1) continue;
    for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) { if (x * x + y * y > r * r + 1) continue; f.px(bx + x, by + y, x + y < -r * .6 ? GW : x + y > r * .9 ? GD : GL); }
  }
  for (let i = 0; i < 40; i++) f.px(Math.round(hash(i, 44) * 56), Math.round(4 + hash(i, 45) * 40), GW);
  return f;
})();
function drawMemory(t) {
  const f = new FB(MW, MH); f.blit(MEMBG, 0, 0);
  for (let i = 0; i < 16; i++) {                                               // falling petals
    const u = mod(t * (.09 + hash(i, 1) * .06) + hash(i, 2), 1), x = Math.round(mod(hash(i, 3) * 120 + u * 30 + Math.sin(t * 2 + i) * 3, 110) - 10), y = Math.round(u * 125);
    f.px(x, y, i % 3 ? GW : GL); if (i % 4 === 0) f.px(x + 1, y, GL);
  }
  memMother(f, 38, 116, t); memChild(f, 64, 116, t);
  for (let r = 3; r < 10; r++) for (let a = 0; a < 40; a++) {                 // the only colour: the pendant's dithered glow
    const x = Math.round(MPEN.x + Math.cos(a / 40 * 6.283) * r), y = Math.round(MPEN.y + Math.sin(a / 40 * 6.283) * r);
    if (bayer(x, y) < (1 - r / 10) * (.55 + .2 * Math.sin(t * 5))) f.px(x, y, r < 6 ? C.pb : C.pd);
  }
  pendant(f, MPEN.x, MPEN.y);
  for (const [a, b, s] of MEM_LINES) if (t >= a && t < b) {                  // light box, dark text, native half resolution
    const bx = 3, by = 122, bw = 84, bh = 35;
    win(f, 3, by - 10, 28, 12, 'gb'); text(f, 'MAMÁ', 7, by - 7, GK);
    win(f, bx, by, bw, bh, 'gb');
    const r = typed(f, s, bx + 4, by + 5, bw - 8, t - a, 26, GK, null, 9);
    if (r.n >= r.total && Math.floor(t * 3) % 2 === 0) text(f, '▼', bx + bw - 9, by + bh - 8, GD);
  }
  return f;
}

// ———————————————————————————————————————— world map (cached) ————————————————————————————————————————
const VIL = [
  { n: 1, name: 'DESIERTO', x: 58, y: 206 }, { n: 2, name: 'LAGUNA', x: 124, y: 160 },
  { n: 3, name: 'IMPERIO', x: 54, y: 108 }, { n: 4, name: 'MONTES ÉLFICOS', x: 120, y: 54 },
];
const MOON = { x: 90, y: 14 };
const MAP = (() => {
  const f = new FB();
  const n2 = (x, y) => Math.sin(x * .09 + y * .02) * 4 + Math.sin(x * .23 + 2) * 2;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const yy = y + n2(x, y), bx = bayer(x, y); let c;
    if (yy < 26) c = bx < yy / 40 ? C.plum : C.ink;
    else if (yy < 84) c = bx < .35 ? C.silver : C.steel;
    else if (yy < 140) c = bx < .3 ? C.lime : C.green;
    else if (yy < 190) c = bx < .3 ? C.lime : C.green;
    else c = bx < .45 ? C.sand : C.tan;
    f.px(x, y, c);
  }
  for (let i = 0; i < 26; i++) { const x = 8 + hash(i, 21) * 170, y = 30 + hash(i, 22) * 46, h = 8 + hash(i, 23) * 10;   // snowy peaks
    for (let j = 0; j < h; j++) for (let k = -j; k <= j; k++) f.px(x + k * .9, y + j, j < h * .4 ? C.white : k < 0 ? C.silver : C.slate); }
  for (let i = 0; i < 70; i++) { const x = hash(i, 31) * W, y = 88 + hash(i, 32) * 96; if (Math.hypot(x - 124, (y - 166) * 1.6) < 40 || Math.hypot(x - 54, y - 108) < 16) continue; f.disc(x, y, 2, C.dgreen); f.px(x - 1, y - 1, C.green); }   // forests
  for (let y = -22; y <= 22; y++) for (let x = -40; x <= 40; x++) { const d = Math.hypot(x / 40, y / 22); if (d > 1) continue; f.px(124 + x, 166 + y, d > .9 ? C.sand : d > .8 ? C.cyan : bayer(x, y) < .2 ? C.cyan : C.blue); }   // lagoon
  for (let k = 0; k < 14; k++) { const yb = 200 + k * 9; for (let x = 0; x < W; x += 1) if (hash(x, k + 50) < .6) f.px(x, yb + Math.round(2 * Math.sin(x * .1 + k)), C.clay); }   // dunes
  for (let r = 9; r < 22; r++) for (let a = 0; a < 90; a++) { const x = Math.round(MOON.x + Math.cos(a / 90 * 6.283) * r), y = Math.round(MOON.y + Math.sin(a / 90 * 6.283) * r); if (bayer(x, y) < (1 - (r - 9) / 13) * .6) f.px(x, y, C.md); }
  f.oval(MOON.x, MOON.y, 9, 9, [C.md, C.mr, C.ml]);
  // the route: a dotted path desert → lagoon → empire → elves → moon
  const route = [VIL[0], VIL[1], VIL[2], VIL[3], { x: MOON.x, y: MOON.y + 10 }];
  for (let i = 0; i < route.length - 1; i++) { const a = route[i], b = route[i + 1], n = Math.hypot(b.x - a.x, b.y - a.y) / 3;
    for (let k = 1; k < n; k++) { const u = k / n, x = lerp(a.x, b.x, u) + Math.sin(u * 3.14) * 8, y = lerp(a.y, b.y, u); if (k % 2) { f.px(x + 1, y + 1, C.ink); f.px(x, y, C.white); } } }
  // villages
  const hut = (x, y, wall, roof) => { f.rect(x - 3, y - 3, 7, 4, wall); f.rect(x - 4, y - 5, 9, 2, roof); f.px(x, y - 1, C.ink); };
  hut(VIL[0].x - 6, VIL[0].y + 2, C.sand, C.clay); hut(VIL[0].x + 5, VIL[0].y, C.sand, C.rust); hut(VIL[0].x, VIL[0].y + 6, C.tan, C.clay);
  hut(VIL[1].x - 5, VIL[1].y + 2, C.brown, C.dbrown); hut(VIL[1].x + 5, VIL[1].y + 3, C.brown, C.dbrown);
  const ex = VIL[2].x, ey = VIL[2].y; f.rect(ex - 12, ey - 4, 25, 9, C.silver); f.hline(ex - 12, ex + 12, ey - 4, C.white);
  for (const tx of [-12, 0, 12]) { f.rect(ex + tx - 2, ey - 12, 5, 9, C.silver); f.rect(ex + tx - 3, ey - 15, 7, 3, C.red); f.px(ex + tx, ey - 16, C.amber); }
  f.rect(ex - 1, ey + 1, 3, 4, C.ink);
  hut(VIL[3].x - 5, VIL[3].y + 3, C.green, C.dgreen); hut(VIL[3].x + 5, VIL[3].y + 1, C.green, C.dgreen); f.disc(VIL[3].x + 11, VIL[3].y - 4, 1, C.amber);
  f.outline();
  return f;
})();

// ———————————————————————————————————————— UI pieces ————————————————————————————————————————
const hpOf = (p, t) => {
  if (t < TL.strike + .25) return p.hp0;
  if (p.k === 'ronin' && t >= TL.hpFill[0]) return Math.round(lerp(1, 120, ss(TL.hpFill[0], TL.hpFill[1], t)));
  if (t < TL.stand || p.k === 'ronin') { const u = ss(TL.strike + .25, TL.strike + 1.05, t); return Math.round(lerp(p.hp0, p.hp0 - p.dmg, u)); }
  return Math.round(lerp(0, Math.round(p.max * .3), ss(TL.stand, TL.stand + .6, t)));
};
const roninMax = t => t >= TL.lvl ? 120 : 96;
const isKO = (p, t) => p.k !== 'ronin' && t >= TL.koDone && t < TL.stand;
function statusWin(fb, t) {
  win(fb, 2, 236, 176, 80);
  STATUS_ORDER.forEach((k, i) => {
    const p = PARTY.find(q => q.k === k), x = 9 + (i % 2) * 86, y = 244 + Math.floor(i / 2) * 24, hp = hpOf(p, t), max = k === 'ronin' ? roninMax(t) : p.max;
    const ko = isKO(p, t), low = k === 'ronin' && hp <= 1 && t < TL.hpFill[0];
    text(fb, p.name, x, y, ko ? C.slate : C.white, C.night);
    if (ko) text(fb, 'KO', x + 66, y, C.red, C.night);
    bar(fb, x + 1, y + 11, 44, hp / max, low ? C.red : hp / max < .3 ? C.amber : C.lime, low ? C.crimson : hp / max < .3 ? C.orange : C.green);
    const s = String(hp), blink = low && Math.floor(t * 4) % 2;
    text(fb, s, x + 74 - textW(s), y + 10, ko ? C.slate : blink ? C.red : C.white, C.night);
  });
}
function topMsg(fb, s, t) {
  const w = Math.min(176, Math.max(90, textW(s) + 18)), x = Math.round((W - w) / 2);
  win(fb, x, 4, w, 18); const n = Math.floor(t * 45);
  text(fb, s.slice(0, n), x + Math.round((w - textW(s)) / 2), 10, C.white, C.night);
}
const slideY = (t, t0, y1) => Math.round(y1 + (1 - eo(clamp((t - t0) / .3, 0, 1))) * (H - y1));
function commandMenu(fb, t) {
  const y = slideY(t, TL.menuIn, 236);
  win(fb, 2, y, 84, 80); win(fb, 88, y, 90, 80);
  const opts = ['ATACAR', 'TÉCNICA', 'OBJETO', 'HUIR'], ci = t < TL.cur[0] ? 0 : t < TL.cur[1] ? 1 : t < TL.cur[2] ? 2 : 2;
  const sel = [0, 1, 2, 2][[TL.cur[0], TL.cur[1], TL.cur[2]].filter(a => t >= a).length];
  opts.forEach((o, i) => text(fb, o, 22, y + 10 + i * 16, i === sel && t >= TL.sel1 ? C.yellow : C.white, C.night));
  hand(fb, 8, y + 10 + sel * 16, t, t < TL.sel1);
  const p = PARTY[3]; text(fb, 'RŌNIN', 96, y + 10, C.white, C.night); text(fb, 'NV 12', 140, y + 10, C.steel, C.night);
  text(fb, 'HP', 96, y + 28, C.silver, C.night); bar(fb, 112, y + 29, 58, 1 / 96, C.red, C.crimson);
  text(fb, '1/96', 96, y + 42, Math.floor(t * 4) % 2 ? C.red : C.white, C.night); text(fb, 'MP 0', 140, y + 42, C.steel, C.night);
  void ci; void p;
}
function itemMenu(fb, t) {
  win(fb, 2, 236, 176, 80); text(fb, 'OBJETOS', 10, 243, C.yellow, C.night);
  const row = t < TL.curEter ? 0 : t < TL.curPend ? 1 : 2, hes = t >= TL.curPend + .1;
  const items = [['Poción', '×0', false], ['Éter', '×0', false], ['Colgante azul', '×1', true]];
  items.forEach(([n, q, ok], i) => { const y = 257 + i * 13; text(fb, n, 32, y, ok ? (row === i ? C.yellow : C.white) : C.slate, C.night); text(fb, q, 160, y, ok ? C.white : C.slate, C.night); });
  pendant(fb, 25, 295, false);
  hand(fb, 13, 257 + row * 13, t, !hes);
  fb.hline(10, 170, 298, C.blue);
  if (t >= TL.potSel && t < TL.curEter) text(fb, 'No te quedan.', 10, 303, Math.floor(t * 8) % 2 ? C.red : C.pink, C.night);
  if (t >= TL.desc) typed(fb, 'Un regalo de su madre.', 10, 303, 160, t - TL.desc, 34, C.silver, C.night);
}
function dialogBox(fb, port, s, t) {
  win(fb, 2, 240, 176, 76);
  fb.rect(8, 251, 34, 34, C.ink); fb.gradV(9, 252, 32, 32, [C.navy, C.night]); fb.blit(port, 9, 252);
  text(fb, 'RŌNIN', 9, 290, C.yellow, C.night);
  const r = typed(fb, s, 50, 254, 120, t, 30, C.white, C.night);
  if (r.n >= r.total && Math.floor(t * 3) % 2 === 0) text(fb, '▼', 164, 302, C.white);
}
function levelWin(fb, t) {
  const y = slideY(t, TL.lvl, 236); win(fb, 2, y, 176, 80);
  text(fb, '¡RŌNIN sube al nivel 13!', 10, y + 9, Math.floor((t - TL.lvl) * 8) % 4 === 0 && t < TL.lvl + 1 ? C.white : C.yellow, C.night);
  const hp = hpOf(PARTY[3], t);
  text(fb, 'HP', 10, y + 24, C.silver, C.night); bar(fb, 26, y + 25, 70, hp / 120, C.lime, C.green); text(fb, hp + '/120', 104, y + 24, C.white, C.night);
  const st = ss(TL.hpFill[0], TL.hpFill[1], t);
  text(fb, 'FUE ' + Math.round(lerp(41, 48, st)), 10, y + 38, C.white, C.night); text(fb, 'ESP ' + Math.round(lerp(22, 35, st)), 64, y + 38, C.white, C.night); text(fb, 'VEL ' + Math.round(lerp(30, 33, st)), 118, y + 38, C.white, C.night);
  if (t >= TL.tech) { text(fb, 'Nueva técnica:', 10, y + 54, C.silver, C.night); typed(fb, 'LUZ DEL ROMBO', 82, y + 54, 90, t - TL.tech, 30, C.pc, C.pd); pendant(fb, 166, y + 58, false); }
}
function itemWin(fb, t) {
  const y = 136; win(fb, 6, y, 168, 44);
  text(fb, 'Obtuviste:', 14, y + 8, C.silver, C.night);
  typed(fb, 'FRAGMENTO DE LUNA ROJA', 14, y + 20, 150, t - TL.item - .15, 40, C.ml, C.md);
  if (t > TL.item + .8) text(fb, '(1/4)', 140, y + 32, C.yellow, C.night);
}
function bigNumber(fb, s, x, y, col) { textOutlined(fb, s, Math.round(x - textW(s) / 2), Math.round(y), col, C.ink, 1); }

// ———————————————————————————————————————— battle ————————————————————————————————————————
function drawFragment(fb, x, y, spin) {
  const s = Math.abs(Math.cos(spin)), side = Math.cos(spin) > 0;
  for (let j = -7; j <= 7; j++) { const hw = (7 - Math.abs(j)) / 7 * 5 * Math.max(.2, s); for (let i = Math.round(-hw); i <= Math.round(hw); i++) fb.px(x + i, y + j, j > 2 ? C.md : (i < 0) === side ? C.ml : C.mr); }
  fb.px(x, y - 7, C.ink); fb.px(x, y + 8, C.ink); for (let j = -6; j <= 7; j++) { const hw = Math.round((7 - Math.abs(j)) / 7 * 5 * Math.max(.2, s)) + 1; fb.px(x - hw, y + j, C.ink); fb.px(x + hw, y + j, C.ink); }
  if (Math.floor(spin * 2) % 3 === 0) { fb.px(x - 1, y - 3, C.white); fb.px(x - 1, y - 4, C.white); }
}
function shakeAt(t) {
  for (const h of [TL.strike, TL.flash]) { const k = Math.floor((t - h) * 30); if (k >= 0 && k < 8) return [3, -3, 2, -2, 2, -1, 1, -1][k]; }
  return 0;
}
function drawBattle(fb, t) {
  fb.blit(BG, 0, 0);
  // Scorpion King
  const alive = t < TL.gone, blinkOff = t >= TL.sko && Math.floor((t - TL.sko) * 12) % 2 === 1;
  if (alive) {
    const strike = t < TL.strike - .15 ? 0 : t < TL.strike ? (t - (TL.strike - .15)) / .15 : t < TL.strike + .5 ? 1 - ss(TL.strike + .1, TL.strike + .5, t) : 0;
    for (let y = -6; y <= 6; y++) for (let x = -56; x <= 56; x++) if ((x / 56) ** 2 + (y / 6) ** 2 < 1 && bayer(x + 90, y + 128) < .6) fb.px(90 + x, 128 + y, C.brown);
    const st = { claw: Math.floor(t * 3) % 2, sway: Math.round(Math.sin(t * 2.4) * 2), strike: Math.max(0, strike), bob: Math.floor(t * 2) % 2 };
    const S = drawScorpion(fb, st), hit = (t >= TL.flash && t < TL.flash + .12);
    if (!blinkOff) {
      if (t >= TL.sko + .35) { const u = (t - (TL.sko + .35)) / (TL.gone - TL.sko - .35); for (let y = 0; y < S.h; y++) for (let x = 0; x < S.w; x++) { const c = S.d[y * S.w + x]; if (c !== T && bayer(x, y) > u) fb.px(x, y, c); } }
      else fb.blit(S, 0, 0, false, hit ? WHITE : null);
    }
  }
  // party
  PARTY.forEach((p, i) => {
    let spr, dx = 0, dy = 0, map = null;
    const ko = p.k !== 'ronin' && t >= TL.koDone && t < TL.stand;
    const fr = Math.floor(t * 8 / 3 + i * .7) % 2 === 1 ? 1 : 0;               // breath, slow
    if (p.k === 'ronin') {
      if (t < TL.strike) spr = SPR.ronin.idle[fr];
      else if (t < TL.back) spr = SPR.ronin.kneel;
      else if (t < TL.sko + .4) spr = SPR.ronin.cast[Math.floor(t * 4) % 2];
      else spr = SPR.ronin.idle[fr];
      if (t >= TL.hop && t < TL.hop + .3) dy = -Math.round(Math.sin((t - TL.hop) / .3 * Math.PI) * 6);
    } else {
      spr = ko ? SPR[p.k].kneel : SPR[p.k].idle[p.k === 'hero' ? Math.floor(t * 8) % 3 : fr];
      if (t >= TL.koBlink && t < TL.koDone && Math.floor((t - TL.koBlink) * 12) % 2 === 1) return;
      if (t >= TL.koBlink && t < TL.koDone) spr = SPR[p.k].idle[0];
    }
    if (t >= TL.strike && t < TL.strike + .25) { dy += 2; dx = i % 2 ? 1 : -1; if (t < TL.strike + .07) map = WHITE; }
    for (let x = -8; x <= 8; x++) for (let y = -2; y <= 2; y++) if ((x / 8) ** 2 + (y / 2.2) ** 2 < 1 && bayer(p.x + x, FOOT + y) < .5) fb.px(p.x + x, FOOT + y, C.brown);
    fb.blit(spr, p.x - FIG.cx + dx, FOOT - FIG.foot + dy, false, map);
  });
  // damage numbers
  if (t >= TL.strike + .05 && t < TL.strike + 1.1) PARTY.forEach(p => { const u = t - TL.strike - .05, y = FOOT - 40 - Math.min(8, u * 40) + (u > .2 ? Math.min(3, (u - .2) * 20) : 0); bigNumber(fb, String(p.dmg), p.x, y, C.white); });
  // the pendant raised: protected blue, pulsing rings
  const holding = t >= TL.back && t < TL.sko + .4;
  if (holding) {
    const hopY = t >= TL.hop && t < TL.hop + .3 ? -Math.round(Math.sin((t - TL.hop) / .3 * Math.PI) * 6) : 0, px = PEND.x, py = PEND.y + hopY;
    const charge = ss(TL.charge, TL.beam, t), R = 9 + Math.sin(t * 6) * 1.5 + charge * 8;
    for (let y = -24; y <= 24; y++) for (let x = -24; x <= 24; x++) { const d = Math.hypot(x, y); if (d > R) continue; if (bayer(px + x, py + y) < (1 - d / R) * .7) fb.px(px + x, py + y, d < R * .45 ? C.pc : d < R * .75 ? C.pb : C.pd); }
    if (charge > 0 && t < TL.beam) for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283 + t * 3, r = (1 - mod(t * 2.5 + i * .37, 1)) * 34; fb.px(px + Math.cos(a) * r, py + Math.sin(a) * r, i % 2 ? C.pw : C.pc); }
    pendant(fb, px, py, true);
  }
  // the beam: a chain of rhombi from the pendant to the scorpion
  if (t >= TL.beam && t < TL.sko + .1) {
    const u = ss(TL.beam, TL.beam + .1, t), y0 = PEND.y - 6, y1 = lerp(y0, 96, u);
    for (let y = y0; y >= y1; y -= 1) { const k = (y0 - y), w = 3 + Math.round(2 * Math.sin(k * .35 - t * 30)); fb.hline(PEND.x - w, PEND.x + w, y, k % 9 < 5 ? C.pc : C.pb); fb.hline(PEND.x - 1, PEND.x + 1, y, C.pw); }
    for (let i = 0; i < 18; i++) { const a = hash(i, Math.floor(t * 15)) * 6.283, r = 6 + hash(i, 9) * 20; fb.px(90 + Math.cos(a) * r, 98 + Math.sin(a) * r, i % 2 ? C.pw : C.pc); }
  }
  if (t >= TL.flash + .05 && t < TL.sko + .7) { const u = t - TL.flash - .05; bigNumber(fb, '9999', 90, 66 - Math.min(8, u * 40), C.yellow); }
  // revive sparkles
  if (t >= TL.revive && t < TL.stand + .4) PARTY.forEach((p, i) => { if (p.k === 'ronin') return; for (let k = 0; k < 4; k++) { const ph = mod((t - TL.revive) * 1.6 + k / 4 + i * .13, 1), x = p.x - 6 + hash(i, k) * 12, y = FOOT - 4 - ph * 30; fb.px(x, y, Math.floor(t * 12 + k) % 2 ? C.pw : C.pc); } });
  // the Red Moon fragment
  if (t >= TL.frag) {
    const u = clamp((t - TL.frag) / (TL.land - TL.frag), 0, 1), y = t < TL.land ? lerp(70, 118, u * u) : 118 - Math.abs(Math.sin((t - TL.land) * 7)) * 4 * Math.exp(-(t - TL.land) * 4);
    for (let r = 6; r < 16; r++) for (let a = 0; a < 60; a++) { const x = Math.round(90 + Math.cos(a / 60 * 6.283) * r), yy = Math.round(y + Math.sin(a / 60 * 6.283) * r); if (bayer(x, yy) < (1 - (r - 6) / 10) * .5) fb.px(x, yy, C.md); }
    drawFragment(fb, 90, Math.round(y), t * 4);
  }
}
// palette for the battle: full → collapse steps (despair) → c4 present → flood from the pendant
function battleLut(t) {
  if (t < TL.c16) return [LUT.full];
  if (t < TL.c8) return [LUT.c16];
  if (t < TL.c4) return [LUT.c8];
  if (t < TL.back) return [LUT.c4];
  if (t < TL.flood) return [LUT.c4];
  if (t < TL.floodEnd) { const R = ss(TL.flood, TL.floodEnd, t) * 360; return [LUT.c4, LUT.full, (x, y) => Math.hypot(x - PEND.x, y - PEND.y) < R * (.8 + .4 * bayer(x, y))]; }
  return [LUT.full];
}

// ———————————————————————————————————————— frame ————————————————————————————————————————
const fb = new FB(), out = makeOut(document.getElementById('out'));
function shift(f, dx) { if (!dx) return; const s = f.d.slice(); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) f.d[y * W + x] = s[y * W + clamp(x - dx, 0, W - 1)]; }
function draw(t) {
  fb.clear(C.ink);
  let lut = [LUT.full], mos = 1;
  if (t < TL.mem || (t >= TL.back && t < TL.mapSw)) {
    drawBattle(fb, t); shift(fb, shakeAt(t));
    for (const [a, b, s] of MSGS) if (t >= a && t < b) topMsg(fb, s, t - a + (a === 0 ? .45 : 0));
    if (t < TL.menuIn) statusWin(fb, t);
    else if (t < TL.items) commandMenu(fb, t);
    else if (t < TL.mem) itemMenu(fb, t);
    else if (t < 17.0) { if (t >= RONIN_LINE[0]) dialogBox(fb, PORT.resolve, RONIN_LINE[2], t - RONIN_LINE[0]); else { win(fb, 2, 240, 176, 76); fb.blit(PORT.sad, 9, 252); } }
    else if (t < TL.lvl) statusWin(fb, t);
    else if (t < TL.hop) levelWin(fb, t);
    else statusWin(fb, t);
    if (t >= TL.item && t < TL.mapX + .3) itemWin(fb, t);
    lut = battleLut(t);
    if (t >= TL.mosIn && t < TL.mem) mos = 1 + Math.round(ss(TL.mosIn, TL.mem, t) * 15);
    if (t >= TL.mapX) mos = 1 + Math.round(ss(TL.mapX, TL.mapSw, t) * 13);
  } else if (t < TL.back) {
    fb.blit2x(drawMemory(t), 0, 0);
    lut = [LUT.gb4];
    if (t < TL.memClear) mos = 1 + Math.round((1 - ss(TL.mem, TL.memClear, t)) * 15);
  } else {
    drawMap(fb, t);
    if (t < TL.mapIn) mos = 1 + Math.round((1 - ss(TL.mapSw, TL.mapIn, t)) * 13);
    if (t > DUR - .5) lut = [darken(LUT.full, ss(DUR - .5, DUR - .05, t))];
  }
  // white flashes (palette steps, never alpha)
  if (t >= TL.strike && t < TL.strike + .1) lut = [whiten(LUT.full, t < TL.strike + .067 ? .75 : .5)];
  if (t >= TL.flash && t < TL.flash + .2) lut = [whiten(LUT.full, t < TL.flash + .1 ? .75 : .5)];
  out.present(fb, lut[0], lut[1] || null, lut[2] || null);
  out.mosaic(mos);
  out.show();
}
function drawMap(f, t) {
  f.blit(MAP, 0, 0);
  const sel = t < TL.cta ? -1 : [1, 2, 3, 1, 2][TL.ctaCur.filter(a => t >= a).length - 1] ?? 1;
  VIL.forEach((v, i) => {
    const on = i === sel && Math.floor(t * 6) % 2 === 0;
    if (on) for (let a = 0; a < 40; a++) f.px(v.x + Math.cos(a / 40 * 6.283) * 15, v.y + Math.sin(a / 40 * 6.283) * 11, C.yellow);
    const bx = v.x + (i % 2 ? 14 : -20), by = v.y - 14; f.disc(bx + 3, by + 3, 5, C.ink); f.disc(bx + 3, by + 3, 4, i === 0 && t >= TL.saved ? C.green : C.navy);
    text(f, i === 0 && t >= TL.saved ? '✓' : String(v.n), bx + 1, by, C.white);
  });
  const bob = Math.floor(t * 4) % 2, mx = VIL[0].x + 2, my = VIL[0].y - 16 - bob;   // party marker: the rōnin's hat
  for (let j = 0; j < 4; j++) f.hline(mx - j * 2, mx + j * 2, my + j, j === 3 ? C.dbrown : j % 2 ? C.tan : C.sand); f.rect(mx - 2, my + 4, 5, 3, C.blue); f.px(mx, my + 7, C.pc);
  for (let r = 9; r < 15; r++) for (let a = 0; a < 50; a++) { const x = Math.round(MOON.x + Math.cos(a / 50 * 6.283 + t) * r), y = Math.round(MOON.y + Math.sin(a / 50 * 6.283 + t) * r); if (bayer(x, y) < .25 * Math.sin(t * 3 + r)) f.px(x, y, C.mr); }
  if (t >= TL.mapIn && t < TL.cta) {
    const y = slideY(t, TL.mapIn, 252); win(f, 14, y, 152, 44);
    if (t < TL.saved) { text(f, 'Guardando' + '...'.slice(0, 1 + Math.floor(t * 4) % 3), 24, y + 9, C.white, C.night); f.rect(24, y + 25, 132, 6, C.ink); f.rect(25, y + 26, Math.round(130 * ss(TL.save, TL.saved, t)), 4, C.cyan); }
    else { const s = '¡PARTIDA GUARDADA!'; text(f, s, 90 - Math.round(textW(s) / 2), y + 10, Math.floor((t - TL.saved) * 6) % 4 === 0 && t < TL.saved + .8 ? C.white : C.yellow, C.night); text(f, 'Aldea 1/4 · Desierto', 90 - Math.round(textW('Aldea 1/4 · Desierto') / 2), y + 26, C.silver, C.night); }
  }
  if (t >= TL.cta) {
    const y = slideY(t, TL.cta, 230); win(f, 2, y, 176, 86);
    text(f, '¿A qué aldea vamos ahora?', 10, y + 9, C.yellow, C.night);
    ['2  LAGUNA', '3  IMPERIO', '4  MONTES ÉLFICOS'].forEach((s, i) => text(f, s, 30, y + 25 + i * 13, sel === i + 1 ? C.white : C.steel, C.night));
    if (sel > 0) hand(f, 14, y + 25 + (sel - 1) * 13, t, true);
    f.hline(10, 170, y + 64, C.blue);
    text(f, '¡Comenta 2, 3 o 4!', 90 - Math.round(textW('¡Comenta 2, 3 o 4!') / 2), y + 70, C.white, C.night);
  }
  if (t >= TL.cont && Math.floor(t * 2.5) % 3 !== 2) { const s = 'CONTINUARÁ...'; textOutlined(f, s, 90 - textW(s), 34, (yy) => yy < 2 ? C.white : yy < 5 ? C.silver : C.steel, C.ink, 2); }
}

// ———————————————————————————————————————— sound effects (synthesised, bit-crushed to the era) ————————————————————————————————————————
function sfxEvents() {
  const E = [];
  const add = (t, kind, o = {}) => E.push(Object.assign({ t, kind }, o));
  const typing = (t0, s, cps, pitch, bus = 'snes', step = 2) => { for (let i = 0; i < s.length; i += step) if (s[i] !== ' ') add(t0 + i / cps, 'blip', { f: pitch * (1 + (i % 3) * .06), bus }); };
  add(0, 'wind', { dur: TL.mem });
  typing(-.45, MSGS[0][2], 45, 990); add(TL.strike - .15, 'whoosh'); add(TL.strike, 'hit');
  add(TL.strike + .25, 'hpTick', { dur: .8 });
  for (let k = 0; k < 6; k++) add(TL.koBlink + k / 12 * 2, 'ko');
  typing(MSGS[1][0], MSGS[1][2], 45, 990); add(MSGS[1][0] + .6, 'thud');
  add(TL.menuIn, 'open'); TL.cur.forEach(a => add(a, 'cursor')); add(TL.sel1, 'select');
  add(TL.curPot, 'cursor'); add(TL.potSel, 'buzz'); add(TL.curEter, 'cursor'); add(TL.curPend, 'cursor');
  typing(TL.desc, 'Un regalo de su madre.', 34, 760);
  add(TL.beat1, 'heart'); add(TL.beat2, 'heart');
  add(TL.c16, 'bitdrop', { n: 0 }); add(TL.c8, 'bitdrop', { n: 1 }); add(TL.c4, 'bitdrop', { n: 2 });
  add(TL.mosIn, 'mosaic', { up: true });
  add(TL.mem, 'memAmb', { dur: TL.back - TL.mem });
  for (const [a, , s] of MEM_LINES) typing(a, s, 26, 620, 'gb');
  for (let k = 0; k < 9; k++) add(TL.mem + .4 + k * .62, 'chime', { f: [784, 659, 587, 523, 587, 659, 523, 440, 523][k] });
  add(TL.back, 'cut'); typing(RONIN_LINE[0], RONIN_LINE[2], 30, 420);
  add(TL.flood - .5, 'swell'); add(TL.flood, 'shimmer');
  add(TL.lvl, 'fanfare'); add(TL.hpFill[0], 'hpUp', { dur: TL.hpFill[1] - TL.hpFill[0] }); add(TL.tech, 'learn');
  add(TL.hop, 'hop'); typing(MSGS[2][0], MSGS[2][2], 45, 990); add(TL.charge, 'charge'); add(TL.beam, 'beam'); add(TL.flash, 'blast');
  for (let k = 0; k < 8; k++) add(TL.sko + k / 12 * 2 * .5, 'ko', { f: 300 });
  add(TL.victory, 'victory'); add(TL.revive, 'sparkle'); add(TL.stand, 'stand');
  add(TL.frag, 'fall'); add(TL.land, 'tink'); add(TL.item, 'itemGet');
  add(TL.mapX, 'mosaic', { up: true }); add(TL.mapIn, 'open');
  for (let k = 0; k < 8; k++) add(TL.save + k * .1, 'tick');
  add(TL.saved, 'saved'); add(TL.cta, 'open'); TL.ctaCur.forEach(a => add(a, 'cursor'));
  return E;
}
window.__renderAudio = async () => {
  const sr = 48000, ac = new OfflineAudioContext(2, Math.ceil(sr * DUR), sr);
  const master = ac.createGain(); master.gain.value = .55; master.connect(ac.destination);
  // true silence after the blast: master cut, echo tails included
  master.gain.setValueAtTime(.55, TL.silence[0] - .02); master.gain.linearRampToValueAtTime(0, TL.silence[0]); master.gain.setValueAtTime(0, TL.silence[1] - .01); master.gain.linearRampToValueAtTime(.55, TL.silence[1]);
  const crushCurve = bits => { const n = 4096, c = new Float32Array(n), q = Math.pow(2, bits - 1); for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1; c[i] = Math.round(x * q) / q; } return c; };
  const bus = (bits, echo, pan = 0) => {
    const drive = bits <= 4 ? 6 : 1;                                          // push quiet sounds over the coarse steps, then back down
    const inp = ac.createGain(), sh = ac.createWaveShaper(), post = ac.createGain(); inp.gain.value = drive; post.gain.value = 1 / drive; sh.curve = crushCurve(bits); inp.connect(sh); sh.connect(post);
    const p = ac.createStereoPanner(); p.pan.value = pan; post.connect(p); p.connect(master);
    if (echo) for (const [d, g] of [[.18, .32], [.27, .22], [.37, .15]]) { const dl = ac.createDelay(1), lp = ac.createBiquadFilter(), gg = ac.createGain(); dl.delayTime.value = d; lp.type = 'lowpass'; lp.frequency.value = 3000; gg.gain.value = g; post.connect(dl); dl.connect(lp); lp.connect(gg); gg.connect(master); }
    return inp;
  };
  const B = { snes: bus(8, true), gb: bus(4, false), clean: (() => { const g = ac.createGain(); g.connect(master); return g; })() };
  const pulse = duty => { const n = 32, re = new Float32Array(n), im = new Float32Array(n); for (let k = 1; k < n; k++) im[k] = 2 / (k * Math.PI) * Math.sin(k * Math.PI * duty); return ac.createPeriodicWave(re, im); };
  const PW = { 12: pulse(.125), 25: pulse(.25), 50: pulse(.5) };
  const noiseBuf = (() => { const b = ac.createBuffer(1, sr * 2, sr), d = b.getChannelData(0); let s = 1; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = (s / 2147483647) * 2 - 1; } return b; })();
  const env = (g, t, vol, a, dur) => { g.gain.setValueAtTime(0, Math.max(0, t)); g.gain.linearRampToValueAtTime(vol, t + a); g.gain.exponentialRampToValueAtTime(.0005, t + dur); };
  const tone = (out, t, f0, f1, dur, o = {}) => {
    if (t + dur < 0) return; const osc = ac.createOscillator(), g = ac.createGain();
    if (o.wave === 'tri' || o.wave === 'sine') osc.type = o.wave === 'tri' ? 'triangle' : 'sine'; else osc.setPeriodicWave(PW[o.duty || 25]);
    osc.frequency.setValueAtTime(f0, Math.max(0, t)); if (f1 !== f0) osc.frequency.exponentialRampToValueAtTime(f1, t + dur);
    env(g, t, o.vol ?? .2, o.a ?? .004, dur); osc.connect(g); g.connect(out); osc.start(Math.max(0, t)); osc.stop(t + dur + .05);
  };
  const noise = (out, t, dur, o = {}) => {
    const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = noiseBuf; s.loop = true;
    f.type = o.type || 'lowpass'; f.frequency.setValueAtTime(o.f0 || 4000, t); if (o.f1) f.frequency.exponentialRampToValueAtTime(o.f1, t + dur); f.Q.value = o.q || .7;
    if (o.flat) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(o.vol ?? .2, t + (o.a ?? .3)); g.gain.setValueAtTime(o.vol ?? .2, t + dur - .4); g.gain.linearRampToValueAtTime(0, t + dur); }
    else env(g, t, o.vol ?? .2, o.a ?? .003, dur);
    s.connect(f); f.connect(g); g.connect(out); s.start(t); s.stop(t + dur + .05);
  };
  const S = B.snes, G4 = B.gb, CL = B.clean;
  for (const e of sfxEvents()) {
    const t = e.t; if (t < 0) continue;   // the hook starts mid-sentence: its earlier blips are off-screen
    switch (e.kind) {
      case 'blip': tone(e.bus === 'gb' ? G4 : S, t, e.f, e.f, .035, { duty: e.bus === 'gb' ? 50 : 12, vol: .07 }); break;
      case 'wind': noise(S, t, e.dur, { f0: 500, q: .5, vol: .05, flat: true, a: .05 }); break;
      case 'whoosh': noise(S, t, .16, { f0: 900, f1: 5000, type: 'bandpass', q: 1.5, vol: .25, a: .12 }); break;
      case 'hit': noise(S, t, .35, { f0: 3000, f1: 300, vol: .5 }); tone(S, t, 120, 40, .3, { duty: 50, vol: .35 }); break;
      case 'hpTick': for (let k = 0; k < e.dur / .05; k++) tone(S, t + k * .05, 1400 - k * 30, 1400 - k * 30, .025, { duty: 12, vol: .05 }); break;
      case 'ko': tone(S, t, e.f || 520, (e.f || 520) * .7, .05, { duty: 50, vol: .07 }); break;
      case 'thud': tone(S, t, 90, 50, .2, { duty: 50, vol: .15 }); break;
      case 'open': tone(S, t, 660, 880, .06, { duty: 25, vol: .1 }); break;
      case 'cursor': tone(S, t, 1320, 1320, .03, { duty: 12, vol: .1 }); break;
      case 'select': tone(S, t, 880, 880, .04, { duty: 25, vol: .12 }); tone(S, t + .05, 1320, 1320, .06, { duty: 25, vol: .12 }); break;
      case 'buzz': tone(S, t, 110, 100, .2, { duty: 50, vol: .18 }); tone(S, t + .22, 110, 100, .12, { duty: 50, vol: .14 }); break;
      case 'heart': for (const [d, v] of [[0, .9], [.16, .6]]) { tone(CL, t + d, 62, 40, .18, { wave: 'sine', vol: v, a: .01 }); noise(CL, t + d, .08, { f0: 160, vol: .25 }); } break;
      case 'bitdrop': { const f0 = [700, 520, 380][e.n], bits = [6, 4, 3][e.n]; const bb = bus(bits, false); tone(bb, t, f0, f0 / 3, .28, { duty: 50, vol: .16 }); break; }
      case 'mosaic': noise(S, t, .4, { f0: 600, f1: 6000, type: 'bandpass', q: 2, vol: .12, a: .35 }); break;
      case 'memAmb': noise(G4, t, e.dur, { f0: 700, q: .4, vol: .035, flat: true }); break;
      case 'chime': tone(G4, t, e.f, e.f, .5, { wave: 'tri', vol: .05, a: .01 }); break;
      case 'cut': tone(S, t, 2000, 2000, .02, { duty: 12, vol: .06 }); break;
      case 'swell': noise(S, t, .5, { f0: 300, f1: 4000, vol: .14, a: .48 }); break;
      case 'shimmer': [0, 4, 7, 12, 16, 19, 24, 28].forEach((s, k) => tone(S, t + k * .07, 523 * Math.pow(2, s / 12), 523 * Math.pow(2, s / 12), .25, { wave: 'tri', vol: .12 })); break;
      case 'fanfare': [[0, 523], [.1, 659], [.2, 784], [.3, 1047], [.48, 988], [.58, 1047]].forEach(([d, f], k) => tone(S, t + d, f, f, k > 3 ? .3 : .09, { duty: 25, vol: .13 })); break;
      case 'hpUp': for (let k = 0; k < e.dur / .04; k++) tone(S, t + k * .04, 600 + k * 25, 600 + k * 25, .02, { duty: 12, vol: .05 }); break;
      case 'learn': [784, 988, 1175, 1568].forEach((f, k) => tone(S, t + k * .06, f, f, .18, { wave: 'tri', vol: .12 })); break;
      case 'hop': tone(S, t, 300, 700, .12, { duty: 25, vol: .12 }); break;
      case 'charge': tone(S, t, 200, 1400, .5, { duty: 12, vol: .12, a: .45 }); noise(S, t, .5, { f0: 800, f1: 6000, vol: .08, a: .45 }); break;
      case 'beam': tone(S, t, 1800, 900, .45, { wave: 'tri', vol: .18 }); break;
      case 'blast': { const bb = bus(6, false); noise(bb, t, 1.1, { f0: 6000, f1: 120, vol: .7 }); tone(bb, t, 48, 30, .9, { wave: 'sine', vol: .8 }); break; }
      case 'victory': [[0, 784], [.12, 784], [.24, 784], [.4, 1047]].forEach(([d, f], k) => tone(S, t + d, f, f, k === 3 ? .4 : .08, { duty: 25, vol: .12 })); break;
      case 'sparkle': for (let k = 0; k < 10; k++) tone(S, t + k * .05, 2000 + (k % 3) * 400, 2000 + (k % 3) * 400, .05, { wave: 'tri', vol: .06 }); break;
      case 'stand': tone(S, t, 400, 800, .1, { duty: 25, vol: .08 }); break;
      case 'fall': tone(S, t, 1600, 500, .5, { wave: 'tri', vol: .08 }); break;
      case 'tink': tone(S, t, 2400, 2400, .2, { wave: 'tri', vol: .15 }); break;
      case 'itemGet': [[0, 659], [.09, 784], [.18, 988], [.27, 1319]].forEach(([d, f]) => tone(S, t + d, f, f, .12, { duty: 12, vol: .13 })); tone(S, t + .36, 1319, 1319, .4, { duty: 25, vol: .1 }); break;
      case 'tick': tone(S, t, 1800, 1800, .015, { duty: 12, vol: .06 }); break;
      case 'saved': [[0, 1047], [.08, 1319], [.16, 1568]].forEach(([d, f]) => tone(S, t + d, f, f, .2, { wave: 'tri', vol: .14 })); break;
    }
  }
  const buf = await ac.startRendering();
  const L = buf.getChannelData(0), R = buf.getChannelData(1), n = L.length, data = new DataView(new ArrayBuffer(44 + n * 4));
  const ws = (o, s) => { for (let i = 0; i < s.length; i++) data.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); data.setUint32(4, 36 + n * 4, true); ws(8, 'WAVE'); ws(12, 'fmt '); data.setUint32(16, 16, true); data.setUint16(20, 1, true); data.setUint16(22, 2, true);
  data.setUint32(24, sr, true); data.setUint32(28, sr * 4, true); data.setUint16(32, 4, true); data.setUint16(34, 16, true); ws(36, 'data'); data.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { data.setInt16(44 + i * 4, clamp(L[i], -1, 1) * 32767, true); data.setInt16(46 + i * 4, clamp(R[i], -1, 1) * 32767, true); }
  const bytes = new Uint8Array(data.buffer); let bin = ''; for (let i = 0; i < bytes.length; i += 32768) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
  return btoa(bin);
};
window.__srt = () => SUBS.slice().sort((a, b) => a.a - b.a).map((s, i) => {
  const ts = x => { const ms = Math.round(Math.max(0, x) * 1000), h = Math.floor(ms / 3600000), m = Math.floor(ms / 60000) % 60, sec = Math.floor(ms / 1000) % 60; return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')},${String(ms % 1000).padStart(3, '0')}`; };
  return `${i + 1}\n${ts(s.a)} --> ${ts(s.b)}\n${s.s}\n`;
}).join('\n');
window.__meta = { DURATION: DUR, W: 1080, H: 1920, FPS: 30 };
window.__draw = draw;
window.__ready = true;
draw(0);
if (!location.search.includes('render')) {          // click to play with sound
  let t0 = null, ctx = null;
  document.body.addEventListener('click', async () => {
    if (t0 !== null) return; const b64 = await window.__renderAudio(); ctx = new AudioContext();
    const bin = atob(b64), u8 = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    const buf = await ctx.decodeAudioData(u8.buffer), src = ctx.createBufferSource(); src.buffer = buf; src.connect(ctx.destination); src.start(); t0 = ctx.currentTime;
    const loop = () => { const t = ctx.currentTime - t0; if (t < DUR) { draw(t); requestAnimationFrame(loop); } }; loop();
  });
}
