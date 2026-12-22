const FONT = (n) => `400 ${n}px "Lilita One", Nunito, sans-serif`;
game({ id: 'reflex', name: 'Reaction time', cat: 'react', tag: 'How fast are you, in ms?', how: 'Wait for green, then tap as fast as you can. Average of five tries.', low: 1, unit: 'ms',
  start(c) {
    const p = c.panel(), r = []; let st = 'idle', t0, tm; p.style.cursor = 'pointer'; p.style.touchAction = 'manipulation';
    const set = (bg, big, small) => { p.style.background = bg; p.style.color = bg !== '#8fe3b0' ? '#fff8ec' : '#141a3a'; p.innerHTML = `<div class="q">${big}</div><p>${small}</p>`; };
    const arm = () => { st = 'wait'; set('#c62b14', 'Wait...', `Try ${r.length + 1} of 5`); tm = c.after(1200 + Math.random() * 2800, () => { set('#8fe3b0', 'Tap', ''); requestAnimationFrame(() => { t0 = performance.now(); st = 'go'; }); }); };
    const hit = () => { if (st === 'wait') { clearTimeout(tm); st = 'show'; buzz(); set('#141a3a', 'Too early', 'Tap to try that one again'); }
      else if (st === 'go') { const ms = Math.round(performance.now() - t0); r.push(ms); tap(); st = 'show'; c.hud({ Average: Math.round(r.reduce((a, b) => a + b) / r.length) }); if (r.length === 5) { st = 'end'; set('#141a3a', ms + ' ms', ''); c.after(600, () => c.end(Math.round(r.reduce((a, b) => a + b) / 5), 'Fastest: ' + Math.min(...r) + ' ms. Many people land around 250 to 300 on a screen.')); } else set('#141a3a', ms + ' ms', 'Tap for the next one'); }
      else if (st === 'show') arm(); };
    set('#141a3a', '', ''); c.ready(() => { arm(); c.on(p, 'pointerdown', hit); c.on(document, 'keydown', e => { if (e.key === ' ' && !e.repeat) { e.preventDefault(); hit(); } }); });
  } });

game({ id: 'aim', name: 'Aim rush', cat: 'react', tag: 'Hit targets for 30 seconds', how: 'Tap targets before they shrink away. Misses cost a point.',
  start(c) {
    const { v, x, at } = c.canvas(360, 440); let T = [], left = 30, s = 0, hits = 0, shots = 0, next = 0, fx = [], on = false;
    c.on(v, 'pointerdown', e => { if (!on) return; const [a, b] = at(e); shots++; const i = T.findIndex(t => Math.hypot(t.x - a, t.y - b) < Math.max(20, t.r + 5)); if (i >= 0) { const t = T[i], bull = Math.hypot(t.x - a, t.y - b) < t.r * .4; s += bull ? 2 : 1; hits++; beep(bull ? 900 : 640, .06); fx.push({ x: t.x, y: t.y, t: 0, s: bull ? '+2' : '+1' }); T.splice(i, 1); next = Math.min(next, .12); } else { s = Math.max(0, s - 1); buzz(); fx.push({ x: a, y: b, t: 0, s: '-1' }); } });
    const draw = () => { x.clearRect(0, 0, 360, 440); for (const t of T) ['#fff8ec', '#ff6a4d', '#fff8ec', '#ff6a4d'].forEach((k, i) => { x.fillStyle = k; x.beginPath(); x.arc(t.x, t.y, Math.max(0, t.r * (1 - i * .26)), 0, 7); x.fill(); }); x.font = FONT(24); x.textAlign = 'center'; for (const f of fx) { x.fillStyle = f.s === '-1' ? '#ff6a4d' : '#ffc93c'; x.fillText(f.s, f.x, f.y - f.t * 60); } };
    draw(); c.ready(() => { on = true; c.loop(d => { left -= d; next -= d; if (next <= 0 && T.length < 4) { let q, n = 0; do q = { x: 40 + Math.random() * 280, y: 40 + Math.random() * 360, a: 0 }; while (T.some(t => Math.hypot(t.x - q.x, t.y - q.y) < 80) && n++ < 20); T.push(q); next = .35 + left / 60; }
      const life = 1.3 + left / 30 * .9; for (const t of T) { t.a += d; t.r = 34 * Math.sin(Math.min(1, t.a / life) * Math.PI); } T = T.filter(t => t.a < life); fx.forEach(f => f.t += d); fx = fx.filter(f => f.t < .5); draw(); c.hud({ Score: s, Time: Math.ceil(Math.max(0, left)) }); if (left <= 0) { c.end(s, `${hits} hits, ${shots ? Math.round(hits / shots * 100) : 0}% accuracy.`, 'Time'); return false; } }); });
  } });

game({ id: 'clash', name: 'Color clash', cat: 'react', tag: 'Ignore what it says', how: 'Tap the color of the ink, not the word it spells. Go fast for 40 seconds.',
  start(c) {
    const C = { Red: '#ff5a3c', Blue: '#6f9bff', Green: '#5fdb8f', Yellow: '#ffd24a' }, ks = Object.keys(C), p = c.panel(), w = el('div', 'n'), o = el('div', 'opts'); p.append(w, o); let ink, s = 0, bad = 0, left = 40, on = false, prev;
    const bt = ks.map(k => { const b = el('button', '', k); b.onclick = c.guard(() => { if (!on) return; if (k === ink) { s++; beep(700, .05); } else { bad++; left -= 2; buzz(); } next(); }); o.append(b); return b; });
    const next = () => { do ink = pick(ks); while (ink === prev); prev = ink; w.textContent = Math.random() < .8 ? pick(ks.filter(k => k !== ink)) : ink; w.style.color = C[ink]; };
    c.on(document, 'keydown', e => { if (e.key > '0' && e.key < '5') bt[e.key - 1].click(); }); w.textContent = 'Blue'; w.style.color = C.Red;
    c.ready(() => { on = true; next(); c.loop(d => { left -= d; c.hud({ Score: s, Time: Math.ceil(Math.max(0, left)) }); if (left <= 0) { on = false; c.end(s, bad ? bad + ' wrong, 2 seconds lost for each.' : 'Not one mistake.', 'Time'); return false; } }); });
  } });

game({ id: 'snake', name: 'Snake', cat: 'react', tag: 'The classic', how: 'Swipe or use the arrow keys. Eat apples, avoid walls and yourself.',
  start(c) {
    const N = 16, Q = 22, { v, x } = c.canvas(N * Q, N * Q); let s = [[5, 8], [4, 8], [3, 8]], d = [1, 0], q = [], f = [11, 8], t = 0, sc = 0;
    const turn = k => { const n = { L: [-1, 0], R: [1, 0], U: [0, -1], D: [0, 1] }[k], l = q[q.length - 1] || d; if (n[0] * l[0] + n[1] * l[1] === 0) q.length < 3 && q.push(n); };
    const draw = () => { for (let i = 0; i < N * N; i++) { x.fillStyle = (i % N + (i / N | 0)) % 2 ? '#a5ebc0' : '#8fe3b0'; x.fillRect(i % N * Q, (i / N | 0) * Q, Q, Q); }
      x.strokeStyle = '#0d8a4c'; x.lineWidth = Q * .8; x.lineCap = x.lineJoin = 'round'; x.beginPath(); s.forEach(([a, b], i) => x[i ? 'lineTo' : 'moveTo'](a * Q + Q / 2, b * Q + Q / 2)); x.stroke();
      const [a, b] = s[0], X = a * Q + Q / 2, Y = b * Q + Q / 2; for (const k of [-1, 1]) { const ex = X + d[0] * 4 - d[1] * 5 * k, ey = Y + d[1] * 4 + d[0] * 5 * k; x.fillStyle = '#fff'; x.beginPath(); x.arc(ex, ey, 4.5, 0, 7); x.fill(); x.fillStyle = '#141a3a'; x.beginPath(); x.arc(ex + d[0] * 1.5, ey + d[1] * 1.5, 2.2, 0, 7); x.fill(); }
      const fx = f[0] * Q + Q / 2, fy = f[1] * Q + Q / 2; x.fillStyle = '#ff4a28'; x.beginPath(); x.arc(fx, fy + 1, 8.5, 0, 7); x.fill(); x.strokeStyle = '#141a3a'; x.lineWidth = 2.5; x.beginPath(); x.moveTo(fx, fy - 6); x.lineTo(fx + 3, fy - 11); x.stroke(); };
    draw(); c.hud({ Apples: 0 }); c.ready(() => { c.arrows(turn); c.swipe(c.el, turn); c.el.style.touchAction = 'none'; c.off.push(() => c.el.style.touchAction = '');
      c.loop(dt => { t += dt; const sp = Math.max(.075, .15 - sc * .002); if (t < sp) return; t -= sp; if (q.length) d = q.shift(); const h = [s[0][0] + d[0], s[0][1] + d[1]], eat = h[0] === f[0] && h[1] === f[1], body = eat ? s : s.slice(0, -1);
        if (h[0] < 0 || h[1] < 0 || h[0] >= N || h[1] >= N || body.some(p => p[0] === h[0] && p[1] === h[1])) { buzz(); c.after(500, () => c.end(sc, sc === 1 ? 'One apple.' : sc + ' apples.', 'Crash')); return false; }
        s.unshift(h); if (eat) { sc++; beep(560 + sc * 8, .08); c.hud({ Apples: sc }); const fr = range(N * N).filter(i => !s.some(p => p[0] === i % N && p[1] === (i / N | 0))); if (!fr.length) { c.end(sc, 'You filled the board.'); return false; } const i = pick(fr); f = [i % N, i / N | 0]; } else s.pop(); draw(); }); });
  } });

game({ id: 'blocks', name: 'Falling blocks', cat: 'react', tag: 'Fill rows, clear rows', how: 'Drag to move, tap to turn, flick down to drop. Keys: arrows, space to drop.', pad: 255,
  start(c) {
    const W = 10, H = 20, Q = 22, { v, x, at } = c.canvas(W * Q + 84, H * Q), g = range(H).map(() => Array(W).fill(0)), COL = [0, '#7fd6ff', '#ffc93c', '#c58bff', '#8fe3b0', '#ff6a4d', '#6f8bff', '#ff9ecb'];
    const SH = [0, [[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]], [[1, 1], [1, 1]], [[0, 1, 0], [1, 1, 1], [0, 0, 0]], [[0, 1, 1], [1, 1, 0], [0, 0, 0]], [[1, 1, 0], [0, 1, 1], [0, 0, 0]], [[1, 0, 0], [1, 1, 1], [0, 0, 0]], [[0, 0, 1], [1, 1, 1], [0, 0, 0]]];
    let bag = [], cur, nx, s = 0, ln = 0, t = 0, on = false, dead = false; const take = () => { if (!bag.length) bag = shuffle([1, 2, 3, 4, 5, 6, 7]); return bag.pop(); };
    const hit = (m, X, Y) => m.some((r, y) => r.some((q, a) => q && (X + a < 0 || X + a >= W || Y + y >= H || Y + y >= 0 && g[Y + y][X + a])));
    const spawn = () => { const k = nx || take(); nx = take(); cur = { k, m: SH[k], x: k === 2 ? 4 : 3, y: k === 1 ? -1 : 0 }; if (hit(cur.m, cur.x, cur.y)) { dead = true; on = false; buzz(); draw(); c.after(600, () => c.end(s, ln + ' rows cleared.', 'Topped out')); } };
    const move = d => { if (on && !hit(cur.m, cur.x + d, cur.y)) { cur.x += d; draw(); return true; } }, turn = () => { if (!on) return; const m = cur.m[0].map((_, i) => cur.m.map(r => r[i]).reverse()); for (const d of [0, 1, -1, 2, -2]) for (const u of [0, -1]) if (!hit(m, cur.x + d, cur.y + u)) { cur.m = m; cur.x += d; cur.y += u; beep(500, .03); return draw(); } };
    const lock = () => { cur.m.forEach((r, y) => r.forEach((q, a) => { if (q && cur.y + y >= 0) g[cur.y + y][cur.x + a] = cur.k; })); let n = 0; for (let y = H - 1; y >= 0; y--) if (g[y].every(Boolean)) { g.splice(y, 1); g.unshift(Array(W).fill(0)); n++; y++; } if (n) { s += [0, 100, 300, 500, 800][n] * (1 + (ln / 10 | 0)); ln += n; n === 4 ? ding() : beep(500 + n * 120, .12); } else beep(180, .04); hud(); spawn(); };
    const down = () => { t = 0; if (hit(cur.m, cur.x, cur.y + 1)) lock(); else cur.y++; if (!dead) draw(); }, slam = () => { if (!on) return; while (!hit(cur.m, cur.x, cur.y + 1)) { cur.y++; s += 2; } down(); };
    const hud = () => c.hud({ Score: s, Rows: ln, Level: 1 + (ln / 10 | 0) }), cell = (a, b, k, al = 1) => { x.globalAlpha = al; x.fillStyle = COL[k]; x.fillRect(a + 1, b + 1, Q - 2, Q - 2); x.fillStyle = 'rgba(20,26,58,.25)'; x.fillRect(a + 1, b + Q - 6, Q - 2, 5); x.globalAlpha = 1; };
    function draw() { x.fillStyle = '#141a3a'; x.fillRect(0, 0, 400, H * Q); x.fillStyle = '#1d2550'; for (let i = 0; i < W; i += 2) x.fillRect(i * Q, 0, Q, H * Q); g.forEach((r, y) => r.forEach((k, a) => k && cell(a * Q, y * Q, k)));
      if (cur) { let gy = cur.y; while (!hit(cur.m, cur.x, gy + 1)) gy++; cur.m.forEach((r, y) => r.forEach((q, a) => { if (q) { cell((cur.x + a) * Q, (gy + y) * Q, cur.k, .28); cell((cur.x + a) * Q, (cur.y + y) * Q, cur.k); } })); }
      x.fillStyle = '#28305c'; x.fillRect(W * Q, 0, 84, H * Q); x.fillStyle = '#fff8ec'; x.font = FONT(18); x.textAlign = 'center'; x.fillText('Next', W * Q + 42, 30); if (nx) { const m = SH[nx], w = m.length; x.save(); x.translate(W * Q + 42 - w * 8.4, 44); x.scale(.76, .76); m.forEach((r, y) => r.forEach((q, a) => q && cell(a * Q, y * Q, nx))); x.restore(); } }
    let dr; c.on(v, 'pointerdown', e => { const [a, b] = at(e); dr = { a, b, a0: a, b0: b, t: performance.now(), m: 0 }; try { v.setPointerCapture(e.pointerId); } catch {} });
    c.on(v, 'pointermove', e => { if (!dr || !on) return; const [a, b] = at(e); while (Math.abs(a - dr.a) >= Q) { const d = Math.sign(a - dr.a); move(d); dr.a += d * Q; dr.m = 1; } if (dr.m !== 1 && b - dr.b >= Q && performance.now() - dr.t > 220) { down(); dr.b += Q; dr.m = 2; } });
    c.on(v, 'pointerup', e => { if (!dr) return; const [a, b] = at(e), ms = performance.now() - dr.t; if (b - dr.b0 > 40 && ms < 260 && Math.abs(a - dr.a0) < b - dr.b0) slam(); else if (!dr.m && Math.hypot(a - dr.a0, b - dr.b0) < 14) turn(); dr = null; });
    hud(); draw(); c.tools({ Left: () => move(-1), Turn: turn, Right: () => move(1), Drop: slam });
    c.ready(() => { on = true; spawn(); draw(); c.arrows(k => on && (k === 'L' ? move(-1) : k === 'R' ? move(1) : k === 'U' ? turn() : down())); c.on(document, 'keydown', e => { if (e.key === ' ') { e.preventDefault(); if (!e.repeat) slam(); } }); c.loop(d => { if (dead) return false; t += d; if (t > Math.max(.08, .8 * .85 ** (ln / 10 | 0))) down(); }); });
  } });

game({ id: 'dodge', name: 'Low battery', cat: 'react', tag: 'Dodge, grab bolts, survive', how: 'Drag anywhere or use left and right. Dodge the red blocks and grab the bolts.',
  start(c) {
    const W = 340, H = 480, { v, x } = c.canvas(W, H); let px = 170, vx = 0, t = 0, s = 0, obs = [], bolts = [], nx = .6, nb = 2, keys = {}, drag = null; const stars = range(40).map(() => [Math.random() * W, Math.random() * H, 20 + Math.random() * 60]);
    c.on(v, 'pointerdown', e => { drag = [e.clientX, px]; try { v.setPointerCapture(e.pointerId); } catch {} }); c.on(v, 'pointermove', e => { if (drag) px = clamp(drag[1] + (e.clientX - drag[0]) * W / v.clientWidth * 1.15, 16, W - 16); }); c.on(window, 'pointerup', () => drag = null);
    for (const ev of ['keydown', 'keyup']) c.on(document, ev, e => { const k = { ArrowLeft: 'L', a: 'L', ArrowRight: 'R', d: 'R' }[e.key]; if (k) { e.preventDefault(); keys[k] = ev === 'keydown'; } });
    const rr = (a, b, w, h, r, f) => { x.fillStyle = f; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const draw = () => { x.fillStyle = '#3a1c80'; x.fillRect(0, 0, W, H); x.fillStyle = '#b79bff'; for (const q of stars) x.fillRect(q[0], q[1], 2, 2 + q[2] / 12); for (const o of obs) { rr(o.x, o.y, o.w, o.h, 6, '#ff6a4d'); rr(o.x, o.y + o.h - 6, o.w, 6, 3, '#c94428'); }
      x.fillStyle = '#ffc93c'; for (const b of bolts) { x.save(); x.translate(b.x, b.y); x.beginPath(); [[3, -14], [-9, 3], [-1, 3], [-4, 14], [9, -4], [1, -4]].forEach(p => x.lineTo(...p)); x.fill(); x.restore(); }
      const y = H - 62; rr(px - 7, y - 6, 14, 8, 2, '#fff8ec'); rr(px - 14, y, 28, 40, 7, '#8fe3b0'); rr(px + 7, y, 7, 40, 5, '#5fbf87'); for (const k of [-1, 1]) { x.fillStyle = '#fff'; x.beginPath(); x.arc(px + k * 6, y + 14, 4.6, 0, 7); x.fill(); x.fillStyle = '#141a3a'; x.beginPath(); x.arc(px + k * 6 + clamp(vx / 200, -1.5, 1.5), y + 14, 2.2, 0, 7); x.fill(); } x.strokeStyle = '#141a3a'; x.lineWidth = 2.5; x.beginPath(); x.arc(px, y + 23, 5, .3, 2.8); x.stroke(); };
    draw(); c.ready(() => c.loop(d => { t += d; const sp = 170 + t * 5; vx = ((keys.R ? 1 : 0) - (keys.L ? 1 : 0)) * 330; px = clamp(px + vx * d, 16, W - 16); for (const q of stars) { q[1] += q[2] * d * 2; if (q[1] > H) q[1] = -4; }
      if ((nx -= d) <= 0) { const w = 40 + Math.random() * 60; obs.push({ x: Math.random() * (W - w), y: -30, w, h: 22, v: sp * (.85 + Math.random() * .3) }); nx = Math.max(.24, .72 - t * .008); } if ((nb -= d) <= 0) { bolts.push({ x: 20 + Math.random() * (W - 40), y: -20 }); nb = 1.8; }
      obs.forEach(o => o.y += o.v * d); bolts.forEach(b => b.y += sp * .8 * d); obs = obs.filter(o => o.y < H); const y = H - 62; bolts = bolts.filter(b => { if (Math.abs(b.x - px) < 26 && b.y > y - 14 && b.y < y + 50) { s += 5; beep(880, .07); return false; } return b.y < H + 20; });
      draw(); const tot = Math.floor(t) + s; c.hud({ Score: tot }); if (obs.some(o => o.x < px + 11 && o.x + o.w > px - 11 && o.y < y + 37 && o.y + o.h > y + 3)) { buzz(); c.after(450, () => c.end(tot, `You lasted ${Math.floor(t)} seconds.`, 'Zapped')); return false; } }));
  } });

game({ id: 'stack', name: 'Stack', cat: 'react', tag: 'One tap, perfect timing', how: 'Tap to drop the sliding block. Whatever hangs over gets cut off.',
  start(c) {
    const W = 340, H = 480, BH = 26, { v, x } = c.canvas(W, H); let st = [{ x: 90, w: 160 }], cur, dir = 1, s = 0, cam = 0, run = 0, fall = [], on = false; const col = i => `hsl(${(200 + i * 14) % 360} 85% 66%)`;
    const spawn = () => { const w = st[st.length - 1].w; dir = s % 2 ? -1 : 1; cur = { x: dir > 0 ? -w * .6 : W - w * .4, w }; };
    const drop = () => { if (!on) return; const l = st[st.length - 1], a = Math.max(l.x, cur.x), b = Math.min(l.x + l.w, cur.x + cur.w); if (b - a <= 0) { on = false; fall.push({ ...cur, i: st.length, y: 0, v: 0 }); cur = null; buzz(); return c.after(800, () => c.end(s, s + ' blocks high.', 'Toppled')); }
      const off = cur.x - l.x; if (Math.abs(off) < 5) { run++; st.push({ x: l.x, w: Math.min(160, l.w + (run > 2 ? 8 : 0)) }); beep(520 + run * 60, .12); } else { run = 0; st.push({ x: a, w: b - a }); fall.push({ x: off > 0 ? b : cur.x, w: Math.abs(off), i: st.length - 1, y: 0, v: 0 }); beep(260, .06); } s++; c.hud({ Height: s, 'Perfect run': run }); spawn(); };
    c.on(v, 'pointerdown', drop); c.on(document, 'keydown', e => { if (e.key === ' ' && !e.repeat && on) { e.preventDefault(); drop(); } });
    const draw = () => { const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#2347e0'); g.addColorStop(1, '#7fd6ff'); x.fillStyle = g; x.fillRect(0, 0, W, H); const Y = i => H - 60 - i * BH + cam, bl = (b, i, y = 0) => { x.fillStyle = col(i); x.fillRect(b.x, Y(i) + y, b.w, BH); x.fillStyle = 'rgba(255,255,255,.35)'; x.fillRect(b.x, Y(i) + y, b.w, 4); x.fillStyle = 'rgba(20,26,58,.2)'; x.fillRect(b.x, Y(i) + y + BH - 5, b.w, 5); }; x.fillStyle = '#1a37b5'; x.fillRect(60, Y(-1), 220, 900); st.forEach((b, i) => bl(b, i)); fall.forEach(f => bl(f, f.i, f.y)); if (cur) bl(cur, st.length); };
    draw(); c.hud({ Height: 0 }); c.ready(() => { on = true; spawn(); c.loop(d => { if (cur) { cur.x += dir * (150 + s * 5) * d; if (cur.x > W - cur.w * .4) dir = -1; if (cur.x < -cur.w * .6) dir = 1; } fall.forEach(f => { f.v += 900 * d; f.y += f.v * d; }); fall = fall.filter(f => f.y < 700); cam += (Math.max(0, (st.length - 8) * BH) - cam) * Math.min(1, d * 6); draw(); }); });
  } });
