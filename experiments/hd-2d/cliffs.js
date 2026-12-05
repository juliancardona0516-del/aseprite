// Set II · Los riscos de las cabras aladas — dawn over stone pillars rising from a sea of pink mist;
// the party rides six three-horned winged goats in formation. Warm low sun (key, from the camera side) vs cool lavender sky fill.
import * as THREE from 'three';
import { PX, PPM, ramp, h2, fbm, texOf, rock, ground, billboard, glow, mulberry, radialTex } from './lib/px.js';
import { mat, mesh, ridge } from './lib/kit.js';
import { sky, particles } from './lib/fx.js';
import { canopy, grassTuft } from './lib/forest_art.js';
import { track } from './lib/lib.js';
import { GOAT } from './art.js';
import { mount, faceCam, capLight } from './common.js';

export const lead = u => -9 + 3.0 * u;
function cloudCanvas(seed, w = 256, h = 96) {
  const P = new PX(w, h), R = ramp(['#9a6e9e', '#c48aaa', '#e6a8b4', '#f8c8bc', '#ffe4cc'], .35), RIM = ramp(['#ffe2c0', '#fff2dc', '#ffffff']);
  const N = (x, y) => { const u = x / w, v = y / h, e = Math.sin(u * Math.PI) * Math.sin(v * Math.PI); return fbm(x * .03, y * .06, seed, 5) * 1.25 + e * .55 - .7; };
  P.fill((x, y) => { const n = N(x, y); if (n < .05) return null; if (N(x, y - 3) < .05) return RIM(.35 + h2(x, y, seed) * .5, x, y); return R(.3 + n * 1.2 - y / h * .35, x, y); });
  return P.done();
}
function mistCanvas(seed, w = 256, h = 256) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), d = g.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const n = fbm(x * .02, y * .02, seed, 5), a = Math.max(0, Math.min(1, (n - .38) * 2.6)), i = (y * w + x) * 4; d.data[i] = 255; d.data[i + 1] = 226; d.data[i + 2] = 232; d.data[i + 3] = Math.round(a * 4) / 4 * 255; }
  g.putImageData(d, 0, 0); return c;
}

export function buildCliffs(A, cast) {
  const scene = new THREE.Scene(), R = mulberry(77);
  scene.fog = new THREE.FogExp2('#e2a6b2', .013);
  const SK = sky({ top: '#3d4790', mid: '#cf86a4', hor: '#ffcf9e', moonDir: new THREE.Vector3(-.55, .1, -1), moonCol: '#fff0c8', moonI: 2.2 }); scene.add(SK.mesh);

  const sun = new THREE.DirectionalLight('#ffc6a0', 2.3); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, near: 1, far: 90 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .04;
  scene.add(sun, sun.target, new THREE.HemisphereLight('#b4b0ec', '#5a3650', 1.0));
  const rim = new THREE.DirectionalLight('#ffb07a', 1.2); rim.position.set(-30, 8, -60); scene.add(rim);

  // Stone pillars rising from the mist, grassy caps with shrubs
  const rockM = mat(rock(96, 96, { seed: 9, cols: ['#2a1e2c', '#4a3440', '#6c4c52', '#8e6a62', '#b08a76', '#cdaa8e'] }), { rough: .95 });
  const capM = new THREE.MeshStandardMaterial({ map: texOf(ground(96, 96, { seed: 4, grass: ['#2a3a24', '#3e5a2e', '#587a38', '#7a9a44', '#a2b856'], dirt: ['#4a3a30', '#6a5040', '#8a6a50', '#a88a68'], mask: () => .9 }), { repeat: [1, 1] }), roughness: .95 });
  const shrubT = [0, 1, 2].map(i => texOf(canopy(90, 62, 41 + i * 5, { n: 6, cols: ['#1a2a1a', '#284026', '#3a5a30', '#52783a', '#6e9444', '#94b456'] })));
  const tuftT = [3, 8].map(s => texOf(grassTuft(18, 12, s)));
  function pillar(x, z, r, topY, o = {}) {
    const hgt = topY + 40, geo = new THREE.CylinderGeometry(r * .92, r * 1.25, hgt, 14, 12), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) { const X = p.getX(i), Y = p.getY(i), Z = p.getZ(i), a = Math.atan2(Z, X), k = 1 + (fbm(a * 2 + x, Y * .12, 3, 3) - .5) * .45 + (Math.floor((Y + hgt / 2) / 2.2) % 2 ? .04 : 0); p.setX(i, X * k); p.setZ(i, Z * k); }
    geo.translate(0, topY - hgt / 2, 0); const m = mesh(geo, rockM); m.position.set(x, 0, z); scene.add(m);
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.0, r * .9, .5, 14), capM); cap.position.set(x, topY + .05, z); cap.receiveShadow = true; cap.castShadow = true; scene.add(cap);
    if (o.shrubs !== false) for (let k = 0; k < Math.round(r * 1.4); k++) { const a = R() * 6.28, d = R() * r * .75, s = .9 + R() * 1.6, b = billboard(shrubT[k % 3], s, s * .69, { ay: .1 }); b.position.set(x + Math.cos(a) * d, topY + .3, z + Math.sin(a) * d); scene.add(b); }
    for (let k = 0; k < r * 4; k++) { const a = R() * 6.28, d = R() * r * .85, b = billboard(tuftT[k % 2], .7, .47, { shadow: false }); b.position.set(x + Math.cos(a) * d, topY + .3, z + Math.sin(a) * d); scene.add(b); }
  }
  [[-14, -2, 3.2, 3.2], [-4, -3.5, 2.6, 4.4], [5, -1.6, 3.4, 2.6], [14, -3.2, 2.8, 4.0], [22, -1.8, 3.0, 2.2], [-22, -6, 3.5, 1.5],
   [-8, -12, 4.2, 5.5], [8, -14, 4.8, 6.5], [24, -13, 4.0, 4.0], [-24, -18, 5.0, 7.5], [32, -9, 3.5, 3.0],
   [-16, -28, 6, 9], [2, -32, 7, 11], [20, -30, 6, 8], [38, -24, 5, 6], [-34, -30, 6, 7], [12, 8, 2.4, 2.6], [-6, 9, 2.2, 1.2], [26, 9, 2.6, 2.0]]
    .forEach(([x, z, r, y]) => pillar(x, z, r, y));
  // Mist layers + distant ridges + clouds
  const mists = [0, 1, 2].map(i => { const tx = texOf(mistCanvas(5 + i), { repeat: [3, 3] }); tx.magFilter = THREE.NearestFilter; tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(260, 260), new THREE.MeshLambertMaterial({ map: tx, transparent: true, depthWrite: false, opacity: .8 - i * .15, color: ['#ffffff', '#f2d6e6', '#e6c8e0'][i] }));
    m.rotation.x = -Math.PI / 2; m.position.y = -3 - i * 3.5; scene.add(m); return m; });
  { const base = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshBasicMaterial({ color: '#d896ac' })); base.rotation.x = -Math.PI / 2; base.position.y = -16; scene.add(base); }
  [['#a8709a', -90, 30, 7], ['#8a5c90', -130, 44, 11], ['#6a4a84', -180, 60, 15]].forEach(([c, z, hM, s]) => { const r = ridge(520, hM, c, s, { ppm: 1.2, f: .02 }); r.position.set(10, -14, z); scene.add(r); });
  const clouds = [];
  for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(60, 22), new THREE.MeshBasicMaterial({ map: texOf(cloudCanvas(i + 3)), transparent: true, alphaTest: .5, fog: false }));
    const far = i < 8; m.position.set(-90 + R() * 200, far ? 18 + R() * 30 : -2 + R() * 4, far ? -150 - R() * 60 : -60 - R() * 20); m.scale.setScalar(far ? 1.4 + R() : .8 + R() * .5); scene.add(m); clouds.push({ m, x: m.position.x, v: .4 + R() * .6 }); }
  const sunG = glow('#ffe2b0', 60, .6); sunG.position.set(-110, 30, -220); scene.add(sunG);

  // —— Six goats, one rider each ——
  const F = [['heroe', 0, 0, 0], ['arquero', -1.7, 1.7, -1.4], ['lyra', -1.5, -1.6, 1.2], ['caballero', -3.4, .5, -.6], ['mago', -3.7, 2.9, -2.4], ['ronin', -5.0, -1.3, .8]];
  const goats = F.map(([ch, dx, dy, dz], i) => {
    const M = mount(A.goat.body, cast, [{ ch, x: GOAT.riderX, y: GOAT.back, keep: .64, sink: 2, z: .05 }], { front: A.goat.wing });
    M.riders.forEach(r => capLight(r, 1.45)); scene.add(M.g); return { M, dx, dy, dz, ph: [0, .37, .71, .19, .55, .88][i] };
  });
  // Wind streaks (speed)
  const WS = [...Array(140)].map(() => [R(), R(), R(), R()]);
  const wind = particles(WS.length, (i, u, o) => { const w = WS[i], cx = lead(u) - 2.5; o.x = cx + 14 - ((w[0] * 28 + u * 16) % 28); o.y = 3 + w[1] * 14; o.z = -6 + w[2] * 12; o.a = .18 + w[3] * .25; o.s = .05; o.r = 1.6; o.g = 1.4; o.b = 1.3; }, { soft: 1 });
  scene.add(wind);

  const cam = track([[0, [-7, 16, 32, 2, 6.5]], [2.8, [-2.5, 12.5, 18, .2, 8]], [5.6, [-1.2, 11.2, 14, 0, 8.6]], [8.8, [.8, 10.6, 12.6, .6, 8.8]]]);
  function update(u, camera, post, renderer) {
    const L = lead(u), cx = L - 2.4, by = 9 + .5 * Math.sin(u * 1.1);
    const [dx, y, z, lx, ly] = cam(u);
    camera.fov = 40; camera.updateProjectionMatrix(); camera.position.set(cx + dx, y, z); camera.lookAt(cx + lx, ly, 0);
    goats.forEach(({ M, dx, dy, dz, ph }, i) => {
      const fl = u * 2.1 + ph, f = Math.floor(fl * 4) % 4;
      M.g.position.set(L + dx + Math.sin(u * .7 + i) * .15, by + dy + Math.sin(fl * Math.PI * 2 - 1.2) * .14, dz); faceCam(M.g, camera);
      M.frame(f, [0, 1, 2, 1][f]);
    });
    sun.position.set(cx - 14, 22, 20); sun.target.position.set(cx, 4, -2);
    mists.forEach((m, i) => { m.material.map.offset.x = u * .004 * (i + 1); });
    clouds.forEach(c => c.m.position.x = c.x + u * c.v);
    wind.userData.update(u);
    renderer.toneMappingExposure = 1.08; post.bloom.strength = .5; post.bloom.threshold = .88;
    const V = post.vig.uniforms; V.amt.value = .5; V.warm.value = .16; V.sat.value = 1.08;
    post.dof.focus = camera.position.distanceTo(new THREE.Vector3(cx, by, 0)); post.dof.aper = u < 2.6 ? 180 : 260; post.dof.maxCoc = 18;
    if (u < 3) { post.dof.tiltAmt = 14 * (1 - u / 3); post.dof.tiltC = .52; post.dof.tiltW = .1; post.dof.tiltF = .28; }
  }
  return { scene, update };
}
