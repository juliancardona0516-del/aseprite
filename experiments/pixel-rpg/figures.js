// figures.js — Pixel Quest cast for the pixel-rpg style: the party seen from behind in battle (a rig of 3-tone capsules +
// a global ink outline, one silhouette mark each), 32×32 portraits for facial acting, the Scorpion King, and the
// 4-colour memory figures (mother and child, drawn at half resolution with GBI indices). All original.
'use strict';

// Capsule part with 3-tone shading lit from the upper left: ramp = [dark, mid, light]
function cap(f, x, y, w, h, ramp) {
  x = Math.round(x); y = Math.round(y);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    if (w > 2 && h > 2 && (i === 0 || i === w - 1) && (j === 0 || j === h - 1)) continue;
    const u = (i + .5) / w; f.px(x + i, y + j, u < .3 ? ramp[2] : u > .7 ? ramp[0] : ramp[1]);
  }
}
const thick = (f, x0, y0, x1, y1, c, c2) => { f.line(x0, y0, x1, y1, c); f.line(x0 + 1, y0, x1 + 1, y1, c2 === undefined ? c : c2); };

// —— The party from behind (24×36, feet on row 34, centre column 12) ——
// pose: 'idle' | 'kneel' | 'cast';  frame: 0/1 breath, scarf/hair flutter uses frame 0..2
const FIG = { w: 24, h: 36, cx: 12, foot: 34 };
function mkFig(kind, pose = 'idle', frame = 0) {
  const f = new FB(FIG.w, FIG.h), cx = FIG.cx, kneel = pose === 'kneel', b = pose !== 'kneel' && frame % 2 === 1 ? -1 : 0;
  const dy = kneel ? 6 : 0, headY = 7 + dy + b + (kneel ? 1 : 0), torY = 16 + dy + b, legY = 26, fl = frame % 3;
  const legs = (ramp, boot, wide = false) => {
    if (kneel) { cap(f, cx - 7, 31, 6, 4, ramp); cap(f, cx + 1, 31, 6, 4, ramp); f.rect(cx - 7, 33, 2, 2, boot[1]); f.rect(cx + 5, 33, 2, 2, boot[1]); return; }
    if (wide) { cap(f, cx - 6, legY, 12, 8, ramp); f.vline(cx, legY + 2, legY + 7, ramp[0]); f.rect(cx - 5, 34, 4, 1, boot[1]); f.rect(cx + 1, 34, 4, 1, boot[1]); return; }
    cap(f, cx - 5, legY, 4, 9, ramp); cap(f, cx + 1, legY, 4, 9, ramp);
    f.rect(cx - 5, 32, 4, 3, boot[1]); f.rect(cx + 1, 32, 4, 3, boot[1]); f.rect(cx - 5, 32, 1, 3, boot[2]); f.rect(cx + 4, 32, 1, 3, boot[0]);
  };
  const torso = (ramp, w = 12, h = 10) => cap(f, cx - w / 2, torY, w, h, ramp);
  const arms = (ramp, hand, w = 3) => {
    if (pose === 'cast') return;
    cap(f, cx - 6 - w, torY + 1, w, 8, ramp); cap(f, cx + 6, torY + 1, w, 8, ramp);
    f.rect(cx - 6 - w, torY + 9, w, 2, hand); f.rect(cx + 6, torY + 9, w, 2, hand);
  };
  const head = ramp => f.oval(cx, headY + 4, 5, 4.6, ramp);
  const S = C;
  if (kind === 'hero') {
    legs([S.night, S.dslate, S.slate], [S.dbrown, S.brown, S.tan]);
    torso([S.navy, S.blue, S.cyan]); f.hline(cx - 5, cx + 5, torY + 8, S.amber);
    arms([S.navy, S.blue, S.cyan], S.skinS);
    head([S.crimson, S.red, S.pink]);
    for (const [x, y] of [[-6, 1], [-7, 2], [-5, 0], [-2, -1], [-1, -2], [0, -1], [2, -2], [3, -3], [3, -1], [6, 1], [7, 2], [5, 0]]) f.px(cx + x, headY + y, y < -1 ? S.pink : S.red);
    f.px(cx - 6, headY + 6, S.crimson); f.px(cx + 6, headY + 6, S.crimson); f.px(cx - 4, headY + 9, S.red); f.px(cx + 3, headY + 9, S.red);
    const fl3 = [0, 1, -1][fl];                                                  // white scarf tails, 3-step flutter
    for (let i = 0; i < 9; i++) { const x = cx - 2 - Math.round(i * .7) + (i > 3 ? fl3 : 0), y = torY + 1 + i; f.px(x, y, S.white); f.px(x + 1, y, i > 5 ? S.silver : S.white); }
    thick(f, cx + 6, torY - 4, cx - 5, torY + 9, S.green, S.dgreen);           // emerald sword on the back
    f.line(cx + 6, torY - 4, cx + 2, torY + 1, S.lime);
    f.rect(cx + 4, torY - 2, 4, 1, S.amber); f.px(cx + 7, torY - 5, S.amber); f.px(cx + 8, torY - 6, S.yellow);
  } else if (kind === 'mage') {
    cap(f, cx - 6, torY, 12, FIG.foot - torY + 1, [C.vd, C.vm, C.vl]);
    f.hline(cx - 5, cx + 5, FIG.foot - 1, C.amber);
    if (pose !== 'cast') { cap(f, cx - 10, torY + 1, 4, 9, [C.vd, C.vm, C.vl]); cap(f, cx + 6, torY + 1, 4, 9, [C.vd, C.vm, C.vl]); f.rect(cx - 9, torY + 10, 2, 1, C.skinS); f.rect(cx + 7, torY + 10, 2, 1, C.skinS); }
    head([C.steel, C.silver, C.white]);
    f.rect(cx - 8, headY + 2, 17, 2, C.vd); f.hline(cx - 7, cx + 7, headY + 2, C.vm);   // hat brim
    for (let k = 0; k < 12; k++) { const w = Math.max(1, Math.round(9 - k * .7)), x0 = Math.round(cx - w / 2 + k * .3); for (let i = 0; i < w; i++) f.px(x0 + i, headY + 1 - k, i < w * .3 ? C.vl : i > w * .7 ? C.vd : C.vm); }
    f.hline(cx - 4, cx + 4, headY, C.amber);
    if (!kneel) { f.vline(cx + 10, headY - 4, FIG.foot, C.dbrown); f.vline(cx + 11, headY - 3, FIG.foot, C.brown); f.disc(cx + 10, headY - 6, 2, C.cyan); f.px(cx + 9, headY - 7, C.white); }
  } else if (kind === 'archer') {
    legs([C.dbrown, C.brown, C.tan], [C.umber, C.dbrown, C.brown]);
    torso([C.dgreen, C.green, C.lime]); arms([C.dgreen, C.green, C.lime], C.skinS);
    cap(f, cx - 6, torY, 12, 12, [C.teal, C.dgreen, C.green]);                  // cloak
    head([C.amber, C.yellow, C.sand]);
    f.px(cx - 6, headY + 4, C.skin); f.px(cx - 7, headY + 3, C.skin); f.px(cx + 6, headY + 4, C.skinS); f.px(cx + 7, headY + 3, C.skinS);   // elf ears
    for (let i = 0; i < 9; i++) { const x = cx - 1 + (i > 4 ? [0, 1, 0][fl] : 0); f.px(x, headY + 7 + i, C.yellow); f.px(x + 1, headY + 7 + i, i % 3 ? C.amber : C.yellow); }
    thick(f, cx + 5, torY - 2, cx - 1, torY + 9, C.dbrown, C.brown);           // quiver + fletchings
    f.px(cx + 5, torY - 4, C.red); f.px(cx + 6, torY - 3, C.white); f.px(cx + 7, torY - 4, C.red); f.px(cx + 4, torY - 3, C.white);
    if (!kneel) for (let y = -9; y <= 9; y++) f.px(cx - 10 - Math.round(3 * Math.cos(y / 9 * 1.3)), torY + 4 + y, C.brown);   // bow
  } else if (kind === 'knight') {
    legs([C.slate, C.steel, C.silver], [C.dslate, C.slate, C.steel]);
    torso([C.slate, C.steel, C.silver], 14); arms([C.slate, C.steel, C.silver], C.slate, 4);
    if (pose !== 'cast') { f.oval(cx - 7, torY + 1, 3, 2.5, [C.slate, C.steel, C.silver]); f.oval(cx + 7, torY + 1, 3, 2.5, [C.slate, C.steel, C.silver]); }
    cap(f, cx - 6, torY + 1, 12, kneel ? 10 : 14, [C.crimson, C.red, C.pink]);  // red cape with two folds
    f.vline(cx - 2, torY + 4, torY + (kneel ? 9 : 13), C.crimson); f.vline(cx + 3, torY + 4, torY + (kneel ? 9 : 13), C.crimson);
    head([C.slate, C.steel, C.silver]);
    f.rect(cx - 1, headY - 2, 3, 9, C.red); f.vline(cx - 1, headY - 2, headY + 5, C.pink); f.rect(cx, headY + 7, 2, 4, C.crimson);   // plume
  } else if (kind === 'lyra') {
    if (!kneel) { f.px(cx - 3, 34, C.skinS); f.px(cx + 2, 34, C.skinS); }
    const top = torY + 7;
    for (let y = top; y <= (kneel ? 34 : 33); y++) { const w = Math.round(lerp(10, kneel ? 18 : 16, (y - top) / (34 - top))); for (let i = 0; i < w; i++) { const u = (i + .5) / w; f.px(cx - Math.floor(w / 2) + i, y, u < .3 ? C.white : u > .7 ? C.steel : C.silver); } }
    torso([C.steel, C.silver, C.white], 10, 8); f.hline(cx - 4, cx + 4, torY + 7, C.amber); f.px(cx, torY + 7, C.yellow);
    if (pose !== 'cast') { cap(f, cx - 7, torY + 1, 2, 9, [C.skinS, C.skin, C.sand]); cap(f, cx + 5, torY + 1, 2, 9, [C.skinS, C.skin, C.sand]); }
    head([C.kd, C.km, C.kl]);
    cap(f, cx - 6, headY + 4, 12, 12, [C.kd, C.km, C.kl]);                     // long pink hair down the back
    for (const [x, d] of [[-5, 2], [-1, 3], [3, 2]]) for (let k = 0; k < d; k++) f.px(cx + x + (fl === 1 ? 1 : 0), headY + 16 + k, C.km);
    f.px(cx + 4, headY + 2, C.cyan);                                           // the cyan gem pin
  } else if (kind === 'ronin') {
    legs([C.night, C.dslate, C.slate], [C.brown, C.tan, C.sand], true);
    torso([C.steel, C.silver, C.white], 12, 10);
    for (const [x, y] of [[-4, 2], [-3, 2], [2, 4], [3, 4], [4, 3], [-2, 6]]) f.px(cx + x, torY + y, C.amber);   // gold clouds
    f.rect(cx - 6, torY + 7, 12, 2, C.red); f.rect(cx - 1, torY + 7, 3, 3, C.crimson);                       // red sash + knot
    if (pose !== 'cast') { cap(f, cx - 10, torY + 1, 4, 8, [C.steel, C.silver, C.white]); cap(f, cx + 6, torY + 1, 4, 8, [C.steel, C.silver, C.white]); f.rect(cx - 9, torY + 9, 2, 1, C.skinS); f.rect(cx + 7, torY + 9, 2, 1, C.skinS); }
    thick(f, cx - 3, torY + 9, cx - 11, torY + 13, C.crimson, C.red);          // red saya behind the left hip
    head([C.navy, C.blue, C.cyan]);
    for (let i = 0; i < 6; i++) f.px(cx + (i > 3 ? -1 : 0), headY + 8 + i, i % 2 ? C.blue : C.navy);           // tied tail
    const rows = [[-3, 1], [-2, 5], [-1, 9], [0, 13], [1, 17], [2, 19], [3, 15]];                            // kasa (conical straw hat)
    for (const [yy, w] of rows) for (let i = 0; i < w; i++) {
      const u = (i + .5) / w, x = cx - Math.floor(w / 2) + i, y = headY + yy;
      let c = u < .32 ? C.sand : u > .7 ? C.brown : C.tan; if (yy === 3) c = C.dbrown; else if ((x + yy) % 4 === 0 && yy > -2) c = DARK[c];
      f.px(x, y, c);
    }
    if (pose === 'cast') {                                                     // both arms raised, hands meeting above the hat
      thick(f, cx - 6, torY + 2, cx - 2, 3, C.silver, C.steel); thick(f, cx + 5, torY + 2, cx + 1, 3, C.white, C.silver);
      f.rect(cx - 2, 1, 4, 2, C.skin); f.px(cx + 1, 2, C.skinS);
    }
  }
  return f.outline();
}

// —— Portraits 32×32, 3/4 view facing right ——
function portraitRonin(expr = 'calm') {
  const f = new FB(32, 32);
  for (let y = 25; y < 32; y++) { const x0 = y === 25 ? 8 : y === 26 ? 5 : 3, x1 = 31 - x0; for (let x = x0; x <= x1; x++) { const u = (x - x0) / (x1 - x0); f.px(x, y, u < .3 ? C.white : u > .72 ? C.steel : C.silver); } }
  for (const [x, y] of [[6, 29], [7, 29], [7, 28], [24, 28], [25, 28], [25, 29]]) f.px(x, y, C.amber);
  f.line(11, 25, 16, 31, C.night); f.line(21, 25, 16, 31, C.night); f.line(12, 25, 16, 30, C.dslate);
  f.rect(14, 21, 5, 5, C.skinS); f.rect(14, 21, 2, 4, C.skin);
  f.line(13, 24, 16, 29, C.red); f.line(19, 24, 16, 29, C.red);                // pendant cord
  const face = { 9: [10, 22], 10: [9, 23], 11: [9, 23], 12: [9, 23], 13: [9, 23], 14: [9, 23], 15: [9, 23], 16: [9, 23], 17: [9, 22], 18: [10, 22], 19: [10, 21], 20: [11, 21], 21: [12, 20], 22: [13, 19], 23: [15, 18] };
  for (const y in face) { const [a, b] = face[y]; for (let x = a; x <= b; x++) f.px(x, +y, x >= b - 1 && y > 12 ? C.skinS : x <= a + 1 && y < 15 ? C.sand : C.skin); }
  f.rect(8, 14, 2, 4, C.skin); f.px(8, 15, C.skinS); f.px(9, 16, C.skinS);    // ear
  const sad = expr === 'sad', res = expr === 'resolve';
  // eyes: near eye (left), far eye (right)
  f.hline(12, 15, 15, C.ink); f.px(12, 16, C.white); f.rect(13, 16, 2, 2, C.navy); f.px(14, 16, res ? C.pc : C.white); f.px(15, 16, C.ink);
  f.hline(19, 21, 15, C.ink); f.rect(19, 16, 2, 2, C.navy); f.px(20, 16, res ? C.pc : C.white); f.px(21, 16, C.ink);
  if (sad) { f.hline(12, 15, 16, C.skinS); f.hline(19, 21, 16, C.skinS); f.px(13, 17, C.navy); f.px(19, 17, C.navy); }
  // brows
  if (res) { f.line(11, 12, 15, 13, C.navy); f.line(19, 13, 21, 12, C.navy); }
  else if (sad) { f.line(11, 13, 15, 12, C.navy); f.line(19, 12, 21, 13, C.navy); }
  else { f.hline(12, 15, 13, C.navy); f.hline(19, 21, 13, C.navy); }
  f.px(22, 18, C.skinS); f.px(21, 19, C.skinS);                               // nose
  if (sad) { f.hline(17, 18, 21, C.dbrown); f.px(19, 22, C.dbrown); } else f.hline(16, 19, 21, C.dbrown);
  // hair (deep blue, three big bangs, side lock)
  const HR = [C.navy, C.blue, C.cyan];
  for (let y = 4; y < 13; y++) for (let x = 6; x < 26; x++) { const dx = (x - 15.5) / 10, dy = (y - 11) / 7.5; if (dx * dx + dy * dy < 1) f.px(x, y, x < 11 && y < 9 ? HR[2] : x > 21 ? HR[0] : HR[1]); }
  for (const [x0, w, len] of [[9, 4, 5], [14, 4, 3], [19, 5, 4]]) for (let k = 0; k < len; k++) { const ww = Math.max(1, Math.round(w * (1 - k / len))); f.hline(x0 + (w - ww), x0 + w - 1, 12 + k, k === 0 ? HR[1] : HR[0]); }
  for (let y = 9; y < 24; y++) { f.px(6, y, HR[0]); f.px(7, y, y < 14 ? HR[1] : HR[0]); if (y > 17) f.px(8, y, HR[0]); }
  f.hline(11, 14, 6, C.cyan);
  // kasa brim on top
  const brim = [[0, 11, 21], [1, 6, 26], [2, 2, 30], [3, 0, 31], [4, 3, 28]];
  for (const [y, a, b] of brim) for (let x = a; x <= b; x++) { const u = (x - a) / Math.max(1, b - a); let c = u < .3 ? C.sand : u > .72 ? C.brown : C.tan; if (y === 4) c = C.dbrown; else if ((x + y * 2) % 5 === 0) c = DARK[c]; f.px(x, y, c); }
  f.px(16, 30, C.pc); f.px(16, 29, C.pw); f.px(15, 30, C.pb); f.px(17, 30, C.pd); f.px(16, 31, C.pd);       // the pendant
  return f.outline();
}

// —— Scorpion King (front view, facing the party) drawn every frame ——
// st: { claw 0..1 (open), sway, strike 0..1, bob }
function drawScorpion(fb, st) {
  const S = new FB(W, 200), R = [C.ink, C.plum, C.rose], bx = 90, by = 100 + (st.bob || 0);
  // legs: 4 per side, knees up
  for (let i = 0; i < 4; i++) for (const s of [-1, 1]) {
    const x0 = bx + s * 13, y0 = by - 4 + i * 4, kx = bx + s * (26 + i * 7), ky = y0 - 9 + i, fx = bx + s * (33 + i * 8), fy = 122 + i * 2;
    thick(S, x0, y0, kx, ky, C.plum, C.ink); thick(S, kx, ky, fx, fy, C.plum, C.ink); S.px(kx, ky - 1, C.rose);
  }
  // tail: a column of segments curving up and over, the stinger at its end
  const k = st.strike || 0, pts = [];
  for (let i = 0; i < 7; i++) {
    const u = i / 6, rx = bx + Math.sin(u * 1.6) * 6 + (st.sway || 0) * u, ry = by - 14 - u * 62 + Math.max(0, u - .7) * 30;
    const sx = lerp(rx, bx, k * u), sy = lerp(ry, by + 10 + u * 80, k * u * u);
    pts.push([sx, sy, Math.round(lerp(8, 4.5, u))]);
  }
  for (const [x, y, r] of pts) S.oval(x, y, r, r * .8, R);
  const [tx, ty] = pts[6];
  S.oval(tx, ty + 6, 5, 4, [C.amber, C.yellow, C.white]);                      // venom bulb
  for (let j = 0; j < 7; j++) S.hline(tx - Math.max(0, 2 - j / 3) | 0, tx + Math.max(0, 2 - j / 3) | 0, ty + 9 + j, j > 4 ? C.ink : C.umber);
  // body (carapace with bands) and head
  S.oval(bx, by - 6, 22, 13, R); for (const yy of [-13, -8, -3]) S.hline(bx - 16, bx + 16, by + yy, C.ink);
  S.oval(bx, by + 7, 16, 9, R);
  // claws on arms
  for (const s of [-1, 1]) {
    const ax = bx + s * 15, ay = by + 6, ex = bx + s * 40, ey = by + 14;
    for (let j = 0; j <= 6; j++) S.oval(lerp(ax, ex, j / 6), lerp(ay, ey, j / 6), 4.5, 3.5, R);
    const cx = bx + s * 50, cy = by + 20, o = (st.claw || 0) * 4;
    S.oval(cx, cy - 3 - o / 2, 11, 5.5, R); S.oval(cx + s * 2, cy + 5 + o / 2, 9, 4, R);
    S.px(cx - s * 8, cy - 7 - o / 2, C.pink); S.px(cx - s * 7, cy - 7 - o / 2, C.pink);
  }
  S.outline();
  // eyes and mandibles after the outline
  for (const [x, c] of [[-6, C.hot], [6, C.hot], [-3, C.red], [3, C.red]]) { S.px(bx + x, by + 4, c); S.px(bx + x, by + 5, C.crimson); }
  S.px(bx - 6, by + 3, C.white); S.px(bx + 6, by + 3, C.white);
  for (const x of [-4, -2, 2, 4]) S.px(bx + x, by + 14, C.amber);
  return S;
}

// —— Memory figures at half resolution (GBI indices: 0 ink, 1 slate, 2 steel, 3 white) ——
const [GK, GD, GL, GW] = GBI;
function memMother(fb, x, y, t) {   // kneeling in seiza, facing right; (x,y) = front knee on the floor line
  const f = new FB(fb.w, fb.h);
  for (let j = 0; j < 11; j++) { const w = 18 - Math.max(0, j - 6) * 2; f.hline(x - 17 + (j > 7 ? 1 : 0), x - 17 + w, y - j, GK); }   // folded legs (dark kimono)
  f.rect(x - 12, y - 27, 10, 17, GK);                                                    // torso
  f.rect(x - 12, y - 19, 10, 4, GL); f.hline(x - 12, x - 3, y - 18, GW); f.rect(x - 15, y - 20, 4, 5, GL); f.px(x - 14, y - 18, GW);   // obi + knot
  for (const [a, b] of [[-15, -3], [-10, -6], [-5, -2], [-9, -24], [-5, -12], [-13, -9], [-2, -7]]) { f.px(x + a, y + b, GW); f.px(x + a + 1, y + b, GL); f.px(x + a, y + b + 1, GL); }   // cherry flowers
  for (let k = 0; k < 4; k++) f.line(x - 6, y - 25 + k, x + 9, y - 21 + k, k === 3 ? GD : GK);   // sleeve reaching forward
  for (let k = 0; k < 6; k++) f.hline(x - 4 + k, x + 4, y - 17 + k, GD);               // the long hanging sleeve
  f.rect(x + 9, y - 22, 3, 3, GW);                                                       // hands
  f.oval(x - 6, y - 33, 4, 5, [GW, GW, GW]); f.px(x - 2, y - 32, GW); f.px(x - 1, y - 31, GW);   // face in profile
  f.rect(x - 7, y - 28, 3, 2, GW);                                                       // neck
  const blink = mod(Math.floor(t * 2), 9) === 0;
  f.px(x - 3, y - 34, GK); f.px(x - 4, y - 35, blink ? GW : GK); f.px(x - 2, y - 35, blink ? GW : GK);   // smiling closed eye
  f.px(x - 3, y - 30, GD); f.px(x - 4, y - 33, GL);                                    // smile, cheek
  for (let j = -6; j <= 3; j++) for (let i = -11; i <= -6 + (j < -3 ? 4 : 0); i++) if ((i + 6) ** 2 / 30 + j * j / 30 < 1.3) f.px(x + i, y - 34 + j, GK);   // hair
  f.oval(x - 10, y - 41, 4, 3, [GK, GK, GK]);                                            // bun
  f.line(x - 7, y - 42, x - 2, y - 46, GL); f.px(x - 1, y - 47, GW); f.px(x - 2, y - 47, GW); f.px(x - 1, y - 46, GW);   // kanzashi
  f.outline(GK); fb.blit(f, 0, 0);
}
function memChild(fb, x, y, t) {    // standing, facing left, both hands up toward the pendant; (x,y) = feet
  const f = new FB(fb.w, fb.h);
  f.rect(x - 3, y - 2, 2, 2, GD); f.rect(x + 1, y - 2, 2, 2, GD);
  for (let j = 0; j < 12; j++) f.hline(x - 4 - (j < 3 ? 1 : 0), x + 3, y - 3 - j, j === 6 || j === 7 ? GK : j % 4 === 1 ? GL : GW);   // white kimono, sash
  f.line(x - 3, y - 12, x - 7, y - 19, GW); f.line(x - 2, y - 12, x - 6, y - 19, GL); f.rect(x - 9, y - 21, 2, 2, GW);   // reaching arms
  f.oval(x, y - 19, 4, 4, [GW, GW, GW]); f.px(x - 4, y - 18, GW);
  f.px(x - 2, y - 20, GK); f.px(x - 2, y - 19, GK); f.px(x - 3, y - 16, GL);           // wide eye, open mouth
  const hb = Math.floor(t * 3) % 2;                                                      // messy hair (blue → steel)
  f.rect(x - 3, y - 25, 8, 4, GL); f.rect(x + 1, y - 22, 4, 5, GL);
  for (const [a, b] of [[-4, -24], [-2, -26 - hb], [1, -26], [3, -25 - (1 - hb)], [5, -23], [5, -20], [-4, -22]]) f.px(x + a, y + b, GL);
  f.outline(GK); fb.blit(f, 0, 0);
}
// The pendant (protected colours) — small rhombus, centre (x,y)
function pendant(fb, x, y, big = false) {
  if (big) {
    const rows = [[0, 0, C.pw], [-1, 1, C.pc], [-2, 2, C.pc], [-2, 2, C.pb], [-1, 1, C.pb], [0, 0, C.pd]];
    rows.forEach(([a, b, c], j) => { for (let i = a; i <= b; i++) fb.px(x + i, y - 3 + j, i > 0 && j > 1 ? C.pd : c); });
    fb.px(x - 1, y - 2, C.pw); return;
  }
  fb.px(x, y - 2, C.pw); fb.px(x - 1, y - 1, C.pc); fb.px(x, y - 1, C.pc); fb.px(x + 1, y - 1, C.pb);
  fb.px(x - 1, y, C.pb); fb.px(x, y, C.pc); fb.px(x + 1, y, C.pd); fb.px(x, y + 1, C.pd);
}
