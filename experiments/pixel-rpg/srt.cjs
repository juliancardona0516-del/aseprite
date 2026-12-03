// Prints the burned-in lines of a scene as SRT (from the page's SUBS array): node srt.cjs desierto.html > out/subtitles_es.srt
const { chromium } = require('playwright'), path = require('path');
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.goto('file://' + path.resolve(__dirname, process.argv[2] || 'desierto.html') + '?render');
  await p.waitForFunction(() => window.__ready === true);
  process.stdout.write(await p.evaluate(() => window.__srt()));
  await b.close();
})();
