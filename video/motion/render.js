// Renders the motion-graphics frames of a project in headless Chromium.
//   NODE_PATH=$(npm root -g) node motion/render.js projects/<name> <story>            -> projects/<name>/motion/frames/NNNNN.jpg
//   NODE_PATH=$(npm root -g) node motion/render.js projects/<name> <story> 9.2,12.5   -> preview frames at those times
// Frame NNNNN is the frame at video time NNNNN/30 s. data.json comes from motion/prep.py.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');

const ROOT = __dirname, proj = path.resolve(process.argv[2]), story = process.argv[3] || 'v01', only = process.argv[4];
const data = JSON.parse(fs.readFileSync(path.join(proj, 'motion', 'data.json')));
const out = path.join(proj, 'motion', only ? 'preview' : 'frames');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.otf': 'font/otf' };

const server = http.createServer((req, res) => {
  const p = path.posix.normalize(decodeURIComponent(req.url.split('?')[0]));
  const file = p.startsWith('/fonts/') ? path.join('/usr/share/fonts/opentype/inter', path.basename(p)) : path.join(ROOT, p);
  fs.readFile(file, (err, buf) => {
    if (err) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' }); res.end(buf);
  });
});

(async () => {
  await new Promise(ok => server.listen(0, '127.0.0.1', ok));
  const url = `http://127.0.0.1:${server.address().port}/index.html`;
  fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
  const first = data.fromStart ? 0 : Math.floor((data.drop - .3) * 30);   // stories without a 3D intro draw every frame
  const times = only ? only.split(',').map(Number)
    : Array.from({ length: Math.ceil(data.end * 30) - first }, (_, i) => (first + i) / 30);
  const workers = only ? 1 : 3, browsers = [];
  await Promise.all(Array.from({ length: workers }, async (_, w) => {
    const browser = await chromium.launch(); browsers.push(browser);
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => { console.error('PAGE', e.message); process.exit(1); });
    await page.goto(url);
    await page.addScriptTag({ url: '/engine.js' }); await page.addScriptTag({ url: '/common.js' }); await page.addScriptTag({ url: `/${story}.js` });
    await page.evaluate(d => window.init(d), data);
    for (let i = w; i < times.length; i += workers) {
      const b64 = await page.evaluate(T => { window.render(T); return document.getElementById('c').toDataURL('image/jpeg', .97); }, times[i]);
      fs.writeFileSync(path.join(out, String(Math.round(times[i] * 30)).padStart(5, '0') + '.jpg'), Buffer.from(b64.split(',')[1], 'base64'));
      if (i % 150 === w) console.log(`motion frame ${i}/${times.length}`);
    }
  }));
  await Promise.all(browsers.map(b => b.close())); server.close();
  console.log('motion done', times.length);
})();
