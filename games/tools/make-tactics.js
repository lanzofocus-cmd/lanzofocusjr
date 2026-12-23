// Self-play positions with exactly one clearly winning move, sorted by what that move does. Usage: make-tactics.js <out.json> [seconds]; then make-tactics.js --join a.json b.json ...
const fs = require('fs'), vm = require('vm'), C = require('../js/chess-engine.js');
const box = { Chess: C, navigator: {}, location: { protocol: 'file:' }, clamp: (v, a, b) => Math.max(a, Math.min(b, v)), game() {}, setTimeout, S: { games: {} } }; vm.createContext(box);
vm.runInContext(fs.readFileSync(__dirname + '/../js/chess.js', 'utf8') + ';this.idea=idea', box);
const KEY = { fork: 'fork', pin: 'pin', win: 'free' };
if (process.argv[2] === '--join') {
  const all = { fork: [], pin: [], free: [] }, seen = new Set(); for (const f of process.argv.slice(3)) { const d = JSON.parse(fs.readFileSync(f)); for (const k in all) for (const e of d[k]) if (!seen.has(e[0].split(' ')[0])) { seen.add(e[0].split(' ')[0]); all[k].push(e); } }
  for (const k in all) all[k] = all[k].sort((a, b) => a[2] - b[2]).slice(0, 48).map(e => e.slice(0, 2));
  fs.writeFileSync(__dirname + '/../js/tactics.js', '// Made by tools/make-tactics.js: [position, the one winning move], easier first.\nconst TACTICS = ' + JSON.stringify(all).replace(/\],/g, '],\n') + ';\n'); console.log(Object.entries(all).map(([k, l]) => k + ' ' + l.length)); process.exit();
}
const out = { fork: [], pin: [], free: [] }, end = Date.now() + (+process.argv[3] || 60) * 1e3;
while (Date.now() < end) {
  const p = C.load(C.START); let last = -9;
  for (let i = 0; i < 80 && Date.now() < end; i++) {
    const l = C.legal(p); if (!l.length || p.h > 30) break;
    if (i > 9 && i - last > 5 && l.length > 6) {
      const r = C.think(p, 4, 120), f = C.fen(p); if (r && Math.abs(r.top) < 9000 && r.top > 150) {
        const k = KEY[box.idea(f, r.move, true)[0]]; if (k && !(k === 'free' && out.free.length > 14)) {
          const a = C.analyse(p, r.move, 700), v = Math.abs(p.b[C.to(r.move)]);
          if (a.best === r.move && a.bs < 9000 && a.bs > 180 && a.second != null && a.bs - a.second >= 220 && a.second < 350 && (k !== 'free' || v > 1) && l.every(q => { if (q === r.move) return true; const u = C.make(p, q), e = C.think(p, 5, 140); C.undo(p, u); return e && -e.top < a.bs - 170; })) { out[k].push([f, r.move, C.VAL[Math.abs(p.b[C.from(r.move)])] / 100 + (v ? 0 : 5) + l.length / 20]); last = i; fs.writeFileSync(process.argv[2], JSON.stringify(out)); }
        } } }
    C.make(p, C.think(p, 2, 60, i < 8 ? 130 : 90).move);
  }
}
console.log(Object.entries(out).map(([k, l]) => k + ' ' + l.length).join(', '));
