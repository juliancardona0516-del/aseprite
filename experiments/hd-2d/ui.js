// On-screen text, drawn on the output canvas over the 3D frame (Cinzel for titles, Cormorant Garamond for lines)
import { TEXT } from './story.js';
import { clamp, seg, eo } from './lib/lib.js';

const W = 1080, H = 1920, GOLD = '#ecc97a', CREAM = '#fff3dc';
export async function uiReady() {
  await Promise.all(['500 30px Cinzel', '700 30px Cinzel', 'italic 500 30px "Cormorant Garamond"', '600 30px "Cormorant Garamond"'].map(f => document.fonts.load(f, 'ÁÉÍÓÚÑ¿¡ōaz…«»')));
}
const alphaOf = (t, a, b, fi = .4, fo = .4) => Math.min(fi > 0 ? eo(seg(t, a, a + fi)) : 1, fo > 0 ? 1 - seg(t, b - fo, b) : 1);
function fit(g, text, font, size, maxW) { for (let s = size; s > 10; s -= 2) { g.font = font.replace('$', s + 'px'); if (g.measureText(text).width <= maxW) return s; } return 10; }
function txt(g, s, x, y, o = {}) {
  g.save(); g.letterSpacing = (o.sp ?? 0) + 'px'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
  g.shadowColor = 'rgba(0,0,0,.75)'; g.shadowBlur = o.blur ?? 14; g.shadowOffsetY = 3;
  if (o.stroke) { g.lineWidth = o.stroke; g.strokeStyle = 'rgba(10,6,12,.85)'; g.lineJoin = 'round'; g.strokeText(s, x, y); }
  g.fillStyle = o.col ?? CREAM; g.fillText(s, x, y); g.restore();
}
function rule(g, y, w, a) { g.save(); g.globalAlpha *= a; const gr = g.createLinearGradient(W / 2 - w, 0, W / 2 + w, 0); gr.addColorStop(0, 'rgba(236,201,122,0)'); gr.addColorStop(.5, 'rgba(236,201,122,.95)'); gr.addColorStop(1, 'rgba(236,201,122,0)'); g.fillStyle = gr; g.fillRect(W / 2 - w, y, w * 2, 2); g.fillStyle = GOLD; g.translate(W / 2, y + 1); g.rotate(Math.PI / 4); g.fillRect(-5, -5, 10, 10); g.restore(); }
function veil(g, y, h, a = .5) { g.save(); const gr = g.createRadialGradient(W / 2, y, 10, W / 2, y, h); gr.addColorStop(0, `rgba(10,6,18,${a})`); gr.addColorStop(.6, `rgba(10,6,18,${a * .55})`); gr.addColorStop(1, 'rgba(10,6,18,0)'); g.fillStyle = gr; g.setTransform(1, 0, 0, .34, 0, y * .66); g.fillRect(0, y - h, W, h * 2); g.restore(); }
function wrap(g, s, maxW) {
  if (g.measureText(s).width <= maxW) return [s];
  const w = s.split(' '); let best = null;                    // two balanced lines
  for (let i = 1; i < w.length; i++) { const a = w.slice(0, i).join(' '), b = w.slice(i).join(' '), m = Math.max(g.measureText(a).width, g.measureText(b).width); if (!best || m < best[0]) best = [m, [a, b]]; }
  return best[1];
}

export function drawOverlay(g, t, items = TEXT) {
  for (const it of items) {
    if (t < it.a || t > it.b + 1e-6) continue;
    const a = alphaOf(t, it.a, it.b, it.kind === 'hook' ? 0 : .45, it.kind === 'end' || it.kind === 'cta' ? 0 : .45); if (a <= 0) continue;
    g.save(); g.globalAlpha = a; const rise = it.kind === 'hook' ? 0 : (1 - eo(seg(t, it.a, it.a + .7))) * 18;
    if (it.kind === 'hook') {
      const s = fit(g, it.main, '700 $ Cinzel', it.size ?? 92, 960), d = (it.y ?? 392) - 392; veil(g, 390 + d, 620, .5);
      g.font = '500 34px Cinzel'; txt(g, it.top, W / 2, 292 + d - (s - 92) * .5, { col: GOLD, sp: 12, stroke: 5 });
      g.font = `700 ${s}px Cinzel`; txt(g, it.main, W / 2, 392 + d, { stroke: 8, blur: 22 });
      rule(g, 424 + d, 300, 1);
      g.font = 'italic 500 48px "Cormorant Garamond"'; txt(g, it.sub, W / 2, 490 + d);
    } else if (it.kind === 'card') {
      veil(g, 350, 600, .55); g.font = '500 30px Cinzel'; txt(g, 'CAPÍTULO ' + it.n, W / 2, 300 + rise, { col: GOLD, sp: 10, stroke: 5 });
      rule(g, 322 + rise, 220, 1);
      const s = fit(g, it.main, '600 $ "Cormorant Garamond"', 70, 960);
      g.font = `600 ${s}px "Cormorant Garamond"`; txt(g, it.main, W / 2, 392 + rise, { stroke: 6, blur: 18 });
    } else if (it.kind === 'line') {
      g.font = 'italic 500 54px "Cormorant Garamond"'; const lines = wrap(g, it.s, 900), y0 = 1400, hgt = 70 + lines.length * 62;
      const gr = g.createLinearGradient(0, y0 - 70, 0, y0 + hgt); gr.addColorStop(0, 'rgba(6,8,16,0)'); gr.addColorStop(.25, 'rgba(6,8,16,.55)'); gr.addColorStop(.8, 'rgba(6,8,16,.55)'); gr.addColorStop(1, 'rgba(6,8,16,0)');
      g.fillStyle = gr; g.fillRect(0, y0 - 70, W, hgt + 40);
      g.font = '700 32px Cinzel'; txt(g, it.who.toUpperCase(), W / 2, y0, { col: GOLD, sp: 6 });
      g.font = 'italic 500 54px "Cormorant Garamond"'; lines.forEach((l, i) => txt(g, l, W / 2, y0 + 66 + i * 62));
    } else if (it.kind === 'end') {
      veil(g, 380, 640, .5); g.font = '500 36px Cinzel'; txt(g, it.top, W / 2, 300 + rise, { col: GOLD, sp: 14, stroke: 5 });
      const s = fit(g, it.main, '700 $ Cinzel', 116, 980); g.font = `700 ${s}px Cinzel`; txt(g, it.main, W / 2, 420 + rise, { stroke: 9, blur: 24 });
      rule(g, 456 + rise, 320, 1);
    } else if (it.kind === 'cta') {
      const y0 = 1330, pulse = 1 + .04 * Math.sin(t * 6);
      g.fillStyle = 'rgba(8,6,14,.58)'; g.beginPath(); g.roundRect(70, y0 - 70, W - 140, 290, 22); g.fill();
      g.strokeStyle = 'rgba(236,201,122,.75)'; g.lineWidth = 2; g.stroke();
      g.font = '600 60px "Cormorant Garamond"'; txt(g, it.q, W / 2, y0);
      g.font = `italic 500 ${fit(g, it.opts, 'italic 500 $ "Cormorant Garamond"', 46, 880)}px "Cormorant Garamond"`; txt(g, it.opts, W / 2, y0 + 70, { col: '#e9e2ff' });
      g.save(); g.translate(W / 2, y0 + 160); g.scale(pulse, pulse); g.font = '700 54px Cinzel'; txt(g, it.go, 0, 0, { col: GOLD, sp: 6, stroke: 6 }); g.restore();
    }
    g.restore();
  }
}
