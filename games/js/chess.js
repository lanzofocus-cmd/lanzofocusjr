/* Chess, mate puzzles and the game review. The engine runs in workers so the board keeps moving smoothly. */
const Engine = (() => {
  const size = clamp((navigator.hardwareConcurrency || 2) - 1, 1, 4), wait = {}, q = []; let ws = null, n = 0;
  const here = j => setTimeout(() => j.ok(Chess[j.fn](Chess.load(j.fen), ...j.args)), 20);
  const feed = w => { const j = q.shift(); w.job = j || null; if (j) w.postMessage({ id: j.id, fn: j.fn, fen: j.fen, args: j.args }); };
  function boot() { ws = []; if (location.protocol === 'file:') return; for (let i = 0; i < size; i++) try { const w = new Worker('js/chess-engine.js'); w.onmessage = e => { const j = w.job; if (j && e.data.id === j.id) j.ok(e.data.r); feed(w); }; w.onerror = e => { e.preventDefault?.(); const j = w.job; ws = ws.filter(x => x !== w); if (j) here(j); if (!ws.length) q.splice(0).forEach(here); }; ws.push(w); } catch { break; } }
  return { ask(fn, fen, ...args) { if (!ws) boot(); return new Promise(ok => { const j = { id: ++n, fn, fen, args, ok }; if (!ws.length) return here(j); q.push(j); const w = ws.find(w => !w.job); if (w) feed(w); }); }, clear() { q.length = 0; } };
})();
const PNAME = ['', 'pawn', 'knight', 'bishop', 'rook', 'queen', 'king'];
const KINDS = { // label, badge, colour
  brilliant: ['Brilliant', '!!', '#0fa8a0'], great: ['Great', '!', '#3f74dd'], best: ['Best', '★', '#2f9440'], excellent: ['Excellent', '✓', '#63ad4c'], good: ['Good', '+', '#7f9c78'], book: ['Book', 'B', '#a27748'], forced: ['Forced', '→', '#7a84a8'],
  inaccuracy: ['Inaccuracy', '?!', '#d9a400'], mistake: ['Mistake', '?', '#ea7d17'], miss: ['Missed chance', '×', '#ee5f7a'], blunder: ['Blunder', '??', '#cf2a14'] };
const BOOK = `Italian Game|e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3
Two Knights Defense|e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5
Ruy Lopez|e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7
Berlin Defense|e4 e5 Nf3 Nc6 Bb5 Nf6 O-O Nxe4
Scotch Game|e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6
Four Knights Game|e4 e5 Nf3 Nc6 Nc3 Nf6 Bb5
Petrov Defense|e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4
Philidor Defense|e4 e5 Nf3 d6 d4 exd4 Nxd4
Vienna Game|e4 e5 Nc3 Nf6 f4 d5
King's Gambit|e4 e5 f4 exf4 Nf3 g5
Bishop's Opening|e4 e5 Bc4 Nf6 d3
Center Game|e4 e5 d4 exd4 Qxd4 Nc6
Sicilian Defense|e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6
Sicilian Defense|e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 Nf6 Nc3
Sicilian Defense|e4 c5 Nf3 e6 d4 cxd4 Nxd4 a6
Closed Sicilian|e4 c5 Nc3 Nc6 g3 g6 Bg2 Bg7
Alapin Sicilian|e4 c5 c3 d5 exd5 Qxd5 d4
French Defense|e4 e6 d4 d5 Nc3 Nf6 Bg5
French Defense|e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3
French Defense|e4 e6 d4 d5 exd5 exd5
Caro-Kann Defense|e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5
Caro-Kann Defense|e4 c6 d4 d5 e5 Bf5 Nf3 e6
Scandinavian Defense|e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6
Scandinavian Defense|e4 d5 exd5 Nf6 d4 Nxd5
Pirc Defense|e4 d6 d4 Nf6 Nc3 g6 Nf3 Bg7
Modern Defense|e4 g6 d4 Bg7 Nc3 d6
Alekhine Defense|e4 Nf6 e5 Nd5 d4 d6
Queen's Gambit Declined|d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7
Queen's Gambit Accepted|d4 d5 c4 dxc4 Nf3 Nf6 e3 e6
Slav Defense|d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4
London System|d4 d5 Bf4 Nf6 e3 c5 c3 Nc6 Nd2
London System|d4 Nf6 Bf4 g6 e3 Bg7
London System|d4 d5 Nf3 Nf6 Bf4 e6 e3
Queen's Pawn Game|d4 d5 e3 Nf6 Bd3
King's Indian Defense|d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O
Grünfeld Defense|d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5
Nimzo-Indian Defense|d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O
Queen's Indian Defense|d4 Nf6 c4 e6 Nf3 b6 g3 Bb7
Benoni Defense|d4 Nf6 c4 c5 d5 e6 Nc3 exd5
Dutch Defense|d4 f5 g3 Nf6 Bg2 e6
English Opening|c4 e5 Nc3 Nf6 g3 d5
English Opening|c4 Nf6 Nc3 e6
English Opening|c4 c5 Nf3 Nf6
Réti Opening|Nf3 d5 g3 Nf6 Bg2
Réti Opening|Nf3 d5 c4 e6
Nimzo-Larsen Attack|b3 e5 Bb2 Nc6
Bird's Opening|f4 d5 Nf3 Nf6`.split('\n').map(s => { const [n, l] = s.split('|'); return [n, l.split(' ')]; });

/* Win chance out of 100 from a score in centipawns (the logistic curve Lichess publishes). */
const winPct = cp => Math.abs(cp) > Chess.MATE - 200 ? (cp > 0 ? 100 : 0) : 50 + 50 * (2 / (1 + Math.exp(-.00368208 * cp)) - 1);
const mateIn = s => Math.abs(s) > Chess.MATE - 200 ? Math.ceil((Chess.MATE - Math.abs(s)) / 2) : 0;
const plain = s => s.replace(/[+#]/, '');
const inBook = (sans, i) => BOOK.some(([, l]) => l.length > i && l.slice(0, i + 1).every((s, k) => s === plain(sans[k])));
/* a: engine numbers for move i; prev: the label before it */
function label(a, i, sans, ms, prev) {
  const w = winPct(a.bs), v = winPct(a.ms), loss = Math.max(0, w - v), again = i && Chess.to(ms[i]) === Chess.to(ms[i - 1]), sharp = a.gap && w - winPct(a.second ?? a.bs);
  let k = (!prev || prev.k === 'book') && inBook(sans, i) ? 'book' : a.n === 1 ? 'forced' : a.sac && loss < 2 && v >= 50 && !again && winPct(a.second ?? 0) < 97 ? 'brilliant' : a.best === ms[i] && sharp >= 15 && !again && v >= 40 ? 'great' : a.best === ms[i] || loss < .3 ? 'best' : loss < 2 ? 'excellent' : loss < 5 ? 'good' : loss < 10 ? 'inaccuracy' : loss < 20 ? 'mistake' : 'blunder';
  if ((k === 'mistake' || k === 'blunder') && prev && prev.loss >= 10 && v >= 42) k = 'miss';
  return { ...a, loss, k, acc: clamp(103.1668 * Math.exp(-.04354 * loss) - 3.1669, 0, 100) };
}
function judge(an, sans, ms) {
  const out = []; let opening = ''; an.forEach((a, i) => { out.push(label(a, i, sans, ms, out[i - 1])); if (out[i].k === 'book' && i) { const n = new Set(BOOK.filter(([, l]) => l.slice(0, i + 1).every((s, k) => s === plain(sans[k]))).map(x => x[0])); if (n.size === 1) opening = [...n][0]; } });
  return { out, opening };
}
const isBad = k => ['inaccuracy', 'mistake', 'miss', 'blunder'].includes(k);

/* ---- plain-English coaching ---- */
const THEMES = { hung: ['Leaving pieces unprotected', 'Before you move, check what each of your pieces is guarded by.'], took: ['Missing free pieces', 'Each turn, ask: is anything of theirs unguarded?'], fork: ['Walking into forks', 'Watch for one enemy piece that can hit two of yours at once, especially knights.'], mateIn: ['Missing checkmates', 'When their king is short of squares, look at every check first.'], mated: ['Letting checkmate happen', 'Give your king an escape square, and look at every check they have.'], plan: ['Slower moves', 'When nothing is under attack, improve your worst-placed piece.'] };
const spell = (p, m) => { const v = Math.abs(p.b[Chess.from(m)]), t = Chess.to(m), f = Chess.from(m), x = Math.abs(p.b[t]); if (v === 6 && Math.abs(t - f) === 2) return t > f ? 'castling short' : 'castling long'; return `${PNAME[v]} ${x ? 'takes the ' + PNAME[x] + ' on' : 'to'} ${Chess.name(t)}${Chess.promo(m) ? ', becoming a ' + PNAME[Chess.promo(m)] : ''}`; };
/* What a move does, as [kind, sentence]. mine: the player made it, not the computer. */
function idea(fen, m, mine) {
  const p = Chess.load(fen), f = Chess.from(m), t = Chess.to(m), v = Math.abs(p.b[f]), x = Math.abs(p.b[t]), their = mine ? 'the computer’s' : 'your', own = mine ? 'your' : 'its', side = p.t, V = Chess.VAL, win = x ? Chess.gain(p, m) : 0;
  const danger = (() => { if (Chess.inCheck(p)) return [0, -1]; const e = p.ep; p.t = -p.t; p.ep = -1; const r = Chess.loose(p); p.t = -p.t; p.ep = e; return r; })();
  Chess.make(p, m); const chk = Chess.inCheck(p), l = Chess.legal(p); if (!l.length) return chk ? ['mate', 'It’s checkmate.'] : ['draw', 'It’s stalemate, so the game is a draw.'];
  if (x > 1 && win >= 200) return ['win', `It wins ${their} ${PNAME[x]}.`];
  const safe = !l.some(q => Chess.to(q) === t && Chess.gain(p, q) > 0), king = p.k[side > 0 ? 1 : 0]; p.t = side; const e = p.ep; p.ep = -1;
  const hits = Chess.legal(p).filter(q => Chess.from(q) === t && Math.abs(p.b[Chess.to(q)]) > 1).filter(q => V[Math.abs(p.b[Chess.to(q)])] > V[v] || Chess.gain(p, q) >= 200).map(q => Math.abs(p.b[Chess.to(q)])).filter(n => n !== 6); p.t = -side; p.ep = e;
  const direct = chk && !l.every(q => 0) || chk, two = [...(direct ? [6] : []), ...hits.sort((a, b) => b - a)].slice(0, 2);
  if (safe && two.length > 1) return ['fork', `It attacks ${their} ${PNAME[two[0]]} and ${PNAME[two[1]]} at once. That’s a fork.`];
  if (v > 2 && v < 6 && safe) { const dx = Math.sign((king & 15) - (t & 15)), dy = Math.sign((king >> 4) - (t >> 4)), str = !dx || !dy, line = str || Math.abs((king & 15) - (t & 15)) === Math.abs((king >> 4) - (t >> 4)); if (line && (v === 5 || (v === 4) === str)) { const on = []; for (let s = t + dx + dy * 16; s !== king && !(s & 136); s += dx + dy * 16) if (p.b[s]) on.push(p.b[s]); if (on.length === 1 && on[0] * side < 0 && Math.abs(on[0]) > 1) return ['pin', `It pins ${their} ${PNAME[Math.abs(on[0])]}: that piece can’t move without exposing the king.`]; } }
  if (chk) return ['check', 'It gives check, so the reply is forced.'];
  if (danger[1] === f && safe) return ['save', `It gets ${own} ${PNAME[v]} out of danger.`]; if (danger[0] >= 200 && v < 6) { p.t = -side; if (Chess.loose(p)[0] < 200) return ['guard', `It protects ${own} ${PNAME[Math.abs(p.b[danger[1]])] || 'piece'}.`]; }
  if (safe && hits.length) return ['hit', `It attacks ${their} ${PNAME[hits[0]]}.`]; if (v === 6 && Math.abs(t - f) === 2) return ['castle', `It tucks ${own} king away safely and brings the rook into play.`];
  if (Chess.promo(m)) return ['queen', 'It turns the pawn into a new piece.']; if (x && win > 0) return ['win', `It wins a ${PNAME[x]}.`]; const back = side > 0 ? 7 : 0; if ((v === 2 || v === 3) && f >> 4 === back) return ['develop', `It brings ${own} ${PNAME[v]} into the game.`];
  if (v === 1 && [51, 52, 67, 68].includes(t)) return ['center', 'It takes space in the center.']; return ['', ''];
}
/* the same for puzzles, where there is no computer to talk about */
const plainly = (fen, m) => idea(fen, m, true)[1].replaceAll('the computer’s', 'their');
/* {theme, text, ring}: why move m earned its label. reply: the best answer to it, if known. */
function explain(fen, m, a, mine, reply) {
  const p = Chess.load(fen), best = spell(p, a.best), You = mine ? 'You' : 'The computer', opp = mine ? 'the computer' : 'you', their = mine ? 'your' : 'the computer’s', does = idea(fen, a.k === 'best' || a.k === 'great' || a.k === 'brilliant' ? m : a.best, mine)[1], was = Math.abs(p.b[Chess.from(m)]), free = Chess.loose(p), q = Chess.load(fen); Chess.make(q, m);
  if (!Chess.legal(q).length) return { text: Chess.inCheck(q) ? 'Checkmate. Game over.' : 'Stalemate. That’s a draw.' };
  if (a.k === 'book') return { text: 'A known opening move. ' + idea(fen, m, mine)[1] }; if (a.k === 'forced') return { text: 'The only legal move.' };
  if (a.k === 'brilliant') return { text: `A sacrifice that works. ${mine ? 'The computer' : 'You'} can take the ${PNAME[Math.abs(q.b[a.lost])] || 'piece'}, but it only makes things worse.`, ring: a.lost };
  if (a.k === 'great') return { text: `The only move that keeps things on track. ${does}` }; if (a.k === 'best') return { text: does || 'The strongest move here.' };
  if (a.k === 'excellent') return { text: `Nearly perfect. The engine slightly prefers ${best}.` }; if (a.k === 'good') return { text: `Solid. A bit better was ${best}. ${does}` };
  const m1 = a.bs > 0 && mateIn(a.bs), m2 = a.ms < 0 && mateIn(a.ms); if (m2 && !(a.bs < 0 && mateIn(a.bs))) return { theme: 'mated', text: `This lets ${opp} force checkmate in ${m2}. Better was ${best}.` }; if (m1) return { theme: 'mateIn', text: `${You} had checkmate in ${m1}, starting with ${best}.` };
  const R = reply && idea(Chess.fen(q), reply, !mine), v = reply ? Math.abs(q.b[Chess.to(reply)]) : 0, L = Chess.loose(q);
  if (R && R[0] === 'win' && v > 1) return { theme: 'hung', ring: Chess.to(reply), text: `${Chess.to(reply) === Chess.to(m) ? `The ${PNAME[was]} isn’t safe there` : `This leaves ${their} ${PNAME[v]} unprotected`}: ${opp} can play ${spell(q, reply)}. Better was ${best}.` };
  if (R && R[0] === 'fork') return { theme: 'fork', ring: Chess.to(reply), text: `This allows ${spell(q, reply)}. ${R[1]} Better was ${best}.` };
  if (free[0] >= 200 && Chess.to(a.best) === free[1]) return { theme: 'took', ring: free[1], text: `${You} could have won a ${PNAME[Math.abs(p.b[free[1]])]} for free with ${best}.` };
  if (!reply && L[0] >= 200) return { theme: 'hung', ring: L[1], text: `This leaves ${their} ${PNAME[Math.abs(q.b[L[1]])]} open to being taken. Better was ${best}.` };
  return { theme: 'plan', text: `Better was ${best}. ${does}` };
}

/* Shared board: tap a piece, tap where it goes. */
function chessBoard(c, p, flip, onMove, canMove) {
  const ids = (flip ? range(64).reverse() : range(64)).map(i => (i >> 3) * 16 + (i & 7)); let sel = -1, last = [], hint = [], dead = -1;
  const { b, cells } = c.grid('chess', 64, i => {
    if (!canMove()) return; const s = ids[i], ms = Chess.legal(p).filter(m => Chess.from(m) === sel && Chess.to(m) === s);
    if (ms.length > 1) return promo(ms);
    if (ms.length) { sel = -1; return onMove(ms[0]); }
    sel = p.b[s] * p.t > 0 && s !== sel ? s : -1; draw(); if (sel >= 0) anim($('svg', cells[i]), [{ transform: 'scale(1)' }, { transform: 'scale(1.14) translateY(-4%)' }, { transform: 'scale(1)' }], 200);
  });
  const pr = el('div', 'tools promo'), top = el('div', 'layer'); b.append(top); b.after(pr);
  const xy = s => { const i = ids.indexOf(s); return [i % 8, i >> 3]; };
  function promo(ms) { pr.innerHTML = ''; ms.forEach(m => { const q = el('button', '', pieceSvg(Chess.promo(m), p.t > 0)); q.setAttribute('aria-label', 'Promote to ' + PNAME[Chess.promo(m)]); q.onclick = c.guard(() => { pr.innerHTML = ''; sel = -1; onMove(m); }); pr.append(q); }); }
  function draw() {
    const go = sel < 0 ? [] : Chess.legal(p).filter(m => Chess.from(m) === sel).map(Chess.to), k = Chess.inCheck(p) ? p.k[p.t > 0 ? 0 : 1] : -1; if (sel < 0) pr.innerHTML = '';
    cells.forEach((x, i) => { const s = ids[i], v = p.b[s];
      x.className = [((s >> 4) + s) & 1 ? 'dk' : '', last.includes(s) && 'last', s === sel && 'sel', s === k && 'chk', s === dead && 'mated', hint.includes(s) && 'hint', go.includes(s) && 'dot' + (v ? ' cap' : '')].filter(Boolean).join(' ');
      x.innerHTML = v ? pieceSvg(Math.abs(v), v > 0) : ''; x.setAttribute('aria-label', Chess.name(s) + (v ? (v > 0 ? ' white ' : ' black ') + PNAME[Math.abs(v)] : ' empty')); });
  }
  const slide = (f, t, ms) => { const x = cells[ids.indexOf(t)], g = $('svg', x), a = xy(f), z = xy(t), w = b.clientWidth / 8; if (!g) return; x.style.zIndex = 3; const r = anim(g, [{ transform: `translate(${(a[0] - z[0]) * w}px,${(a[1] - z[1]) * w}px)` }, { transform: 'none' }], ms, 'cubic-bezier(.3,.1,.2,1)'); if (r) r.onfinish = () => x.style.zIndex = ''; else x.style.zIndex = ''; };
  const B = { b, draw,
    mark(m) { last = m == null ? [] : [Chess.from(m), Chess.to(m)]; hint = []; sel = -1; dead = -1; top.innerHTML = ''; },
    hint(m) { hint = m == null ? [] : [Chess.from(m), Chess.to(m)]; sel = -1; draw(); },
    /* show a move that was just made on p; u is its undo record */
    moved(u, ms = 280) { const f = Chess.from(u.m), t = Chess.to(u.m); B.mark(u.m); draw(); slide(f, t, ms); if (Math.abs(u.v) === 6 && Math.abs(t - f) === 2) slide(t > f ? f + 3 : f - 4, (f + t) / 2, ms);
      if (u.x) { const [x, y] = xy(t), g = el('div', 'ghost', pieceSvg(Math.abs(u.x), u.x > 0)); g.style.cssText = `left:${x * 12.5}%;top:${y * 12.5}%`; top.append(g); const r = anim(g, [{ opacity: 1, transform: 'scale(1)' }, { opacity: 1, transform: 'scale(1)', offset: .6 }, { opacity: 0, transform: 'scale(1.5)' }], ms * 1.5); if (r) r.onfinish = () => g.remove(); else g.remove(); B.burst(t, u.x > 0 ? '#fff8ec' : K); beep(210, .09, 'square', .05); } else beep(360, .05); },
    arrow(m, col = '#2f9440') { const [x, y] = xy(Chess.from(m)), [a, z] = xy(Chess.to(m)), L = Math.hypot(a - x, z - y), dx = (a - x) / L, dy = (z - y) / L, X = a + .5 - dx * .42, Y = z + .5 - dy * .42; top.insertAdjacentHTML('beforeend', `<svg class="arw" viewBox="0 0 8 8"><path d="M${x + .5 + dx * .2} ${y + .5 + dy * .2}L${X} ${Y}" stroke="${col}" stroke-width=".18" stroke-linecap="round"/><path d="M${X + dx * .36} ${Y + dy * .36}L${X - dy * .26} ${Y + dx * .26}L${X + dy * .26} ${Y - dx * .26}z" fill="${col}"/></svg>`); },
    badge(s, k) { const [x, y] = xy(s), g = el('div', 'bdg', KINDS[k][1]); g.style.cssText = `left:${clamp(x * 12.5 + 7.6, 0, 93)}%;top:${Math.max(0, y * 12.5 - 2.5)}%;background:${KINDS[k][2]}`; top.append(g); anim(g, [{ transform: 'scale(0)' }, { transform: 'scale(1.3)' }, { transform: 'scale(1)' }], 320); },
    ring(s, col = '#cf2a14') { const [x, y] = xy(s), g = el('div', 'rng'); g.style.cssText = `left:${x * 12.5}%;top:${y * 12.5}%;border-color:${col}`; top.append(g); anim(g, [{ transform: 'scale(2)', opacity: 0 }, { transform: 'scale(1)', opacity: 1 }], 300); },
    burst(s, col) { if (calmMotion) return; const [x, y] = xy(s); for (let i = 0; i < 16; i++) { const g = el('i', 'spk'), a = i / 16 * 6.28, d = 34 + Math.random() * 40; g.style.cssText = `left:${x * 12.5 + 6.25}%;top:${y * 12.5 + 6.25}%;background:${i % 3 ? col : '#fff'}`; top.append(g); anim(g, [{ transform: 'scale(1)', opacity: 1 }, { transform: `translate(${Math.cos(a) * d}px,${Math.sin(a) * d}px) scale(.2)`, opacity: 0 }], 700).onfinish = () => g.remove(); } },
    /* every piece of one colour hops for joy */
    cheer(t) { ids.forEach((s, i) => p.b[s] * t > 0 && anim($('svg', cells[i]), [{ transform: 'none' }, { transform: 'translateY(-34%) rotate(-7deg)' }, { transform: 'none' }, { transform: 'translateY(-18%) rotate(6deg)' }, { transform: 'none' }], 760, 'ease-in-out', { delay: (i % 8) * 70 })); },
    deal() { cells.forEach((x, i) => anim($('svg', x), [{ transform: 'translateY(-160%) rotate(-20deg)', opacity: 0 }, { transform: 'translateY(8%)', opacity: 1, offset: .8 }, { transform: 'none' }], 420, 'ease-out', { delay: (i % 8) * 38 + (i >> 3) * 16, fill: 'backwards' })); },
    clear() { top.innerHTML = ''; },
    fall(s) { dead = s; draw(); const g = $('svg', cells[ids.indexOf(s)]); anim(g, [{ transform: 'rotate(0)' }, { transform: 'rotate(-12deg)', offset: .2 }, { transform: 'rotate(12deg)', offset: .4 }, { transform: 'rotate(0)', offset: .55 }, { transform: 'rotate(82deg) translateX(8%)' }], 1300, 'ease-in', { fill: 'forwards' }); } };
  return B;
}

{
  const LV = { Beginner: [2, 300, 260], Easy: [2, 400, 90], Medium: [3, 900, 25], Hard: [9, 1600, 0] };
  const keepGame = r => { S.games[Date.now()] = r; const k = Object.keys(S.games).sort(); while (k.length > 12) delete S.games[k.shift()]; save(); return r; };
  game({ id: 'chess', name: 'Chess', cat: 'think', tag: 'Four levels, coach and game review', how: 'Tap a piece, then tap where it should go. The coach speaks up when a move costs you.', wins: 1, long: 1, modes: Object.keys(LV),
    start(c) { if (c.arg?.review) return review(c, c.arg.review); if (c.arg?.past) return past(c); if (c.arg?.drill) return drill(c); play(c); } });

  function play(c) {
    const k = c.kept() || {}, g = c.g; let me = k.me || 1, tags = [], shown = null, p, st = [], sans = [], seen = {}, busy = false, scores = {}, bd, turn = 0, say, log;
    const put = m => { sans.push(Chess.san(p, m)); const u = Chess.make(p, m); st.push(u); const q = Chess.key(p); seen[q] = (seen[q] || 0) + 1; return u; };
    const replay = l => { turn++; busy = false; shown = null; tags.length = Math.min(tags.length, l.length); p = Chess.load(Chess.START); st = []; sans = []; seen = { [Chess.key(p)]: 1 }; l.forEach(put); };
    replay(k.ms || []); const sync = () => c.keep({ me, ms: st.map(u => u.m) });
    const rec = res => keepGame({ me, mode: c.mode, res, ms: st.map(u => u.m) }), see = r => run(g, { review: r });
    function board() {
      c.el.innerHTML = ''; bd = chessBoard(c, p, me < 0, m => after(put(m)), () => !busy && p.t === me); say = c.msg(); log = el('div', 'moves'); c.el.append(log);
      c.tools({ Undo() { if (busy || !st.length) return; const n = p.t === me ? 2 : 1; if (st.length < n) return; replay(st.slice(0, -n).map(u => u.m)); sync(); board(); if (p.t !== me) bot(); },
        async Hint() { if (busy || p.t !== me) return; busy = true; say.textContent = 'Looking...'; const t = turn, r = await Engine.ask('think', Chess.fen(p), 5, 900, 0, seen); if (!c.alive || t !== turn) return; busy = false; if (r) { bd.hint(r.move); say.textContent = 'Try ' + Chess.san(p, r.move) + '.'; } },
        'Switch sides'() { me = -me; replay([]); scores = {}; sync(); board(); if (p.t !== me) bot(); },
        'End and review'() { if (st.length < 2) { say.textContent = 'Play a few moves first.'; return; } const r = rec('stopped'); c.keep(null); logPlay(g); see(r); },
        'Past games'() { run(g, { past: 1 }); }, ...(drills().length ? { 'My mistakes'() { run(g, { drill: 1 }); } } : {}),
        [S.set.noLive ? 'Live ratings: off' : 'Live ratings: on'](e) { S.set.noLive = !S.set.noLive; save(); this_.textContent = 'Live ratings: ' + (S.set.noLive ? 'off' : 'on'); } }); const this_ = [...c.el.querySelectorAll('.tools button')].pop();
      bd.mark(st.length ? st[st.length - 1].m : null); bd.draw(); text(); if (!st.length) bd.deal();
    }
    const text = () => { say.textContent = p.t === me ? (Chess.inCheck(p) ? 'Check. Protect your king.' : 'Your move.') : 'Thinking...'; log.textContent = sans.map((s, i) => (i % 2 ? '' : i / 2 + 1 + '. ') + s).join(' '); log.scrollTop = 9e3; };
    function over() {
      const l = Chess.legal(p), rep = seen[Chess.key(p)] >= 3; if (l.length && p.h < 100 && !rep && !Chess.thin(p)) return false;
      busy = true; turn++; c.keep(null); const mate = !l.length && Chess.inCheck(p), win = mate && p.t !== me, r = rec(mate ? (win ? 'won' : 'lost') : 'draw'), u = st[st.length - 1], sq = Chess.name(Chess.to(u.m));
      const why = mate ? `${win ? 'Your' : 'The'} ${PNAME[Math.abs(p.b[Chess.to(u.m)])]} on ${sq} ${win ? 'delivered' : 'gave'} checkmate.` : !l.length ? 'Stalemate: no legal moves, but no check.' : rep ? 'The same position came up three times.' : p.h >= 100 ? 'Fifty moves with no capture or pawn move.' : 'Neither side has enough pieces to win.';
      say.textContent = mate ? `Checkmate. ${sans[sans.length - 1]}` : 'Draw.';
      if (mate) { c.after(500, () => { bd.arrow(u.m, win ? '#2f9440' : '#cf2a14'); }); c.after(1000, () => { bd.fall(p.k[p.t > 0 ? 0 : 1]); if (win) { ding(); bd.cheer(me); } else [330, 262, 196].forEach((f, i) => setTimeout(() => beep(f, .3, 'triangle', .1), i * 220)); }); }
      // the result sits under the board, so the final position stays in view
      c.after(mate ? 2600 : 1400, () => c.end(win ? 1 : 0, why, mate ? (win ? 'You won' : 'You got checkmated') : 'Draw', { below: 1, first: ['Review game', () => see(r)] }));
      return true;
    }
    function after(u) { sync(); bd.moved(u); text(); if (!over() && p.t !== me) bot(); }
    async function bot() {
      busy = true; const t = turn, [d, ms, n] = LV[c.mode], i = st.length - 1, mine = sans[i], was = scores[i], mv = st[i]?.m; let tag = null, note = null;
      const rate = i < 0 || S.set.noLive ? null : (() => { const u = Chess.load(Chess.START); st.slice(0, -1).forEach(q => Chess.make(u, q.m)); const f = Chess.fen(u); return Engine.ask('analyse', f, mv, 350).then(a => { if (!c.alive || t !== turn) return; tag = tags[i] = label(a, i, sans.slice(0, i + 1), st.map(q => q.m), tags[i - 1] || (inBook(sans, i) ? { k: 'book' } : { k: '', loss: 0 })); note = isBad(tag.k) ? explain(f, mv, tag, true) : null; bd.badge(Chess.to(mv), tag.k); if (tag.k === 'brilliant' || tag.k === 'great') { bd.burst(Chess.to(mv), KINDS[tag.k][2]); ding(); } }); })();
      const [r] = await Promise.all([Engine.ask('think', Chess.fen(p), d, ms, n, seen), c.wait(650), rate?.then(() => c.wait(450))]); if (!c.alive || t !== turn || !r) return;
      const lost = was == null ? 0 : was + r.top, u = put(r.move); scores[st.length] = -r.top; busy = false; bd.moved(u, 420); sync(); text(); if (over()) return; if (tag && Chess.to(mv) !== Chess.to(u.m)) bd.badge(Chess.to(mv), tag.k); if (tag) say.textContent = `${mine}: ${KINDS[tag.k][0]}. ${note ? note.text.split(' Better was')[0] : ''}`;
      const mate = r.top > Chess.MATE - 100;
      if (!tag && (lost > 170 || mate && lost > 0)) say.textContent = mate ? `Coach: ${mine} lets me force checkmate. Undo to try again.` : `Coach: ${mine} cost you about ${Math.max(2, Math.round(lost / 100))} points. Undo to try again.`;
    }
    board(); if (p.t !== me && !over()) bot();
  }

  const drills = () => Object.values(S.games).flatMap(g => (g.drill || []).map(d => ({ fen: d[0], best: d[1], played: d[2], me: g.me })));
  function past(c) {
    $('#modes').innerHTML = ''; $('#how').textContent = 'Your last 12 games are kept here.'; const l = Object.entries(S.games).sort((a, b) => b[0] - a[0]), ul = el('ul', 'jarlist'); c.el.append(el('h2', '', 'Past games'));
    const ac = [...l].reverse().filter(([, r]) => r.acc), th = {}; l.forEach(([, r]) => { for (const k in r.th || {}) th[k] = (th[k] || 0) + r.th[k]; }); const top = Object.entries(th).filter(e => e[0] !== 'plan').sort((a, b) => b[1] - a[1])[0];
    if (ac.length > 1) c.el.append(el('div', 'panel mini', `<div class="acbars">${ac.map(([, r]) => `<div><b>${r.acc}</b><i style="height:${r.acc * .7}px"></i></div>`).join('')}</div><p>Your accuracy, oldest to newest</p>`)); [...c.el.querySelectorAll('.acbars i')].forEach((b, i) => anim(b, [{ transform: 'scaleY(0)' }, { transform: 'none' }], 400, 'ease-out', { delay: i * 60, fill: 'backwards' }));
    if (top) c.el.append(el('div', 'note wide', `<b>Work on: ${THEMES[top[0]][0].toLowerCase()}</b>${top[1]} ${top[1] === 1 ? 'time' : 'times'} in these games. ${THEMES[top[0]][1]}`)); c.el.append(ul);
    if (!l.length) ul.append(el('li', '', 'Finish a game and it shows up here, ready to review.'));
    l.forEach(([t, r]) => { const li = el('li'), s = el('span', '', `<small>${new Date(+t).toLocaleDateString(undefined, { month: 'long', day: 'numeric' })}, ${Math.ceil(r.ms.length / 2)} moves</small>`), b = el('button', '', 'Review'); s.append(({ won: 'Won', lost: 'Lost', draw: 'Draw', stopped: 'Stopped' }[r.res] || '') + ' against ' + r.mode + (r.acc ? `, ${r.acc}% accuracy` : '')); b.onclick = () => run(c.g, { review: r }); li.append(s, b); ul.append(li); });
    c.tools({ 'Back to chess': () => run(c.g), ...(drills().length ? { 'Practice my mistakes': () => run(c.g, { drill: 1 }) } : {}) });
  }

  /* positions where you went wrong, served back as puzzles */
  function drill(c) {
    $('#modes').innerHTML = ''; $('#gname').textContent = 'My mistakes'; $('#how').textContent = 'These are real positions from your own games.'; const D = shuffle(drills()).slice(0, 6); let i = 0, ok = 0;
    const next = () => {
      c.el.innerHTML = ''; if (i >= D.length) { logPlay(c.g); const p = c.panel(); p.innerHTML = `<div class="n">${ok} of ${D.length}</div><p>${!D.length ? 'Review a game first, and your mistakes will show up here.' : ok === D.length ? 'You fixed every one, first try.' : 'Fixed first try. The rest will come around again.'}</p>`; if (ok && ok === D.length) confetti(); c.tools({ 'Go again': () => run(c.g, { drill: 1 }), 'Past games': () => run(c.g, { past: 1 }), 'New game': () => run(c.g) }); return; }
      const d = D[i], P = Chess.load(d.fen); let open = true, clean = true; c.hud({ Position: i + 1 + '/' + D.length, Fixed: ok }); const was = Chess.san(P, d.played), bd = chessBoard(c, P, d.me < 0, go, () => open), note = el('div', 'note', `<b>You played ${was} here</b>Find something better.`); note.style.setProperty('--k', '#3f74dd'); note.setAttribute('role', 'status'); c.el.append(note); bd.draw(); bd.deal();
      const T = c.tools({ 'Which piece?'() { if (open) { clean = false; bd.clear(); bd.ring(Chess.from(d.best), '#2f9440'); } }, 'Show me'() { if (!open) return; clean = false; bd.clear(); bd.arrow(d.best); note.innerHTML = `<b>${Chess.san(P, d.best)}</b>${idea(d.fen, d.best, true)[1]} Now play it.`; }, Next() { i++; next(); } }); T.Next.hidden = true;
      async function go(m) { open = false; const s = Chess.san(P, m); bd.moved(Chess.make(P, m)); note.innerHTML = `<b>${s}</b>Checking...`; const a = await Engine.ask('analyse', d.fen, m, 500); if (!c.alive || !note.isConnected) return; const good = m === d.best || winPct(a.bs) - winPct(a.ms) < 5;
        if (good) { if (clean) ok++; ding(); bd.badge(Chess.to(m), m === a.best ? 'best' : 'excellent'); bd.burst(Chess.to(m), '#2f9440'); note.style.setProperty('--k', '#2f9440'); note.innerHTML = `<b>${s}: that’s it</b>${idea(d.fen, m, true)[1] || 'Much better.'}`; T['Show me'].hidden = T['Which piece?'].hidden = true; T.Next.hidden = false; T.Next.className = 'big'; }
        else { clean = false; buzz(); bd.badge(Chess.to(m), 'mistake'); shake(bd.b); note.style.setProperty('--k', '#ea7d17'); note.innerHTML = `<b>${s}: not quite</b>Take another look.`; c.after(1100, () => { Object.assign(P, Chess.load(d.fen)); bd.mark(null); bd.draw(); open = true; }); } }
    }; next();
  }

  const cache = new Map();
  async function review(c, rec) {
    $('#modes').innerHTML = ''; $('#gname').textContent = 'Game review'; $('#how').textContent = '';
    const p = Chess.load(Chess.START), fens = [Chess.fen(p)], sans = [], us = []; for (const m of rec.ms) { sans.push(Chess.san(p, m)); us.push(Chess.make(p, m)); fens.push(Chess.fen(p)); }
    const id = rec.ms.join(); let raw = cache.get(id);
    if (!raw) { // replay the game on a small board while the engine works
      const Q = Chess.load(Chess.START), mini = chessBoard(c, Q, rec.me < 0, () => {}, () => false), box = el('div', 'panel mini', '<div class="q">Reviewing your game</div><div class="load"><i></i></div><p>Checking every move for something better...</p>'); let done = 0, k = 0; mini.b.classList.add('small'); mini.draw(); c.el.append(box); Engine.clear(); const off = c.every(Math.max(160, 5000 / rec.ms.length), () => { if (k < rec.ms.length) { const m = rec.ms[k++], u = Chess.make(Q, m); mini.mark(m); mini.draw(); } });
      raw = await Promise.all(rec.ms.map((m, i) => Engine.ask('analyse', fens[i], m, 500).then(r => { if (c.alive) $('.load i', box).style.width = ++done / rec.ms.length * 100 + '%'; return r; }))); if (!c.alive) return; off(); cache.set(id, raw); }
    const { out: an, opening } = judge(raw, sans, rec.ms), mineAt = i => (i % 2 ? -1 : 1) === rec.me, avg = f => { const l = an.filter(f); return l.length ? Math.round(l.reduce((a, b) => a + b.acc, 0) / l.length) : null; };
    const n = an.length, why = an.map((a, i) => explain(fens[i], rec.ms[i], a, mineAt(i), an[i + 1]?.best)), bad = i => mineAt(i) && isBad(an[i].k), ya = avg((_, i) => mineAt(i)) || 0, ta = avg((_, i) => !mineAt(i)) || 0, th = {};
    an.forEach((_, i) => { if (bad(i) && why[i].theme) th[why[i].theme] = (th[why[i].theme] || 0) + 1; });
    const worst = range(n).filter(i => bad(i) && an[i].loss >= 8).sort((a, b) => an[b].loss - an[a].loss), info = { acc: ya, th, drill: worst.slice(0, 4).map(i => [fens[i], an[i].best, rec.ms[i]]) }; Object.assign(rec, info); for (const t in S.games) if (S.games[t].ms.join() === id) Object.assign(S.games[t], info); save();
    const heavy = f => [...f.split(' ')[0]].reduce((s, ch) => s + ({ q: 9, r: 5, b: 3, n: 3 }[ch.toLowerCase()] || 0), 0), phase = i => heavy(fens[i]) <= 26 ? 2 : i < 20 ? 0 : 1, mateEnd = sans[n - 1].endsWith('#'), W = [50, ...an.map((a, i) => { const w = i === n - 1 && mateEnd ? 100 : winPct(a.ms); return mineAt(i) ? w : 100 - w; })];
    const keys = range(n).filter(i => ['brilliant', 'great'].includes(an[i].k) && mineAt(i) || an[i].loss >= 14).sort((a, b) => (an[b].k === 'brilliant') - (an[a].k === 'brilliant') || an[b].loss - an[a].loss).slice(0, 5).sort((a, b) => a - b);
    const dial = (v, l, col) => `<div><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="42" stroke="#28305c"/><circle class="dl" cx="50" cy="50" r="42" stroke="${col}" stroke-dasharray="${v * 2.639} 264" transform="rotate(-90 50 50)"/></svg><b class="n">${v}</b>${l}</div>`;

    function summary() {
      c.el.innerHTML = ''; const d = el('div', 'panel rev'), cnt = (k, s) => an.filter((a, i) => a.k === k && mineAt(i) === s).length, top = Object.entries(th).sort((a, b) => (a[0] === 'plan') - (b[0] === 'plan') || b[1] - a[1])[0];
      d.innerHTML = `<div class="accs">${dial(ya, 'Your accuracy', '#ffc93c')}${dial(ta, rec.mode + ' computer', '#7fd6ff')}</div>${opening ? `<p>Opening: ${opening}</p>` : ''}<div class="phs">${['Opening', 'Middle', 'Endgame'].map((l, k) => [l, avg((_, i) => mineAt(i) && phase(i) === k)]).filter(x => x[1] != null).map(([l, v]) => `<div><span>${l}</span><i><u style="width:${v}%"></u></i><b>${v}</b></div>`).join('')}</div><table><thead><tr><th></th><th>You</th><th></th><th>Them</th></tr></thead><tbody>${Object.entries(KINDS).filter(([k]) => cnt(k, true) + cnt(k, false)).map(([k, [l, b, col]]) => `<tr><td>${l}</td><td>${cnt(k, true)}</td><td><i class="bdg" style="background:${col}">${b}</i></td><td>${cnt(k, false)}</td></tr>`).join('')}</tbody></table>`;
      c.el.append(d); [...d.querySelectorAll('.accs .n')].forEach(x => countUp(x, +x.textContent, 1100)); [...d.querySelectorAll('.dl')].forEach(x => anim(x, [{ strokeDasharray: '0 264' }, { strokeDasharray: x.getAttribute('stroke-dasharray') }], 1100)); [...d.querySelectorAll('.phs u')].forEach((x, i) => anim(x, [{ width: 0 }, { width: x.style.width }], 700, 'ease-out', { delay: 300 + i * 120, fill: 'backwards' })); [...d.querySelectorAll('tr')].forEach((x, i) => anim(x, [{ opacity: 0, transform: 'translateX(-16px)' }, { opacity: 1, transform: 'none' }], 260, 'ease-out', { delay: 400 + i * 60, fill: 'backwards' }));
      const T = c.tools({ 'Go through the moves': () => walk(0), ...(range(n).some(bad) ? { 'Jump to my mistakes': () => walk(range(n).find(bad) + 1) } : {}), ...(drills().length ? { 'Practice my mistakes': () => run(c.g, { drill: 1 }) } : {}), 'New game': () => run(c.g) }); T['Go through the moves'].className = 'big';
      if (top) { const w = el('div', 'note wide', `<b>${top[0] === 'plan' ? 'Good news: no big slips' : 'Work on: ' + THEMES[top[0]][0].toLowerCase()}</b>${THEMES[top[0]][1]}`); w.style.setProperty('--k', '#3f74dd'); c.el.append(w); }
      if (keys.length) { const u = el('div', 'keysl', '<h2>Key moments</h2>'); keys.forEach(i => { const b = el('button', '', `<i class="bdg" style="background:${KINDS[an[i].k][2]}">${KINDS[an[i].k][1]}</i><span><b>${(i >> 1) + 1}${i % 2 ? '...' : '.'} ${sans[i]}${mineAt(i) ? '' : ' (computer)'}</b>${why[i].text}</span>`); b.onclick = c.guard(() => walk(i + 1)); u.append(b); }); c.el.append(u); }
    }
    function walk(at) {
      c.el.innerHTML = ''; const bar = el('div', 'evb', '<i></i><b></b>'), P = Chess.load(fens[at]); c.el.append(bar); let i = at, mode = '', tok = 0;
      const bd = chessBoard(c, P, rec.me < 0, tryMove, () => mode === 'try'), note = el('div', 'note'), graph = el('div', 'graph'), list = el('div', 'mlist'); note.setAttribute('role', 'status'); c.el.append(note);
      const T = c.tools({ Back: () => go(i - 1), Play: auto, Next: () => go(i + 1), Summary: summary }), X_ = c.tools({ 'Show the better line': () => demo(true), 'What happens next?': () => demo(false), 'Try it again': retry, 'Next mistake'() { let k = range(n).find(k => k >= i && bad(k)); if (k == null) k = range(n).find(bad); go(k + 1, 1); } }); T.Next.className = 'on2'; T.row.classList.add('nav'); c.el.append(graph, list); X_['Next mistake'].hidden = !range(n).some(bad);
      list.innerHTML = sans.map((s, k) => `${k % 2 ? '' : `<span>${k / 2 + 1}.</span>`}<button data-i="${k + 1}"><i class="bdg" style="background:${KINDS[an[k].k][2]}">${KINDS[an[k].k][1]}</i>${s}</button>`).join(''); list.onclick = e => { const b = e.target.closest('button'); if (b) go(+b.dataset.i, 1); };
      const X = k => k / Math.max(1, n) * 300, Y = w => 60 - w * .6; graph.innerHTML = `<svg viewBox="0 0 300 60" preserveAspectRatio="none" role="img" aria-label="Your winning chances through the game"><rect width="300" height="60" fill="#141a3a"/><path d="M0 60${W.map((w, k) => `L${X(k)} ${Y(w)}`).join('')}L300 60z" fill="#fff8ec"/><path d="M0 30h300" stroke="#7a84a8" stroke-width=".7"/><path class="cur" stroke="#ff4a28" stroke-width="2"/></svg>${an.map((a, k) => ['brilliant', 'great', 'mistake', 'miss', 'blunder'].includes(a.k) ? `<i style="left:${X(k + 1) / 3}%;top:${100 - W[k + 1]}%;background:${KINDS[a.k][2]}"></i>` : '').join('')}`; graph.onclick = e => { const r = graph.getBoundingClientRect(); go(Math.round((e.clientX - r.left) / r.width * n), 1); }; anim($('path', graph), [{ transform: 'scaleY(0)' }, { transform: 'none' }], 600);
      const load = f => Object.assign(P, Chess.load(f)), tell = (h, t, col) => { note.style.setProperty('--k', col); note.innerHTML = `<b>${h}</b>${t}`; }, meter = w => { bar.firstChild.style.width = w + '%'; bar.lastChild.textContent = Math.round(w) + '% you'; }, ctx = on => { const a = i && an[i - 1], q = on && a && a.best !== rec.ms[i - 1] && a.loss >= 2 && a.k !== 'book'; X_['Show the better line'].hidden = !q; X_['What happens next?'].hidden = !(q && isBad(a.k) && i < n + 1 && !sans[i - 1].endsWith('#')); X_['Try it again'].hidden = !(on && i && bad(i - 1)); };
      function show(slide) {
        mode = mode === 'auto' ? 'auto' : ''; load(fens[i]); if (slide) bd.moved(us[i - 1]); else { bd.mark(i ? rec.ms[i - 1] : null); bd.draw(); } meter(W[i]); $('.cur', graph).setAttribute('d', `M${X(i)} 0V60`); [...list.querySelectorAll('button')].forEach(b => { const on = +b.dataset.i === i; b.className = on ? 'on1' : ''; if (on) list.scrollTop = b.offsetTop - 40; }); T.Back.disabled = !i; T.Next.disabled = i === n; T.Play.textContent = mode === 'auto' ? 'Pause' : 'Play'; ctx(true);
        if (!i) return tell('Start of the game', 'Press Next to step, or Play to watch it with comments.', '#7a84a8'); const a = an[i - 1], [l, , col] = KINDS[a.k], y = why[i - 1], to = Chess.to(rec.ms[i - 1]); tell(`${sans[i - 1]}: ${l}`, y.text, col); bd.badge(to, a.k); if (y.ring != null && y.ring !== to && P.b[y.ring]) bd.ring(y.ring, a.k === 'brilliant' ? col : '#cf2a14'); if (a.best !== rec.ms[i - 1] && a.loss >= 2 && a.k !== 'book') bd.arrow(a.best);
        if (a.k === 'brilliant' || a.k === 'great') { bd.burst(to, col); ding(); } else if (a.k === 'blunder') { buzz(); shake(bd.b); } if (i === n && mateEnd) bd.fall(P.k[P.t > 0 ? 0 : 1]);
      }
      function go(k, stop) { k = clamp(k, 0, n); const s = k === i + 1 && !['demo', 'try', 'tried'].includes(mode); tok++; if (stop || mode !== 'auto') mode = ''; i = k; show(s); look(); }
      function look() { if (bar.getBoundingClientRect().top < 0) c.el.scrollIntoView({ behavior: calmMotion ? 'auto' : 'smooth' }); }
      /* watch the game; it lingers on the moments that matter */
      async function auto() { if (mode === 'auto') { mode = ''; tok++; T.Play.textContent = 'Play'; return; } mode = 'auto'; if (i === n) i = 0; for (;;) { const t = ++tok; i++; show(true); if (i >= n) { mode = ''; T.Play.textContent = 'Play'; return; } await c.wait(isBad(an[i - 1].k) || ['brilliant', 'great'].includes(an[i - 1].k) ? 3600 : 1300); if (t !== tok || !note.isConnected) return; } }
      async function demo(better) {
        const t = ++tok, k = i, a = an[k - 1]; mode = 'demo'; look(); T.Play.textContent = 'Play'; ctx(false); tell('One second...', 'Working out the line.', '#3f74dd'); const l = await Engine.ask('line', fens[k - 1], better ? a.best : rec.ms[k - 1], better ? 5 : 4); if (t !== tok || !note.isConnected) return;
        const col = better ? '#2f9440' : '#cf2a14', said = []; load(fens[k - 1]); bd.mark(k > 1 ? rec.ms[k - 2] : null); bd.draw(); meter(W[k - 1]); await c.wait(600);
        for (let j = 0; j < l.length; j++) { if (t !== tok || !note.isConnected) return; const f = Chess.fen(P), s = Chess.san(P, l[j]), mn = mineAt(k - 1 + j), w = idea(f, l[j], mn)[1]; bd.moved(Chess.make(P, l[j]), 420); said.push(s); bd.arrow(l[j], mn ? '#2f9440' : '#cf2a14'); tell(`${better ? 'Better' : 'What happens'}: ${said.join(' ')}`, `${mn ? 'You play' : 'The computer plays'} ${spell(Chess.load(f), l[j])}. ${w}`, col); await c.wait(1900); }
        if (t !== tok || !note.isConnected) return; const e = Chess.legal(P).length ? better ? a.bs : a.ms : null, wn = e == null ? null : mineAt(k - 1) ? winPct(e) : 100 - winPct(e); if (wn != null) meter(wn); tell(`${better ? 'Better' : 'What happens'}: ${said.join(' ')}`, wn == null ? 'And that ends the game.' : `Your winning chances: about ${Math.round(wn)}%. Press Back or Next to return to the game.`, col); ctx(true);
      }
      function retry() { tok++; look(); mode = 'try'; load(fens[i - 1]); bd.mark(i > 1 ? rec.ms[i - 2] : null); bd.draw(); T.Play.textContent = 'Play'; ctx(false); tell('Your turn again', 'Find a better move than ' + sans[i - 1] + '.', '#3f74dd'); }
      async function tryMove(m) { mode = 'tried'; const t = ++tok, k = i, s = Chess.san(P, m); bd.moved(Chess.make(P, m)); tell(s, 'Checking...', '#3f74dd'); const a = await Engine.ask('analyse', fens[k - 1], m, 600); if (t !== tok || !note.isConnected) return; const loss = winPct(a.bs) - winPct(a.ms), ok = loss < 5; bd.badge(Chess.to(m), ok ? (loss < .5 ? 'best' : 'excellent') : 'mistake'); meter(winPct(a.ms)); if (ok) { ding(); bd.burst(Chess.to(m), '#2f9440'); tell(`${s}: yes`, `That fixes it. ${idea(fens[k - 1], m, true)[1]}`, '#2f9440'); } else { buzz(); shake(bd.b); tell(`${s}: not quite`, 'There’s still something better.', '#ea7d17'); } ctx(true); }
      c.on(document, 'keydown', e => { if (!note.isConnected) return; if (e.key === 'ArrowRight') { e.preventDefault(); go(i + 1, 1); } if (e.key === 'ArrowLeft') { e.preventDefault(); go(i - 1, 1); } }); show();
    }
    summary();
  }

  /* ---- puzzles: mates plus forks, pins and free pieces, and training on what you miss ---- */
  const TH = { mate1: ['Mate in 1', 'Checkmate in one move.'], mate2: ['Mate in 2', 'Checkmate in two moves.'], fork: ['Forks', 'Attack two pieces at once.'], pin: ['Pins', 'Freeze a piece in front of its king.'], free: ['Free pieces', 'Something can be won. Find it.'] }, FROM = { hung: 'free', took: 'free', fork: 'fork', mateIn: 'mate1', mated: 'mate2' };
  const pool = k => k === 'mate1' ? PUZZLES[1].map(f => [f]) : k === 'mate2' ? PUZZLES[2].map(f => [f]) : TACTICS[k];
  /* how much each theme needs work: puzzle misses plus the slips found in game reviews */
  const need = () => { const o = {}; for (const k in TH) { const [ok, all] = S.tac[k] || [0, 0]; o[k] = 1 + (all - ok) / (all + 2) * 6; } for (const g of Object.values(S.games)) for (const t in g.th || {}) if (FROM[t]) o[FROM[t]] += Math.min(3, g.th[t]) * .8; return o; };
  game({ id: 'puzzles', name: 'Chess puzzles', cat: 'think', tag: 'Forks, pins and checkmates', how: 'Find the one winning move. A puzzle counts when you solve it first try.', modes: ['For you', 'In a row', 'Forks', 'Pins', 'Free pieces', 'Mate in 1', 'Mate in 2'], fmt: v => v + ' solved',
    start(c) {
      const run_ = c.mode === 'In a row', you = c.mode === 'For you', only = Object.keys(TH).find(k => TH[k][0] === c.mode), used = new Set(); let i = 0, ok = 0; const total = run_ ? 0 : 5, log = [];
      const choose = () => { let k = only; if (!k) { const w = need(), L = Object.keys(TH).filter(k => !(run_ && k === 'mate2' && i < 6)), sum = L.reduce((a, k) => a + (you ? w[k] ** 1.6 : 1), 0); let r = Math.random() * sum; k = L.find(k => (r -= you ? w[k] ** 1.6 : 1) <= 0) || L[0]; } const P = pool(k), hi = run_ ? Math.min(P.length, 10 + i * 4) : P.length; let q; for (let t = 0; t < 60; t++) { q = P[rnd(hi)]; if (!used.has(q[0])) break; } used.add(q[0]); return [k, ...q]; };
      const finish = () => c.end(ok, run_ ? ok ? `You solved ${ok} in a row.` : 'One miss ends it. Take your time and look at every check.' : ok === 5 ? 'Clean sweep, all first try.' : 'The ones you missed will come up more in “For you”.', run_ ? 'Missed one' : 'Set finished');
      const next = () => {
        if (total && i === total) return finish(); const [k, f, best] = choose(), p = Chess.load(f), me = p.t; let n = k === 'mate2' ? 2 : 1, clean = true, lock = false; c.el.innerHTML = ''; c.hud(run_ ? { 'In a row': ok } : { Puzzle: i + 1 + '/5', Solved: ok });
        const right = m => best ? m === best : Chess.forces(p, m, n), answer = () => best || Chess.legal(p).find(m => Chess.forces(p, m, n)), scored = () => { if (scored.done) return; scored.done = 1; const [a, b] = S.tac[k] || [0, 0]; S.tac[k] = [a + (clean ? 1 : 0), b + 1]; save(); if (clean) ok++; log.push(clean); };
        const miss = () => { clean = false; T['Show me'].hidden = false; };
        const bd = chessBoard(c, p, me < 0, m => {
          if (!right(m)) { miss(); buzz(); shake(bd.b); bd.draw(); say.textContent = `${Chess.san(p, m)} ${best ? 'misses it' : 'lets the king escape'}. ${run_ ? '' : 'Look again.'}`; if (run_) { lock = true; T.row.hidden = true; scored(); c.after(900, () => { say.textContent = 'This was the move.'; const a = answer(); bd.arrow(a); c.after(1300, () => { bd.moved(Chess.make(p, a), 480); say.textContent = plainly(f, a) || 'Checkmate follows.'; c.after(2400, finish); }); }); } return; }
          const from = Chess.fen(p); bd.moved(Chess.make(p, m)); const l = Chess.legal(p);
          if (best || !l.length) { lock = true; T.row.hidden = true; scored(); i++; c.hud(run_ ? { 'In a row': ok } : { Puzzle: i + '/5', Solved: ok }); say.textContent = best ? plainly(from, m) : 'Checkmate.'; c.after(350, () => { ding(); bd.badge(Chess.to(m), clean ? 'great' : 'good'); bd.burst(Chess.to(m), '#2f9440'); if (!best) { bd.fall(p.k[p.t > 0 ? 0 : 1]); bd.cheer(me); } if (clean) float(bd.b, run_ && ok > 2 ? ok + ' in a row' : '+1', '#0d6b3a'); }); return best ? payoff(p, bd, m) : c.after(2300, next); }
          n--; lock = true; c.after(650, () => { bd.moved(Chess.make(p, pick(l)), 380); lock = false; say.textContent = 'Now finish it.'; });
        }, () => !lock);
        /* show how the win is collected */
        const payoff = async (p, bd, m) => { const now = Chess.fen(p), r = await Engine.ask('think', now, 5, 300, 0, {}), a = r && r.move; await c.wait(1700); if (!c.alive || !bd.b.isConnected) return; if (a) { bd.moved(Chess.make(p, a), 420); await c.wait(900); const t = await Engine.ask('think', Chess.fen(p), 5, 300, 0, {}); if (!c.alive || !bd.b.isConnected) return; if (t && p.b[Chess.to(t.move)]) { const x = Math.abs(p.b[Chess.to(t.move)]); bd.moved(Chess.make(p, t.move), 420); if (x > 1) say.textContent = `And the ${PNAME[x]} falls.`; await c.wait(1300); } } next(); };
        const say = c.msg(`${me > 0 ? 'White' : 'Black'} to move. ${only || you || run_ ? TH[k][1] : ''}`), T = c.tools({ Hint() { if (lock) return; miss(); bd.clear(); bd.ring(Chess.from(answer()), '#2f9440'); }, 'Show me'() { if (lock) return; miss(); bd.hint(answer()); } }); T['Show me'].hidden = !!run_; if (run_) T.row.hidden = true;
        bd.draw(); bd.deal(); if (you && !i) { const w = need(), top = Object.keys(w).sort((a, b) => w[b] - w[a])[0], d = el('div', 'skill', Object.keys(TH).map(k => { const [a, b] = S.tac[k] || [0, 0]; return `<div><span>${TH[k][0]}</span><i><u style="width:${b ? a / b * 100 : 0}%"></u></i><b>${b ? a + '/' + b : 'new'}</b></div>`; }).join('')); c.el.append(el('p', 'msg', w[top] > 1.3 ? `Working on: ${TH[top][0].toLowerCase()}` : 'Your puzzle skills'), d); [...d.querySelectorAll('u')].forEach((x, q) => anim(x, [{ width: 0 }, { width: x.style.width }], 600, 'ease-out', { delay: 200 + q * 80, fill: 'backwards' })); }
      }; next();
    } });
}
