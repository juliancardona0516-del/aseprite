// Pixel Quest · El nido — timeline + on-screen text (Spanish). Pure data: also read by srt.cjs.
export const DUR = 34;
// Story beats (seconds)
export const T = {
  catch: 1.1,                     // the falling nest lands in the knight's gauntlet
  place: [3.7, 4.5],              // he sets the broken nest on the fork
  cycles: [8.6, 10.1, 11.6, 13.1, 14.6], cycle: 1.5,   // reach up → snap a twig → weave it in (one nest stage each)
  pluck: [16.1, 16.6, 17.2, 17.8],                      // hand to the plume → a red tuft → lining the nest
  lined: 17.5, birds: [[17.9, 18.45], [18.2, 18.75]], heart: 18.8,
  sit: 19.5, freeze: 22.2,
  book: [22.3, 23.2], lineStart: 23.6, lineEvery: .78,  // the last close-up becomes the book's illustration
};
// Shots (camera set-ups), cut between
export const SHOTS = [
  { id: 'catch', t0: 0, t1: 3.0 }, { id: 'place', t0: 3.0, t1: 8.5 }, { id: 'build', t0: 8.5, t1: 13.0 },
  { id: 'wide', t0: 13.0, t1: 16.0 }, { id: 'line', t0: 16.0, t1: 19.5 }, { id: 'rest', t0: 19.5, t1: DUR },
];
// The quote, in the book (3x5 pixel font: ^ before a letter = acute accent, % before N = Ñ; {…} = highlighted word)
export const QUOTE = {
  lines: [{ s: 'UNA CASA EST^A HECHA', sc: 2 }, { s: 'DE PAREDES Y VIGAS;', sc: 2 }, { s: 'UN HOGAR SE', sc: 2 }, { s: 'CONSTRUYE CON', sc: 2 }, { s: '{AMOR} Y {SUE%NOS}."', sc: 3 }],
  author: '- RALPH WALDO EMERSON -', page: '- 20 -',
  text: '«Una casa está hecha de paredes y vigas; un hogar se construye con amor y sueños.» — Ralph Waldo Emerson',
};
// kind: hook | line | quote (quote = the book, drawn by book.js; listed here for the subtitles)
export const TEXT = [
  { kind: 'hook', a: 0, b: 2.9, top: 'PIXEL QUEST', main: 'EL NIDO', sub: 'Un hogar se cayó del árbol.', y: 1500, size: 130 },
  { kind: 'line', a: 4.6, b: 7.9, who: 'Caballero', s: '«Tranquilos… yo lo arreglo.»' },
  { kind: 'line', a: 19.0, b: 21.9, who: 'Caballero', s: '«Listo. Ya estáis en casa.»' },
  { kind: 'quote', a: 23.6, b: 34, s: '«Una casa está hecha de paredes y vigas; un hogar se construye con amor y sueños.»', who: 'Ralph Waldo Emerson' },
];
