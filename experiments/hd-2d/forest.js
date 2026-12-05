// Set I · El bosque del gólem — night forest, the party rides a mossy stone golem along the path.
// Cold moonlight + fog; warm practical = the lantern on the golem's back; cyan = runes, eye, the mage's orb.
import * as THREE from 'three';
import { PPM, texOf, spriteMats, billboard, glow, radialTex, mulberry, rock } from './lib/px.js';
import { mat, mesh } from './lib/kit.js';
import { particles, beamCard, flick } from './lib/fx.js';
import { pathZ, bark, canopy, fern, grassTuft, mushroom, forestGround, treeline } from './lib/forest_art.js';
import { clamp, seg, ss, eio, lerp, track } from './lib/lib.js';
import { GOLEM, SPX } from './art.js';
import { mount, faceCam, shake, capLight } from './common.js';

export const SPEED = 1.5, X0 = -6;
export const gx = u => X0 + SPEED * u;

export function buildForest(A, cast) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#122339');
  scene.fog = new THREE.FogExp2('#152a48', .035);
  const R = mulberry(31);

  const moon = new THREE.DirectionalLight('#8aa8e4', 1.25); moon.castShadow = true; moon.shadow.mapSize.set(2048, 2048);
  Object.assign(moon.shadow.camera, { left: -18, right: 18, top: 16, bottom: -16, near: 1, far: 70 }); moon.shadow.bias = -.0008; moon.shadow.normalBias = .03;
  scene.add(moon, moon.target, new THREE.HemisphereLight('#36527e', '#07090c', 1.0));

  // Ground with the path
  const GW = 56, GD = 34, GZ = -5, GX = 2;
  const gnd = new THREE.Mesh(new THREE.PlaneGeometry(GW, GD), new THREE.MeshStandardMaterial({ map: texOf(forestGround(GW * PPM, GD * PPM, (u, v) => [GX - GW / 2 + u * GW, GZ - GD / 2 + v * GD])), roughness: .95 }));
  gnd.rotation.x = -Math.PI / 2; gnd.position.set(GX, 0, GZ); gnd.receiveShadow = true; scene.add(gnd);

  // Trees: 3D bark trunks + canopy billboards
  const barkM = [bark(48, 48, 3), bark(48, 48, 7)].map(c => mat(c, { rough: .95 }));
  const canopyTex = [0, 1, 2, 3].map(i => texOf(canopy(150, 104, 11 + i * 7, { n: 8 + i })));
  function tree(x, z, r, hgt, o = {}) {
    const g = new THREE.Group(), geo = new THREE.CylinderGeometry(r * .82, r * 1.05, hgt, 10, 3); geo.translate(0, hgt / 2, 0);
    g.add(mesh(geo, barkM[o.b ?? 0]));
    for (let k = 0; k < 4; k++) { const a = k / 4 * Math.PI * 2 + R(), rg = new THREE.ConeGeometry(r * .5, r * 1.6, 5); rg.rotateZ(Math.PI / 2 + .9); rg.rotateY(a); rg.translate(Math.cos(a) * r * .9, r * .25, -Math.sin(a) * r * .9); g.add(mesh(rg, barkM[o.b ?? 0])); }
    for (let k = 0; k < (o.canopy ?? 3); k++) { const s = (o.cs ?? 5.5) * (.75 + R() * .5), c = billboard(canopyTex[(k + (o.b ?? 0)) % 4], s, s * .69, { ay: .5 }); c.position.set((R() - .5) * s * .5, hgt * (o.ch ?? .82) + (R() - .3) * 1.6, (R() - .5) * 1.2); g.add(c); }
    g.position.set(x, 0, z); scene.add(g); return g;
  }
  for (let x = -20; x < 24; x += 2.4 + R() * 1.6) tree(x + R(), -4 - R() * 3, .4 + R() * .3, 13, { b: (x * 7 | 0) & 1, cs: 6, ch: .62 });
  for (let x = -22; x < 26; x += 3.2 + R() * 2) tree(x, -10 - R() * 5, .55 + R() * .3, 14, { b: 1, cs: 7, ch: .5 });
  [[-12, 4.6, .5], [3.6, 4.4, .55], [13.5, 4.8, .5]].forEach(([x, z, r], i) => tree(x, z, r, 14, { b: i & 1, canopy: 0 }));        // foreground trunks (parallax)
  [[-8.5, -2.2], [-1.2, -2.4], [5.2, -2.1], [10.5, -2.3]].forEach(([x, z], i) => tree(x, z, .24, 8, { b: i & 1, cs: 3.4, ch: .55, canopy: 2 }));
  { const lg = new THREE.CylinderGeometry(.34, .42, 4.6, 9); lg.rotateZ(Math.PI / 2); lg.rotateY(.25); lg.translate(-3.5, .32, -2.9); scene.add(mesh(lg, barkM[1])); }
  const rockM = mat(rock(64, 64, { seed: 4, cols: ['#0b0c10', '#171820', '#24252e', '#33343e', '#474854'] }));
  [[-4.6, -1.7, .45], [2.4, 2.0, .38], [7.2, -1.6, .55], [-9.4, 1.8, .5], [11.6, 1.9, .42]].forEach(([x, z, s]) => { const g = new THREE.DodecahedronGeometry(s, 0); g.scale(1.3, .75, 1); g.translate(x, s * .5, z); scene.add(mesh(g, rockM)); });

  function scatter(canvas, wM, hM, n, place) {
    const M = spriteMats(texOf(canvas), null), geo = new THREE.PlaneGeometry(wM, hM).translate(0, hM / 2, 0);
    const im = new THREE.InstancedMesh(geo, M.m, n); im.castShadow = true; im.customDepthMaterial = M.depth; im.customDistanceMaterial = M.dist;
    const o = new THREE.Object3D();
    for (let i = 0; i < n; i++) { const [x, z, s] = place(i); o.position.set(x, 0, z); o.rotation.set(0, (R() - .5) * .5, 0); o.scale.set(s * (R() > .5 ? 1 : -1), s, s); o.updateMatrix(); im.setMatrixAt(i, o.matrix); }
    scene.add(im);
  }
  const offPath = (minD = 1.4) => { for (; ;) { const x = -18 + R() * 40, z = -8 + R() * 12, d = Math.abs(z - pathZ(x)); if (d > minD) return [x, z]; } };
  [grassTuft(18, 12, 4), grassTuft(20, 14, 9), grassTuft(16, 10, 13)].forEach(c => scatter(c, .75, .5, 80, () => { const [x, z] = offPath(1.2 + R() * .5); return [x, z, .8 + R() * .7]; }));
  [fern(44, 26, 2), fern(40, 24, 6)].forEach(c => scatter(c, 1.7, 1.0, 30, () => { const [x, z] = offPath(1.8); return [x, z, .8 + R() * .6]; }));
  scatter(fern(44, 26, 17), 2.8, 1.65, 12, i => [-16 + i * 3.4 + R() * 1.5, 5.6 + R() * 1.8, 1 + R() * .5]);   // big foreground ferns (blurred)
  for (let i = 0; i < 26; i++) { const [x, z] = offPath(2.2); if (z > 0) continue; const s = 1.4 + R() * 1.8, b = billboard(canopyTex[i % 4], s, s * .69, { ay: .12 }); b.position.set(x, 0, z - .4); scene.add(b); }
  const mushGlows = [];
  [[-7.1, -2.0], [-2.6, -2.5], [1.1, -2.0], [6.2, -1.6], [-5.2, 1.6], [8.8, 1.5], [12.2, -1.9], [3.4, 1.7]].forEach(([x, z], i) => {
    const m = mushroom(5 + i), b = billboard(texOf(m.c), .5, .43, { em: texOf(m.e), emCol: '#9ff6ff', emI: 1.4, shadow: false }); b.position.set(x, 0, z); scene.add(b);
    const g = glow('#6fe8ff', .9, .5); g.position.set(x, .2, z + .05); scene.add(g); mushGlows.push(g);
  });
  { const tl = new THREE.Mesh(new THREE.PlaneGeometry(90, 14).translate(0, 7, 0), new THREE.MeshBasicMaterial({ map: texOf(treeline(270, 42)), transparent: true, alphaTest: .5 })); tl.position.set(2, 0, -20); scene.add(tl); }

  // Moonbeams
  const shafts = [], moonDir = new THREE.Vector3(.36, -1, -.3).normalize();
  [[-4.3, -.8, 1.1], [3.2, -.4, .9], [9.5, -1.2, .8]].forEach(([x, z, k]) => {
    const top = new THREE.Vector3(x, 0, z).addScaledVector(moonDir, -16), b = beamCard(16.5, 1.3, 2.4, '#a8c2ff', { k: .3 * k, fall: .35 }); scene.add(b); shafts.push({ b, top, k });
    const sp = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.7), new THREE.MeshBasicMaterial({ map: radialTex('spot', [[0, 'rgba(255,255,255,.9)'], [.5, 'rgba(255,255,255,.35)'], [1, 'rgba(255,255,255,0)']]), color: new THREE.Color('#7f9ee8').multiplyScalar(.22 * k), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
    sp.rotation.x = -Math.PI / 2; sp.position.set(x, .02, z); scene.add(sp);
  });
  const FF = [...Array(90)].map(() => [-14 + R() * 30, .3 + R() * 3.4, -6 + R() * 10, R() * 20, .5 + R()]);
  const flies = particles(FF.length, (i, t, o) => { const f = FF[i]; o.x = f[0] + Math.sin(t * .31 * f[4] + f[3]) * 1.1; o.y = f[1] + Math.sin(t * .47 + f[3] * 1.7) * .35; o.z = f[2] + Math.cos(t * .23 * f[4] + f[3]) * .7;
    const bl = Math.max(0, Math.sin(t * (.9 + f[4] * .6) + f[3] * 3)); o.a = .15 + Math.pow(bl, 3) * 1.6; o.s = .11; o.r = 2.2; o.g = 2.8; o.b = .7; }, { soft: 1 });
  scene.add(flies);

  // —— The golem + riders (back → front): rōnin, caballero, arquero, Lyra, héroe, mago (with the orb, on the shoulder) ——
  const top = x => GOLEM.top[x];
  const seats = [['ronin', 38], ['caballero', 53], ['arquero', 67], ['lyra', 81], ['heroe', 95], ['mago', 111]].map(([ch, x]) => ({ ch, x, y: top(x) }));
  const G = mount(A.golem, cast, seats); G.g.position.y = -4 * SPX; const root = new THREE.Group(); root.add(G.g); scene.add(root);
  G.riders.forEach(r => capLight(r, 1.5)); capLight(G.board, 1.6);
  const mage = G.riders[5];
  const lantern = new THREE.PointLight('#ffa648', 9, 11, 1.3); scene.add(lantern);
  const lanG = glow('#ffc070', 1.0, 1.1), lanG2 = glow('#ff9a40', 3.4, .3); scene.add(lanG, lanG2);
  const eye = new THREE.PointLight('#5fe6ff', 3, 6, 1.6), eyeG = glow('#7ff0ff', 1.4, .7); scene.add(eye, eyeG);
  const orb = new THREE.PointLight('#a8f4ff', 4, 7, 1.5), orbG = glow('#bff8ff', .9, 1.1), orbG2 = glow('#6fe0ff', 2.6, .35); scene.add(orb, orbG, orbG2);
  const fill = new THREE.PointLight('#8fa6e0', 1.6, 9, 2); scene.add(fill);
  // Dust kicked up at each footfall
  const DU = [...Array(60)].map(() => [R(), R(), R(), R()]);
  const dust = particles(DU.length, (i, t, o) => { const d = DU[i], k = Math.floor(t * 2), ph = t * 2 - k, side = (k % 2) ? .55 : -.65; const x0 = gx(k / 2) + side + (d[0] - .5) * 1.2;
    o.x = x0 + (d[0] - .5) * ph * 1.4; o.y = .05 + ph * (.3 + d[1] * .6); o.z = pathZ(x0) + (d[2] - .5) * 1.2 + .4; o.a = (1 - ph) * .5 * (d[3] > .3 ? 1 : 0); o.s = .07; o.r = .55; o.g = .62; o.b = .8; }, { soft: 1, blend: THREE.NormalBlending });
  scene.add(dust);

  // Camera: hook close on the eye + the mage's orb → high 3/4 tracking wide
  const cam = track([[0, [2.8, 4.1, 7.6, 1.55, 3.2]], [1.2, [2.3, 4.7, 8.8, 1.1, 3.1]], [3.6, [.7, 7.2, 13.6, .4, 2.5]], [6.5, [.2, 7.8, 14.4, .2, 2.4]], [9.2, [-.2, 8.2, 15, .1, 2.3]]]);
  const hits = [0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9];
  const _v = new THREE.Vector3();
  function update(u, camera, post, renderer) {
    const x = gx(u), z = pathZ(x), f = Math.floor(u * 4) % 4, bob = [1, -1, 1, -1][f];
    const [cx, cy, cz, lx, ly] = cam(u), sk = shake(u, hits, .035);
    camera.fov = 40; camera.updateProjectionMatrix();
    camera.position.set(x + cx, cy + sk, z + cz); camera.lookAt(x + lx, ly + sk * .5, z);
    root.position.set(x, 0, z); faceCam(root, camera); root.updateMatrixWorld(true);
    G.frame(f, bob, G.riders.map((_, k) => Math.max(0, Math.sin(u * 8 + k * 1.7)) * .02));
    moon.position.set(x - 8, 20, z + 9); moon.target.position.set(x + 2, 0, z - 2);
    const fk = flick(u, 3);
    G.world(GOLEM.lantern[0] + 2, GOLEM.lantern[1] + bob + 4, _v); lanG.position.copy(_v); lanG2.position.copy(_v); lantern.position.copy(_v).add(new THREE.Vector3(0, 0, .6)); lantern.intensity = 9 * fk; lanG.material.opacity = .85 + .15 * fk; lanG2.material.opacity = .3 * fk;
    G.world(GOLEM.eye[0] + 6, GOLEM.eye[1] - 3 + bob, _v); eyeG.position.copy(_v); eye.position.copy(_v).add(new THREE.Vector3(.6, 0, .8));
    _v.set(mage.position.x + (22.5 - 14) * SPX, mage.position.y + (mage.userData.h - 7.5) * SPX, mage.position.z + .05); G.g.localToWorld(_v);
    const pulse = .85 + .15 * Math.sin(u * 5.3); orbG.position.copy(_v); orbG2.position.copy(_v); orb.position.copy(_v).add(new THREE.Vector3(.2, .1, .5)); orb.intensity = 4 * pulse; orbG2.material.opacity = .35 * pulse;
    fill.position.set(x - .4, 3.4, z + 3.2);
    mushGlows.forEach((g, i) => g.material.opacity = .35 + .15 * Math.sin(u * 1.3 + i * 2));
    shafts.forEach(s => { const side = s.b.userData.aim(s.top, moonDir, camera); s.b.material.uniforms.k.value = .28 * s.k * side; s.b.material.uniforms.t.value = u; });
    flies.userData.update(u); dust.userData.update(u);
    renderer.toneMappingExposure = 1.22; post.bloom.strength = .62; post.bloom.threshold = .8;
    const V = post.vig.uniforms; V.amt.value = .7; V.warm.value = 0; V.sat.value = 1.06;
    post.dof.focus = camera.position.distanceTo(_v.set(x, 2.6, z)); post.dof.aper = 300; post.dof.maxCoc = 20;
  }
  return { scene, update, ambience: { hits } };
}
