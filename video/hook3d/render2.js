// node render2.js jobs.json   (module scenes served from http://127.0.0.1:8123)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2]));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: jobs[0].w, height: jobs[0].h } });
  p.on('pageerror', e => console.log('PAGEERR', e.message)); p.on('console', m => console.log('CONSOLE', m.type(), m.text()));p.on('requestfailed', r => console.log('REQFAIL', r.url()));
  await p.goto('http://127.0.0.1:8123/index.html'); await p.waitForFunction('window.setup && window.stuntsReady', null, { timeout: 60000 });
  for (const j of jobs) {
    fs.mkdirSync(j.out, { recursive: true });
    await p.setViewportSize({ width: j.w, height: j.h });
    await p.evaluate(async jb => { window.ready = false; await window.setup(jb) }, j);
    const flashes = [];
    for (let i = 0; i < j.frames; i++) {
      if (j.only && !j.only.includes(i)) continue;
      const u = Math.min(1, (i / 30) / j.total);
      const wf = await p.evaluate(([u, t]) => window.draw(u, t), [u, i / 30]);
      flashes.push(+wf.toFixed(3));
      await p.screenshot({ path: path.join(j.out, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 90 });
    }
    fs.writeFileSync(path.join(j.out, 'flash.json'), JSON.stringify(flashes)); console.log('done', j.out);
  }
  await b.close();
})();
