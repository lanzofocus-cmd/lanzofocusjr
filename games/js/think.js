/* ---------- Chess ---------- */
{
  const order = flip => flip ? range(64).reverse() : range(64), sqOf = i => (i >> 3) * 16 + (i & 7);
  /* Shared board: tap a piece, tap where it goes. */
  function chessBoard(c, p, flip, onMove, canMove) {
    const ids = order(flip).map(sqOf); let sel = -1, last = [], hint = [];
    const names = ['', 'pawn', 'knight', 'bishop', 'rook', 'queen', 'king'];
    const { b, cells } = c.grid('chess', 64, i => {
      if (!canMove()) return; const s = ids[i], ms = Chess.legal(p).filter(m => Chess.from(m) === sel && Chess.to(m) === s);
      if (ms.length > 1) return promo(ms);
      if (ms.length) { sel = -1; return onMove(ms[0]); }
      sel = p.b[s] * p.t > 0 && s !== sel ? s : -1; draw();
    });
    const pr = el('div', 'tools promo');
    function promo(ms) { pr.innerHTML = ''; ms.forEach(m => { const q = el('button', '', pieceSvg(Chess.promo(m), p.t > 0)); q.setAttribute('aria-label', 'Promote to ' + names[Chess.promo(m)]); q.onclick = c.guard(() => { pr.innerHTML = ''; sel = -1; onMove(m); }); pr.append(q); }); }
    b.after(pr);
    function draw() {
      const go = sel < 0 ? [] : Chess.legal(p).filter(m => Chess.from(m) === sel).map(Chess.to), k = Chess.inCheck(p) ? p.k[p.t > 0 ? 0 : 1] : -1;
      if (sel < 0) pr.innerHTML = '';
      cells.forEach((x, i) => { const s = ids[i], v = p.b[s];
        x.className = [((s >> 4) + s) & 1 ? 'dk' : '', last.includes(s) && 'last', s === sel && 'sel', s === k && 'chk', hint.includes(s) && 'hint', go.includes(s) && 'dot' + (v ? ' cap' : '')].filter(Boolean).join(' ');
        x.innerHTML = v ? pieceSvg(Math.abs(v), v > 0) : ''; x.setAttribute('aria-label', Chess.name(s) + (v ? (v > 0 ? ' white ' : ' black ') + names[Math.abs(v)] : ' empty')); });
    }
    return { draw, mark(m) { last = m == null ? [] : [Chess.from(m), Chess.to(m)]; hint = []; sel = -1; }, hint(m) { hint = m == null ? [] : [Chess.from(m), Chess.to(m)]; sel = -1; draw(); } };
  }
  const LV = { Beginner: [2, 300, 260], Easy: [2, 400, 90], Medium: [3, 900, 25], Hard: [9, 1600, 0] };
  game({ id: 'chess', name: 'Chess', cat: 'think', tag: 'Four levels and a coach', how: 'Tap a piece, then tap where it should go. The coach speaks up when a move costs you.', wins: 1, long: 1, modes: Object.keys(LV),
    start(c) {
      const k = c.kept() || {}; let me = k.me || 1, ms = k.ms || [], p, st = [], sans = [], seen = {}, busy = false, scores = {}, bd;
      const play = m => { sans.push(Chess.san(p, m)); st.push(Chess.make(p, m)); const q = Chess.key(p); seen[q] = (seen[q] || 0) + 1; };
      const replay = l => { p = Chess.load(Chess.START); st = []; sans = []; seen = { [Chess.key(p)]: 1 }; l.forEach(play); };
      replay(ms);
      const board = () => { c.el.innerHTML = ''; bd = chessBoard(c, p, me < 0, m => { play(m); after(); }, () => !busy && p.t === me); say = c.msg(); log = el('div', 'moves'); c.el.append(log);
        T = c.tools({ Undo() { if (busy || !st.length) return; const n = p.t === me ? 2 : 1; if (st.length < n) return; replay(st.slice(0, -n).map(u => u.m)); sync(); board(); if (p.t !== me) bot(); },
          Hint() { if (busy || p.t !== me) return; busy = true; say.textContent = 'Looking...'; c.after(30, () => { const r = Chess.think(p, 4, 900, 0, seen); busy = false; if (r) { bd.hint(r.move); say.textContent = 'Try ' + Chess.san(p, r.move) + '.'; } }); },
          'Switch sides'() { if (busy) return; me = -me; replay([]); scores = {}; sync(); board(); if (p.t !== me) bot(); } });
        bd.mark(st.length ? st[st.length - 1].m : null); bd.draw(); text(); };
      let say, log, T;
      const text = () => { say.textContent = p.t === me ? (Chess.inCheck(p) ? 'Check. Protect your king.' : 'Your move.') : 'Thinking...'; log.textContent = sans.map((s, i) => (i % 2 ? '' : i / 2 + 1 + '. ') + s).join(' '); log.scrollTop = 9e3; };
      const sync = () => c.keep({ me, ms: st.map(u => u.m) });
      function over() {
        const l = Chess.legal(p), rep = seen[Chess.key(p)] >= 3;
        if (l.length && p.h < 100 && !rep && !Chess.thin(p)) return false;
        c.keep(null); const mate = !l.length && Chess.inCheck(p), win = mate && p.t !== me;
        if (!win) buzz(); c.end(win ? 1 : 0, mate ? (win ? `Checkmate in ${Math.ceil(st.length / 2)} moves.` : 'You got checkmated. Undo and hints are there to learn from.') : !l.length ? 'Stalemate: no legal moves.' : rep ? 'Same position three times.' : 'Neither side can win from here.', mate ? (win ? 'You won' : 'Checkmate') : 'Draw');
        return true;
      }
      function after() { tap(); sync(); bd.mark(st[st.length - 1].m); bd.draw(); text(); if (!over() && p.t !== me) bot(); }
      function bot() {
        busy = true; c.after(180, () => {
          const [d, t, n] = LV[c.mode], r = Chess.think(p, d, t, n, seen); if (!r) return; const was = scores[st.length - 1], lost = was == null ? 0 : was + r.top; // centipawns: my outlook before the move, plus theirs after it
          const mine = sans[sans.length - 1]; play(r.move); scores[st.length] = -r.top; busy = false; after();
          if (c.done) return; const mate = r.top > Chess.MATE - 100;
          if (lost > 170 || mate && lost > 0) say.textContent = mate ? `Coach: ${mine} lets me force checkmate. Undo to try again.` : `Coach: ${mine} cost you about ${Math.max(2, Math.round(lost / 100))} points. Undo to try again.`;
        });
      }
      board(); if (p.t !== me) bot();
    } });

  game({ id: 'puzzles', name: 'Mate puzzles', cat: 'think', tag: 'Find the winning move', how: 'You can force checkmate. Find the move that does it.', modes: ['Mate in 1', 'Mate in 2'], fmt: v => v + ' of 5',
    start(c) {
      const deck = shuffle(PUZZLES[c.mode.slice(-1)]).slice(0, 5); let i = 0, ok = 0;
      const next = () => {
        if (i === deck.length) return c.end(ok, ok === 5 ? 'Clean sweep, all first try.' : 'Puzzles count when you solve them first try.', 'Set finished');
        const p = Chess.load(deck[i]), me = p.t; let n = +c.mode.slice(-1), clean = true, lock = false; c.el.innerHTML = ''; c.hud({ Puzzle: i + 1 + '/5', Solved: ok });
        const bd = chessBoard(c, p, me < 0, m => {
          if (!Chess.forces(p, m, n)) { clean = false; buzz(); bd.draw(); say.textContent = Chess.san(p, m) + ' lets the king escape. Look again.'; return; }
          Chess.make(p, m); bd.mark(m); bd.draw(); tap(); const l = Chess.legal(p);
          if (!l.length) { lock = true; ding(); if (clean) ok++; i++; say.textContent = 'Checkmate.'; return c.after(1100, next); }
          n--; lock = true; c.after(500, () => { const r = pick(l); Chess.make(p, r); bd.mark(r); bd.draw(); lock = false; say.textContent = 'Now finish it.'; });
        }, () => !lock);
        const say = c.msg((me > 0 ? 'White' : 'Black') + ' to move. ' + c.mode + '.');
        c.tools({ 'Show me'() { if (lock) return; clean = false; bd.hint(Chess.legal(p).find(m => Chess.forces(p, m, n))); } }); bd.draw();
      }; next();
    } });
}

/* ---------- Four in a row ---------- */
{
  const LINES = []; for (let y = 0; y < 6; y++) for (let x = 0; x < 7; x++) for (const [a, b] of [[1, 0], [0, 1], [1, 1], [1, -1]]) { const X = x + 3 * a, Y = y + 3 * b; if (X < 7 && Y >= 0 && Y < 6) LINES.push(range(4).map(i => (y + i * b) * 7 + x + i * a)); }
  const won = (b, s) => LINES.find(l => l.every(i => b[i] === s)), drop = (b, x) => { for (let y = 5; y >= 0; y--) if (!b[y * 7 + x]) return y * 7 + x; return -1; };
  const score = b => { let s = 0; for (const l of LINES) { let a = 0, o = 0; for (const i of l) b[i] === 2 ? a++ : b[i] === 1 && o++; if (a && !o) s += [0, 1, 6, 30][a]; if (o && !a) s -= [0, 1, 6, 34][o]; } return s; };
  function ab(b, d, al, be, me) {
    if (won(b, 3 - me)) return -1e4 - d; if (!d) return me === 2 ? score(b) : -score(b); let any = false;
    for (const x of [3, 2, 4, 1, 5, 0, 6]) { const i = drop(b, x); if (i < 0) continue; any = true; b[i] = me; const v = -ab(b, d - 1, -be, -al, 3 - me); b[i] = 0; if (v > al) al = v; if (al >= be) break; }
    return any ? al : 0;
  }
  game({ id: 'four', name: 'Four in a row', cat: 'think', tag: 'Beat the computer', how: 'Tap a column to drop a red disc. First to line up four wins.', wins: 1, modes: ['Easy', 'Medium', 'Hard'],
    start(c) {
      const b = Array(42).fill(0); let busy = false; const { cells } = c.grid('c4', 42, i => mine(i % 7)), say = c.msg('Your turn.');
      const draw = w => cells.forEach((x, i) => { x.style.setProperty('--p', ['#17309f', '#ff6a4d', '#ffc93c'][b[i]]); x.className = w?.includes(i) ? 'win' : ''; x.setAttribute('aria-label', `Column ${i % 7 + 1}, ${['empty', 'red', 'yellow'][b[i]]}`); });
      const done = () => { for (const s of [1, 2]) { const w = won(b, s); if (w) { draw(w); busy = true; c.after(900, () => c.end(s === 1 ? 1 : 0, s === 1 ? 'Four in a row.' : 'The computer got four in a row.', s === 1 ? 'You won' : 'You lost')); return 1; } } if (b.every(Boolean)) { c.end(0, 'The board is full.', 'Draw'); return 1; } };
      function mine(x) { if (busy) return; const i = drop(b, x); if (i < 0) return; b[i] = 1; tap(); draw(); if (done()) return; busy = true; say.textContent = 'Thinking...';
        c.after(350, () => { const d = { Easy: 1, Medium: 3, Hard: 6 }[c.mode]; let bs = -1e9, m = -1;
          for (const x of [3, 2, 4, 1, 5, 0, 6]) { const j = drop(b, x); if (j < 0) continue; b[j] = 2; const v = -ab(b, d, -1e9, 1e9, 1) + Math.random() * (d === 1 ? 14 : 1); b[j] = 0; if (v > bs) { bs = v; m = j; } }
          b[m] = 2; beep(300, .06); busy = false; say.textContent = 'Your turn.'; draw(); done(); }); }
      draw();
    } });
}

/* ---------- Sudoku ---------- */
{
  const PEER = range(81).map(i => range(81).filter(j => j !== i && (j % 9 === i % 9 || (j / 9 | 0) === (i / 9 | 0) || (j % 9 / 3 | 0) === (i % 9 / 3 | 0) && (j / 27 | 0) === (i / 27 | 0))));
  function solve(g, lim, rand) { // counts solutions up to lim, leaves the last one in g when lim is 1
    let bi = -1, bo; for (let i = 0; i < 81; i++) if (!g[i]) { const o = [1, 2, 3, 4, 5, 6, 7, 8, 9].filter(v => !PEER[i].some(j => g[j] === v)); if (!bo || o.length < bo.length) { bi = i; bo = o; if (o.length < 2) break; } }
    if (bi < 0) return 1; let n = 0; for (const v of rand ? shuffle(bo) : bo) { g[bi] = v; n += solve(g, lim - n, rand); if (n >= lim) { if (lim > 1 || !rand) g[bi] = 0; return n; } g[bi] = 0; } return n;
  }
  function make(n) { const sol = Array(81).fill(0); solve(sol, 1, true); const q = [...sol]; let left = 81; for (const i of shuffle(range(81))) { if (left <= n) break; const v = q[i]; q[i] = 0; if (solve([...q], 2) > 1) q[i] = v; else left--; } return { q, sol }; }
  game({ id: 'sudoku', name: 'Sudoku', cat: 'think', tag: 'A new grid every time', how: 'Every row, column and 3 by 3 box needs 1 to 9. Tap a square, then a number.', low: 1, long: 1, fmt: mmss, modes: ['Easy', 'Medium', 'Hard'],
    start(c) {
      let s = c.kept(); if (!s || s.mode !== c.mode) { const m = make({ Easy: 42, Medium: 33, Hard: 27 }[c.mode]); s = { ...m, mode: c.mode, v: [...m.q], n: {}, t: 0, bad: 0 }; }
      let cur = s.q.findIndex(v => !v), notes = false, hist = [];
      const { cells } = c.grid('sud', 81, i => { cur = i; draw(); }), pad = el('div', 'pad'); c.el.append(pad);
      const nums = range(9).map(i => { const b = el('button', '', i + 1); b.onclick = c.guard(() => put(i + 1)); pad.append(b); return b; });
      const T = c.tools({ Notes() { notes = !notes; draw(); }, Erase: () => put(0), Undo() { const h = hist.pop(); if (h) { s.v[h[0]] = h[1]; s.n[h[0]] = h[2]; cur = h[0]; draw(); } }, Hint() { if (s.q[cur] || s.v[cur] === s.sol[cur]) cur = s.v.findIndex((v, i) => v !== s.sol[i]); s.t += 30; notes = false; put(s.sol[cur]); } });
      function put(v) { if (s.q[cur]) return; hist.push([cur, s.v[cur], [...(s.n[cur] || [])]]);
        if (notes && v) { const n = s.n[cur] || []; s.n[cur] = n.includes(v) ? n.filter(x => x !== v) : [...n, v]; s.v[cur] = 0; }
        else { s.v[cur] = v; if (v && v !== s.sol[cur]) { s.bad++; buzz(); } else if (v) { tap(); PEER[cur].forEach(j => { if (s.n[j]) s.n[j] = s.n[j].filter(x => x !== v); }); } }
        draw(); c.keep(s); if (s.v.every((v, i) => v === s.sol[i])) { c.keep(null); c.end(s.t, s.bad ? s.bad + ' wrong tries along the way.' : 'No mistakes.', 'Solved'); } }
      function draw() { const cv = s.v[cur]; cells.forEach((x, i) => { const v = s.v[i];
          x.className = [s.q[i] && 'fix', PEER[cur].includes(i) && 'rel', cv && v === cv && 'same', i === cur && 'cur', v && v !== s.sol[i] && 'err', i % 9 % 3 === 2 && i % 9 < 8 && 'r', (i / 9 | 0) % 3 === 2 && i < 72 && 'd'].filter(Boolean).join(' ');
          x.innerHTML = v || ((s.n[i] || []).length ? '<small>' + range(9).map(k => `<span>${s.n[i].includes(k + 1) ? k + 1 : '&nbsp;'}</span>`).join('') + '</small>' : ''); x.setAttribute('aria-label', `Row ${(i / 9 | 0) + 1} column ${i % 9 + 1} ${v || 'empty'}`); });
        nums.forEach((b, i) => b.disabled = s.v.filter((v, j) => v === i + 1 && v === s.sol[j]).length === 9); T.Notes.className = notes ? 'on1' : ''; T.Notes.setAttribute('aria-pressed', notes); hud(); }
      const hud = () => c.hud({ Time: mmss(s.t), Mistakes: s.bad });
      c.every(1000, () => { if (document.hidden) return; s.t++; hud(); if (s.t % 5 === 0) c.keep(s); });
      c.on(document, 'keydown', e => { if (e.key > '0' && e.key <= '9') put(+e.key); if (e.key === 'Backspace' || e.key === 'Delete') put(0); const d = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -9, ArrowDown: 9 }[e.key]; if (d) { e.preventDefault(); cur = (cur + d + 81) % 81; draw(); } });
      draw();
    } });
}

/* ---------- 2048 ---------- */
game({ id: 'merge', name: '2048', cat: 'think', tag: 'Slide and double', how: 'Swipe or use the arrow keys. Equal tiles join up. Keep your biggest tile in a corner.',
  start(c) {
    const k = c.kept(); let b = k?.b || Array(16).fill(0), sc = k?.s || 0, prev = null, won = b.some(v => v >= 2048);
    const g = el('div', 'board t48'), cells = range(16).map(() => { const d = el('div'); g.append(d); return d; }); c.el.append(g);
    const add = () => { const i = pick(range(16).filter(i => !b[i])); b[i] = Math.random() < .9 ? 2 : 4; return i; }; if (!k) { add(); add(); }
    const COL = { 2: '#fff8ec', 4: '#ffeaba', 8: '#ffc93c', 16: '#ffa640', 32: '#ff8a5c', 64: '#ff6a4d', 128: '#ff9ecb', 256: '#f57fb4', 512: '#7fd6ff', 1024: '#58b9f0', 2048: '#8fe3b0' };
    const lines = { L: i => j => i * 4 + j, R: i => j => i * 4 + 3 - j, U: i => j => j * 4 + i, D: i => j => (3 - j) * 4 + i };
    const slid = d => { const n = Array(16).fill(0); let g = 0; for (let i = 0; i < 4; i++) { const at = lines[d](i), l = range(4).map(j => b[at(j)]).filter(Boolean), o = []; while (l.length) { const v = l.shift(); if (l[0] === v) { l.shift(); o.push(v * 2); g += v * 2; } else o.push(v); } o.forEach((v, j) => n[at(j)] = v); } return { n, g, ok: n.some((v, i) => v !== b[i]) }; };
    const draw = nw => { cells.forEach((x, i) => { const v = b[i]; x.textContent = v || ''; x.className = i === nw ? 'new' : ''; x.style.background = v ? COL[v] || '#8fe3b0' : ''; x.style.color = '#141a3a'; x.style.fontSize = v > 999 ? 'clamp(18px,6vw,30px)' : ''; }); c.hud({ Score: sc, 'Top tile': Math.max(...b) }); c.keep({ b, s: sc }); };
    const go = d => { const r = slid(d); if (!r.ok) return; prev = [b, sc]; b = r.n; sc += r.g; r.g ? beep(300 + Math.min(600, r.g * 2), .07) : tap(); draw(add());
      if (!won && b.includes(2048)) { won = true; ding(); say.textContent = 'You made 2048. Keep going.'; }
      if (!Object.keys(lines).some(d => slid(d).ok)) { c.keep(null); c.after(500, () => c.end(sc, 'Top tile ' + Math.max(...b) + '.', 'No moves left')); } };
    const say = c.msg(); c.tools({ Undo() { if (prev) { [b, sc] = prev; prev = null; draw(); } } }); c.arrows(go); c.swipe(g, go); draw();
  } });

/* ---------- Minefield ---------- */
game({ id: 'mines', name: 'Minefield', cat: 'think', tag: 'Find every mine', how: 'Numbers count the mines touching that square. Hold, right-click or use Flag to mark one.', low: 1, fmt: mmss, modes: ['Easy', 'Medium', 'Hard'],
  start(c) {
    const [n, mines] = { Easy: [8, 9], Medium: [10, 17], Hard: [12, 30] }[c.mode], N = n * n, near = range(N).map(i => range(N).filter(j => j !== i && Math.abs(i % n - j % n) < 2 && Math.abs((i / n | 0) - (j / n | 0)) < 2));
    let m = null, op = new Set(), fl = new Set(), flag = false, t = 0, held = 0, dead = false;
    const { b, cells } = c.grid('mine', N, i => { if (held) { held = 0; return; } flag ? mark(i) : open(i); }); b.style.gridTemplate = `repeat(${n},1fr)/repeat(${n},1fr)`;
    const T = c.tools({ 'Flag mode: off'() { flag = !flag; const q = T['Flag mode: off']; q.textContent = 'Flag mode: ' + (flag ? 'on' : 'off'); q.className = flag ? 'on1' : ''; } });
    const cnt = i => near[i].filter(j => m?.has(j)).length, COL = ['', '#2347e0', '#0b7a43', '#c62405', '#5b2bb0', '#8a3b00', '#00708a', '#141a3a', '#141a3a'];
    const mark = i => { if (op.has(i) || dead) return; fl.has(i) ? fl.delete(i) : fl.add(i); tap(); draw(); };
    function open(i) { if (dead || fl.has(i)) return;
      if (!m) { const safe = [i, ...near[i]]; m = new Set(shuffle(range(N).filter(j => !safe.includes(j))).slice(0, mines)); c.every(1000, () => { if (!dead && !document.hidden) { t++; hud(); } }); }
      if (op.has(i)) { if (near[i].filter(j => fl.has(j)).length !== cnt(i)) return; near[i].filter(j => !op.has(j) && !fl.has(j)).forEach(j => dead || reveal(j)); } else reveal(i);
      draw(); if (dead) { buzz(); return c.after(1200, () => c.end(null, 'You hit a mine.', 'Boom')); } tap();
      if (op.size === N - mines) { dead = true; c.after(500, () => c.end(t, 'Every mine found.', 'Cleared')); } }
    function reveal(i) { if (m.has(i)) { dead = true; return; } const q = [i]; while (q.length) { const x = q.pop(); if (op.has(x)) continue; op.add(x); fl.delete(x); if (!cnt(x)) q.push(...near[x].filter(j => !op.has(j))); } }
    const F = '<svg viewBox="0 0 20 20"><path d="M6 2v16" stroke="#141a3a" stroke-width="2.5"/><path d="M7 2l10 5-10 5z" fill="#ff4a28"/></svg>', M = '<svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="6" fill="#141a3a"/><path d="M10 1v18M1 10h18M4 4l12 12M16 4L4 16" stroke="#141a3a" stroke-width="2"/></svg>';
    const draw = () => { cells.forEach((x, i) => { const o = op.has(i), k = o ? cnt(i) : 0; x.className = o ? 'open' : dead && m?.has(i) && t >= 0 && op.size < N - mines ? 'bad' : ''; x.innerHTML = o ? k || '' : x.className ? M : fl.has(i) ? F : ''; x.style.color = COL[k]; x.setAttribute('aria-label', `Row ${(i / n | 0) + 1} column ${i % n + 1} ${o ? k : fl.has(i) ? 'flag' : 'hidden'}`); }); hud(); };
    const hud = () => c.hud({ Mines: mines - fl.size, Time: mmss(t) });
    let lp; cells.forEach((x, i) => { c.on(x, 'contextmenu', e => { e.preventDefault(); if (!held) mark(i); }); c.on(x, 'pointerdown', e => { held = 0; if (e.pointerType === 'mouse') return; lp = c.after(380, () => { held = 1; mark(i); }); }); for (const v of ['pointerup', 'pointerleave', 'pointercancel']) c.on(x, v, () => clearTimeout(lp)); });
    draw();
  } });

/* ---------- Lights out ---------- */
game({ id: 'lights', name: 'Lights out', cat: 'think', tag: 'Switch every lamp off', how: 'A tap flips that lamp and the ones beside it. Turn them all off.', low: 1, unit: 'extra moves', modes: ['Easy', 'Medium', 'Hard'],
  start(c) {
    const n = { Easy: 4, Medium: 6, Hard: 9 }[c.mode]; let on = Array(25).fill(false), mv = 0;
    const flip = i => { for (const j of [i, i > 4 && i - 5, i < 20 && i + 5, i % 5 > 0 && i - 1, i % 5 < 4 && i + 1]) if (j !== false) on[j] = !on[j]; };
    do { on.fill(false); shuffle(range(25)).slice(0, n).forEach(flip); } while (!on.some(Boolean)); const first = [...on];
    const draw = () => { cells.forEach((x, i) => { x.className = on[i] ? 'lit' : ''; x.setAttribute('aria-label', `Lamp ${i + 1} ${on[i] ? 'on' : 'off'}`); }); c.hud({ Moves: mv, 'Can be done in': n }); };
    const { cells } = c.grid('lamp', 25, i => { flip(i); mv++; tap(); draw(); if (!on.some(Boolean)) c.after(400, () => c.end(Math.max(0, mv - n), `Done in ${mv} moves.`, 'Lights out')); });
    c.tools({ 'Same puzzle again'() { on = [...first]; mv = 0; draw(); } }); draw();
  } });
