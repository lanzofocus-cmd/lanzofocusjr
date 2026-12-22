// Move generator check against published perft counts.
const C = require('../js/chess-engine.js'), perft = (p, d) => { const l = C.legal(p); if (d === 1) return l.length; let n = 0; for (const m of l) { const u = C.make(p, m); n += perft(p, d - 1); C.undo(p, u); } return n; };
for (const [f, d, want] of [[C.START, 4, 197281], ['r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1', 3, 97862], ['8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', 5, 674624], ['r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', 4, 422333]]) {
  const p = C.load(f), n = perft(p, d); console.log(n === want ? 'ok  ' : 'FAIL', n, want, C.fen(p).split(' ')[0] === f.split(' ')[0]); if (n !== want) process.exitCode = 1; }
