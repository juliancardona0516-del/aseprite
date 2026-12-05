// Set III · El gran río — bright morning on a wide turquoise river; the party rides the kappa hippo
// (shell saddle, dish hat full of water) at full speed. Foreground reeds whip past, bow spray and wake.
import * as THREE from 'three';
import { PX, PPM, ramp, h2, fbm, mulberry, texOf, rock, ground, billboard, glow } from './lib/px.js';
import { mat, mesh, box, ridge } from './lib/kit.js';
import { sky, sea, particles } from './lib/fx.js';
import { canopy } from './lib/forest_art.js';
import { track } from './lib/lib.js';
import { HIPPO, SPX } from './art.js';
import { mount, faceCam, capLight } from './common.js';

export const hx = u => -18 + 7.2 * u;
function reeds(w, h, seed) {
  const P = new PX(w, h), R = mulberry(seed), G = ramp(['#1c3a1a', '#2e5a26', '#467e32', '#66a040', '#92c45a'], .3), C = ramp(['#3a2010', '#6a3a1a', '#8a5428'], .3);
  for (let i = 0; i < 16; i++) { let x = 2 + R() * (w - 4); const lean = (R() - .5) * .5, hh = h * (.5 + R() * .5);
    for (let y = 0; y < hh; y++) { const u = y / hh; P.set(x + lean * u * u * 10, h - 1 - y, G(.3 + u * .55 + (i % 3) * .08, i, y)); }
    if (R() > .55) { const tx = x + lean * 10, ty = h - hh; for (let j = 0; j < 6; j++) { P.set(tx, ty + j, C(.5 + (j < 2 ? .3 : 0), 0, j)); P.set(tx + 1, ty + j, C(.3, 0, j)); } } }
  P.outline(.4, [6, 14, 8]); return P.done();
}
function bamboo(w, h, seed) {
  const P = new PX(w, h), R = mulberry(seed), S = ramp(['#2a4a1a', '#3e6a24', '#5a8e30', '#7cb03e', '#a8d05a'], .3), L = ramp(['#1e4018', '#2e6024', '#4a8a30', '#6eb040'], .3);
  for (let i = 0; i < 5; i++) { const x0 = 3 + i * (w - 6) / 4 + (R() - .5) * 3, lean = (R() - .5) * .08;
    for (let y = 0; y < h - i * 9; y++) { const x = x0 + lean * (h - y), node = y % 16 === 0; P.set(x, h - 1 - y, S(node ? .3 : .6, x | 0, y)); P.set(x + 1, h - 1 - y, S(node ? .2 : .38, x | 0, y)); }
  }
  for (let k = 0; k < 70; k++) {                                   // leaf sprays: drooping blades in clusters, mostly in the upper part
    const cx = 4 + R() * (w - 8), cy = h * (.05 + Math.pow(R(), 1.4) * .6), dir = R() > .5 ? 1 : -1, len = 6 + R() * 6, droop = .25 + R() * .4;
    for (let j = 0; j < len; j++) { const x = cx + dir * j, y = cy + j * droop + j * j * .02; P.set(x, y, L(.75 - j / len * .4 + (k % 3) * .06, x | 0, y | 0)); if (j < len - 2) P.set(x, y + 1, L(.3, x | 0, y | 0)); }
  }
  P.outline(.4, [8, 16, 6]); return P.done();
}

export function buildRiver(A, cast) {
  const scene = new THREE.Scene(), R = mulberry(51);
  scene.fog = new THREE.FogExp2('#bfe2ee', .009);
  const SK = sky({ top: '#2c6cc0', mid: '#86c0ec', hor: '#e8f6ff', moonDir: new THREE.Vector3(-.4, .5, -1), moonCol: '#fff6dc', moonI: 1.5 }); scene.add(SK.mesh);
  const sun = new THREE.DirectionalLight('#fff0d4', 2.4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, near: 1, far: 80 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .04;
  scene.add(sun, sun.target, new THREE.HemisphereLight('#c4e6ff', '#3a6a4a', 1.0));

  const SEA = sea(700, { ppm: 5, deep: '#0a5c68', shallow: '#18a2a2', crest: '#bff8ee' }); SEA.u.calm.value = .25; scene.add(SEA.mesh);
  SEA.u.fogColor.value.copy(scene.fog.color); SEA.u.fogDensity.value = scene.fog.density;
  SEA.setLights([{ p: new THREE.Vector3(-40, 40, -120), c: new THREE.Color('#fff4d8'), i: .9 }]);

  // Banks: far bank (trees, bamboo, rocks) and near bank (reeds in the foreground)
  const grassM = new THREE.MeshStandardMaterial({ map: texOf(ground(96, 96, { seed: 8, grass: ['#2a5a22', '#3c7a2c', '#56963a', '#78b04a', '#a0c860'], dirt: ['#5a4630', '#7a6040', '#9a7c54', '#b89a70'], mask: () => .85 }), { repeat: [60, 2] }), roughness: .95 });
  const mudM = mat(rock(96, 48, { seed: 3, cols: ['#2a2218', '#463a28', '#64543a', '#86724e', '#a89064'] }));
  for (const [z0, d, hgt] of [[-14, 18, 1.1], [11, 14, .7]]) {
    const top = new THREE.Mesh(new THREE.PlaneGeometry(420, d), grassM); top.rotation.x = -Math.PI / 2; top.position.set(40, hgt, z0 + (z0 < 0 ? -d / 2 : d / 2)); top.receiveShadow = true; scene.add(top);
    const face = box(420, hgt + 1.5, .6, mudM); face.position.set(40, -1.5, z0); scene.add(face);
  }
  const treeT = [0, 1, 2, 3].map(i => texOf(canopy(150, 104, 61 + i * 7, { n: 8 + i, cols: ['#0e2a14', '#1a4420', '#2a6428', '#3e8432', '#5aa43e', '#82c454'] })));
  const bambooT = [1, 2, 3].map(s => texOf(bamboo(40, 150, s))), reedT = [4, 5, 6].map(s => texOf(reeds(36, 30, s)));
  const trunkM = new THREE.MeshStandardMaterial({ color: '#4a3424', roughness: 1 });
  for (let x = -40; x < 120; x += 2.2 + R() * 3) {
    const z = -15.5 - R() * 6;
    if (R() < .45) { const b = billboard(bambooT[(R() * 3) | 0], 1.4, 5.2 + R() * 1.5, {}); b.position.set(x, 1.1, z); scene.add(b); }
    else { const tr = new THREE.Mesh(new THREE.CylinderGeometry(.18, .26, 4, 6).translate(0, 2, 0), trunkM); tr.position.set(x, 1.1, z); tr.castShadow = true; scene.add(tr);
      for (let k = 0; k < 3; k++) { const s = (3.4 + R() * 2.4) * (k ? .75 : 1), c = billboard(treeT[(R() * 4) | 0], s, s * .69, { ay: .5 }); c.position.set(x + (k ? (k === 1 ? -1.3 : 1.3) : 0) + (R() - .5) * .4, 1.1 + 3.6 + (k ? -.6 : .6) + R() * .6, z + (k ? .3 : 0)); scene.add(c); } }
  }
  for (let x = -40; x < 120; x += .9 + R() * 1.4) { const r = billboard(reedT[(R() * 3) | 0], 1.6, 1.33, {}); r.position.set(x, .2, -13.6 - R() * .6); scene.add(r); }
  for (let x = -40; x < 120; x += 1.1 + R() * 1.5) { const s = 1.3 + R() * .9, r = billboard(reedT[(R() * 3) | 0], 1.6 * s, 1.33 * s, {}); r.position.set(x, .4, 7.2 + R() * 1.0); scene.add(r); }   // foreground (blurred)
  const rockM = mat(rock(64, 64, { seed: 6, cols: ['#1e2626', '#34403e', '#4e5c58', '#6c7a74', '#8e9a92'] }));
  const rocks = [];
  [[-6, -5, .8], [9, -8, 1.1], [24, -4.5, .7], [38, -7, 1.3], [52, -5, .9], [66, -8.5, 1.0], [4, 5.5, .6], [31, 6, .8], [58, 5.2, .7]].forEach(([x, z, s]) => { const g = new THREE.DodecahedronGeometry(s, 0); g.scale(1.4, .7, 1); g.translate(x, s * .2, z); scene.add(mesh(g, rockM)); rocks.push([x, z, s]); });
  [['#7aa8b8', -70, 26, 3], ['#5a86a4', -110, 40, 6]].forEach(([c, z, hM, s]) => { const r = ridge(600, hM, c, s, { ppm: 1.2, f: .018 }); r.position.set(40, 0, z); scene.add(r); });

  // —— The kappa hippo + riders on the shell ——
  const top = x => HIPPO.top[x];
  const seats = [['caballero', 60], ['arquero', 73], ['lyra', 86], ['mago', 99], ['heroe', 112], ['ronin', 125]].map(([ch, x]) => ({ ch, x, y: top(x), sink: 4 }));
  const Hm = mount(A.hippo, cast, seats); Hm.g.position.y = -(HIPPO.H - HIPPO.WL) * SPX; const root = new THREE.Group(); root.add(Hm.g); scene.add(root);
  Hm.riders.forEach(r => capLight(r, 1.35)); capLight(Hm.board, 1.4);
  const dishG = glow('#c8fbff', .9, .6); scene.add(dishG);
  const fill = new THREE.PointLight('#d8f2ff', 2, 10, 2); scene.add(fill);

  // Wake: foam left behind (V), bow spray, dish droplets
  const WK = [...Array(260)].map(() => [R(), R(), R(), R()]);
  const wake = particles(WK.length, (i, u, o) => {
    const w = WK[i], life = 1.6, age = ((u * 1.0 + w[0]) % 1) * life, tb = u - age, side = w[1] < .5 ? -1 : 1, rear = w[2] < .6;
    const x0 = hx(tb) + (rear ? -3.4 + w[3] * 1.2 : 2.6 - w[3] * 5.5); o.x = x0 - age * .6; o.z = side * (rear ? .3 + age * 1.8 : 1.0 + age * 1.3) + (w[3] - .5) * .4; o.y = .03;
    o.a = (1 - age / life) * (.55 + w[3] * .45); o.s = .09 + (1 - age / life) * .1; o.r = o.g = o.b = 1.3; }, { soft: 0, blend: THREE.NormalBlending });
  const SP = [...Array(120)].map(() => [R(), R(), R(), R()]);
  const spray = particles(SP.length, (i, u, o) => {
    const s = SP[i], life = .55, age = ((u * 1.8 + s[0]) % 1) * life, tb = u - age, side = s[1] < .5 ? -1 : 1;
    o.x = hx(tb) + 3.55 + age * (5.2 + s[2] * 2); o.y = .1 + age * (3 + s[3] * 2) - age * age * 9; o.z = side * (.4 + age * (1.6 + s[2])); o.a = Math.max(0, o.y > 0 ? 1 - age / life : 0); o.s = .1 + s[3] * .07; o.r = 1.25; o.g = 1.35; o.b = 1.35; }, { soft: 0, blend: THREE.NormalBlending });
  scene.add(wake, spray);
  const RK = [...Array(90)].map(() => [R(), R(), R()]);
  const rockFoam = particles(RK.length, (i, u, o) => { const r = rocks[i % rocks.length], k = RK[i], a = k[0] * 6.28 + u * .8, d = r[2] * (1.3 + .3 * Math.sin(u * 3 + k[1] * 6)); o.x = r[0] + Math.cos(a) * d * 1.3 - ((u * .6 + k[2]) % 1) * 1.5; o.z = r[1] + Math.sin(a) * d; o.y = .04; o.a = .7; o.s = .08; o.r = o.g = o.b = 1.2; }, { soft: 0, blend: THREE.NormalBlending });
  scene.add(rockFoam);

  const cam = track([[0, [5.6, 3.5, 12.6, 1.3, 1.7]], [1.8, [2.6, 4.6, 12.0, .8, 1.7]], [4.2, [-.3, 6.0, 12.6, .2, 1.5]], [7.0, [-.8, 6.4, 13.0, .4, 1.5]], [9.0, [-3.2, 7.4, 14.6, 2.2, 1.4]]]);
  const _v = new THREE.Vector3();
  function update(u, camera, post, renderer) {
    const x = hx(u), f = Math.floor(u * 6) % 4, b = [0, 1, 0, -1][f];
    const [dx, y, z, lx, ly] = cam(u);
    camera.fov = 40; camera.updateProjectionMatrix(); camera.position.set(x + dx, y, z); camera.lookAt(x + lx, ly, 0);
    root.position.set(x, 0, 0); faceCam(root, camera); root.updateMatrixWorld(true);
    Hm.frame(f, b, Hm.riders.map((_, k) => Math.abs(Math.sin(u * 9 + k * 1.3)) * .03));
    Hm.world(HIPPO.dish[0], HIPPO.dish[1] - 1 + [0, -1, 0, 1][f], _v); dishG.position.copy(_v); dishG.material.opacity = .45 + .25 * Math.sin(u * 7);
    sun.position.set(x - 12, 22, 16); sun.target.position.set(x, 0, -2);
    fill.position.set(x + 1, 3.5, 4);
    SEA.u.t.value = u; SEA.u.camPos.value.copy(camera.position);
    wake.userData.update(u); spray.userData.update(u); rockFoam.userData.update(u);
    renderer.toneMappingExposure = 1.02; post.bloom.strength = .42; post.bloom.threshold = .9;
    const V = post.vig.uniforms; V.amt.value = .45; V.warm.value = .06; V.sat.value = 1.12;
    post.dof.focus = camera.position.distanceTo(_v.set(x, 1.6, 0)); post.dof.aper = 260; post.dof.maxCoc = 18;
  }
  return { scene, update };
}
