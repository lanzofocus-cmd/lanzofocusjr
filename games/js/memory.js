game({ id: 'tiles', name: 'Tile flash', cat: 'memory', tag: 'Where did they light up?', how: 'Some tiles light up for a moment. Tap the same ones. Three lives.', unit: 'levels',
  start(c) {
    let lv = 1, lives = 3; const round = async () => {
      c.el.innerHTML = ''; const n = Math.min(7, 3 + (lv / 3 | 0)), k = Math.min(n * n - 4, 2 + lv), on = shuffle(range(n * n)).slice(0, k); let got = 0, miss = 0, ok = false; c.hud({ Level: lv, Lives: lives });
      const { b, cells } = c.grid('tiles', n * n, i => { const x = cells[i]; if (!ok || x.className) return; if (on.includes(i)) { x.className = 'lit'; pop(x, 200); tap(); if (++got === k) { ok = false; ding(); lv++; c.after(700, round); } } else { x.className = 'bad'; shake(x); buzz(); if (++miss === 3) { ok = false; lives--; c.hud({ Level: lv, Lives: lives }); on.forEach(j => cells[j].className = 'lit'); c.after(1200, () => lives ? round() : c.end(lv - 1, `You reached ${k} tiles.`)); } } });
      b.style.gridTemplate = `repeat(${n},1fr)/repeat(${n},1fr)`; const say = c.msg('Watch...'); await c.wait(500); on.forEach(i => { cells[i].className = 'lit'; pop(cells[i], 240); }); await c.wait(900 + k * 90); on.forEach(i => cells[i].className = ''); ok = true; say.textContent = `Tap the ${k} tiles.`;
    };
    c.grid('tiles', 9, () => {}).b.style.gridTemplate = 'repeat(3,1fr)/repeat(3,1fr)'; c.ready(round);
  } });

game({ id: 'echo', name: 'Echo', cat: 'memory', tag: 'Repeat the growing tune', how: 'Watch and listen, then repeat the pattern. It grows by one each time.', unit: 'steps',
  start(c) {
    const F = [330, 392, 494, 587], seq = []; let i = 0, ok = false; const { cells } = c.grid('simon', 4, k => { if (!ok) return; flash(k, 180); if (seq[i] !== k) { ok = false; buzz(); shake(cells[k].parentNode); say.textContent = 'Not that one.'; return c.after(1000, () => c.end(seq.length - 1, 'The next one was ' + N[seq[i]] + '.')); } if (++i === seq.length) { ok = false; c.hud({ Steps: seq.length }); c.after(700, next); } });
    const N = ['red', 'yellow', 'blue', 'green'], say = c.msg(), flash = (k, ms) => { cells[k].className = 'lit'; anim(cells[k], [{ transform: 'none' }, { transform: 'scale(1.05)' }, { transform: 'none' }], ms); beep(F[k], ms / 1e3 + .1, 'sine', .2); c.after(ms, () => cells[k].className = ''); };
    ['#ff6a4d', '#ffc93c', '#6f9bff', '#8fe3b0'].forEach((k, j) => { cells[j].style.background = k; cells[j].setAttribute('aria-label', N[j]); }); c.hud({ Steps: 0 });
    const next = async () => { seq.push(rnd(4)); say.textContent = 'Watch...'; const ms = Math.max(180, 420 - seq.length * 14); for (const k of seq) { flash(k, ms); await c.wait(ms + 130); } i = 0; ok = true; say.textContent = 'Your turn.'; }; c.ready(next);
  } });

game({ id: 'nback', name: 'N-back', cat: 'memory', tag: 'The tough one', how: 'Letters appear one by one. Tap Match when a letter is the same as the one N steps back.', unit: '%', modes: ['1 back', '2 back', '3 back'], def: 1,
  start(c) {
    const n = +c.mode[0], L = 'BCDFGHJKLMPQRSTV'.split(''), len = 20 + n, seq = []; const at = new Set(shuffle(range(len - n)).slice(0, 7).map(i => i + n));
    for (let i = 0; i < len; i++) seq.push(at.has(i) ? seq[i - n] : pick(L.filter(k => k !== seq[i - n]))); const p = c.panel(), w = el('div', 'n', '&nbsp;'), f = el('p', '', '&nbsp;'); p.append(w, f); let i = -1, hit = 0, fa = 0, said = false;
    const press = () => { if (i < 0 || said) return; said = true; if (at.has(i)) { hit++; ding(); f.textContent = 'Yes, a match'; } else { fa++; buzz(); f.textContent = 'Not a match'; } };
    const T = c.tools({ Match: press }); T.Match.className = 'big'; T.Match.style.background = '#fff8ec'; c.on(document, 'keydown', e => { if (e.key === ' ' && i >= 0) { e.preventDefault(); if (!e.repeat) press(); } });
    c.ready(async () => { for (i = 0; i < len; i++) { said = false; w.textContent = seq[i]; pop(w, 180); f.innerHTML = '&nbsp;'; c.hud({ Letter: i + 1 + '/' + len }); await c.wait(1500); if (at.has(i) && !said) f.textContent = 'Missed a match'; w.innerHTML = '&nbsp;'; await c.wait(700); }
      c.end(Math.round((hit / 7 + 1 - fa / (len - 7)) * 50) , `${hit} of 7 matches caught, ${fa} false alarms.`); });
  } });

game({ id: 'digits', name: 'Number span', cat: 'memory', tag: 'How many can you hold?', how: 'A number shows, then hides. Type it back. It gets one digit longer each time.', unit: 'digits', modes: ['Forward', 'Backward'],
  start(c) {
    let n = 3, lives = 2, best = 0; const p = c.panel(), w = el('div', 'n', '&nbsp;'), f = el('p', '', '&nbsp;'); p.style.minHeight = '190px'; p.append(w, f); const pad = el('div', 'pad'); pad.style.gridTemplateColumns = 'repeat(3,1fr)'; c.el.append(pad); let num = '', typed = '', ok = false;
    [1, 2, 3, 4, 5, 6, 7, 8, 9, 'Back', 0, 'Enter'].forEach(k => { const b = el('button', '', k); b.onclick = c.guard(() => key(String(k))); pad.append(b); });
    const key = k => { if (!ok) return; if (k === 'Back') typed = typed.slice(0, -1); else if (k === 'Enter') return check(); else if (typed.length < num.length) { typed += k; tap(); } w.textContent = typed || '_'; if (typed.length === num.length) check(); };
    c.on(document, 'keydown', e => { if (/^\d$/.test(e.key)) key(e.key); if (e.key === 'Backspace') key('Back'); });
    const check = () => { if (!typed) return; ok = false; const want = c.mode === 'Backward' ? [...num].reverse().join('') : num; if (typed === want) { best = n; n++; ding(); f.textContent = 'Right'; } else { lives--; buzz(); shake(p); f.textContent = 'It was ' + want; } c.after(1300, () => lives ? round() : c.end(best, best >= 7 ? 'Strong. Most people hold around seven.' : 'Try grouping digits in twos or threes.')); };
    const round = async () => { num = ''; while (num.length < n) { const d = String(rnd(10)); if (d !== num.slice(-1)) num += d; } typed = ''; c.hud({ Digits: n, Lives: lives }); f.textContent = 'Remember'; w.textContent = num; pop(w, 220); await c.wait(900 + n * 420); w.textContent = '_'; f.textContent = c.mode === 'Backward' ? 'Type it backward' : 'Type it'; ok = true; }; c.ready(round);
  } });

game({ id: 'pairs', name: 'Pairs', cat: 'memory', tag: 'Match every card', how: 'Flip two cards at a time and find all eight pairs.', low: 1, unit: 'turns',
  start(c) {
    const ids = shuffle(GAMES.map(g => g.id).filter(i => ['chess', 'lights', 'reflex', 'aim', 'snake', 'dodge', 'tiles', 'maths', 'capitals', 'breathe', 'jar', 'four'].includes(i))).slice(0, 8), d = shuffle([...ids, ...ids]); let up = [], t = 0, ok = 0, lock = false;
    const nm = i => GAMES.find(g => g.id === d[i]).name, face = (i, on) => { cells[i].className = on ? 'up' : ''; cells[i].innerHTML = on ? art(d[i]).replace('<svg ', '<svg width="100%" height="100%" ') : ''; cells[i].setAttribute('aria-label', on ? nm(i) : `Card ${i + 1}`); };
    const turn = i => anim(cells[i], [{ transform: 'perspective(400px) rotateY(90deg)' }, { transform: 'perspective(400px) rotateY(0)' }], 240);
    const { cells } = c.grid('pairs', 16, i => { if (lock || cells[i].className) return; face(i, 1); turn(i); tap(); up.push(i); if (up.length < 2) return; t++; const [a, b] = up; up = []; if (d[a] === d[b]) { c.after(180, () => { pop(cells[a], 320); pop(cells[b], 320); }); cells[a].className = cells[b].className = 'ok'; ding(); ok++; if (ok === 8) c.after(600, () => c.end(t, 'All eight pairs found.', 'Matched')); } else { lock = true; c.after(850, () => { face(a); face(b); turn(a); turn(b); lock = false; }); } c.hud({ Turns: t, Pairs: ok + '/8' }); });
    range(16).forEach(i => face(i)); c.hud({ Turns: 0, Pairs: '0/8' });
  } });
