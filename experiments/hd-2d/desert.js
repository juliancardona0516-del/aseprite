// Set IV · El desierto — dusk. The hippo waits in the oasis; the party walks over the sand to the gate of
// the first village; windows light up one by one, torches burn, the camera rises to an extra-wide diorama.
import * as THREE from 'three';
import { PX, PPM, ramp, hex, h2, fbm, mulberry, texOf, plaster, billboard, glow, radialTex } from './lib/px.js';
import { mat, mesh, box, fire, ridge } from './lib/kit.js';
import { sky, stars, particles, flick } from './lib/fx.js';
import { track, seg, eo, lerp, clamp } from './lib/lib.js';
import { HIPPO, SPX, walker } from './art.js';
import { mount, faceCam, capLight } from './common.js';

const P0 = new THREE.Vector3(-12, 0, 2.0), P1 = new THREE.Vector3(9.4, 0, -2.0), SPEED = 1.0, GAP = .75, S0 = 8.6;
export const pathAt = (s, out = new THREE.Vector3()) => out.copy(P0).lerp(P1, clamp(s / P0.distanceTo(P1)));
function sandCanvas(w, h, seed) {
  const P = new PX(w, h), R = ramp(['#5a2e2a', '#86483a', '#b06a4a', '#d08e5c', '#eab276', '#f8d29a'], .35);
  P.fill((x, y) => { const rip = Math.sin(x * .55 + fbm(x * .05, y * .05, seed) * 9 + y * .12); let v = .52 + (fbm(x * .04, y * .04, seed + 2) - .5) * .5 + (rip > .75 ? .06 : rip < -.85 ? -.06 : 0); if (h2(x, y, seed) > .985) v += .2; return R(v, x, y); });
  return P.done();
}
function palm(w, h, seed) {
  const P = new PX(w, h), R = mulberry(seed), T = ramp(['#2a1a12', '#4a3020', '#6e4a2e', '#8e6a42'], .3), L = ramp(['#10200e', '#1e3a16', '#2e5a20', '#467a2c', '#64983a'], .3);
  const bend = (R() - .5) * 14, cx = w / 2, crown = [cx + bend, h * .3];
  for (let y = h - 1; y > crown[1]; y--) { const u = (h - y) / (h - crown[1]), x = cx + bend * u * u; for (let i = -2; i <= 2; i++) P.set(x + i, y, T(.55 - i * .12 + ((y >> 2) % 2 ? .12 : -.05), x | 0, y)); }
  for (let k = 0; k < 9; k++) { const a = -Math.PI * (.05 + .9 * k / 8) + (R() - .5) * .2, len = w * (.34 + R() * .14);
    for (let s = 0; s < len; s++) { const u = s / len, x = crown[0] + Math.cos(a) * s, y = crown[1] + Math.sin(a) * s * .55 + u * u * len * .55; P.set(x, y, L(.75 - u * .3, x | 0, y | 0)); P.set(x, y + 1, L(.45, x | 0, y | 0));
      if (s % 2 === 0) for (let j = 1; j < 5 - u * 3; j++) { P.set(x + Math.sin(a) * j * .4, y + j, L(.5 - j * .05, x | 0, y | 0)); } } }
  for (let i = 0; i < 3; i++) P.ellipse(crown[0] - 2 + i * 2, crown[1] + 3, 1.6, 1.6, '#4a3018');
  P.outline(.4, [20, 10, 14]); return P.done();
}

export function buildDesert(A, cast) {
  const scene = new THREE.Scene(), R = mulberry(91);
  scene.fog = new THREE.FogExp2('#b4706e', .011);
  const SK = sky({ top: '#1c1c4c', mid: '#8a4a7c', hor: '#ffa868', moonDir: new THREE.Vector3(.45, .05, -1), moonCol: '#ffcf8a', moonI: 2.6 }); scene.add(SK.mesh);
  const ST = stars(500, 7); scene.add(ST);
  const key = new THREE.DirectionalLight('#ffb27a', 1.9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -30, right: 30, top: 30, bottom: -30, near: 1, far: 120 }); key.shadow.bias = -.0006; key.shadow.normalBias = .05;
  scene.add(key, key.target, new THREE.HemisphereLight('#6c5cac', '#5a3020', 1.0));

  // Sand: gentle dunes away from the road
  { const geo = new THREE.PlaneGeometry(220, 140, 110, 70); geo.rotateX(-Math.PI / 2); const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), road = Math.min(1, Math.abs(z - lerp(2.0, -2, clamp((x + 12) / 21.4))) / 6) * (Math.hypot(x + 5, z + 9.5) < 9 ? .15 : 1), town = x > 4 && z < -2 ? .15 : 1;
      p.setY(i, (Math.pow(fbm(x * .03, z * .05, 7, 3), 1.6) * 7 - .6) * road * town * clamp((-z + 2) / 10 + .3)); }
    geo.computeVertexNormals();
    const g = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: texOf(sandCanvas(256, 256, 3), { repeat: [24, 16] }), roughness: 1 })); g.receiveShadow = true; scene.add(g); }
  [['#a8607a', -70, 14, 5], ['#7a4a78', -110, 24, 9], ['#4e3a6a', -160, 34, 12]].forEach(([c, z, hM, s]) => { const r = ridge(600, hM, c, s, { ppm: 1.2, f: .01 }); r.position.set(10, -1, z); scene.add(r); });

  // Village: adobe houses on terraces, domes, a tower, wall + gate with torches; windows switch on one by one
  const wallM = mat(plaster(96, 96, { seed: 4, wall: ['#7e4c38', '#a46c4c', '#c48c62', '#dcae7c'], beams: [] }));
  const wallM2 = mat(plaster(96, 96, { seed: 9, wall: ['#8a5a44', '#b07a58', '#cc9a70', '#e6c08e'], beams: [] }));
  const domeM = new THREE.MeshStandardMaterial({ color: '#d8e8e4', roughness: .7 }), domeM2 = new THREE.MeshStandardMaterial({ color: '#2a9a9a', roughness: .5 });
  const winTex = (() => { const P = new PX(8, 12), E = new PX(8, 12), G = ramp(['#8a3e14', '#e0822c', '#ffc05a', '#ffe6a4'], .3); P.fill((x, y) => { const arch = y < 3 && Math.abs(x - 3.5) > 1.5 + y; if (arch) return null; const c = G(.55 + (1 - y / 12) * .3 + (h2(x, y, 3) - .5) * .2, x, y); E.set(x, y, c); return c; }); return [texOf(P.done()), texOf(E.done())]; })();
  const windows = [];
  function win(parent, x, y, z, ry, tOn) { const m = new THREE.MeshStandardMaterial({ map: winTex[0], emissiveMap: winTex[1], emissive: new THREE.Color('#ffffff'), emissiveIntensity: 0, color: '#2a1a14', alphaTest: .5, transparent: false });
    const q = new THREE.Mesh(new THREE.PlaneGeometry(.55, .82), m); q.position.set(x, y, z); q.rotation.y = ry; parent.add(q); windows.push({ m, tOn }); }
  function house(x, z, w, d, hgt, y0 = 0, o = {}) {
    const g = new THREE.Group(), b = box(w, hgt, d, o.m ?? wallM); g.add(b);
    for (const [sx, sz, sw, sd] of [[0, d / 2, w, .2], [0, -d / 2, w, .2], [w / 2, 0, .2, d], [-w / 2, 0, .2, d]]) { const pp = box(sw, .35, sd, o.m ?? wallM); pp.position.set(sx, hgt, sz); g.add(pp); }
    if (o.dome) { const dm = new THREE.Mesh(new THREE.SphereGeometry(Math.min(w, d) * .36, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), o.dome === 2 ? domeM2 : domeM); dm.position.y = hgt; dm.castShadow = dm.receiveShadow = true; g.add(dm); }
    const nw = Math.max(1, Math.floor(w / 1.6)); for (let i = 0; i < nw; i++) { const wx = -w / 2 + (i + .5) * w / nw; if (R() < .8) win(g, wx, hgt * .6, d / 2 + .02, 0, 4.0 + R() * 3.4); }
    if (o.door !== false) { const dr = box(.8, 1.3, .1, new THREE.MeshStandardMaterial({ color: '#2a160e' })); dr.position.set((R() - .5) * (w - 1.2), 0, d / 2 + .02); g.add(dr); }
    g.position.set(x, y0, z); scene.add(g); return g;
  }
  const H = [[12, -6, 3.2, 3, 2.6], [15.8, -6.5, 2.8, 3.2, 3.4, 0, { dome: 1 }], [19.4, -5.8, 3.6, 3, 2.4, 0, { m: wallM2 }], [23, -6.4, 3, 3, 3.0], [26.5, -6, 3.4, 3.4, 2.6, 0, { dome: 2 }],
    [13.5, -10, 3.4, 3.2, 3.0, 1.2, { m: wallM2 }], [17.6, -10.6, 3, 3, 2.6, 1.2, { dome: 1 }], [21.4, -10, 3.6, 3.4, 3.2, 1.2], [25.6, -10.4, 3, 3, 2.8, 1.2, { m: wallM2 }],
    [15.4, -14, 3.6, 3.2, 3.2, 2.4], [20.2, -14.4, 3.2, 3.2, 2.6, 2.4, { dome: 2 }], [24.4, -14, 3, 3, 3.4, 2.4, { m: wallM2 }]];
  H.forEach(a => house(...a));
  { const terr = [[19, -10.3, 18, 3.6, 1.2], [19.6, -14.2, 14, 4, 2.4]]; terr.forEach(([x, z, w, d, hgt]) => { const b = box(w, hgt, d, wallM2); b.position.set(x, 0, z); scene.add(b); }); }
  const tower = house(29.5, -11.5, 2.4, 2.4, 9, 0, { dome: 2, door: false, m: wallM2 });
  // Wall + gate (opening at P1)
  for (const [x0, x1] of [[4.5, 8.4], [10.4, 31]]) { const b = box(x1 - x0, 2.4, .8, wallM); b.position.set((x0 + x1) / 2, 0, -2.6); scene.add(b);
    for (let x = x0 + .3; x < x1 - .2; x += .9) { const c = box(.45, .4, .8, wallM); c.position.set(x, 2.4, -2.6); scene.add(c); } }
  for (const x of [8.1, 10.7]) { const p = box(1.0, 3.6, 1.2, wallM2); p.position.set(x, 0, -2.6); scene.add(p); }
  { const l = box(3.6, .7, 1.2, wallM2); l.position.set(9.4, 3.4, -2.6); scene.add(l); }
  const torches = [], fires = [];
  for (const x of [7.4, 11.4]) { const post = box(.14, 1.6, .14, new THREE.MeshStandardMaterial({ color: '#3a2416' })); post.position.set(x, 0, -1.6); scene.add(post);
    const fl = fire(.7, { i: 3.4, seed: x }); const g = new THREE.Group(); g.position.set(x, 1.6, -1.6); g.add(fl); scene.add(g); fires.push(fl);
    const L = new THREE.PointLight('#ff9a48', 6, 9, 1.4); L.position.set(x, 2.1, -1.2); scene.add(L); const gl = glow('#ffb060', 1.6, .8); gl.position.set(x, 2.0, -1.55); scene.add(gl); torches.push([L, gl]); }
  const townLights = [[15, 2.6, -4.5], [21, 3.4, -8.5], [18, 4.4, -12.5], [26, 3.0, -4.5]].map(([x, y, z]) => { const L = new THREE.PointLight('#ffa860', 0, 10, 1.5); L.position.set(x, y, z); scene.add(L); return L; });

  // Oasis: pond + palms + the hippo waiting (no riders)
  const palmT = [1, 2, 3, 4].map(s => texOf(palm(64, 96, s)));
  { const pond = new THREE.Mesh(new THREE.CircleGeometry(5.2, 40), new THREE.MeshStandardMaterial({ color: '#1a8a92', emissive: '#0a4a54', emissiveIntensity: .6, roughness: .2, metalness: .1 })); pond.rotation.x = -Math.PI / 2; pond.scale.set(1.3, 1, 1); pond.position.set(-5, .06, -9.5); scene.add(pond); }
  [[-11.5, -10.5], [-10.4, -6.6], [.8, -11.2], [.4, -6.8], [-13.5, -8], [4.6, -4.2], [30.5, -4], [3.2, -8.5], [-4.5, -15]].forEach(([x, z], i) => { const s = 2.6 + R() * 1.4, b = billboard(palmT[i % 4], s * .67, s, {}); b.position.set(x, 0, z); scene.add(b); });
  const hip = mount(A.hippo, cast, []); hip.g.scale.setScalar(.6); hip.g.position.set(-5, -(HIPPO.H - HIPPO.WL) * SPX * .6 + .06, -9.2); scene.add(hip.g); capLight(hip.board, 1.4);

  // The party on foot (front → back)
  const order = ['heroe', 'lyra', 'arquero', 'caballero', 'mago', 'ronin'], zj = [0, .35, -.25, .45, -.1, .25];
  const walkers = order.map(id => { const m = walker(cast[id]); capLight(m, 1.5); scene.add(m); return m; });
  const DU = [...Array(50)].map(() => [R(), R(), R()]);
  const sandDust = particles(DU.length, (i, u, o) => { const d = DU[i]; o.x = -12 + ((d[0] * 50 + u * 1.4) % 50); o.y = .2 + d[1] * 2.5 + Math.sin(u + d[2] * 6) * .2; o.z = -6 + d[2] * 10; o.a = .25; o.s = .04; o.r = 1.4; o.g = 1.1; o.b = .8; }, { soft: 1 });
  scene.add(sandDust);
  const fillL = new THREE.PointLight('#ffd8b0', 1.4, 8, 2); scene.add(fillL);

  const wideT = track([[0, [7.5, 13.5, 26, 11, 1.6, -6]], [3.2, [8.8, 14.8, 28.2, 11.8, 1.4, -6]]]);
  const _v = new THREE.Vector3(), _c = new THREE.Vector3(), _l = new THREE.Vector3();
  function update(u, camera, post, renderer) {
    pathAt(S0 + u * SPEED - 1.95, _c);
    const near = [_c.x + .3, 4.8, _c.z + 12.8, _c.x + .4, 1.0, _c.z - 1.0], far = wideT(Math.max(0, u - 7.8)), k = THREE.MathUtils.smootherstep(u, 4.8, 7.8);
    const [cx, cy, cz, lx, ly, lz] = near.map((v, i) => lerp(v, far[i], k));
    camera.fov = 40; camera.updateProjectionMatrix(); camera.position.set(cx, cy, cz); camera.lookAt(_l.set(lx, ly, lz));
    const f = Math.floor(u * 8) % 4;
    walkers.forEach((m, k) => { const s = S0 + u * SPEED - k * GAP; pathAt(s, _v); m.position.set(_v.x, 0, _v.z + zj[k]); faceCam(m, camera); m.userData.frame((f + k) % 4); m.visible = s < P0.distanceTo(P1) + .4; });
    fillL.position.set(_c.x, 2.4, _c.z + 2.8);
    hip.g.rotation.y = 0; faceCam(hip.g, camera); hip.frame(Math.floor(u * 3) % 4);
    key.position.set(cx + 16, 9, cz + 6); key.target.position.set(lx, 0, -4);
    const fk = flick(u, 2); torches.forEach(([L, g], i) => { const k = flick(u, i * 3 + 1); L.intensity = 6 * k; g.material.opacity = .7 + .2 * k; }); fires.forEach(fl => fl.userData.update(u, camera, 1));
    windows.forEach(w => { w.m.emissiveIntensity = 2.4 * eo(seg(u, w.tOn, w.tOn + .25)); });
    townLights.forEach((L, i) => L.intensity = 5 * eo(seg(u, 4.4 + i * .7, 5.2 + i * .7)) * fk);
    ST.material.uniforms.t.value = u; ST.material.uniforms.k.value = .2 + .8 * seg(u, 3, 9);
    SK.u.k.value = 1 - .25 * seg(u, 2, 11);
    sandDust.userData.update(u);
    renderer.toneMappingExposure = 1.12; post.bloom.strength = .6; post.bloom.threshold = .82;
    const V = post.vig.uniforms; V.amt.value = .6; V.warm.value = .14; V.sat.value = 1.1;
    const wide = seg(u, 5.2, 7.8); _v.copy(_c);
    post.dof.focus = lerp(camera.position.distanceTo(_v.setY(1)), camera.position.distanceTo(new THREE.Vector3(14, 2, -7)), wide); post.dof.aper = lerp(280, 160, wide); post.dof.maxCoc = 20;
    post.dof.tiltAmt = 16 * wide; post.dof.tiltC = .5; post.dof.tiltW = .09; post.dof.tiltF = .26; V.sat.value *= 1 + .1 * wide; V.contrast.value = .2 + .08 * wide;
  }
  return { scene, update };
}
