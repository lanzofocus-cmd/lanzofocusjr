/* Small chess engine. Board is 0x88: square = row*16+col, row 0 is rank 8.
   Pieces: 1 pawn 2 knight 3 bishop 4 rook 5 queen 6 king; white positive, black negative. */
const Chess = (() => {
  const N = [-33, -31, -18, -14, 14, 18, 31, 33], D = [-17, -15, 15, 17], O = [-16, -1, 1, 16], A = [...D, ...O];
  const VAL = [0, 100, 320, 330, 500, 900, 0];
  const PST = [null,
    [0,0,0,0,0,0,0,0, 50,50,50,50,50,50,50,50, 10,10,20,30,30,20,10,10, 5,5,10,25,25,10,5,5, 0,0,0,20,20,0,0,0, 5,-5,-10,0,0,-10,-5,5, 5,10,10,-20,-20,10,10,5, 0,0,0,0,0,0,0,0],
    [-50,-40,-30,-30,-30,-30,-40,-50, -40,-20,0,0,0,0,-20,-40, -30,0,10,15,15,10,0,-30, -30,5,15,20,20,15,5,-30, -30,0,15,20,20,15,0,-30, -30,5,10,15,15,10,5,-30, -40,-20,0,5,5,0,-20,-40, -50,-40,-30,-30,-30,-30,-40,-50],
    [-20,-10,-10,-10,-10,-10,-10,-20, -10,0,0,0,0,0,0,-10, -10,0,5,10,10,5,0,-10, -10,5,5,10,10,5,5,-10, -10,0,10,10,10,10,0,-10, -10,10,10,10,10,10,10,-10, -10,5,0,0,0,0,5,-10, -20,-10,-10,-10,-10,-10,-10,-20],
    [0,0,0,0,0,0,0,0, 5,10,10,10,10,10,10,5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, 0,0,0,5,5,0,0,0],
    [-20,-10,-10,-5,-5,-10,-10,-20, -10,0,0,0,0,0,0,-10, -10,0,5,5,5,5,0,-10, -5,0,5,5,5,5,0,-5, 0,0,5,5,5,5,0,-5, -10,5,5,5,5,5,0,-10, -10,0,5,0,0,0,0,-10, -20,-10,-10,-5,-5,-10,-10,-20],
    [-30,-40,-40,-50,-50,-40,-40,-30, -30,-40,-40,-50,-50,-40,-40,-30, -30,-40,-40,-50,-50,-40,-40,-30, -30,-40,-40,-50,-50,-40,-40,-30, -20,-30,-30,-40,-40,-30,-30,-20, -10,-20,-20,-20,-20,-20,-20,-10, 20,20,0,0,0,0,20,20, 20,30,10,0,0,10,30,20]];
  const KEND = [-50,-40,-30,-20,-20,-30,-40,-50, -30,-20,-10,0,0,-10,-20,-30, -30,-10,20,30,30,20,-10,-30, -30,-10,30,40,40,30,-10,-30, -30,-10,30,40,40,30,-10,-30, -30,-10,20,30,30,20,-10,-30, -30,-30,0,0,0,0,-30,-30, -50,-30,-30,-30,-30,-30,-30,-50];
  const L = ' pnbrqk', MATE = 100000;
  const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
  const name = s => 'abcdefgh'[s & 15] + (8 - (s >> 4)), sq = n => (8 - n[1]) * 16 + 'abcdefgh'.indexOf(n[0]);

  function load(fen) {
    const [rows, t, c, e, h] = fen.split(' '), p = { b: new Int8Array(128), t: t === 'w' ? 1 : -1, c: 0, ep: -1, h: +h || 0, k: [0, 0] };
    rows.split('/').forEach((r, y) => { let x = 0; for (const ch of r) { if (ch > '0' && ch < '9') { x += +ch; continue; }
      const v = L.indexOf(ch.toLowerCase()) * (ch < 'a' ? 1 : -1), s = y * 16 + x++; p.b[s] = v; if (v === 6) p.k[0] = s; if (v === -6) p.k[1] = s; } });
    'KQkq'.split('').forEach((k, i) => { if (c.includes(k)) p.c |= 1 << i; });
    if (e && e !== '-') p.ep = sq(e);
    return p;
  }
  function fen(p) {
    let o = '';
    for (let y = 0; y < 8; y++) { let n = 0; for (let x = 0; x < 8; x++) { const v = p.b[y * 16 + x]; if (!v) { n++; continue; } if (n) o += n; n = 0; const l = L[Math.abs(v)]; o += v > 0 ? l.toUpperCase() : l; } if (n) o += n; if (y < 7) o += '/'; }
    return o + (p.t > 0 ? ' w ' : ' b ') + ('KQkq'.split('').filter((_, i) => p.c >> i & 1).join('') || '-') + ' ' + (p.ep < 0 ? '-' : name(p.ep)) + ' ' + p.h + ' 1';
  }
  function attacked(p, s, by) {
    const b = p.b;
    for (const d of by > 0 ? [15, 17] : [-15, -17]) if (!(s + d & 136) && b[s + d] === by) return true;
    for (const d of N) if (!(s + d & 136) && b[s + d] === 2 * by) return true;
    for (const d of A) { let n = s + d; if (n & 136) continue; if (b[n] === 6 * by) return true;
      while (!(n & 136) && !b[n]) n += d;
      if (n & 136) continue; const v = b[n] * by; if (v === 5 || v === (d === 16 || d === -16 || d === 1 || d === -1 ? 4 : 3)) return true; }
    return false;
  }
  const inCheck = (p, t = p.t) => attacked(p, p.k[t > 0 ? 0 : 1], -t);
  // A move packs from, to and promotion piece into one number.
  const mv = (f, t, pr = 0) => f | t << 7 | pr << 14, from = m => m & 127, to = m => m >> 7 & 127, promo = m => m >> 14;
  function gen(p, caps) {
    const o = [], { b, t } = p;
    const pawn = (f, to) => { if ((to >> 4) % 7 === 0) for (const q of [5, 2, 4, 3]) o.push(mv(f, to, q)); else o.push(mv(f, to)); };
    for (let s = 0; s < 120; s++) {
      if (s & 136) { s += 7; continue; }
      const v = b[s] * t; if (v <= 0) continue;
      if (v === 1) {
        const f = s - 16 * t;
        if (!b[f] && (!caps || (f >> 4) % 7 === 0)) { pawn(s, f); if (!caps && s >> 4 === (t > 0 ? 6 : 1) && !b[f - 16 * t]) o.push(mv(s, f - 16 * t)); }
        for (const n of [f - 1, f + 1]) if (!(n & 136) && (b[n] * t < 0 || n === p.ep)) pawn(s, n);
      } else if (v === 2 || v === 6) {
        for (const d of v === 2 ? N : A) { const n = s + d; if (!(n & 136) && (b[n] * t < 0 || !caps && !b[n])) o.push(mv(s, n)); }
        if (v === 6 && !caps) {
          const sh = t > 0 ? 0 : 2;
          if (p.c >> sh & 1 && !b[s + 1] && !b[s + 2] && !attacked(p, s, -t) && !attacked(p, s + 1, -t)) o.push(mv(s, s + 2));
          if (p.c >> sh & 2 && !b[s - 1] && !b[s - 2] && !b[s - 3] && !attacked(p, s, -t) && !attacked(p, s - 1, -t)) o.push(mv(s, s - 2));
        }
      } else for (const d of v === 3 ? D : v === 4 ? O : A) for (let n = s + d; !(n & 136); n += d) { if (b[n] * t > 0) break; if (b[n] || !caps) o.push(mv(s, n)); if (b[n]) break; }
    }
    return o;
  }
  const CR = { 119: 1, 112: 2, 116: 3, 7: 4, 0: 8, 4: 12 };
  function make(p, m) {
    const f = from(m), to_ = to(m), b = p.b, v = b[f], a = Math.abs(v), t = p.t;
    const u = { m, v, x: b[to_], c: p.c, ep: p.ep, h: p.h, e: 0 };
    b[to_] = promo(m) ? promo(m) * t : v; b[f] = 0; p.h = a === 1 || u.x ? 0 : p.h + 1;
    if (a === 1 && to_ === p.ep) { b[to_ + 16 * t] = 0; u.e = 1; }
    p.ep = a === 1 && Math.abs(to_ - f) === 32 ? (f + to_) / 2 : -1;
    if (a === 6) { p.k[t > 0 ? 0 : 1] = to_; if (to_ - f === 2) { b[f + 1] = b[f + 3]; b[f + 3] = 0; } if (f - to_ === 2) { b[f - 1] = b[f - 4]; b[f - 4] = 0; } }
    p.c &= ~((CR[f] || 0) | (CR[to_] || 0)); p.t = -t;
    return u;
  }
  function undo(p, u) {
    const f = from(u.m), to_ = to(u.m), b = p.b, t = p.t = -p.t;
    b[f] = u.v; b[to_] = u.x; p.c = u.c; p.ep = u.ep; p.h = u.h;
    if (u.e) b[to_ + 16 * t] = -t;
    if (Math.abs(u.v) === 6) { p.k[t > 0 ? 0 : 1] = f; if (to_ - f === 2) { b[f + 3] = b[f + 1]; b[f + 1] = 0; } if (f - to_ === 2) { b[f - 4] = b[f - 1]; b[f - 1] = 0; } }
  }
  function legal(p) { return gen(p).filter(m => { const u = make(p, m), ok = !inCheck(p, -p.t); undo(p, u); return ok; }); }
  function evaluate(p) {
    let s = 0, heavy = 0; const b = p.b;
    for (let i = 0; i < 120; i++) { if (i & 136) { i += 7; continue; } const v = b[i]; if (!v) continue; const a = v < 0 ? -v : v; if (a > 1 && a < 6) heavy += VAL[a];
      if (a === 6) continue; const x = i & 15, y = i >> 4; s += v > 0 ? VAL[a] + PST[a][y * 8 + x] : -VAL[a] - PST[a][(7 - y) * 8 + x]; }
    const K = heavy < 2700 ? KEND : PST[6], [w, k] = p.k;
    s += K[(w >> 4) * 8 + (w & 15)] - K[(7 - (k >> 4)) * 8 + (k & 15)];
    return s * p.t;
  }
  let stop = 0, nodes = 0, hist = new Int32Array(1 << 14), kill = [];
  const order = (p, ms, ply = 63) => { const b = p.b, k = kill[ply], w = m => (b[to(m)] ? 1e4 + 10 * VAL[Math.abs(b[to(m)])] - VAL[Math.abs(b[from(m)])] : m === k ? 8e3 : Math.min(7e3, hist[m & 16383])) + (promo(m) ? 9e3 + promo(m) : 0);
    return ms.map(m => [w(m), m]).sort((a, b) => b[0] - a[0]).map(a => a[1]); };
  const tick = () => { if ((++nodes & 1023) === 0 && Date.now() > stop) throw 'time'; };
  function quiet(p, a, b) {
    tick(); let s = evaluate(p); if (s >= b) return b; if (s > a) a = s;
    for (const m of order(p, gen(p, true))) { const u = make(p, m); if (inCheck(p, -p.t)) { undo(p, u); continue; }
      let v; try { v = -quiet(p, -b, -a); } finally { undo(p, u); } if (v >= b) return b; if (v > a) a = v; }
    return a;
  }
  function search(p, d, a, b, ply) {
    const chk = inCheck(p); if (chk && ply < 12) d++;
    if (d <= 0) return quiet(p, a, b);
    tick(); if (p.h >= 100) return 0;
    let any = false;
    for (const m of order(p, gen(p), ply)) { const u = make(p, m); if (inCheck(p, -p.t)) { undo(p, u); continue; } any = true;
      let v; try { v = -search(p, d - 1, -b, -a, ply + 1); } finally { undo(p, u); } if (v >= b) { if (!p.b[to(m)]) { kill[ply] = m; hist[m & 16383] += d * d; } return b; } if (v > a) a = v; }
    return any ? a : chk ? -MATE + ply : 0;
  }
  /* Scores every root move (exact when noise is wanted), best first. */
  function think(p, depth, ms, noise = 0, seen = {}) {
    stop = Date.now() + ms; nodes = 0; hist.fill(0); kill = []; let roots = legal(p).map(m => ({ m, s: 0 })), done = 0;
    if (!roots.length) return null;
    roots.sort(() => Math.random() - .5);
    for (let d = 1; d <= depth; d++) {
      const next = []; let a = -Infinity;
      try { for (const r of roots) { const u = make(p, r.m); let v; try { v = seen[key(p)] >= 2 ? 0 : -search(p, d - 1, -MATE * 2, noise ? MATE * 2 : -a, 1); } finally { undo(p, u); } next.push({ m: r.m, s: v }); if (v > a) a = v; } }
      catch (e) { if (e !== 'time') throw e; if (d === 1 && next.length) roots = next.sort((x, y) => y.s - x.s); break; }
      roots = next.sort((x, y) => y.s - x.s); done = d;
      if (roots[0].s > MATE - 100) break;
    }
    const top = roots[0].s; let pick = roots[0];
    if (noise) pick = roots.map(r => ({ ...r, n: r.s + Math.random() * noise })).sort((x, y) => y.n - x.n)[0];
    return { move: pick.m, score: pick.s, best: roots[0].m, top, depth: done };
  }
  /* Biggest piece the side to move can win outright with one capture: [centipawns, square]. */
  function loose(p) {
    let top = [0, -1];
    for (const m of legal(p)) { const v = VAL[Math.abs(p.b[to(m)])]; if (v < 300) continue; const a = VAL[Math.abs(p.b[from(m)])] || 1e4, u = make(p, m), back = legal(p).some(q => to(q) === to(m)); undo(p, u); const g = v - (back ? a : 0); if (g > top[0]) top = [g, to(m)]; }
    return top;
  }
  /* Judges one played move: the best move and both scores at the same depth, plus what the labels need. */
  function analyse(p, m, ms) {
    const t0 = Date.now(), l = legal(p), score = (q, d, a = -MATE * 2, b = MATE * 2) => { const u = make(p, q); try { return -search(p, d - 1, -b, -a, 1); } finally { undo(p, u); } };
    hist.fill(0); kill = []; stop = t0 + ms * 4; let all = l.map(q => ({ m: q, s: 0 })), depth = 0, bs, best, mine;
    for (let d = 1; d <= 3; d++) try { const n = all.map(r => ({ m: r.m, s: score(r.m, d) })).sort((x, y) => y.s - x.s); all = n; depth = d; if (Date.now() - t0 > ms) break; } catch (e) { if (e !== 'time') throw e; break; }
    best = all[0].m; bs = all[0].s; mine = all.find(r => r.m === m).s; const first = best, gap = all[1] ? all[0].s - all[1].s : 0, second = all[1] ? all[1].s : null;
    stop = t0 + ms;
    for (let d = 4; d < 9 && Math.abs(bs) < MATE - 100; d++) try { let b = -1, a = -MATE * 2; for (const r of all) { const v = score(r.m, d, a); if (v > a) { a = v; b = r.m; } } const mv = b === m ? a : score(m, d); best = b; bs = Math.max(a, mv); mine = mv; if (mv >= a) best = m; depth = d; const i = all.findIndex(r => r.m === best); all.unshift(all.splice(i, 1)[0]); } catch (e) { if (e !== 'time') throw e; break; }
    if (mine >= bs) best = m;
    const took = VAL[Math.abs(p.b[to(m)])]; p.t = -p.t; const ep = p.ep; p.ep = -1; const before = loose(p)[0]; p.ep = ep; p.t = -p.t;
    const u = make(p, m), after = loose(p); undo(p, u);
    return { best, bs, ms: mine, gap: best === first ? gap : 0, second, depth, n: l.length, sac: after[0] - took >= 150 && after[0] > before, lost: after[1] };
  }
  /* True when the side to move can force mate in n moves. */
  function mates(p, n) { return legal(p).some(m => forces(p, m, n)); }
  function forces(p, m, n) {
    const u = make(p, m); let r;
    const l = legal(p);
    if (!l.length) r = inCheck(p); else if (n === 1) r = false; else r = l.every(q => { const w = make(p, q), k = mates(p, n - 1); undo(p, w); return k; });
    undo(p, u); return r;
  }
  const key = p => fen(p).split(' ').slice(0, 4).join(' ');
  function san(p, m) {
    const f = from(m), t = to(m), a = Math.abs(p.b[f]), x = p.b[t] || a === 1 && t === p.ep; let s;
    if (a === 6 && Math.abs(t - f) === 2) s = t > f ? 'O-O' : 'O-O-O';
    else { let d = ''; if (a > 1) { const o = legal(p).filter(q => to(q) === t && from(q) !== f && p.b[from(q)] === p.b[f]); if (o.length) d = o.every(q => (from(q) & 15) !== (f & 15)) ? name(f)[0] : o.every(q => from(q) >> 4 !== f >> 4) ? name(f)[1] : name(f); } else if (x) d = name(f)[0];
      s = (a > 1 ? L[a].toUpperCase() : '') + d + (x ? 'x' : '') + name(t) + (promo(m) ? '=' + L[promo(m)].toUpperCase() : ''); }
    const u = make(p, m), c = inCheck(p), l = legal(p).length; undo(p, u);
    return s + (c ? l ? '+' : '#' : '');
  }
  function thin(p) { let n = 0; for (let i = 0; i < 120; i++) if (!(i & 136)) { const a = Math.abs(p.b[i]); if (a === 1 || a > 3 && a < 6) return false; if (a && a < 6) n++; } return n < 2; }
  return { START, MATE, VAL, load, fen, legal, make, undo, inCheck, think, analyse, loose, mates, forces, key, san, thin, from, to, promo, name };
})();
if (typeof module !== 'undefined') module.exports = Chess;
// In a worker: answer {id, fn, fen, args}.
if (typeof WorkerGlobalScope !== 'undefined') onmessage = e => { const { id, fn, fen, args } = e.data; postMessage({ id, r: Chess[fn](Chess.load(fen), ...args) }); };
