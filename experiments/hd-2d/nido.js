// Pixel Quest · El nido — 2.5D pixel art (three.js). The knight rebuilds a robins' nest in an autumn oak at sunset;
// the last close-up freezes into the illustration of the series' book and the quote is typed below it.
// Deterministic window.__draw(t).
import * as THREE from 'three';
import { makePost } from './lib/post_ts.js';
import { seg } from './lib/lib.js';
import { DUR, T, TEXT, QUOTE } from './nido_story.js';
import { buildNido } from './nido_set.js';
import { drawOverlay, uiReady } from './ui.js';
import { makeBook, PW, PH, BK, bayer8 } from './book.js';

const W = 1080, H = 1920, Q = new URLSearchParams(location.search), SS = +(Q.get('ss') ?? 1);
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const camera = new THREE.PerspectiveCamera(40, W / H, .2, 2000);
const S = buildNido();
const post = makePost(renderer, S.scene, camera, W, H, { ssaa: SS });
await uiReady();
const out = document.getElementById('out').getContext('2d');
const book = makeBook(QUOTE, T);

function drawScene(t) {
  post.dof.scene = S.scene; S.update(t, camera, post, renderer);
  post.vig.uniforms.fade.value = 1;
  post.composer.render();
}
// The illustration: the frozen last close-up, brought down to book pixels (each = 4 screen px, like the page)
let ILL = null;
function illustration() {
  if (ILL) return ILL;
  drawScene(T.freeze);
  const c = document.createElement('canvas'); c.width = BK.w; c.height = BK.h; const g = c.getContext('2d');
  const cw = BK.w * 6, ch = BK.h * 6, p = S.nestWorld().add(S.knightWorld()).multiplyScalar(.5).add(new THREE.Vector3(0, .25, 0)).project(camera);
  const sx = Math.max(0, Math.min(W - cw, Math.round((p.x * .5 + .5) * W - cw / 2))), sy = Math.max(0, Math.min(H - ch, Math.round((-p.y * .5 + .5) * H - ch / 2)));
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.drawImage(renderer.domElement, sx, sy, cw, ch, 0, 0, BK.w, BK.h);
  return (ILL = c);
}
const BOOKC = document.createElement('canvas'); BOOKC.width = W; BOOKC.height = H; const bctx = BOOKC.getContext('2d');
const MASKC = document.createElement('canvas'); MASKC.width = PW; MASKC.height = PH; const mctx = MASKC.getContext('2d'), MASKI = mctx.createImageData(PW, PH);

function draw(t) {
  if (t < T.book[0]) { drawScene(t); out.drawImage(renderer.domElement, 0, 0); drawOverlay(out, t, TEXT); return; }
  const ill = illustration();
  bctx.imageSmoothingEnabled = false; bctx.clearRect(0, 0, W, H);
  bctx.drawImage(ill, 0, 0, BK.w, BK.h, BK.x * 4, BK.y * 4, BK.w * 4, BK.h * 4);
  bctx.drawImage(book.draw(t), 0, 0, PW, PH, 0, 0, W, H);
  out.imageSmoothingEnabled = false;
  if (t >= T.book[1]) { out.drawImage(BOOKC, 0, 0); return; }
  drawScene(t); out.drawImage(renderer.domElement, 0, 0);          // the dissolve: the book appears through an 8x8 ordered dither
  const p = seg(t, ...T.book); for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) MASKI.data[(y * PW + x) * 4 + 3] = p > bayer8(x >> 1, y >> 1) ? 255 : 0;
  mctx.putImageData(MASKI, 0, 0); bctx.globalCompositeOperation = 'destination-in'; bctx.drawImage(MASKC, 0, 0, PW, PH, 0, 0, W, H); bctx.globalCompositeOperation = 'source-over';
  out.drawImage(BOOKC, 0, 0);
}

window.__meta = { DURATION: DUR, W, H, FPS: 30 };
window.__draw = draw;
window.__renderAudio = async () => (await import('./nido_audio.js')).renderAudio();
draw(+(Q.get('t') ?? 0));
window.__ready = true;
