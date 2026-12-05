// Renders the spike's 12 s timeline frame by frame and, if ffmpeg is installed, encodes an MP4.
// three.js is always served locally (never from the CDN), so the export does not depend on the network:
//   THREE_JS=/path/three.module.min.js  if set, else .cache/three-0.160.0 (fetched once with `npm pack three@0.160.0`).
// Needs Node and Playwright with a Chromium; neither is a dependency of this repo.
//   node capture.cjs [--page index.html] [--out preview.mp4] [--frames out/frames] [--fps 30] [--query "camMode=d8"]
//   node capture.cjs --page wakayama.html --out out/wakayama.mp4
//   --serve  serves experiments/ over http://127.0.0.1 instead of file:// (pages built from ES modules need it)
//   --from N --to M  render only frames [N, M) into --frames without clearing it, no audio, no encode (parallel workers)
//   --audio-only  write only <frames>/audio.wav (from window.__renderAudio)
//   --encode-only  skip rendering: take the frames already in --frames (+ audio.wav) and encode
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { execSync, spawnSync } = require('child_process');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const outMp4 = arg('out', path.join(__dirname, 'out', 'preview.mp4')), framesDir = arg('frames', path.join(__dirname, 'out', 'frames')), fps = +arg('fps', 30), query = arg('query', ''), page = arg('page', 'index.html');
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.min.js', CDN_ROOT = 'https://cdn.jsdelivr.net/npm/three@0.160.0/';
const serve = process.argv.includes('--serve'), from = arg('from', null), to = arg('to', null), partial = from !== null, encodeOnly = process.argv.includes('--encode-only'), audioOnly = process.argv.includes('--audio-only');
function localThree() {
  if (process.env.THREE_JS) return process.env.THREE_JS;
  const dir = path.join(__dirname, '.cache', 'three-0.160.0'), file = path.join(dir, 'package', 'build', 'three.module.min.js');
  if (!fs.existsSync(file)) {
    fs.mkdirSync(dir, { recursive: true });
    const tgz = execSync('npm pack three@0.160.0 --silent', { cwd: dir, encoding: 'utf8' }).trim().split('\n').pop();
    execSync(`tar xzf "${tgz}"`, { cwd: dir }); fs.rmSync(path.join(dir, tgz));
  }
  return file;
}
(async () => {
  if (encodeOnly) return encode(fs.existsSync(path.join(framesDir, 'audio.wav')));
  const three = fs.readFileSync(localThree());
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1100, height: 1950 } });
  await p.route(CDN, r => r.fulfill({ body: three, contentType: 'text/javascript' }));
  const pkg = path.join(path.dirname(localThree()), '..');                                  // any other file of the package (addons)
  await p.route(CDN_ROOT + '**', r => { const f = path.join(pkg, r.request().url().slice(CDN_ROOT.length).split('?')[0]); return fs.existsSync(f) ? r.fulfill({ body: fs.readFileSync(f), contentType: 'text/javascript' }) : r.continue(); });
  p.on('pageerror', e => console.error('page error:', e.message));
  let url = 'file://' + path.join(__dirname, page);
  if (serve) {                                                                             // static server rooted at experiments/
    const root = path.join(__dirname, '..'), TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.woff2': 'font/woff2', '.json': 'application/json' };
    const srv = require('http').createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s); });
    await new Promise(r => srv.listen(0, '127.0.0.1', r)); srv.unref();
    url = `http://127.0.0.1:${srv.address().port}/` + path.relative(root, path.join(__dirname, page)).split(path.sep).join('/');
  }
  await p.goto(url + '?render&' + query);
  await p.waitForFunction(() => window.__ready === true, null, { timeout: 30000 });
  const { DURATION } = await p.evaluate(() => window.__meta), n = Math.round(fps * DURATION);
  if (audioOnly) { fs.mkdirSync(framesDir, { recursive: true }); fs.writeFileSync(path.join(framesDir, 'audio.wav'), Buffer.from(await p.evaluate(() => window.__renderAudio()), 'base64')); await b.close(); return console.log('audio -> ' + framesDir); }
  if (!partial) fs.rmSync(framesDir, { recursive: true, force: true }); fs.mkdirSync(framesDir, { recursive: true });
  const i0 = partial ? +from : 0, i1 = partial ? Math.min(n, +(to ?? n)) : n;
  for (let i = i0; i < i1; i++) {
    const data = await p.evaluate(t => { window.__draw(t); return (document.getElementById('out') || document.querySelector('canvas')).toDataURL('image/png'); }, i / fps);
    fs.writeFileSync(path.join(framesDir, String(i).padStart(4, '0') + '.png'), Buffer.from(data.split(',')[1], 'base64'));
  }
  if (partial) { await b.close(); console.log(`frames ${i0}..${i1 - 1} -> ${framesDir}`); return; }
  const hasAudio = await p.evaluate(() => typeof window.__renderAudio === 'function'), wav = path.join(framesDir, 'audio.wav');
  if (hasAudio) fs.writeFileSync(wav, Buffer.from(await p.evaluate(() => window.__renderAudio()), 'base64'));   // pages with sound effects get them muxed in
  await b.close(); console.log(`${n} frames -> ${framesDir}${hasAudio ? ' + audio.wav' : ''}`);
  encode(hasAudio);
})();
function encode(hasAudio) {
  const wav = path.join(framesDir, 'audio.wav');
  const ff = spawnSync('ffmpeg', ['-loglevel', 'error', '-y', '-framerate', String(fps), '-i', path.join(framesDir, '%04d.png'), ...(hasAudio ? ['-i', wav, '-c:a', 'aac', '-b:a', '192k', '-shortest'] : []), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-movflags', '+faststart', outMp4], { stdio: 'inherit' });
  console.log(ff.status === 0 ? `video -> ${outMp4}` : 'ffmpeg not available: frames only');
}
