game({ id: 'breathe', name: 'Breathe', cat: 'calm', tag: 'Two slow minutes', how: 'Follow the circle. Stop any time, and go back to normal breathing if you feel dizzy.', modes: ['Even 5-5', 'Box 4-4-4-4', 'Long out 4-6'],
  start(c) {
    const P = { 'Even 5-5': [['Breathe in', 5, 1], ['Breathe out', 5, .5]], 'Box 4-4-4-4': [['Breathe in', 4, 1], ['Hold', 4, 1], ['Breathe out', 4, .5], ['Hold', 4, .5]], 'Long out 4-6': [['Breathe in', 4, 1], ['Breathe out', 6, .5]] }[c.mode];
    const p = c.panel(), o = el('div', 'orb'), w = el('div', 'q', 'Ready'), n = el('p', '', '&nbsp;'); p.style.background = '#1a37b5'; p.append(o, w, n); let left = 120, i = -1, t = 0;
    const T = c.tools({ Start() { T.row.remove(); step(); c.loop(d => { left -= d; t -= d; if (t <= 0) { if (left <= 0) { c.end(null, 'Two minutes done. Notice how you feel now.', 'Nicely done'); return false; } step(); } n.textContent = Math.max(1, Math.ceil(t)); c.hud({ Left: mmss(Math.max(0, left)) }); }); } }); T.Start.className = 'big';
    const step = () => { i = (i + 1) % P.length; const [a, s, z] = P[i]; t = s; w.textContent = a; o.style.transition = calmMotion ? 'none' : `transform ${s}s ease-in-out`; o.style.transform = `scale(${z})`; beep(z === 1 ? 262 : 196, .5, 'sine', .07); };
    c.hud({ Left: '2:00' });
  } });

game({ id: 'bubbles', name: 'Bubble wrap', cat: 'calm', tag: 'Pop pop pop', how: 'Pop them all, or slide across with your finger. A fresh sheet comes when you finish.',
  start(c) {
    const w = el('div', 'wrap'); w.style.touchAction = 'none'; c.el.append(w); let left = 0, tot = 0; const pop = b => { if (!b?.parentNode || b.parentNode !== w || b.className) return; b.className = 'pop'; anim(b, [{ transform: 'scale(1.25)' }, { transform: 'scale(.85)' }, { transform: 'none' }], 200); tot++; left--; beep(220 + Math.random() * 380, .05, 'sine', .25); try { navigator.vibrate?.(8); } catch {} c.hud({ Popped: tot }); if (!left) c.after(500, sheet); };
    const sheet = () => { w.innerHTML = ''; left = 42; range(42).forEach(i => { const b = el('button'); b.setAttribute('aria-label', 'Bubble ' + (i + 1)); b.onclick = c.guard(() => pop(b)); w.append(b); }); }; let dn = false;
    c.on(w, 'pointerdown', e => { dn = true; try { e.target.releasePointerCapture(e.pointerId); } catch {} pop(e.target); }); c.on(w, 'pointermove', e => dn && pop(document.elementFromPoint(e.clientX, e.clientY))); c.on(window, 'pointerup', () => dn = false);
    sheet(); c.hud({ Popped: 0 }); c.tools({ 'I feel better': () => c.end(null, tot + ' bubbles popped.', 'All done') });
  } });

game({ id: 'sand', name: 'Sand garden', cat: 'calm', tag: 'Rake lines, place stones', how: 'Drag to rake the sand. Tap to place a stone.',
  start(c) {
    const W = 360, H = 420, { v, x, at } = c.canvas(W, H); let last = null, moved = 0, stones = []; v.style.background = '#f0d6a2'; const lay = document.createElement('canvas'); lay.width = W * 2; lay.height = H * 2; const s = lay.getContext('2d'); s.scale(2, 2);
    const smooth = () => { s.fillStyle = '#f0d6a2'; s.fillRect(0, 0, W, H); for (let i = 0; i < 2600; i++) { s.fillStyle = Math.random() < .5 ? '#e2c48a' : '#f8e4bb'; s.fillRect(Math.random() * W, Math.random() * H, 1.2, 1.2); } };
    const stone = q => { x.fillStyle = 'rgba(120,84,30,.35)'; x.beginPath(); x.ellipse(q.x + 5, q.y + 7, q.r * 1.1, q.r * .8, 0, 0, 7); x.fill(); x.fillStyle = q.k; x.beginPath(); x.ellipse(q.x, q.y, q.r, q.r * .76, q.a, 0, 7); x.fill(); x.fillStyle = 'rgba(255,255,255,.28)'; x.beginPath(); x.ellipse(q.x - q.r * .25, q.y - q.r * .3, q.r * .45, q.r * .2, q.a - .3, 0, 7); x.fill(); };
    const draw = () => { x.drawImage(lay, 0, 0, W, H); stones.forEach(stone); };
    const rake = (a, b) => { const L = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / L, ny = (b[0] - a[0]) / L; s.lineCap = 'round'; for (const k of [-14, -7, 0, 7, 14]) for (const [o, col, w] of [[1.6, '#fbeccb', 2.6], [0, '#c79a55', 2.4]]) { s.strokeStyle = col; s.lineWidth = w; s.beginPath(); s.moveTo(a[0] + nx * k + o, a[1] + ny * k + o); s.lineTo(b[0] + nx * k + o, b[1] + ny * k + o); s.stroke(); } };
    c.on(v, 'pointerdown', e => { last = at(e); moved = 0; try { v.setPointerCapture(e.pointerId); } catch {} }); c.on(v, 'pointermove', e => { if (!last) return; const n = at(e), L = Math.hypot(n[0] - last[0], n[1] - last[1]); if (L < 5) return; moved += L; rake(last, n); last = n; draw(); });
    c.on(window, 'pointerup', () => { if (last && moved < 5) { stones.push({ x: last[0], y: last[1], r: 14 + Math.random() * 18, a: Math.random() - .5, k: pick(['#6f7898', '#8a8478', '#565e7c', '#9a9187']) }); beep(150, .08, 'sine', .2); draw(); } last = null; });
    smooth(); for (let r = 0; r < 5; r++) for (let i = 0; i < 40; i++) { const f = j => [j * 9.4 - 4, 60 + r * 38 + Math.sin(j / 5) * 16]; rake(f(i), f(i + 1)); } stones.push({ x: 235, y: 320, r: 34, a: -.2, k: '#6f7898' }, { x: 280, y: 345, r: 18, a: .2, k: '#8a8478' }); draw();
    c.tools({ 'Smooth it all'() { smooth(); stones = []; draw(); }, 'Undo stone'() { stones.pop(); draw(); }, Done: () => c.end(null, 'Your garden is finished.', 'Peaceful') });
  } });

game({ id: 'jar', name: 'Good things jar', cat: 'calm', tag: 'Drop in one good thing', how: 'Write one good thing from today, however small. Come back and read them on a rough day.',
  start(c) {
    const f = el('form', 'tools'), i = el('input'), b = el('button', 'big', 'Drop it in'); i.type = 'text'; i.id = 'jarbox'; i.maxLength = 140; i.placeholder = 'Today I liked...'; i.setAttribute('aria-label', 'One good thing'); i.value = c.kept() || ''; f.style.width = '100%'; f.append(i, b); const j = el('div'), ul = el('ul', 'jarlist'), say = el('p', 'msg'); j.style.width = 'min(260px,70%)'; say.setAttribute('role', 'status'); c.el.append(j, f, say, ul); let read = false;
    const all = () => Object.entries(S.jar).filter(e => e[1]).sort((a, b) => b[0] - a[0]), COL = ['#ffc93c', '#ff9ecb', '#7fd6ff', '#fff8ec', '#ff6a4d'];
    const draw = () => { const l = all(); j.innerHTML = `<svg viewBox="0 0 200 190" width="100%" role="img" aria-label="Jar holding ${l.length} good things"><ellipse cx="100" cy="180" rx="76" ry="8" fill="#5fbf87"/><rect x="26" y="34" width="148" height="146" rx="30" fill="#141a3a"/>${l.slice(0, 48).map((e, k, a) => { const n = a.length - 1 - k, r = n / 8 | 0; return `<circle cx="${43 + n % 8 * 16.3 + (r % 2 ? 1.5 : -1.5)}" cy="${166 - r * 17}" r="8" fill="${COL[+e[0] % 5]}"/>`; }).join('')}<path d="M42 62v84" stroke="#fff" stroke-opacity=".35" stroke-width="7" stroke-linecap="round"/><rect x="42" y="12" width="116" height="26" rx="7" fill="#ff6a4d"/><path d="M42 29h116v2a7 7 0 0 1-7 7H49a7 7 0 0 1-7-7z" fill="#c94428"/></svg>`;
      ul.innerHTML = ''; if (read) l.forEach(([t, s]) => { const li = el('li'), sp = el('span'), sm = el('small'), x = el('button', '', 'Remove'); sp.textContent = s; sm.textContent = new Date(+t).toLocaleDateString(undefined, { month: 'long', day: 'numeric' }); sp.prepend(sm); x.onclick = c.guard(() => { S.jar[t] = ''; save(); draw(); }); li.append(sp, x); ul.append(li); }); T['Read them'].disabled = !l.length; };
    c.on(i, 'input', () => c.keep(i.value)); c.on(f, 'submit', e => { e.preventDefault(); const v = i.value.trim(); if (!v) return; S.jar[Date.now()] = v; i.value = ''; c.keep(null); logPlay(c.g); ding(); say.textContent = 'In the jar.'; draw(); anim($('circle', j), [{ transform: 'translateY(-150px)' }, { transform: 'none', offset: .7 }, { transform: 'translateY(-12px)', offset: .85 }, { transform: 'none' }], 800, 'ease-in'); });
    const T = c.tools({ 'Read them'() { read = !read; T['Read them'].textContent = read ? 'Close the lid' : 'Read them'; draw(); } }); ul.before(T.row); draw();
  } });
