// Timeline + on-screen text (Spanish). Pure data: also read by srt.cjs to write the subtitle file.
export const DUR = 38;
export const SETS = [
  { id: 'forest', t0: 0, t1: 9.2 },
  { id: 'cliffs', t0: 9.2, t1: 18 },
  { id: 'river', t0: 18, t1: 27 },
  { id: 'desert', t0: 27, t1: 38 },
];
// kind: hook | card | line | end | cta
export const TEXT = [
  { kind: 'hook', a: 0, b: 2.9, top: 'PIXEL QUEST', main: 'RUMBO AL DESIERTO', sub: 'Tres monturas. Un destino.' },
  { kind: 'card', a: 3.1, b: 5.5, n: 'I', main: 'El bosque del gólem' },
  { kind: 'line', a: 5.8, b: 8.7, who: 'Mago', s: '«El gólem conoce el camino. ¡Sujetaos!»' },
  { kind: 'card', a: 9.5, b: 12.0, n: 'II', main: 'Los riscos de las cabras aladas' },
  { kind: 'line', a: 13.0, b: 16.4, who: 'Lyra', s: '«¡¿Desde cuándo las cabras vuelan?!»' },
  { kind: 'card', a: 18.3, b: 20.8, n: 'III', main: 'El gran río' },
  { kind: 'line', a: 21.2, b: 23.7, who: 'Rōnin', s: '«…¿Ese hipopótamo lleva sombrero?»' },
  { kind: 'line', a: 23.9, b: 26.6, who: 'Caballero', s: '«Es un kappa. No le derrames el plato.»' },
  { kind: 'card', a: 27.3, b: 29.8, n: 'IV', main: 'El desierto' },
  { kind: 'line', a: 30.3, b: 33.2, who: 'Héroe', s: '«Primera aldea. Aguanta, princesa… ya vamos.»' },
  { kind: 'end', a: 33.6, b: 38, top: 'PRIMER DESTINO', main: 'EL DESIERTO' },
  { kind: 'cta', a: 34.4, b: 38, q: '¿Qué montura elegirías?', opts: 'Gólem · Cabra alada · Hipopótamo kappa', go: '¡Comenta!' },
];
