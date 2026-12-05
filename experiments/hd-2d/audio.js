// Sound effects only (the music is added by the author): synthesized with an OfflineAudioContext, deterministic.
// Returns a base64 16-bit stereo WAV (48 kHz) for the capture script; the same file is delivered separately.
import { DUR, SETS, TEXT } from './story.js';
import { mulberry, clamp } from './lib/lib.js';

export async function renderAudio() {
  const sr = 48000, ac = new OfflineAudioContext(2, Math.ceil(sr * DUR), sr), R = mulberry(2024);
  const master = ac.createGain(); master.gain.value = .8; master.connect(ac.destination);
  const nb = (() => { const b = ac.createBuffer(1, sr * 4, sr), d = b.getChannelData(0); let s = 7; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = (s / 2147483647) * 2 - 1; } return b; })();
  const pan = (p, out = master) => { const n = ac.createStereoPanner(); n.pan.value = p; n.connect(out); return n; };
  const env = (g, t, vol, a, dur) => { g.gain.setValueAtTime(0, Math.max(0, t)); g.gain.linearRampToValueAtTime(vol, t + a); g.gain.exponentialRampToValueAtTime(.0005, t + dur); };
  // noise burst / bed through a filter
  const noise = (t, dur, o = {}) => {
    if (t + dur < 0) return; t = Math.max(0, t);
    const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = nb; s.loop = true; s.loopStart = R() * 3;
    f.type = o.type ?? 'lowpass'; f.frequency.setValueAtTime(o.f0 ?? 2000, t); if (o.f1) f.frequency.exponentialRampToValueAtTime(o.f1, t + dur); f.Q.value = o.q ?? .7;
    if (o.curve) { const c = new Float32Array(64).map((_, i) => o.curve(i / 63) * (o.vol ?? .2)); g.gain.setValueAtTime(0, t); g.gain.setValueCurveAtTime(c, t, dur); }
    else env(g, t, o.vol ?? .2, o.a ?? .004, dur);
    s.connect(f); f.connect(g); g.connect(pan(o.pan ?? 0)); s.start(t, R() * 3); s.stop(t + dur + .05);
  };
  const tone = (t, f0, f1, dur, o = {}) => {
    if (t < 0) return; const osc = ac.createOscillator(), g = ac.createGain(); osc.type = o.wave ?? 'sine';
    osc.frequency.setValueAtTime(f0, t); if (f1 !== f0) osc.frequency.exponentialRampToValueAtTime(f1, t + dur);
    if (o.vib) { const l = ac.createOscillator(), lg = ac.createGain(); l.frequency.value = o.vib[0]; lg.gain.value = o.vib[1]; l.connect(lg); lg.connect(osc.frequency); l.start(t); l.stop(t + dur + .05); }
    let node = osc; if (o.bp) { const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = o.bp; f.Q.value = o.q ?? 2; osc.connect(f); node = f; }
    env(g, t, o.vol ?? .2, o.a ?? .005, dur); node.connect(g); g.connect(pan(o.pan ?? 0)); osc.start(t); osc.stop(t + dur + .05);
  };
  const bell = (t, f, vol = .12, p = 0) => { tone(t, f, f, 1.6, { vol, a: .003, pan: p }); tone(t, f * 2.76, f * 2.76, .6, { vol: vol * .35, a: .002, pan: p }); tone(t, f * 5.4, f * 5.4, .25, { vol: vol * .15, a: .002, pan: p }); };
  const whoosh = (t, vol = .22) => noise(t - .35, .75, { type: 'bandpass', f0: 250, f1: 3200, q: 1.2, vol, curve: x => Math.sin(Math.PI * Math.pow(x, .8)) });
  const S = Object.fromEntries(SETS.map(s => [s.id, s]));

  // —— I · forest ——
  { const { t0, t1 } = S.forest;
    noise(t0, t1 - t0, { f0: 380, vol: .14, curve: x => .7 + .3 * Math.sin(x * 9) });                                    // night wind bed
    for (let t = t0 + .1; t < t1 - .2; t += .18 + R() * .5) { const f = 4300 + R() * 600, p = (R() - .5) * 1.4; for (let k = 0; k < 3; k++) tone(t + k * .045, f, f, .03, { vol: .03, pan: p }); }   // crickets
    for (const ot of [2.4, 7.1]) { tone(ot, 400, 360, .35, { vol: .05, a: .06, pan: -.5 }); tone(ot + .5, 390, 350, .5, { vol: .045, a: .06, pan: -.5 }); }   // owl
    for (let k = 0; k * .5 < t1 - .1; k++) { const t = k * .5, v = k === 0 ? 1.4 : 1;                                       // golem footfalls
      tone(t, 62, 34, .45, { vol: .3 * v, a: .004 }); noise(t, .28, { f0: 900, f1: 200, vol: .13 * v }); noise(t + .03, .2, { type: 'bandpass', f0: 2600, q: 1.5, vol: .05 * v, pan: (R() - .5) * .4 }); }
    { const o = ac.createOscillator(), o2 = ac.createOscillator(), g = ac.createGain(), tr = ac.createOscillator(), tg = ac.createGain(); o.frequency.value = 110; o2.frequency.value = 165.3; tr.frequency.value = .8; tg.gain.value = .015;  // rune hum
      g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(.03, t0 + .3); g.gain.setValueAtTime(.03, t1 - .4); g.gain.linearRampToValueAtTime(0, t1); tr.connect(tg); tg.connect(g.gain); o.connect(g); o2.connect(g); g.connect(master); [o, o2, tr].forEach(x => { x.start(t0); x.stop(t1); }); }
    [0, 4, 7, 12, 16].forEach((s, k) => tone(.05 + k * .06, 880 * Math.pow(2, s / 12), 880 * Math.pow(2, s / 12), .6, { wave: 'triangle', vol: .035, pan: .3 }));   // orb shimmer at the hook
  }
  // —— II · cliffs ——
  { const { t0, t1 } = S.cliffs;
    noise(t0, t1 - t0, { type: 'bandpass', f0: 700, q: .5, vol: .3, curve: x => .55 + .45 * Math.pow(Math.sin(x * 7.3 + 1) * .5 + .5, 2) });   // wind with gusts
    noise(t0, t1 - t0, { f0: 250, vol: .07, curve: x => 1 });
    [0, .37, .71].forEach((ph, i) => { for (let k = 0; ; k++) { const t = t0 + (k - ph) / 2.1 + .12; if (t > t1 - .2) break; if (t < t0) continue; noise(t, .16, { f0: 900, f1: 220, vol: .2 - i * .04, pan: [.2, -.3, .4][i] }); } });   // wing flaps
    for (const bt of [t0 + 1.4, t0 + 7.2]) tone(bt, 520, 470, .55, { wave: 'sawtooth', vib: [9, 40], bp: 1300, q: 3, vol: .09, a: .03, pan: .35 });   // bleat
  }
  // —— III · river ——
  { const { t0, t1 } = S.river;
    noise(t0, t1 - t0, { f0: 1600, vol: .36, curve: x => .85 + .15 * Math.sin(x * 31) });                                  // rushing water
    noise(t0, t1 - t0, { type: 'highpass', f0: 3500, vol: .05, curve: () => 1 });
    for (let t = t0 + .15; t < t1 - .1; t += 1 / 1.5) { noise(t, .3, { type: 'bandpass', f0: 1800 + R() * 900, q: .8, vol: .26, pan: (R() - .5) * .6 }); }   // strokes / splashes
    for (const st of [t0 + 1.2, t0 + 7.0]) { noise(st, .35, { f0: 700, f1: 200, vol: .22 }); tone(st, 92, 70, .35, { wave: 'sawtooth', bp: 300, vol: .14 }); }   // hippo snort
    tone(t0 + 6.9, 600, 1500, .09, { vol: .1 }); tone(t0 + 7.05, 700, 1700, .08, { vol: .08 });                         // dish slosh
    for (let k = 0; k < 6; k++) { const t = t0 + .8 + k * 1.4 + R() * .4; tone(t, 3200, 4600, .07, { vol: .025, pan: -.6 }); tone(t + .1, 3400, 4200, .06, { vol: .02, pan: -.6 }); }   // birds
  }
  // —— IV · desert ——
  { const { t0, t1 } = S.desert;
    noise(t0, t1 - t0, { type: 'bandpass', f0: 500, q: .6, vol: .24, curve: x => .6 + .4 * Math.pow(Math.sin(x * 5.1) * .5 + .5, 2) });   // desert wind
    for (let t = t0 + .1; t < t0 + 6.5; t += .25) noise(t, .09, { type: 'bandpass', f0: 3000 + R() * 1500, q: 1, vol: .035 * clamp((t0 + 6.5 - t) / 2), pan: (R() - .5) * .3 });   // sand steps
    for (let t = t0 + 1; t < t1; t += .05 + R() * .25) { const v = .02 + .03 * clamp((t - t0 - 4) / 4); noise(t, .03, { type: 'highpass', f0: 2500, vol: v * (R() > .7 ? 2.2 : 1), pan: (R() - .5) * .8 }); }   // torch crackle
    [0, 2, 4, 7, 9, 12, 14, 9, 16, 12].forEach((s, k) => bell(t0 + 4.0 + k * .36 + R() * .08, 1046 * Math.pow(2, s / 12), .045, (R() - .5) * .9));   // windows light up
    tone(33.6, 55, 40, 2.2, { vol: .25, a: .02 }); noise(33.6, 2.2, { f0: 400, vol: .08, a: .3 });                       // arrival boom
    [0, 4, 7, 11, 14].forEach((s, k) => tone(33.65 + k * .08, 440 * Math.pow(2, s / 12), 440 * Math.pow(2, s / 12), 2.4, { wave: 'triangle', vol: .04, a: .05 }));
  }
  // Cards, transitions, CTA
  TEXT.filter(x => x.kind === 'card').forEach(c => bell(c.a + .05, 880, .07));
  SETS.slice(1).forEach(s => whoosh(s.t0));
  TEXT.filter(x => x.kind === 'cta').forEach(c => { bell(c.a + .05, 1318, .08); bell(c.a + .17, 1760, .07); });

  const buf = await ac.startRendering();
  const L = buf.getChannelData(0), Rr = buf.getChannelData(1), n = L.length, dv = new DataView(new ArrayBuffer(44 + n * 4));
  const ws = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); dv.setUint32(4, 36 + n * 4, true); ws(8, 'WAVE'); ws(12, 'fmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 2, true);
  dv.setUint32(24, sr, true); dv.setUint32(28, sr * 4, true); dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); ws(36, 'data'); dv.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { dv.setInt16(44 + i * 4, clamp(L[i], -1, 1) * 32767, true); dv.setInt16(46 + i * 4, clamp(Rr[i], -1, 1) * 32767, true); }
  const bytes = new Uint8Array(dv.buffer); let bin = ''; for (let i = 0; i < bytes.length; i += 32768) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
  return btoa(bin);
}
