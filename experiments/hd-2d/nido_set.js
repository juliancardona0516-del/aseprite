// Pixel Quest · El nido — the set: a great autumn oak on a hilltop at sunset. The knight stands on a low branch,
// a twig fork holds the nest, two robins. Warm key (the sunset, from the front right) vs cool lilac sky fill; the sun
// itself sits low behind the tree, between the branches.
import * as THREE from 'three';
import { PX, ramp, h2, fbm, texOf, billboard, glow, mulberry, radialTex } from './lib/px.js';
import { mat, mesh, ridge } from './lib/kit.js';
import { sky, particles } from './lib/fx.js';
import { canopy } from './lib/forest_art.js';
import { clamp, seg, lerp, eio, eo, ei, track } from './lib/lib.js';
import { atlasBoard, SPX } from './art.js';
import { faceCam, capLight } from './common.js';
import { knightAtlas, POSES, handOf, KN, birdAtlas, BIRD_FR, nestAtlases, NEST, heartCanvas, autumnBark, leafGround } from './nido_art.js';
import { T, SHOTS } from './nido_story.js';

// —— Geometry of the tree (metres) ——
const B0 = [0.15, 3.82, -0.08], B1 = [3.9, 4.22, 0.0], R0 = .22, R1 = .09;   // the knight's branch (from the trunk outwards)
export const branchTop = x => { const u = clamp((x - B0[0]) / (B1[0] - B0[0])); return lerp(B0[1], B1[1], u) + lerp(R0, R1, u) * .92; };
const KX = 0.9, KSIT = 0.82, NX = 1.5, NB = () => branchTop(NX) + .16;          // knight x; nest centre x, nest bottom
const PERCH = [2.2, 2.52];
const SUN = new THREE.Vector3(-.05, .055, -1).normalize();                    // low sun, right behind the tree

function cloudCanvas(seed, w = 256, h = 72) {   // sunset cloud: violet body, hot pink, an orange-gold underside (the sun is below them)
  const P = new PX(w, h), R = ramp(['#4a2458', '#7a3070', '#b8487e', '#e8708a', '#ff9a7a'], .35), RIM = ramp(['#ffb060', '#ffd27a', '#fff0b0']);
  const N = (x, y) => { const u = x / w, v = y / h, e = Math.sin(u * Math.PI) * Math.sin(v * Math.PI); return fbm(x * .025, y * .09, seed, 5) * 1.3 + e * .5 - .72; };
  P.fill((x, y) => { const n = N(x, y); if (n < .05) return null; if (N(x, y + 3) < .05) return RIM(.3 + h2(x, y, seed) * .6, x, y); return R(.25 + n * 1.1 + y / h * .45, x, y); });
  return P.done();
}
function sunCanvas(n = 72) {   // a big pixel sun: white-gold core → orange rim, dithered bands, two violet cloud streaks across it
  const P = new PX(n, n), r = n / 2 - 1, cols = ['#fffbe0', '#fff0a8', '#ffd468', '#ffb040', '#ff8a30'];
  P.fill((x, y) => { const d = Math.hypot(x + .5 - n / 2, y + .5 - n / 2) / r; if (d > 1) return null;
    for (const [yy, hh, c] of [[n * .62, 3, '#9a3478'], [n * .74, 2, '#b8407a'], [n * .83, 4, '#7a2a6a']]) if (y >= yy && y < yy + hh && (x + y * 3) % 23 > 2) return c;
    const v = d * (cols.length - 1) + (bay4(x, y) - .5) * .9; return cols[Math.max(0, Math.min(cols.length - 1, Math.round(v)))]; });
  return P.done();
}
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5], bay4 = (x, y) => (B4[(y & 3) * 4 + (x & 3)] + .5) / 16;
function lakeCanvas(w = 128, h = 128) {   // still water: sky gradient + a broken gold streak under the sun
  const P = new PX(w, h), W = ramp(['#3a1e4e', '#6a2c62', '#a8406e', '#e0687a', '#ffa070'], .3);
  P.fill((x, y) => { const v = y / h, d = Math.abs(x - w * .48) / w, streak = Math.max(0, 1 - d * (6 + (1 - v) * 10)) * (h2(x >> 1, y, 3) > .35 ? 1 : .3);
    if (streak > .45) return streak > .8 ? '#fff0b0' : '#ffc060'; return W(.25 + v * .6 + (h2(x >> 2, y, 5) - .5) * .1, x, y); });
  return P.done();
}

export function buildNido() {
  const scene = new THREE.Scene(), R = mulberry(20);
  scene.fog = new THREE.FogExp2('#e88a6a', .0075);
  const SK = sky({ top: '#1e1450', mid: '#a83a86', hor: '#ffb24a', moonDir: SUN, moonCol: '#fff2b0', moonI: 1.2 }); scene.add(SK.mesh);

  const key = new THREE.DirectionalLight('#ffc08a', 2.3); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -9, right: 9, top: 11, bottom: -3, near: 1, far: 60 }); key.shadow.bias = -.0006; key.shadow.normalBias = .03;
  key.position.set(9, 9, 12); key.target.position.set(1, 4, 0);
  const hemi = new THREE.HemisphereLight('#a690e0', '#4e3446', 1.0);
  const rim = new THREE.DirectionalLight('#ff8a5a', 1.3); rim.position.copy(SUN).multiplyScalar(40);
  scene.add(key, key.target, hemi, rim);

  // —— Hill, valley, lake, far ridges ——
  const leafM = new THREE.MeshStandardMaterial({ map: texOf(leafGround(256, 256), { repeat: [10, 10] }), roughness: .95 });
  { const g = new THREE.CylinderGeometry(16, 34, 9, 40, 1), m = new THREE.Mesh(g, leafM); m.position.y = -4.5; m.receiveShadow = true; scene.add(m);
    const top = new THREE.Mesh(new THREE.CircleGeometry(16, 40), leafM); top.rotation.x = -Math.PI / 2; top.receiveShadow = true; scene.add(top); }
  { const v = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshStandardMaterial({ color: '#4a2a2a', roughness: 1 })); v.rotation.x = -Math.PI / 2; v.position.y = -9; scene.add(v); }
  { const l = new THREE.Mesh(new THREE.PlaneGeometry(140, 70), new THREE.MeshBasicMaterial({ map: texOf(lakeCanvas()), fog: false })); l.rotation.x = -Math.PI / 2; l.position.set(-6, -8.9, -95); scene.add(l); }
  [['#8a3a6a', -110, 11, 7], ['#6a2c66', -170, 17, 11], ['#4a2460', -260, 25, 15]].forEach(([c, z, hM, s]) => { const r = ridge(700, hM, c, s, { ppm: 1.2, f: .018 }); r.material.fog = false; r.position.set(0, -9, z); scene.add(r); });   // purple silhouettes; the sun sets just above the last one
  // distant autumn woods in the valley
  const farT = [0, 1, 2].map(i => texOf(canopy(120, 84, 61 + i * 3, { n: 7, cols: ['#2a0e1a', '#4a1822', '#74281e', '#9e3e1c', '#c4602a', '#de8a3e'] })));
  for (let i = 0; i < 70; i++) { const a = R() * Math.PI * 2, d = 22 + R() * 50; const x = Math.cos(a) * d, z = -Math.abs(Math.sin(a)) * d - 8; if (z > -14 && Math.abs(x) < 20) continue;
    const s = 3 + R() * 3, b = billboard(farT[i % 3], s, s * .7, { ay: .1, shadow: false }); b.position.set(x, -9 + (d < 30 ? 2 : 0), z); scene.add(b); }
  // clouds + the sun's halo
  const clouds = [];
  for (let i = 0; i < 9; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(80, 22), new THREE.MeshBasicMaterial({ map: texOf(cloudCanvas(i + 7)), transparent: true, alphaTest: .5, fog: false }));
    const low = i < 3; m.position.set(-120 + R() * 240, low ? 40 + i * 9 : 70 + R() * 120, -420 - R() * 60); m.scale.setScalar(low ? 1.2 : 1.6 + R()); scene.add(m); clouds.push({ m, x: m.position.x, v: .6 + R() * .8 }); }
  const sunD = new THREE.Mesh(new THREE.PlaneGeometry(64, 64), new THREE.MeshBasicMaterial({ map: texOf(sunCanvas()), transparent: true, alphaTest: .5, fog: false, depthWrite: false })); sunD.renderOrder = -8; scene.add(sunD);
  const sunG = glow('#ffd890', 150, .5), sunG2 = glow('#ff9a50', 420, .3); sunG.position.copy(SUN).multiplyScalar(600); sunG2.position.copy(SUN).multiplyScalar(620); scene.add(sunG, sunG2);

  // —— The oak ——
  const barkM = mat(autumnBark(64, 128, 3), { rough: .95 }), barkM2 = mat(autumnBark(64, 128, 8), { rough: .95 });
  const limb = (a, b, r0, r1, m = barkM) => { const A = new THREE.Vector3(...a), Bv = new THREE.Vector3(...b), L = A.distanceTo(Bv), g = new THREE.CylinderGeometry(r1, r0, L, 9, 2); g.translate(0, L / 2, 0);
    const me = mesh(g, m); me.position.copy(A); me.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), Bv.clone().sub(A).normalize()); scene.add(me); return me; };
  { const g = new THREE.CylinderGeometry(.3, .62, 9, 12, 6), p = g.attributes.position;               // trunk with flared roots
    for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = 1 + (y < -3.8 ? (-3.8 - y) * .5 : 0) + (fbm(Math.atan2(p.getZ(i), p.getX(i)) * 2, y * .3, 4, 3) - .5) * .25; p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); }
    g.translate(0, 4.5, 0); const t = mesh(g, barkM); t.position.set(0, 0, -.35); scene.add(t); }
  limb(B0, B1, R0, R1);                                                         // the knight's branch
  limb([B1[0] - .2, branchTop(B1[0] - .2) - .1, 0], [4.6, 4.9, -.1], .08, .03, barkM2);
  limb([NX, branchTop(NX) - .06, -.05], [NX - .28, NB() + .38, -.08], .032, .014, barkM2);   // the fork that holds the nest (behind it)
  limb([NX + .02, branchTop(NX) - .06, -.05], [NX + .3, NB() + .42, -.1], .032, .014, barkM2);
  limb([.1, 5.05, -.25], [2.7, 5.62, -.2], .11, .03, barkM2);                     // the branchlets the twigs come from (within reach)
  limb([1.6, 5.4, -.22], [2.0, 6.1, -.25], .04, .018, barkM2); limb([.9, 5.25, -.23], [1.3, 5.9, -.3], .04, .018, barkM2);
  { const b = billboard(texOf(canopy(70, 48, 93, { n: 5, cols: ['#4a1a10', '#7e3010', '#b85212', '#e07818', '#ffa02c', '#ffd05a'] })), 1.5, 1.03, { ay: .5 }); b.position.set(1.75, 5.85, -.4); scene.add(b); }
  limb([-.1, 5.8, -.4], [-2.6, 7.2, -.6], .2, .07); limb([.1, 6.6, -.4], [2.4, 8.2, -.8], .17, .06); limb([0, 7.6, -.4], [-1.6, 9.2, -.9], .14, .05);
  limb([-.1, 3.4, -.4], [-2.4, 4.6, -.3], .16, .05, barkM2);
  // crown: autumn canopy clumps (wine → orange → gold), billboards facing the camera
  const crownT = [0, 1, 2, 3].map(i => texOf(canopy(150, 104, 31 + i * 7, { n: 9 + i, cols: ['#4a1a10', '#7e3010', '#b85212', '#e07818', '#ffa02c', '#ffd05a'] })));
  const crown = [];
  [[-2.4, 6.4, -1.2, 4.6], [2.8, 6.9, -1.5, 4.8], [0.3, 9.0, -1.0, 5.6], [-1.1, 7.6, -.5, 4.2], [1.9, 8.2, -.7, 4.4], [4.1, 5.5, -.9, 3.3], [-3.0, 5.0, -1.6, 3.2],
   [3.6, 7.8, -1.9, 4.2], [-2.6, 8.8, -1.6, 4.8], [-2.8, 7.0, .7, 3.4], [4.6, 7.2, .4, 3.0], [1.0, 7.0, -1.4, 3.6], [-0.6, 10.2, -1.4, 4.4], [2.4, 9.8, -1.6, 4.0]]
    .forEach(([x, y, z, s], i) => { const b = billboard(crownT[i % 4], s, s * .69, { ay: .5 }); b.position.set(x, y, z); scene.add(b); crown.push(b); });
  // a few clumps on the hilltop + fallen-leaf mounds around the roots
  const bushT = texOf(canopy(90, 56, 77, { n: 6, cols: ['#4a1a10', '#7e3010', '#b85212', '#e07818', '#ffa02c', '#ffd05a'] }));
  [[-5, 2.2, 1.6], [5.5, -1, 1.8], [-7, -3, 2.2], [7.5, 3, 1.4], [3.5, 4.5, 1.1]].forEach(([x, z, s]) => { const b = billboard(bushT, s, s * .62, { ay: .1 }); b.position.set(x, 0, z); scene.add(b); });

  // —— Sprites ——
  const KA = knightAtlas(), knight = atlasBoard(KA, { ay: (KN.H - KN.base) / KN.H, ax: KN.cx / KN.W }); capLight(knight, 1.5);
  const kG = new THREE.Group(); kG.add(knight); scene.add(kG);
  const NA = nestAtlases(), nestB = atlasBoard(NA.back, { ay: 0 }), nestF = atlasBoard(NA.front, { ay: 0 }); nestF.position.z = .05; nestF.castShadow = false;
  const nG = new THREE.Group(); nG.add(nestB, nestF); scene.add(nG); capLight(nestB, 1.5); capLight(nestF, 1.5);
  const birds = [birdAtlas(0), birdAtlas(1)].map(A => { const b = atlasBoard(A, { ay: 0 }), g = new THREE.Group(); g.add(b); capLight(b, 1.6); scene.add(g); return { b, g }; });
  const hearts = [0, 1, 2].map(i => { const m = new THREE.Mesh(new THREE.PlaneGeometry(9 * SPX * 1.2, 8 * SPX * 1.2), new THREE.MeshBasicMaterial({ map: texOf(heartCanvas(i === 1 ? '#ff6a8a' : '#ff4a5e')), transparent: true, alphaTest: .5, fog: false })); m.visible = false; scene.add(m); return m; });

  // —— Particles: falling leaves, the gust, twig bits, motes in the light ——
  const LC = [[1.0, .42, .1], [.88, .22, .08], [1.0, .62, .18], [.7, .16, .1], [1.0, .78, .3]];
  const FL = [...Array(150)].map(() => [R(), R(), R(), R(), R()]);
  const leaves = particles(FL.length, (i, t, o) => { const f = FL[i], per = 6 + f[3] * 6, p = ((t / per + f[0]) % 1), c = LC[i % 5];
    o.x = -4 + f[1] * 9 + Math.sin(p * 9 + f[2] * 6) * .5 + p * 1.2; o.y = 9.5 - p * 10; o.z = -2.2 + f[2] * 4.2; o.a = o.y > 0 ? 1 : 0; o.s = .055 + f[4] * .04; o.r = c[0]; o.g = c[1]; o.b = c[2]; }, { blend: THREE.NormalBlending });
  const GU = [...Array(70)].map(() => [R(), R(), R(), R()]);
  const gust = particles(GU.length, (i, t, o) => { const f = GU[i], c = LC[i % 5], u = t * (1.6 + f[3]) + f[0] * 2.4 - .6; o.x = -1.5 + u * 2.2; o.y = 4.2 + f[1] * 2.4 + Math.sin(u * 5 + i) * .15 - u * .25; o.z = -.6 + f[2] * 1.8;
    o.a = t < 3.2 && u > 0 && u < 2.4 ? 1 : 0; o.s = .06 + f[3] * .03; o.r = c[0]; o.g = c[1]; o.b = c[2]; }, { blend: THREE.NormalBlending });
  const TW = [...Array(18)].map(() => [R(), R(), R()]);
  const twigs = particles(TW.length, (i, t, o) => { const f = TW[i], u = t + .25 + f[0] * .2; o.x = 1.7 + (f[1] - .5) * 1.2 * u; o.y = 5.9 - u * u * 3.2 + f[2] * .3; o.z = .05 + (f[2] - .5) * .5;
    o.a = t < 2 && o.y > branchTop(o.x) - .1 ? 1 : 0; o.s = .05; o.r = .46; o.g = .27; o.b = .12; }, { blend: THREE.NormalBlending });
  // a puff of leaves where the knight snaps each twig (from the branchlets above)
  const SN = [...Array(12 * T.cycles.length)].map(() => [R(), R(), R()]);
  const snaps = particles(SN.length, (i, t, o) => { const c0 = T.cycles[(i / 12) | 0] + .45, f = SN[i], u = t - c0, col = LC[i % 5];
    o.x = 1.2 + (f[0] - .5) * .5 + Math.sin(u * 6 + i) * .12; o.y = 5.3 - u * .55; o.z = -.1 + (f[1] - .5) * .4; o.a = u > 0 && u < 3.2 ? 1 : 0; o.s = .05 + f[2] * .03; o.r = col[0]; o.g = col[1]; o.b = col[2]; }, { blend: THREE.NormalBlending });
  const MO = [...Array(60)].map(() => [R(), R(), R(), R()]);
  const motes = particles(MO.length, (i, t, o) => { const f = MO[i]; o.x = -1 + f[0] * 4 + Math.sin(t * .3 + f[3] * 6) * .3; o.y = 3.6 + f[1] * 3 + Math.sin(t * .4 + f[3] * 9) * .2; o.z = -.8 + f[2] * 2;
    o.a = .25 + .5 * Math.pow(Math.max(0, Math.sin(t * 1.3 + f[3] * 20)), 3); o.s = .03; o.r = 1.6; o.g = 1.2; o.b = .6; }, { soft: 1 });
  scene.add(leaves, gust, twigs, snaps, motes);

  // —— Cameras: [t, [px, py, pz, lx, ly, lz]] per shot (local time) ——
  const CAM = {
    catch: track([[0, [1.6, 5.35, 3.3, 1.2, 5.05, 0]], [3, [1.5, 5.1, 2.9, 1.15, 4.85, 0]]]),
    place: track([[0, [2.6, 5.95, 5.6, 1.62, 4.62, 0]], [5.5, [2.25, 5.75, 5.0, 1.58, 4.62, 0]]]),
    build: track([[0, [.25, 5.65, 3.7, 1.3, 4.9, 0]], [4.5, [.65, 5.55, 3.4, 1.35, 4.88, 0]]]),
    wide: track([[0, [-3.2, 7.4, 23, -2.4, 4.9, 0]], [3, [-2.6, 6.8, 19.5, -2.0, 4.7, 0]]]),
    line: track([[0, [2.0, 5.2, 2.5, 1.32, 4.78, 0]], [3.5, [1.88, 5.12, 2.25, 1.32, 4.72, 0]]]),
    rest: track([[0, [1.75, 5.35, 4.3, 1.2, 4.62, 0]], [3, [1.5, 5.2, 3.75, 1.18, 4.6, 0]]]),
  };

  // —— Who does what, as functions of t ——
  const P = name => POSES.indexOf(name);
  function knightPose(t) {
    if (t >= T.sit) return 'sit';
    if (t < .85) return 'idle'; if (t < 1.5) return 'fwd'; if (t < T.place[0]) return 'hold'; if (t < T.place[1] + .1) return 'fwd';
    for (const c of T.cycles) { const u = t - c; if (u >= 0 && u < T.cycle) return u < .45 ? 'up' : u < .55 ? 'up:twig' : u < .9 ? 'hold:twig' : u < 1.25 ? 'fwd:twig' : 'idle'; }
    const [a, b, c, d] = T.pluck; if (t >= a && t < d) return t < b ? 'helm' : t < c ? 'hold:tuft' : 'fwd:tuft';
    return 'idle';
  }
  const stageAt = t => t >= T.lined ? 6 : T.cycles.filter(c => t >= c + 1.1).length;
  const _v = new THREE.Vector3(), _h = new THREE.Vector3();
  const handWorld = (pose, out) => { const [hx, hy] = handOf(pose.split(':')[0]); kG.updateMatrixWorld(true); return out.set(hx * SPX, hy * SPX, .03).applyMatrix4(kG.matrixWorld); };
  function birdAt(i, t, cam) {   // → position, frame, facing
    const perch = new THREE.Vector3(PERCH[i], branchTop(PERCH[i]), .02 - i * .03), seat = nG.position.clone().add(new THREE.Vector3((i ? .13 : -.15), NEST.seat * SPX - .02, 0));
    const flap = Math.floor(t * 14 + i * 3) % 2 ? 2 : 3, [f0, f1] = T.birds[i];
    if (t < 3.4) { const a = t * (3.6 + i * .7) + i * 2.4, c = new THREE.Vector3(1.55 + i * .2, 5.25 + Math.sin(t * 2 + i) * .15, .25); return { p: c.add(new THREE.Vector3(Math.cos(a) * (.55 - i * .1), Math.sin(a * 1.3) * .22, Math.sin(a) * .25)), f: flap, dir: -Math.sin(a) }; }
    if (t < 3.95) { const u = eio(seg(t, 3.4, 3.95)), a = 3.4 * (3.6 + i * .7) + i * 2.4, c = new THREE.Vector3(1.55 + i * .2 + Math.cos(a) * (.55 - i * .1), 5.25 + Math.sin(3.4 * 2 + i) * .15 + Math.sin(a * 1.3) * .22, .25 + Math.sin(a) * .25);
      return { p: c.lerp(perch, u).add(new THREE.Vector3(0, Math.sin(u * Math.PI) * .15, 0)), f: flap, dir: 1 }; }
    if (t < f0) { let hop = 0; for (const c of [...T.cycles.map(c => c + 1.1), T.place[1]]) { const d = t - c - i * .08; if (d > 0 && d < .3) hop = Math.sin(d / .3 * Math.PI) * .06; }
      const chirp = (t < 5.6 ? (Math.floor(t * 6 + i * 2) % 3 === 0) : (Math.floor(t * 2.2 + i * 1.7) % 5 === 0)) || hop > 0; return { p: perch.clone().add(new THREE.Vector3(0, hop, 0)), f: chirp ? 1 : 0, dir: -1 }; }
    if (t < f1) { const u = eio(seg(t, f0, f1)); return { p: perch.clone().lerp(seat, u).add(new THREE.Vector3(0, Math.sin(u * Math.PI) * .32, .03)), f: flap, dir: -1 }; }
    const chirp = Math.floor(t * 2 + i * 1.3) % 6 === 0 && t < T.freeze - .4; return { p: seat.clone().add(new THREE.Vector3(0, 0, .025)), f: chirp ? 1 : 0, dir: i ? -1 : 1, inNest: true };
  }

  function update(t, camera, post, renderer) {
    const shot = SHOTS.find(s => t >= s.t0 && t < s.t1) ?? SHOTS[SHOTS.length - 1], u = t - shot.t0, [px, py, pz, lx, ly, lz] = CAM[shot.id](u);
    camera.fov = 40; camera.updateProjectionMatrix(); camera.position.set(px, py, pz); camera.lookAt(lx, ly, lz);
    // knight
    const pose = knightPose(t), kx = pose === 'sit' ? KSIT : KX; kG.position.set(kx, branchTop(kx) - .01, 0); faceCam(kG, camera); knight.userData.frame(P(pose));
    // nest: falling → caught → held at the chest → set on the fork
    const st = stageAt(t); nestB.userData.frame(st); nestF.userData.frame(st);
    const fork = _v.set(NX, NB(), .02); let tilt = 0;
    if (t < T.catch) { const p = ei(seg(t, -.25, T.catch)), hp = handWorld('fwd', _h); nG.position.set(lerp(1.95, hp.x + .1, p) + Math.sin(t * 7) * .08 * (1 - p), lerp(5.65, hp.y - .14, p), lerp(.25, .05, p)); tilt = (1 - p) * 2.6 + Math.sin(t * 9) * .2 * (1 - p); }
    else if (t < T.place[0]) { const k = eo(seg(t, 1.5, 1.8)), a = handWorld('fwd', new THREE.Vector3()), b = handWorld('hold', _h); nG.position.set(lerp(a.x + .1, b.x + .1, k), lerp(a.y - .14, b.y - .14, k), .06); tilt = Math.sin((t - T.catch) * 18) * .25 * Math.exp(-(t - T.catch) * 4); }
    else if (t < T.place[1]) { const k = eio(seg(t, T.place[0], T.place[1])), b = handWorld('hold', _h); nG.position.set(lerp(b.x + .1, fork.x, k), lerp(b.y - .14, fork.y, k) + Math.sin(k * Math.PI) * .1, lerp(.06, fork.z, k)); }
    else nG.position.copy(fork);
    faceCam(nG, camera); nG.rotation.z = tilt;
    // birds
    birds.forEach(({ b, g }, i) => { const s = birdAt(i, t, camera); g.position.copy(s.p); faceCam(g, camera); b.scale.x = s.dir < 0 ? -1 : 1; b.userData.frame(s.f);
      if (s.inNest) { g.rotation.copy(nG.rotation); g.position.add(new THREE.Vector3(0, 0, .02).applyEuler(nG.rotation)); } });
    // hearts above the nest
    hearts.forEach((h, i) => { const u = t - T.heart - i * .22; h.visible = u > 0 && u < 1.6; if (!h.visible) return; h.position.set(NX + (i - 1) * .16 + Math.sin(u * 4 + i) * .03, NB() + .45 + u * .35, .12); faceCam(h, camera); h.material.opacity = 1; h.scale.setScalar(Math.min(1, u * 5) * (1 - seg(u, 1.2, 1.6))); });
    // sky and light: the sun sinks, the colours deepen
    const k = seg(t, 0, T.freeze), sd = SUN.clone(); sd.y = lerp(.062, .04, k); sd.normalize(); SK.u.moonDir.value.copy(sd); sunG.position.copy(sd).multiplyScalar(600); sunG2.position.copy(sd).multiplyScalar(620); sunD.position.copy(sd).multiplyScalar(560); sunD.lookAt(0, 0, 0);
    SK.u.mid.value.set('#a83a86').lerp(new THREE.Color('#b8306e'), k); SK.u.hor.value.set('#ffb24a').lerp(new THREE.Color('#ff9440'), k);
    key.color.set('#ffc08a').lerp(new THREE.Color('#ffa070'), k); key.intensity = lerp(2.3, 2.0, k); hemi.intensity = lerp(.95, .82, k);
    clouds.forEach(c => c.m.position.x = c.x + t * c.v);
    [leaves, gust, twigs, snaps, motes].forEach(p => p.userData.update(t));
    crown.forEach((b, i) => b.position.x += Math.sin(t * .9 + i) * .0006);
    // grade
    renderer.toneMappingExposure = 1.16; post.bloom.strength = .6; post.bloom.threshold = .82; post.bloom.radius = .8;
    const V = post.vig.uniforms; V.amt.value = .5; V.warm.value = .06; V.contrast.value = .16; V.sat.value = 1.16;
    const focusP = shot.id === 'wide' ? new THREE.Vector3(.8, 5, 0) : new THREE.Vector3(1.2, 4.7, 0);
    post.dof.focus = camera.position.distanceTo(focusP); post.dof.aper = shot.id === 'wide' ? 120 : 260; post.dof.maxCoc = 18; post.dof.tiltAmt = 0;
    if (shot.id === 'wide') { post.dof.tiltAmt = 14; post.dof.tiltC = .5; post.dof.tiltW = .12; post.dof.tiltF = .25; }
  }
  return { scene, update, nestWorld: () => nG.position.clone(), knightWorld: () => kG.position.clone() };
}
