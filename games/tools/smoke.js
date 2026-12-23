// Opens every game at phone size, plays a little, reports errors and overflow, saves screenshots to argv[2]. Optional: part number and how many parts.
const { chromium } = require('playwright'), out = process.argv[2];
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 390, height: 780 } }), errs = []; pg.on('pageerror', e => errs.push(e.message + ' ' + (e.stack || '').split('\n')[1])); pg.on('console', m => m.type() === 'error' && !/ERR_|Failed to load/.test(m.text()) && errs.push(m.text()));
  await pg.goto('file://' + require('path').resolve(__dirname, '../index.html')); await pg.waitForTimeout(800); await pg.screenshot({ path: out + '/home.png', fullPage: true });
  const part = +process.argv[3] || 0, of = +process.argv[4] || 1, ids = (await pg.evaluate(() => GAMES.map(g => g.id))).filter((_, i) => i % of === part);
  for (const id of ids) { const n = errs.length; await pg.evaluate(i => location.hash = i, id); await pg.waitForTimeout(250); const s = pg.locator('.over button').first(); if (await s.count()) await s.click(); await pg.waitForTimeout(100); await pg.waitForFunction(() => !document.querySelector('.count')); await pg.waitForTimeout(id === 'tiles' ? 700 : 1100);
    const o = await pg.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.scrollHeight]); await pg.screenshot({ path: `${out}/g-${id}.png` });
    for (const k of ['ArrowLeft', 'ArrowDown', 'ArrowUp', ' ', '3']) await pg.keyboard.press(k); await pg.waitForTimeout(100);
    // finish the round directly to check the result screen and saving
    const r = await pg.evaluate(() => { const c = live; if (!c) return 'no game'; if (c.done) return 'ended'; c.end(c.g.cat === 'calm' ? null : 1, 'test'); return 'ended'; }); await pg.waitForTimeout(700); if (!await pg.locator('.over h2').count() && r === 'ended') errs.push(id + ' has no result card');
    console.log(id.padEnd(9), o.join('x'), r, errs.slice(n).join(' | ')); }
  await pg.evaluate(() => location.hash = ''); await pg.waitForTimeout(200); await pg.setViewportSize({ width: 1200, height: 800 }); await pg.waitForTimeout(200); await pg.screenshot({ path: out + '/desk.png', fullPage: true }); await b.close(); process.exit(errs.length ? 1 : 0);
})();
