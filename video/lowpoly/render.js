// NODE_PATH=$(npm root -g) node lowpoly/render.js projects/<name> <story> [t1,t2,...]   (times = preview stills in <project>/preview)
// Without times: renders every frame and writes output/<name>_9x16.mp4 with <project>/audio.wav.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [, , projArg, story, only] = process.argv, proj = path.resolve(projArg), ROOT = __dirname, data = JSON.parse(fs.readFileSync(path.join(proj, 'data.json')));
const three = path.join(ROOT, 'three');
if (!fs.existsSync(path.join(three, 'three.module.js'))) { // from npm, once per container
  fs.mkdirSync(three, { recursive: true }); execFileSync('npm', ['pack', 'three@0.170.0', '--silent'], { cwd: three });
  execFileSync('tar', ['xzf', 'three-0.170.0.tgz', '--strip-components=2', 'package/build'], { cwd: three });
}
const T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.otf': 'font/otf' };
const srv = http.createServer((q, r) => {
  const p = path.posix.normalize(decodeURIComponent(q.url.split('?')[0]));
  const f = p.startsWith('/fonts/') ? '/usr/share/fonts/opentype/inter/' + path.basename(p) : p.startsWith('/project/') ? path.join(proj, path.basename(p)) : path.join(ROOT, p === '/' ? 'index.html' : p);
  fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'Content-Type': T[path.extname(f)] || 'application/octet-stream' }); r.end(b); });
});
(async () => {
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const dir = path.join(proj, only ? 'preview' : 'frames'); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const times = only ? only.split(',').map(Number) : Array.from({ length: Math.round(data.end * 30) }, (_, i) => i / 30), n = only && times.length < 9 ? 1 : 3;
  await Promise.all(Array.from({ length: n }, async (_, w) => {
    const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), pg = await b.newPage({ viewport: { width: 540, height: 960 } });
    pg.on('pageerror', (e) => { console.error('PAGE', e.message); process.exit(1); }); pg.on('console', (m) => { if (!w && (m.type() === 'error' || /^arm/.test(m.text()))) console.log(m.text().slice(0, 600)); });
    await pg.goto(`http://127.0.0.1:${srv.address().port}/?story=${story}`); await pg.waitForFunction('window.ready', null, { timeout: 60000 });
    if (!w) console.log(JSON.stringify(await pg.evaluate('ready')));
    for (let i = w; i < times.length; i += n) {
      const s = await pg.evaluate((t) => { render(t); return document.querySelector('canvas').toDataURL('image/jpeg', .96); }, times[i]);
      fs.writeFileSync(path.join(dir, String(only ? i : Math.round(times[i] * 30)).padStart(5, '0') + '.jpg'), Buffer.from(s.split(',')[1], 'base64'));
    }
    if (only && process.env.PICK) console.log(JSON.stringify(await pg.evaluate('pick(' + process.env.PICK + ')')));
    await b.close();
  }));
  srv.close(); if (only) return;
  const out = path.join(ROOT, '..', 'output'); fs.mkdirSync(out, { recursive: true });
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', '30', '-i', path.join(dir, '%05d.jpg'), '-i', path.join(proj, 'audio.wav'), '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', path.join(out, path.basename(proj) + '_9x16.mp4')]);
  console.log('done', path.basename(proj) + '_9x16.mp4');
})();
