// Writes the on-screen text of story.js (or another story file) as an SRT (stdout): node srt.cjs [nido_story.js] > out/subtitles_es.srt
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, process.argv[2] || 'story.js'), 'utf8').replace(/^export /gm, '');
const { TEXT } = new Function(src + '\nreturn { TEXT };')();
const ts = x => { const ms = Math.round(x * 1000), p = (n, k = 2) => String(n).padStart(k, '0'); return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`; };
const body = it => ({ hook: `${it.top}\n${it.main}\n${it.sub}`, card: `Capítulo ${it.n}: ${it.main}`, line: `${it.who}: ${it.s}`, end: `${it.top}: ${it.main}`, cta: `${it.q}\n${it.opts} — ${it.go}`, quote: `${it.s}\n— ${it.who}` })[it.kind];
process.stdout.write(TEXT.slice().sort((a, b) => a.a - b.a).map((it, i) => `${i + 1}\n${ts(it.a)} --> ${ts(it.b)}\n${body(it)}\n`).join('\n'));
