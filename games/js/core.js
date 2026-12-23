/* Shared helpers, saving, sound and the game runner. Each game calls game({...}) with a start(ctx) function. */
const $ = (q, r = document) => r.querySelector(q), GAMES = [], CATS = {
  think: ['Think', 'Slow down and plan ahead.'], react: ['React', 'Fast hands, fast eyes.'],
  memory: ['Remember', 'Hold more in your head.'], learn: ['Learn', 'Words, numbers and the world.'], calm: ['Calm', 'No score to beat. Just breathe out.'] };
const game = g => GAMES.push(g);
const rnd = n => Math.floor(Math.random() * n), pick = a => a[rnd(a.length)], range = n => [...Array(n).keys()];
const shuffle = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = rnd(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const el = (tag, cls = '', html = '') => { const e = document.createElement(tag); if (cls) e.className = cls; e.innerHTML = html; return e; };
const dayKey = (d = new Date()) => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const mmss = s => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
const calmMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---- saving: this browser first, then the player's private cloud copy ---- */
const store = { get(k) { try { return JSON.parse(localStorage.getItem('bb:' + k)); } catch { return null; } }, set(k, v) { try { v == null ? localStorage.removeItem('bb:' + k) : localStorage.setItem('bb:' + k, JSON.stringify(v)); } catch {} } };
const blank = { best: {}, hist: {}, days: {}, jar: {}, games: {}, mood: {}, set: {}, daily: {}, look: {}, tac: {} };
const lowKey = k => GAMES.find(g => g.id === k.split(':')[0])?.low;
function merge(a, b) {
  const o = structuredClone({ ...blank, ...a }); b = { ...blank, ...b };
  for (const k in b.best) o.best[k] = k in o.best ? Math[lowKey(k) ? 'min' : 'max'](o.best[k], b.best[k]) : b.best[k];
  for (const k in b.hist) o.hist[k] = [...new Map([...(o.hist[k] || []), ...b.hist[k]].map(e => [e.t, e])).values()].sort((x, y) => x.t - y.t).slice(-15);
  for (const d in b.days) { o.days[d] = o.days[d] || {}; for (const g in b.days[d]) o.days[d][g] = Math.max(o.days[d][g] || 0, b.days[d][g]); }
  for (const t in b.jar) if (o.jar[t] !== '') o.jar[t] = b.jar[t];
  for (const t in b.games) o.games[t] = { ...b.games[t], ...o.games[t] }; // finished chess games, newest 12
  for (const t of Object.keys(o.games).sort().slice(0, -12)) delete o.games[t];
  for (const d in b.mood) if (!o.mood[d] || b.mood[d].t > o.mood[d].t) o.mood[d] = b.mood[d];
  for (const d in b.daily) o.daily[d] = { ...b.daily[d], ...o.daily[d] }; // the first go counts
  if ((b.look.t || 0) > (o.look.t || 0)) o.look = b.look;
  for (const k in b.tac) if (!o.tac[k] || b.tac[k][1] > o.tac[k][1]) o.tac[k] = b.tac[k]; // chess themes: [right first try, tried]
  return o;
}
let S = merge(blank, store.get('save')), cloud = null, timer = 0, busy = false, onSync = () => {};
function save() { store.set('save', S); clearTimeout(timer); timer = setTimeout(push, 1200); }
async function push() {
  if (!cloud) return; if (busy) { timer = setTimeout(push, 1200); return; }
  busy = true;
  try { const s = await cloud.get(); if (!s.metadata?.fromCache) { S = merge(S, s.exists ? s.data() : {}); store.set('save', S); await cloud.set(JSON.parse(JSON.stringify(S))); } else timer = setTimeout(push, 15000); } catch {}
  busy = false;
}
(async () => { try {
  if (!window.claude?.use) return;
  const [db, user] = await Promise.all([claude.use('db'), claude.use('user')]); if (!db || !user) return;
  const id = await user.id(); if (!id) return;
  cloud = db.doc('data/users/' + id + '/save'); await push(); onSync();
} catch {} })();

/* ---- sound ---- */
let ac;
function beep(f = 440, d = .09, type = 'triangle', v = .13) {
  if (S.set.mute) return;
  try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume().catch(() => {});
    const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.001, t + d); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + d); } catch {}
}
const ding = () => { beep(660, .08); setTimeout(() => beep(990, .12), 70); }, buzz = () => beep(140, .18, 'square', .06), tap = () => beep(420, .05);

/* ---- motion ---- */
const anim = (e, frames, ms = 250, easing = 'ease-out', more = {}) => e && !calmMotion && e.animate ? e.animate(frames, { duration: ms, easing, ...more }) : null;
const pop = (e, ms = 260, o) => anim(e, [{ transform: 'scale(.5)' }, { transform: 'scale(1.12)' }, { transform: 'scale(1)' }], ms, 'ease-out', o);
const shake = e => anim(e, [0, -8, 8, -6, 6, -3, 0].map(x => ({ transform: `translateX(${x}px)` })), 340);
/* a word that floats up from an element and fades */
function float(e, text, col = '#141a3a') { if (calmMotion) return; const r = e.getBoundingClientRect(), f = el('b', 'float'); f.textContent = text; f.style.cssText = `left:${r.left + r.width / 2}px;top:${r.top + r.height * .3}px;color:${col}`; document.body.append(f); anim(f, [{ transform: 'translate(-50%,0) scale(.6)', opacity: 0 }, { transform: 'translate(-50%,-22px) scale(1.15)', opacity: 1, offset: .3 }, { transform: 'translate(-50%,-64px) scale(1)', opacity: 0 }], 800).onfinish = () => f.remove(); }
const flip = (e, o) => anim(e, [{ transform: 'rotateX(90deg)' }, { transform: 'rotateX(0)' }], 260, 'ease-out', { fill: 'backwards', ...o });
function countUp(e, to, ms = 800, f = v => v) { if (calmMotion || !(to > 0)) return e.textContent = f(to); const t0 = performance.now(), s = t => { const k = Math.min(1, (t - t0) / ms); e.textContent = f(k === 1 ? to : Math.round(to * (1 - (1 - k) ** 3))); if (k < 1 && e.isConnected) requestAnimationFrame(s); }; e.textContent = f(0); requestAnimationFrame(s); }
/* little bursts for the canvas games */
function sparks(x) { let l = []; return { add(X, Y, col, n = 12, v = 160) { if (!calmMotion) for (let i = 0; i < n; i++) { const a = Math.random() * 6.3, s = v * (.3 + Math.random()); l.push({ x: X, y: Y, a: Math.cos(a) * s, b: Math.sin(a) * s, t: 0, k: .35 + Math.random() * .4, col, r: 2 + Math.random() * 3.5 }); } }, draw(d) { l = l.filter(p => (p.t += d) < p.k); for (const p of l) { p.b += 420 * d; p.x += p.a * d; p.y += p.b * d; x.globalAlpha = 1 - p.t / p.k; x.fillStyle = p.col; x.fillRect(p.x - p.r, p.y - p.r, p.r * 2, p.r * 2); } x.globalAlpha = 1; } }; }
function confetti() {
  if (calmMotion) return; const v = el('canvas', 'confetti'), w = v.width = innerWidth, h = v.height = innerHeight, x = v.getContext('2d'), C = ['#ffc93c', '#ff6a4d', '#7fd6ff', '#ff9ecb', '#8fe3b0', '#fff8ec']; document.body.append(v);
  const P = range(110).map(i => ({ x: w * (i % 2 ? .1 : .9), y: h * .75, a: (i % 2 ? 1 : -1) * Math.random() * w * .8, b: -h * (.6 + Math.random() * .75), r: Math.random() * 6, s: 5 + Math.random() * 6, c: pick(C) })); let last = 0, t = 0;
  const f = n => { const d = last ? Math.min(.04, (n - last) / 1e3) : 0; last = n; t += d; x.clearRect(0, 0, w, h); for (const p of P) { p.b += h * 1.3 * d; p.a *= 1 - d; p.x += p.a * d; p.y += p.b * d; p.r += d * 7; x.save(); x.translate(p.x, p.y); x.rotate(p.r); x.fillStyle = p.c; x.fillRect(-p.s / 2, -p.s / 2 * Math.cos(p.r * 1.7), p.s, p.s * Math.cos(p.r * 1.7)); x.restore(); } t < 3 ? requestAnimationFrame(f) : v.remove(); }; requestAnimationFrame(f);
}

/* three quick bursts over an element */
function fireworks(e) { if (calmMotion) return; const r = e.getBoundingClientRect(), C = ['#ffc93c', '#ff6a4d', '#7fd6ff', '#ff9ecb', '#8fe3b0']; for (let k = 0; k < 3; k++) setTimeout(() => { const X = r.left + r.width * (.2 + Math.random() * .6), Y = r.top + r.height * (.12 + Math.random() * .4), col = pick(C); beep(700 + k * 120, .08, 'sine', .06); for (let i = 0; i < 18; i++) { const f = el('i', 'fw'), a = i / 18 * 6.28, d = 60 + Math.random() * 50; f.style.cssText = `left:${X}px;top:${Y}px;background:${i % 3 ? col : '#fff'}`; document.body.append(f); anim(f, [{ transform: 'scale(1)', opacity: 1 }, { transform: `translate(${Math.cos(a) * d}px,${Math.sin(a) * d}px) scale(1)`, opacity: 1, offset: .6 }, { transform: `translate(${Math.cos(a) * d * 1.1}px,${Math.sin(a) * d * 1.1 + 34}px) scale(0)`, opacity: 0 }], 850, 'cubic-bezier(.1,.7,.4,1)').onfinish = () => f.remove(); } }, k * 230); }

/* ---- game runner ---- */
let live = null;
const bestOf = (g, m = '') => S.best[g.id + (m ? ':' + m : '')];
const show = (g, v) => g.fmt ? g.fmt(v) : v + (g.unit ? (g.unit === '%' ? '' : ' ') + g.unit : '');
function logPlay(g) { const d = S.days[dayKey()] = S.days[dayKey()] || {}; d[g.id] = (d[g.id] || 0) + 1; save(); }
function stop() { if (live) { live.alive = false; live.off.forEach(f => f()); live = null; } }
function run(g, arg) {
  stop(); $('.confetti')?.remove();
  const stage = $('#stage'), mode = g.modes ? (g.modes.includes(S.set['m-' + g.id]) ? S.set['m-' + g.id] : g.modes[g.def || 0]) : '';
  stage.innerHTML = ''; $('#hud').innerHTML = ''; $('#gname').textContent = g.name; $('#how').textContent = g.how;
  $('#room').style.setProperty('--c', `var(--${g.cat})`); $('#room').classList.remove('dark');
  $('#modes').innerHTML = (g.modes || []).map(m => `<button class="${m === mode ? 'on' : ''}" aria-pressed="${m === mode}">${m}</button>`).join('');
  [...$('#modes').children].forEach(b => b.onclick = () => { if (b.textContent === mode) return; S.set['m-' + g.id] = b.textContent; save(); run(g); });
  const c = live = { arg, alive: true, off: [], el: stage, mode, g,
    guard: f => (...a) => c.alive && f(...a),
    on(t, ev, f, o) { const h = c.guard(f); t.addEventListener(ev, h, o); c.off.push(() => t.removeEventListener(ev, h, o)); },
    after(ms, f) { const i = setTimeout(c.guard(f), ms); c.off.push(() => clearTimeout(i)); return i; },
    every(ms, f) { const i = setInterval(c.guard(f), ms); c.off.push(() => clearInterval(i)); return () => clearInterval(i); },
    wait: ms => new Promise(r => c.after(ms, r)),
    /* f(seconds since last frame); return false to stop */
    loop(f) { let last = 0; const s = t => { if (!c.alive) return; const d = last ? Math.min(.05, (t - last) / 1e3) : 0; last = t; if (f(d) !== false) requestAnimationFrame(s); }; requestAnimationFrame(s); },
    hud(o) { const h = $('#hud'), E = Object.entries(o); if (h.children.length !== E.length || E.some(([k], i) => h.children[i].firstChild.data !== k)) return h.innerHTML = E.map(([k, v]) => `<span>${k}<b>${v}</b></span>`).join(''); // numbers jump when they go up
      E.forEach(([, v], i) => { const b = h.children[i].lastChild, w = b.textContent; v = String(v); if (w === v) return; b.textContent = v; if (+v > +w) anim(b, [{ transform: 'none' }, { transform: 'scale(1.45) rotate(-5deg)' }, { transform: 'none' }], 240); }); },
    keep: v => store.set('game-' + g.id, v), kept: () => store.get('game-' + g.id),
    panel() { const p = el('div', 'panel'); stage.append(p); return p; },
    msg(t = '') { const p = el('p', 'msg'); p.setAttribute('role', 'status'); p.textContent = t; stage.append(p); return p; },
    tools(o) { const d = el('div', 'tools'); const r = {}; for (const k in o) { const b = r[k] = el('button'); b.textContent = k; b.onclick = c.guard(o[k]); d.append(b); } stage.append(d); r.row = d; return r; },
    grid(cls, n, f) { const b = el('div', 'board ' + cls); const cells = range(n).map(i => { const x = el('button'); x.onclick = c.guard(() => f(i)); b.append(x); return x; }); stage.append(b); return { b, cells }; },
    canvas(w, h) {
      const v = el('canvas'), r = Math.min(3, devicePixelRatio || 1), x = v.getContext('2d'); v.width = w * r; v.height = h * r; x.scale(r, r);
      v.style.cssText = `width:min(100%, calc((100dvh - ${g.pad || 190}px) * ${w / h}), ${w * 1.35}px);min-width:${Math.min(w, 200)}px;aspect-ratio:${w}/${h}`;
      stage.append(v); return { v, x, at: e => { const b = v.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * w, (e.clientY - b.top) / b.height * h]; } };
    },
    swipe(t, f) { let s; c.on(t, 'pointerdown', e => s = [e.clientX, e.clientY]); const m = e => { if (!s) return; const dx = e.clientX - s[0], dy = e.clientY - s[1]; if (Math.max(Math.abs(dx), Math.abs(dy)) < 24) return; s = null; f(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'R' : 'L') : dy > 0 ? 'D' : 'U'); }; c.on(t, 'pointermove', m); c.on(window, 'pointerup', () => s = null); },
    arrows(f) { c.on(document, 'keydown', e => { const k = { ArrowLeft: 'L', a: 'L', ArrowRight: 'R', d: 'R', ArrowUp: 'U', w: 'U', ArrowDown: 'D', s: 'D' }[e.key]; if (k && !e.ctrlKey && !e.metaKey) { e.preventDefault(); f(k); } }); },
    over(html, btns) { const o = el('div', 'over'), d = el('div', '', html); d.setAttribute('role', 'dialog'); btns.filter(Boolean).forEach(([t, f, big]) => { const b = el('button', big ? 'big' : ''); b.textContent = t; b.onclick = f; d.append(b); }); o.append(d); stage.append(o); $('button', d).focus({ preventScroll: true }); return o; },
    ready(f) { const b = bestOf(g, mode); const o = c.over(`<h2>${g.name}</h2><p>${g.how}</p>${b != null ? `<p>Your best: ${show(g, b)}</p>` : ''}`, [['Start', c.guard(() => { o.remove(); document.activeElement?.blur(); tap(); if (g.cat !== 'react' || g.easy || calmMotion) return f(); const n = el('div', 'count'); stage.append(n); ['3', '2', '1', 'Go'].forEach((t, i) => c.after(i * 380, () => { n.textContent = t; beep(i < 3 ? 440 : 880, .1); anim(n, [{ transform: 'scale(2.2)', opacity: 0 }, { transform: 'scale(1)', opacity: 1, offset: .4 }, { transform: 'scale(.9)', opacity: .9 }], 370); })); c.after(1520, () => { n.remove(); f(); }); }), 1]]); anim(o.firstChild, [{ opacity: 0, transform: 'translateY(24px) scale(.95)' }, { opacity: 1, transform: 'none' }], 320, 'cubic-bezier(.2,1.3,.4,1)'); },
    /* end the round. score null = played, nothing to rank; wins add up */
    end(score, line = '', title = 'Round over', opt = {}) { // opt.below: card under the board; opt.first: extra main button
      if (!c.alive || c.done) return; c.done = true; c.alive = false; c.off.forEach(f => f()); c.off = [];
      const k = g.id + (mode ? ':' + mode : ''); let rec = false, party = false;
      if (g.wins) { if (score) { S.best[k] = (S.best[k] || 0) + 1; ding(); party = true; } }
      else if (score != null) { const o = S.best[k]; rec = o == null || (g.low ? score < o : score > o); if (rec) S.best[k] = score; rec = rec && (g.low || score > 0); if (rec) { ding(); party = true; } S.hist[k] = [...(S.hist[k] || []), { t: Date.now(), s: score }].slice(-15); }
      logPlay(g);
      const h = (g.wins ? [] : S.hist[k] || []).slice(-10).map(e => e.s), mx = Math.max(1, ...h), nx = nextPick(g);
      setTimeout(() => { if (live !== c) return; // moved on already
      const o = c.over(`<h2>${rec ? 'New best' : title}</h2>${score != null && !g.wins ? `<div class="n">${show(g, score)}</div>` : ''}<p>${line}</p>${g.wins ? `<p>Wins so far: ${S.best[k] || 0}</p>` : ''}${h.length > 2 ? `<div class="bars" aria-hidden="true">${h.map(v => `<i style="height:${Math.max(6, v / mx * 100)}%"></i>`).join('')}</div><p>Your last ${h.length} rounds${g.low ? ' (shorter is better)' : ''}</p>` : ''}`,
        [opt.first && [...opt.first, 1], ['Play again', () => run(g), !opt.first], [nx ? 'Next: ' + nx.name : 'All games', () => location.hash = nx ? nx.id : ''], !opt.below && ['See the board', () => { o.hidden = true; const b = el('button', 'back', 'Show result'); b.onclick = () => { b.remove(); o.hidden = false; }; stage.append(b); b.focus({ preventScroll: true }); }]]);
      if (opt.below) { o.classList.add('below'); $('.tools', stage)?.remove(); $('.moves', stage)?.after(o); o.scrollIntoView({ block: 'nearest', behavior: calmMotion ? 'auto' : 'smooth' }); }
      anim(o.firstChild, [{ opacity: 0, transform: 'translateY(40px) scale(.94)' }, { opacity: 1, transform: 'none' }], 420, 'cubic-bezier(.2,1.3,.4,1)'); if (score > 0 && !g.wins && !g.fmt) countUp($('.n', o), score, 700, v => show(g, v)); $('.bars', o)?.querySelectorAll('i').forEach((b, i) => anim(b, [{ transform: 'scaleY(0)' }, { transform: 'none' }], 300, 'ease-out', { delay: 200 + i * 40, fill: 'backwards' })); if (party) { confetti(); if (rec) fireworks(o.firstChild); } }, opt.below ? 0 : 650);
    } };
  g.start(c);
  /* boards build themselves square by square */
  const bd = $('.board:not(.chess):not(.jam):not(.dots)', stage); if (bd && live === c) { const w = Math.round(Math.sqrt(bd.children.length)) || 1; [...bd.children].slice(0, 100).forEach((e, i) => e.tagName === 'BUTTON' && anim(e, [{ scale: .3, opacity: 0 }, { scale: 1.06, opacity: 1, offset: .75 }, { scale: 1 }], 260, 'ease-out', { delay: (i % w + (i / w | 0)) * 22, fill: 'backwards' })); }
}

/* ---- charging: one game from each shelf, or the matching round of Today's five ---- */
const dayPlays = (d = dayKey()) => S.days[d] || {};
const filled = (cat, d) => S.daily[d || dayKey()]?.[cat] != null || GAMES.some(g => g.cat === cat && dayPlays(d)[g.id]);
function todays() { let h = 7; for (const ch of dayKey()) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return Object.keys(CATS).map((c, i) => { const l = GAMES.filter(g => g.cat === c && !g.long); return l[((h >>> i * 3) + h % 97) % l.length]; }); }
function nextPick(cur) { return todays().find(g => g.cat !== cur.cat && !filled(g.cat)) || null; }
