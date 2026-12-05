// Pixel Quest · Rumbo al desierto — 2.5D pixel art (three.js). Four sets, one renderer:
// forest (golem) → cliffs (winged goats) → river (kappa hippo) → desert (arrival). Deterministic window.__draw(t).
import * as THREE from 'three';
import { makePost } from './lib/post_ts.js';
import { seg } from './lib/lib.js';
import { DUR, SETS } from './story.js';
import { golemAtlas, goatAtlas, hippoAtlas, loadCast } from './art.js';
import { drawOverlay, uiReady } from './ui.js';

const W = 1080, H = 1920, Q = new URLSearchParams(location.search), SS = +(Q.get('ss') ?? 1);
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const camera = new THREE.PerspectiveCamera(40, W / H, .3, 2000);

const cast = await loadCast(), A = { golem: golemAtlas(), goat: goatAtlas(), hippo: hippoAtlas() };
const ONLY = Q.get('only'), builders = {
  forest: async () => (await import('./forest.js')).buildForest(A, cast),
  cliffs: async () => (await import('./cliffs.js')).buildCliffs(A, cast),
  river: async () => (await import('./river.js')).buildRiver(A, cast),
  desert: async () => (await import('./desert.js')).buildDesert(A, cast),
};
const sets = [];
for (const s of SETS) if (!ONLY || ONLY === s.id) sets.push({ ...s, ...(await builders[s.id]()) });

const post = makePost(renderer, sets[0].scene, camera, W, H, { ssaa: SS });
const V = post.vig.uniforms;
await uiReady();
const out = document.getElementById('out').getContext('2d');

function draw(t) {
  const S = sets.find(s => t >= s.t0 && t < s.t1) ?? sets[sets.length - 1];
  post.dof.scene = S.scene;
  post.bloom.strength = .55; post.bloom.radius = .75; post.bloom.threshold = .85; renderer.toneMappingExposure = 1.15;
  V.amt.value = .62; V.warm.value = .1; V.contrast.value = .2; V.sat.value = 1.05; post.dof.tiltAmt = 0;
  S.update(t - S.t0, camera, post, renderer, t);
  // dips to black between sets (the first set opens hot, on action)
  const i = SETS.findIndex(s => s.id === S.id), fin = i === 0 ? 1 : seg(t, S.t0, S.t0 + .4), fout = i === SETS.length - 1 ? 1 : 1 - seg(t, S.t1 - .3, S.t1);
  V.fade.value = Math.min(fin, fout);
  post.composer.render();
  out.drawImage(renderer.domElement, 0, 0);
  drawOverlay(out, t);
}

window.__meta = { DURATION: DUR, W, H, FPS: 30 };
window.__draw = draw;
window.__renderAudio = async () => (await import('./audio.js')).renderAudio();
draw(+(Q.get('t') ?? 0));
window.__ready = true;
