// Shared helpers for the four sets: mounts with riders, camera-facing groups, footfall shake
import * as THREE from 'three';
import { atlasBoard, rider, SPX } from './art.js';

// Turn a group around Y so its +z faces the camera (sprites stay upright)
const _w = new THREE.Vector3();
export function faceCam(o, cam) { o.getWorldPosition(_w); o.rotation.y = Math.atan2(cam.position.x - _w.x, cam.position.z - _w.z); }

// A mount: one atlas billboard + riders seated behind its plane (the mount's own pixels hide their legs).
// seats: [{ ch, x, y, z? }] in sprite pixels: x = rider centre, y = the surface they sit on.
export function mount(A, cast, seats, o = {}) {
  const g = new THREE.Group(), board = atlasBoard(A, { ay: o.ay ?? 0 }); g.add(board);
  const px = (x, y) => new THREE.Vector3((x - A.w / 2) * SPX, (A.h - y) * SPX - (o.ay ?? 0) * A.h * SPX, 0);
  const riders = seats.map((s, i) => {
    const im = cast[s.ch].stand, keep = Math.round(im.height * (s.keep ?? .74)), m = rider(im, keep);
    const p = px(s.x, s.y + (s.sink ?? 5)); m.position.set(p.x, p.y, s.z ?? -(.04 + i * .018)); m.userData.base = m.position.y; m.userData.id = s.ch;
    g.add(m); return m;
  });
  const extra = [];
  if (o.front) { const f = atlasBoard(o.front, { ay: o.ay ?? 0 }); f.position.z = .03; g.add(f); extra.push(f); }
  return {
    g, board, riders, px,
    frame(i, bobPx = 0, riderBob = []) { board.userData.frame(i); extra.forEach(e => e.userData.frame(i)); riders.forEach((r, k) => r.position.y = r.userData.base - bobPx * SPX + (riderBob[k] ?? 0)); },
    // world position of a sprite pixel (e.g. a lantern, the mage's orb)
    world(x, y, out = new THREE.Vector3()) { g.updateMatrixWorld(); return out.copy(px(x, y)).applyMatrix4(g.matrixWorld); },
  };
}

// Footfall shake: sum of decaying kicks at given times
export function shake(t, hits, amp = .06, dec = 9) { let s = 0; for (const h of hits) { const d = t - h; if (d >= 0 && d < .6) s += Math.exp(-d * dec) * Math.sin(d * 55) * amp; } return s; }

// Light the pixel sprites of a scene a little less harshly up close (cap on received light), from the demo's Wren fix
export function capLight(mesh, k = 1.35) {
  const m = mesh.material; m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `outgoingLight = min(outgoingLight, diffuseColor.rgb * ${k.toFixed(2)} + totalEmissiveRadiance);\n#include <opaque_fragment>`); };
  m.customProgramCacheKey = () => 'cap' + k; m.needsUpdate = true;
}
