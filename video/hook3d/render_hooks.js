// node render_hooks.js jobs.json   (jobs: [{template, params, frames, total, out, w, h}])
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2]));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('PAGEERR', e.message)); p.on('console', m => { if (m.type() === 'error') console.log('CONSOLE', m.text()) });
  await p.goto('file://' + path.resolve(__dirname, 'page.html'));
  for (const j of jobs) {
    fs.mkdirSync(j.out, { recursive: true });
    await p.evaluate(jb => { window.ready = false; window.setup(jb) }, j);
    await p.waitForFunction('window.ready');
    const flashes = [];
    for (let i = 0; i < j.frames; i++) {
      const u = Math.min(1, (i / 30) / j.total);
      const wf = await p.evaluate(([u, t]) => window.draw(u, t), [u, i / 30]);
      flashes.push(+wf.toFixed(3));
      await p.screenshot({ path: path.join(j.out, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 88 });
    }
    fs.writeFileSync(path.join(j.out, 'flash.json'), JSON.stringify(flashes));
    console.log('done', j.out);
  }
  await b.close();
})();
