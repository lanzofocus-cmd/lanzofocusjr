// Plays the engine against itself and keeps positions with exactly one mating first move.
const C = require('../js/chess-engine.js'), fs = require('fs'), out = { 1: [], 2: [] }, want = { 1: 40, 2: 40 }, t0 = Date.now();
while ((out[1].length < want[1] || out[2].length < want[2]) && Date.now() - t0 < 420e3) {
  const p = C.load(C.START); const got = {};
  for (let i = 0; i < 90; i++) {
    const l = C.legal(p); if (!l.length || p.h > 40) break;
    if (i > 14) { const pieces = p.b.reduce((n, v, s) => n + (!(s & 136) && v ? 1 : 0), 0);
      if (pieces > 9) for (const n of [1, 2]) { if (got[n] || out[n].length >= want[n]) continue; if (n === 2 && (C.mates(p, 1) || Math.abs(C.think(p, 3, 400).top) < C.MATE - 100)) continue;
        const good = l.filter(m => C.forces(p, m, n)); if (good.length === 1) { out[n].push(C.fen(p)); got[n] = 1; } } }
    C.make(p, C.think(p, 2, 200, i < 10 ? 120 : 70).move);
  }
}
fs.writeFileSync(__dirname + '/../js/puzzles.js', '// Made by tools/make-puzzles.js; each has one first move that forces mate.\nconst PUZZLES = ' + JSON.stringify(out, null, 1) + ';\n');
console.log(out[1].length, out[2].length, (Date.now() - t0) / 1e3);
