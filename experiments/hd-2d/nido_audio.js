// Pixel Quest · El nido — sound effects only (the music is added by the author): synthesized with an OfflineAudioContext,
// deterministic. Returns a base64 16-bit stereo WAV (48 kHz) for the capture script; the same file is delivered separately.
import { DUR, T, QUOTE } from './nido_story.js';
import { mulberry, clamp } from './lib/lib.js';

export async function renderAudio() {
  const sr = 48000, ac = new OfflineAudioContext(2, Math.ceil(sr * DUR), sr), R = mulberry(2020);
  const master = ac.createGain(); master.gain.value = .8; master.connect(ac.destination);
  const nb = (() => { const b = ac.createBuffer(1, sr * 4, sr), d = b.getChannelData(0); let s = 7; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = (s / 2147483647) * 2 - 1; } return b; })();
  const pan = (p, out = master) => { const n = ac.createStereoPanner(); n.pan.value = p; n.connect(out); return n; };
  // gain.value = 0 first: otherwise the default gain of 1 can let one sample through before the ramp (a click)
  const env = (g, t, vol, a, dur) => { g.gain.value = 0; g.gain.setValueAtTime(0, Math.max(0, t)); g.gain.linearRampToValueAtTime(vol, t + a); g.gain.exponentialRampToValueAtTime(.0005, t + dur); };
  const noise = (t, dur, o = {}) => {
    if (t + dur < 0) return; t = Math.max(0, t);
    const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = nb; s.loop = true;
    f.type = o.type ?? 'lowpass'; f.frequency.setValueAtTime(o.f0 ?? 2000, t); if (o.f1) f.frequency.exponentialRampToValueAtTime(o.f1, t + dur); f.Q.value = o.q ?? .7;
    if (o.curve) { const c = new Float32Array(64).map((_, i) => o.curve(i / 63) * (o.vol ?? .2)); g.gain.value = 0; g.gain.setValueAtTime(0, t); g.gain.setValueCurveAtTime(c, t, dur); }
    else env(g, t, o.vol ?? .2, o.a ?? .004, dur);
    s.connect(f); f.connect(g); g.connect(pan(o.pan ?? 0)); s.start(t, R() * 3); s.stop(t + dur + .05);
  };
  const tone = (t, f0, f1, dur, o = {}) => {
    if (t < 0) return; const osc = ac.createOscillator(), g = ac.createGain(); osc.type = o.wave ?? 'sine';
    osc.frequency.setValueAtTime(f0, t); if (f1 !== f0) osc.frequency.exponentialRampToValueAtTime(f1, t + dur * (o.glide ?? 1));
    let node = osc; if (o.bp) { const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = o.bp; f.Q.value = o.q ?? 2; osc.connect(f); node = f; }
    env(g, t, o.vol ?? .2, o.a ?? .005, dur); node.connect(g); g.connect(pan(o.pan ?? 0)); osc.start(t); osc.stop(t + dur + .05);
  };
  const bell = (t, f, vol = .1, p = 0) => { tone(t, f, f, 1.6, { vol, a: .003, pan: p }); tone(t, f * 2.76, f * 2.76, .6, { vol: vol * .35, a: .002, pan: p }); tone(t, f * 5.4, f * 5.4, .25, { vol: vol * .15, a: .002, pan: p }); };
  const clank = (t, vol = .12, p = 0) => { [1180, 1730, 2610, 3420].forEach((f, i) => tone(t, f, f * .99, .35 - i * .06, { vol: vol / (1 + i * .6), a: .001, pan: p })); noise(t, .05, { type: 'highpass', f0: 3000, vol: vol * .8, pan: p }); };
  const snap = (t, vol = .16, p = 0) => { noise(t, .035, { type: 'highpass', f0: 2500, vol, pan: p }); tone(t, 900, 380, .05, { wave: 'triangle', vol: vol * .6, pan: p }); noise(t + .03, .08, { type: 'bandpass', f0: 1800, q: 2, vol: vol * .4, pan: p }); };
  const rustle = (t, dur, vol = .05, p = 0) => { for (let x = t; x < t + dur; x += .02 + R() * .05) noise(x, .03 + R() * .03, { type: 'bandpass', f0: 2200 + R() * 2400, q: 1.2, vol: vol * (.5 + R()), pan: p + (R() - .5) * .4 }); };
  const flap = (t, vol = .07, p = 0) => noise(t, .07, { f0: 1400, f1: 400, vol, pan: p });
  const chirp = (t, k = 0, vol = .045, p = 0) => {   // robin: short bright slides
    const b = 3000 + k * 250; tone(t, b, b * 1.35, .06, { vol, a: .004, pan: p, glide: .8 }); tone(t + .08, b * 1.25, b * .9, .07, { vol: vol * .85, a: .004, pan: p });
  };
  const L = QUOTE.lines;

  // —— Ambience until the book: evening wind in the leaves, distant birds, crickets as the sun sinks ——
  noise(0, T.book[1], { type: 'bandpass', f0: 520, q: .5, vol: .16, curve: x => (.6 + .4 * Math.pow(Math.sin(x * 9.1) * .5 + .5, 2)) * (x * T.book[1] > T.book[0] ? clamp((T.book[1] - x * T.book[1]) / .9) : 1) });
  for (let t = 3; t < T.book[0]; t += .35 + R() * .5) rustle(t, .25 + R() * .3, .018, (R() - .5) * 1.2);
  for (let t = 12; t < T.book[0] - .3; t += .3 + R() * .45) { const f = 4400 + R() * 500, p = (R() - .5) * 1.4, v = .012 + .014 * clamp((t - 12) / 6); for (let k = 0; k < 3; k++) tone(t + k * .045, f, f, .03, { vol: v, pan: p }); }
  for (const t of [6.3, 11.8, 15.2]) { chirp(t, 3, .015, -.7); chirp(t + .3, 4, .012, -.7); }

  // —— Hook: the gust, the nest falls, alarm chirps, the catch ——
  noise(0, 1.8, { type: 'bandpass', f0: 300, f1: 2600, q: 1, vol: .3, curve: x => Math.sin(Math.PI * Math.pow(x, .6)) });
  rustle(0, 2.2, .07, .2);
  for (let t = 0; t < 3.6; t += .12 + R() * .22) chirp(t, R() * 3 | 0, .05, (R() - .5) * .8);
  for (let t = 0; t < 3.95; t += 1 / 7) { flap(t, .035, .3); flap(t + .05, .03, -.2); }
  clank(T.catch, .14, -.1); snap(T.catch + .01, .12, .1); rustle(T.catch, .3, .06); tone(T.catch, 140, 80, .18, { vol: .14 });
  noise(1.5, .25, { type: 'bandpass', f0: 1200, q: .8, vol: .06 }); clank(1.5, .04, -.1);
  // —— Setting it on the fork ——
  clank(T.place[0], .04); tone(T.place[1] - .05, 320, 190, .12, { wave: 'triangle', vol: .12 }); noise(T.place[1] - .05, .1, { type: 'bandpass', f0: 1300, vol: .08 }); rustle(T.place[1], .25, .05);
  // —— Rebuilding: reach (armour), snap a twig, weave it in; the robins cheer each time ——
  T.cycles.forEach((c, i) => { clank(c + .05, .035, -.1); snap(c + .45, .15, .15); rustle(c + .45, .4, .035, .2);
    for (let k = 0; k < 4; k++) noise(c + 1.0 + k * .06, .05, { type: 'bandpass', f0: 1600 + k * 300, q: 1.5, vol: .07 }); tone(c + 1.1, 260, 200, .06, { wave: 'triangle', vol: .07 });
    chirp(c + 1.15, 1, .05, .4); chirp(c + 1.3, 2, .045, .5); });
  // —— A tuft of the plume for the lining; the robins fly in; a heart ——
  const [pa, pb, , pd] = T.pluck; clank(pa + .1, .035); noise(pb - .1, .16, { type: 'bandpass', f0: 600, f1: 3200, q: 1.2, vol: .12 });
  noise(T.lined, .25, { f0: 900, vol: .07 }); rustle(T.lined, .2, .03);
  T.birds.forEach(([a, b], i) => { for (let t = a; t < b; t += 1 / 7) flap(t, .05, .4 - i * .2); chirp(b + .05, 2 + i, .05, .2); });
  [1568, 2093, 2637].forEach((f, i) => bell(T.heart + i * .1, f, .05, (i - 1) * .3));
  for (let k = 0; k < 4; k++) chirp(19.2 + k * .55, k % 3, .035, .25);
  clank(T.sit, .05, -.1); tone(T.sit, 150, 90, .15, { vol: .08 });
  chirp(21.0, 1, .03, .2); chirp(21.6, 3, .025, .3);

  // —— The book ——
  noise(T.book[0] - .2, .5, { type: 'bandpass', f0: 3500, f1: 900, q: .8, vol: .12 }); tone(T.book[0] + .2, 660, 660, .06, { wave: 'square', vol: .035 }); tone(T.book[0] + .26, 990, 990, .08, { wave: 'square', vol: .035 });
  L.forEach((ln, i) => { const chars = [...ln.s.replace(/[\^%{}]/g, '')], n = chars.length, t0 = T.lineStart + i * T.lineEvery;
    let hl = false; const marks = []; for (const ch of ln.s.replace(/[\^%]/g, '')) { if (ch === '{') { hl = true; continue; } if (ch === '}') { hl = false; continue; } marks.push(hl); }
    for (let k = 0; k < n; k++) if (chars[k] !== ' ') tone(t0 + k * (.62 / n), marks[k] ? 1900 : 1500 + (k % 3) * 120, marks[k] ? 1700 : 1300, .025, { wave: 'square', vol: .028 }); });
  const tDone = T.lineStart + L.length * T.lineEvery;
  [1047, 1319, 1568, 2093].forEach((f, i) => tone(tDone + .05 + i * .07, f, f, .45, { vol: .035 }));        // the highlighted words light up
  for (let k = 0; k < 6; k++) bell(tDone + .4 + k * .13, [2349, 2637, 3136, 2794, 3520, 3136][k], .018, (k % 2 ? .4 : -.4));
  const ta = tDone + .35; bell(ta + .5, 880, .05); bell(ta + .62, 1318, .04);
  for (let t = Math.ceil(ta + .5); t < DUR - .3; t += 1) { tone(t, 70, 50, .12, { vol: .07 }); tone(t + .18, 65, 48, .1, { vol: .05 }); }

  const buf = await ac.startRendering();
  const Lc = buf.getChannelData(0), Rc = buf.getChannelData(1), n = Lc.length, dv = new DataView(new ArrayBuffer(44 + n * 4));
  const ws = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); dv.setUint32(4, 36 + n * 4, true); ws(8, 'WAVE'); ws(12, 'fmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 2, true);
  dv.setUint32(24, sr, true); dv.setUint32(28, sr * 4, true); dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); ws(36, 'data'); dv.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { dv.setInt16(44 + i * 4, clamp(Lc[i], -1, 1) * 32767, true); dv.setInt16(46 + i * 4, clamp(Rc[i], -1, 1) * 32767, true); }
  const bytes = new Uint8Array(dv.buffer); let bin = ''; for (let i = 0; i < bytes.length; i += 32768) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
  return btoa(bin);
}
