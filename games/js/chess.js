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
/* Turns raw engine numbers into labels. an[i] belongs to move i. */
function judge(an, sans, ms) {
  const out = []; let book = true, opening = '';
  an.forEach((a, i) => {
    const w = winPct(a.bs), v = winPct(a.ms), loss = Math.max(0, w - v), prev = out[i - 1];
    if (book) { book = BOOK.some(([, l]) => l.length > i && l.slice(0, i + 1).every((s, k) => s === plain(sans[k]))); const nm = BOOK.filter(([, l]) => i >= 1 && l.slice(0, i + 1).every((s, k) => s === plain(sans[k]))).map(x => x[0]); if (book && new Set(nm).size === 1) opening = nm[0]; }
    const again = i && Chess.to(ms[i]) === Chess.to(ms[i - 1]), sharp = a.gap && winPct(a.bs) - winPct(a.second ?? a.bs);
    let k = book ? 'book' : a.n === 1 ? 'forced' : a.sac && loss < 2 && v >= 50 && !again && winPct(a.second ?? 0) < 97 ? 'brilliant' : a.best === ms[i] && sharp >= 15 && !again && v >= 40 ? 'great' : a.best === ms[i] || loss < .3 ? 'best' : loss < 2 ? 'excellent' : loss < 5 ? 'good' : loss < 10 ? 'inaccuracy' : loss < 20 ? 'mistake' : 'blunder';
    if ((k === 'mistake' || k === 'blunder') && prev && prev.loss >= 10 && v >= 42) k = 'miss';
    out.push({ ...a, loss, k, acc: clamp(103.1668 * Math.exp(-.04354 * loss) - 3.1669, 0, 100) });
  });
  return { out, opening };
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
      if (u.x) { const [x, y] = xy(t), g = el('div', 'ghost', pieceSvg(Math.abs(u.x), u.x > 0)); g.style.cssText = `left:${x * 12.5}%;top:${y * 12.5}%`; top.append(g); const r = anim(g, [{ opacity: 1, transform: 'scale(1)' }, { opacity: 1, transform: 'scale(1)', offset: .6 }, { opacity: 0, transform: 'scale(1.5)' }], ms * 1.5); if (r) r.onfinish = () => g.remove(); else g.remove(); beep(210, .09, 'square', .05); } else beep(360, .05); },
    arrow(m, col = '#2f9440') { const [x, y] = xy(Chess.from(m)), [a, z] = xy(Chess.to(m)), L = Math.hypot(a - x, z - y), dx = (a - x) / L, dy = (z - y) / L, X = a + .5 - dx * .42, Y = z + .5 - dy * .42; top.insertAdjacentHTML('beforeend', `<svg class="arw" viewBox="0 0 8 8"><path d="M${x + .5 + dx * .2} ${y + .5 + dy * .2}L${X} ${Y}" stroke="${col}" stroke-width=".18" stroke-linecap="round"/><path d="M${X + dx * .36} ${Y + dy * .36}L${X - dy * .26} ${Y + dx * .26}L${X + dy * .26} ${Y - dx * .26}z" fill="${col}"/></svg>`); },
    badge(s, k) { const [x, y] = xy(s), g = el('div', 'bdg', KINDS[k][1]); g.style.cssText = `left:${clamp(x * 12.5 + 7.6, 0, 93)}%;top:${Math.max(0, y * 12.5 - 2.5)}%;background:${KINDS[k][2]}`; top.append(g); anim(g, [{ transform: 'scale(0)' }, { transform: 'scale(1.3)' }, { transform: 'scale(1)' }], 320); },
    fall(s) { dead = s; draw(); const g = $('svg', cells[ids.indexOf(s)]); anim(g, [{ transform: 'rotate(0)' }, { transform: 'rotate(-12deg)', offset: .2 }, { transform: 'rotate(12deg)', offset: .4 }, { transform: 'rotate(0)', offset: .55 }, { transform: 'rotate(82deg) translateX(8%)' }], 1300, 'ease-in', { fill: 'forwards' }); } };
  return B;
}

{
  const LV = { Beginner: [2, 300, 260], Easy: [2, 400, 90], Medium: [3, 900, 25], Hard: [9, 1600, 0] };
  const keepGame = r => { S.games[Date.now()] = r; const k = Object.keys(S.games).sort(); while (k.length > 12) delete S.games[k.shift()]; save(); return r; };
  game({ id: 'chess', name: 'Chess', cat: 'think', tag: 'Four levels, coach and game review', how: 'Tap a piece, then tap where it should go. The coach speaks up when a move costs you.', wins: 1, long: 1, modes: Object.keys(LV),
    start(c) { if (c.arg?.review) return review(c, c.arg.review); if (c.arg?.past) return past(c); play(c); } });

  function play(c) {
    const k = c.kept() || {}, g = c.g; let me = k.me || 1, p, st = [], sans = [], seen = {}, busy = false, scores = {}, bd, turn = 0, say, log;
    const put = m => { sans.push(Chess.san(p, m)); const u = Chess.make(p, m); st.push(u); const q = Chess.key(p); seen[q] = (seen[q] || 0) + 1; return u; };
    const replay = l => { turn++; busy = false; p = Chess.load(Chess.START); st = []; sans = []; seen = { [Chess.key(p)]: 1 }; l.forEach(put); };
    replay(k.ms || []); const sync = () => c.keep({ me, ms: st.map(u => u.m) });
    const rec = res => keepGame({ me, mode: c.mode, res, ms: st.map(u => u.m) }), see = r => run(g, { review: r });
    function board() {
      c.el.innerHTML = ''; bd = chessBoard(c, p, me < 0, m => after(put(m)), () => !busy && p.t === me); say = c.msg(); log = el('div', 'moves'); c.el.append(log);
      c.tools({ Undo() { if (busy || !st.length) return; const n = p.t === me ? 2 : 1; if (st.length < n) return; replay(st.slice(0, -n).map(u => u.m)); sync(); board(); if (p.t !== me) bot(); },
        async Hint() { if (busy || p.t !== me) return; busy = true; say.textContent = 'Looking...'; const t = turn, r = await Engine.ask('think', Chess.fen(p), 5, 900, 0, seen); if (!c.alive || t !== turn) return; busy = false; if (r) { bd.hint(r.move); say.textContent = 'Try ' + Chess.san(p, r.move) + '.'; } },
        'Switch sides'() { me = -me; replay([]); scores = {}; sync(); board(); if (p.t !== me) bot(); },
        'End and review'() { if (st.length < 2) { say.textContent = 'Play a few moves first.'; return; } const r = rec('stopped'); c.keep(null); logPlay(g); see(r); },
        'Past games'() { run(g, { past: 1 }); } });
      bd.mark(st.length ? st[st.length - 1].m : null); bd.draw(); text();
    }
    const text = () => { say.textContent = p.t === me ? (Chess.inCheck(p) ? 'Check. Protect your king.' : 'Your move.') : 'Thinking...'; log.textContent = sans.map((s, i) => (i % 2 ? '' : i / 2 + 1 + '. ') + s).join(' '); log.scrollTop = 9e3; };
    function over() {
      const l = Chess.legal(p), rep = seen[Chess.key(p)] >= 3; if (l.length && p.h < 100 && !rep && !Chess.thin(p)) return false;
      busy = true; turn++; c.keep(null); const mate = !l.length && Chess.inCheck(p), win = mate && p.t !== me, r = rec(mate ? (win ? 'won' : 'lost') : 'draw'), u = st[st.length - 1], sq = Chess.name(Chess.to(u.m));
      const why = mate ? `${win ? 'Your' : 'The'} ${PNAME[Math.abs(p.b[Chess.to(u.m)])]} on ${sq} ${win ? 'delivered' : 'gave'} checkmate.` : !l.length ? 'Stalemate: no legal moves, but no check.' : rep ? 'The same position came up three times.' : p.h >= 100 ? 'Fifty moves with no capture or pawn move.' : 'Neither side has enough pieces to win.';
      say.textContent = mate ? `Checkmate. ${sans[sans.length - 1]}` : 'Draw.';
      if (mate) { c.after(500, () => { bd.arrow(u.m, win ? '#2f9440' : '#cf2a14'); }); c.after(1000, () => { bd.fall(p.k[p.t > 0 ? 0 : 1]); win ? ding() : [330, 262, 196].forEach((f, i) => setTimeout(() => beep(f, .3, 'triangle', .1), i * 220)); }); }
      // the result sits under the board, so the final position stays in view
      c.after(mate ? 2600 : 1400, () => c.end(win ? 1 : 0, why, mate ? (win ? 'You won' : 'You got checkmated') : 'Draw', { below: 1, first: ['Review game', () => see(r)] }));
      return true;
    }
    function after(u) { sync(); bd.moved(u); text(); if (!over() && p.t !== me) bot(); }
    async function bot() {
      busy = true; const t = turn, [d, ms, n] = LV[c.mode], mine = sans[sans.length - 1], was = scores[st.length - 1];
      const [r] = await Promise.all([Engine.ask('think', Chess.fen(p), d, ms, n, seen), c.wait(650)]); if (!c.alive || t !== turn || !r) return;
      const lost = was == null ? 0 : was + r.top, u = put(r.move); scores[st.length] = -r.top; busy = false; bd.moved(u, 420); sync(); text(); if (over()) return;
      const mate = r.top > Chess.MATE - 100;
      if (lost > 170 || mate && lost > 0) say.textContent = mate ? `Coach: ${mine} lets me force checkmate. Undo to try again.` : `Coach: ${mine} cost you about ${Math.max(2, Math.round(lost / 100))} points. Undo to try again.`;
    }
    board(); if (p.t !== me && !over()) bot();
  }

  function past(c) {
    $('#modes').innerHTML = ''; const l = Object.entries(S.games).sort((a, b) => b[0] - a[0]), ul = el('ul', 'jarlist'); $('#how').textContent = 'Your last 12 games are kept here.'; c.el.append(el('h2', '', 'Past games'), ul);
    if (!l.length) ul.append(el('li', '', 'Finish a game and it shows up here, ready to review.'));
    l.forEach(([t, r]) => { const li = el('li'), s = el('span', '', `<small>${new Date(+t).toLocaleDateString(undefined, { month: 'long', day: 'numeric' })}, ${Math.ceil(r.ms.length / 2)} moves</small>`), b = el('button', '', 'Review'); s.append(({ won: 'Won', lost: 'Lost', draw: 'Draw', stopped: 'Stopped' }[r.res] || '') + ' against ' + r.mode + (r.acc ? `, ${r.acc}% accuracy` : '')); b.onclick = () => run(c.g, { review: r }); li.append(s, b); ul.append(li); });
    c.tools({ 'Back to chess': () => run(c.g) });
  }

  async function review(c, rec) {
    $('#modes').innerHTML = ''; $('#gname').textContent = 'Game review'; $('#how').textContent = '';
    const p = Chess.load(Chess.START), fens = [Chess.fen(p)], sans = [], us = []; for (const m of rec.ms) { sans.push(Chess.san(p, m)); us.push(Chess.make(p, m)); fens.push(Chess.fen(p)); }
    const box = c.panel(); box.innerHTML = '<div class="q">Reviewing your game</div><div class="load"><i></i></div><p>Checking every move for better ones...</p>'; let done = 0; Engine.clear();
    const raw = await Promise.all(rec.ms.map((m, i) => Engine.ask('analyse', fens[i], m, 420).then(r => { if (c.alive) $('.load i', box).style.width = ++done / rec.ms.length * 100 + '%'; return r; }))); if (!c.alive) return;
    const { out: an, opening } = judge(raw, sans, rec.ms), mineAt = i => (i % 2 ? -1 : 1) === rec.me, acc = side => { const l = an.filter((_, i) => mineAt(i) === side); return l.length ? Math.round(l.reduce((a, b) => a + b.acc, 0) / l.length) : 0; };
    const ya = acc(true), ta = acc(false); rec.acc = ya; for (const t in S.games) if (S.games[t].ms.join() === rec.ms.join()) S.games[t].acc = ya; save();
    /* win chance for me after each move */
    const mateEnd = sans[sans.length - 1].endsWith('#'), W = [50, ...an.map((a, i) => { const w = i === an.length - 1 && mateEnd ? 100 : winPct(a.ms); return mineAt(i) ? w : 100 - w; })];
    const bad = i => mineAt(i) && ['inaccuracy', 'mistake', 'miss', 'blunder'].includes(an[i].k);

    function summary() {
      c.el.innerHTML = ''; const d = el('div', 'panel rev'), n = (k, s) => an.filter((a, i) => a.k === k && mineAt(i) === s).length, worst = an.map((a, i) => [a.loss, i]).filter(x => bad(x[1])).sort((a, b) => b[0] - a[0])[0];
      d.innerHTML = `<div class="accs"><div><b class="n">${ya}</b>Your accuracy</div><div><b class="n">${ta}</b>${rec.mode} computer</div></div>${opening ? `<p>Opening: ${opening}</p>` : ''}<table><thead><tr><th></th><th>You</th><th></th><th>Them</th></tr></thead><tbody>${Object.entries(KINDS).filter(([k]) => n(k, true) + n(k, false)).map(([k, [l, b, col]]) => `<tr><td>${l}</td><td>${n(k, true)}</td><td><i class="bdg" style="background:${col}">${b}</i></td><td>${n(k, false)}</td></tr>`).join('')}</tbody></table>${worst ? `<p>Your biggest turning point was move ${(worst[1] >> 1) + 1}, ${sans[worst[1]]}.</p>` : '<p>No real mistakes. That’s a clean game.</p>'}`;
      c.el.append(d); [...d.querySelectorAll('.accs .n')].forEach(x => countUp(x, +x.textContent)); [...d.querySelectorAll('tr')].forEach((x, i) => anim(x, [{ opacity: 0, transform: 'translateX(-16px)' }, { opacity: 1, transform: 'none' }], 260, 'ease-out', { delay: i * 55, fill: 'backwards' }));
      const T = c.tools({ 'Go through the moves': () => walk(0), ...(worst ? { 'Jump to my mistakes': () => walk(an.findIndex((_, i) => bad(i)) + 1) } : {}), 'New game': () => run(c.g) }); T['Go through the moves'].className = 'big';
    }
    function words(i) {
      const a = an[i], who = mineAt(i), S_ = sans[i], P = Chess.load(fens[i]), best = Chess.san(P, a.best), nx = an[i + 1], You = who ? 'You' : 'The computer', opp = who ? 'the computer' : 'you', their = who ? 'your' : 'the computer’s';
      if (S_.endsWith('#')) return 'Checkmate.'; const q = Chess.load(fens[i + 1]);
      if (a.k === 'brilliant') return `A sacrifice that works: ${opp} can take the ${PNAME[Math.abs(q.b[a.lost])] || 'piece'}, but it doesn’t help.`;
      if (a.k === 'great') return 'The one move that keeps the position on track. Everything else was clearly worse.';
      if (a.k === 'book') return 'A well-known opening move.'; if (a.k === 'forced') return 'The only legal move.'; if (a.k === 'best') return 'The strongest move here.';
      if (a.k === 'excellent') return `Almost as strong as ${best}.`; if (a.k === 'good') return `Solid. ${best} was a little better.`;
      const m1 = a.bs > 0 && mateIn(a.bs), m2 = a.ms < 0 && mateIn(a.ms); if (m2 && !(a.bs < 0 && mateIn(a.bs))) return `This allows checkmate in ${m2}. ${best} was the move.`; if (m1) return `${You} had checkmate in ${m1}, starting with ${best}.`;
      if (nx) { const v = Math.abs(q.b[Chess.to(nx.best)]), [g, s] = Chess.loose(q); if (v > 1 && g >= 200 && s === Chess.to(nx.best)) return `Now ${opp} can win ${their} ${PNAME[v]} with ${Chess.san(q, nx.best)}. ${best} was better.`; }
      const v = Math.abs(P.b[Chess.to(a.best)]); if (v > 1 && Chess.loose(P)[1] === Chess.to(a.best)) return `${You} could have won a ${PNAME[v]} with ${best}.`;
      return `${best} was stronger. This gave away about ${Math.round(a.loss)}% of ${their} winning chances.`;
    }
    function walk(at) {
      c.el.innerHTML = ''; const bar = el('div', 'evb', '<i></i><b></b>'), P = Chess.load(fens[at]); c.el.append(bar); let i = at, trying = false, bd;
      bd = chessBoard(c, P, rec.me < 0, tryMove, () => trying); const note = el('div', 'note'); note.setAttribute('role', 'status'); const graph = el('div', 'graph'), list = el('div', 'mlist'); c.el.append(note);
      const T = c.tools({ Back: () => go(i - 1), Next: () => go(i + 1), 'Next mistake'() { const n = an.findIndex((_, k) => k >= i && bad(k)); go((n < 0 ? an.findIndex((_, k) => bad(k)) : n) + 1); }, 'Try it again': retry, Summary: summary }); T.Next.className = 'on2'; c.el.append(graph, list);
      T['Next mistake'].hidden = !an.some((_, k) => bad(k));
      list.innerHTML = sans.map((s, k) => `${k % 2 ? '' : `<span>${k / 2 + 1}.</span>`}<button data-i="${k + 1}"><i class="bdg" style="background:${KINDS[an[k].k][2]}">${KINDS[an[k].k][1]}</i>${s}</button>`).join(''); list.onclick = e => { const b = e.target.closest('button'); if (b) go(+b.dataset.i); };
      const n = W.length - 1, X = k => k / Math.max(1, n) * 300, Y = w => 60 - w * .6; graph.innerHTML = `<svg viewBox="0 0 300 60" preserveAspectRatio="none" role="img" aria-label="Your winning chances through the game"><rect width="300" height="60" fill="#141a3a"/><path d="M0 60${W.map((w, k) => `L${X(k)} ${Y(w)}`).join('')}L300 60z" fill="#fff8ec"/><path d="M0 30h300" stroke="#7a84a8" stroke-width=".7"/><path class="cur" stroke="#ff4a28" stroke-width="2"/></svg>${an.map((a, k) => ['brilliant', 'great', 'mistake', 'miss', 'blunder'].includes(a.k) ? `<i style="left:${X(k + 1) / 3}%;top:${100 - W[k + 1]}%;background:${KINDS[a.k][2]}"></i>` : '').join('')}`; graph.onclick = e => { const r = graph.getBoundingClientRect(); go(Math.round((e.clientX - r.left) / r.width * n)); };
      const load = f => Object.assign(P, Chess.load(f));
      function show(slide) {
        trying = false; load(fens[i]); if (slide) bd.moved(us[i - 1]); else { bd.mark(i ? rec.ms[i - 1] : null); bd.draw(); }
        const w = W[i]; bar.firstChild.style.width = w + '%'; bar.lastChild.textContent = Math.round(w) + '% you'; $('.cur', graph).setAttribute('d', `M${X(i)} 0V60`); [...list.querySelectorAll('button')].forEach(b => { const on = +b.dataset.i === i; b.className = on ? 'on1' : ''; if (on) list.scrollTop = b.offsetTop - list.offsetTop - 40; }); T.Back.disabled = !i; T.Next.disabled = i === n; T['Try it again'].hidden = !i || !bad(i - 1);
        if (!i) { note.style.setProperty('--k', '#7a84a8'); note.innerHTML = `<b>Start of the game</b>Press Next, or use the arrow keys.`; return; }
        const a = an[i - 1], [l, , col] = KINDS[a.k]; note.style.setProperty('--k', col); note.innerHTML = `<b>${sans[i - 1]}: ${l}</b>${words(i - 1)}`; bd.badge(Chess.to(rec.ms[i - 1]), a.k); if (a.best !== rec.ms[i - 1] && a.loss >= 2 && a.k !== 'book') bd.arrow(a.best);
        if (['brilliant', 'great'].includes(a.k)) ding(); else if (a.k === 'blunder') buzz();
        if (i === n && mateEnd) bd.fall(P.k[P.t > 0 ? 0 : 1]);
      }
      const go = k => { k = clamp(k, 0, n); const s = k === i + 1; if (k === i && !trying) return; i = k; show(s); if (bar.getBoundingClientRect().top < 0) c.el.scrollIntoView({ behavior: calmMotion ? 'auto' : 'smooth' }); };
      function retry() { load(fens[i - 1]); bd.mark(i > 1 ? rec.ms[i - 2] : null); bd.draw(); trying = true; T['Try it again'].hidden = true; note.style.setProperty('--k', '#3f74dd'); note.innerHTML = '<b>Your turn again</b>Find a better move than ' + sans[i - 1] + '.'; }
      async function tryMove(m) {
        trying = false; const k = i, s = Chess.san(P, m); bd.moved(Chess.make(P, m)); note.innerHTML = `<b>${s}</b>Checking...`; const a = await Engine.ask('analyse', fens[k - 1], m, 600); if (!c.alive || k !== i || !note.isConnected) return;
        const loss = winPct(a.bs) - winPct(a.ms), ok = loss < 5; bd.badge(Chess.to(m), ok ? (loss < .5 ? 'best' : 'excellent') : 'mistake'); ok ? ding() : buzz(); note.style.setProperty('--k', KINDS[ok ? 'best' : 'mistake'][2]);
        if (ok) { note.innerHTML = `<b>${s}: yes</b>That fixes it.`; T['Try it again'].hidden = true; } else { note.innerHTML = `<b>${s}: not quite</b>There’s still something better.`; T['Try it again'].hidden = false; }
      }
      c.on(document, 'keydown', e => { if (!note.isConnected) return; if (e.key === 'ArrowRight') { e.preventDefault(); go(i + 1); } if (e.key === 'ArrowLeft') { e.preventDefault(); go(i - 1); } }); show();
    }
    summary();
  }

  game({ id: 'puzzles', name: 'Mate puzzles', cat: 'think', tag: 'Find the winning move', how: 'You can force checkmate. Find the move that does it.', modes: ['Mate in 1', 'Mate in 2'], fmt: v => v + ' of 5',
    start(c) {
      const deck = shuffle(PUZZLES[c.mode.slice(-1)]).slice(0, 5); let i = 0, ok = 0;
      const next = () => {
        if (i === deck.length) return c.end(ok, ok === 5 ? 'Clean sweep, all first try.' : 'Puzzles count when you solve them first try.', 'Set finished');
        const p = Chess.load(deck[i]), me = p.t; let n = +c.mode.slice(-1), clean = true, lock = false; c.el.innerHTML = ''; c.hud({ Puzzle: i + 1 + '/5', Solved: ok });
        const bd = chessBoard(c, p, me < 0, m => {
          if (!Chess.forces(p, m, n)) { clean = false; buzz(); shake(bd.b); bd.draw(); say.textContent = Chess.san(p, m) + ' lets the king escape. Look again.'; return; }
          bd.moved(Chess.make(p, m)); const l = Chess.legal(p);
          if (!l.length) { lock = true; if (clean) ok++; i++; say.textContent = 'Checkmate.'; c.after(350, () => { ding(); bd.badge(Chess.to(m), clean ? 'great' : 'good'); bd.fall(p.k[p.t > 0 ? 0 : 1]); }); return c.after(2300, next); }
          n--; lock = true; c.after(650, () => { bd.moved(Chess.make(p, pick(l)), 380); lock = false; say.textContent = 'Now finish it.'; });
        }, () => !lock);
        const say = c.msg((me > 0 ? 'White' : 'Black') + ' to move. ' + c.mode + '.');
        c.tools({ 'Show me'() { if (lock) return; clean = false; bd.hint(Chess.legal(p).find(m => Chess.forces(p, m, n))); } }); bd.draw(); anim(bd.b, [{ opacity: 0, transform: 'translateX(30px)' }, { opacity: 1, transform: 'none' }], 260);
      }; next();
    } });
}
