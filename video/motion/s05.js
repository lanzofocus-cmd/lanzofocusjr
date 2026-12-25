// "You lived one day, 365 times": one calendar of 365 squares carries the whole film. Red = the same day on repeat,
// gold = a day you remember. Shared parts (you, captions, compositor) are in common.js.
'use strict';
const RED_WORDS = new Set(['365', 'one', 'march', 'nothing', 'tomorrow', 'same', 'disappeared', 'remember', 'trip', 'first', 'anyway', 'have', 'different', 'other', 'call', 'walk', 'again', 'back']);
const CHUNK_SIZES = { 0: [3, 4], 1: [4, 2], 2: [3, 4, 4, 2], 3: [1], 4: [4, 3, 4, 2, 3], 5: [4, 4, 4, 4, 4, 4], 6: [5, 3, 2, 3, 5, 4], 7: [3, 4, 5], 8: [4, 4, 2, 3], 9: [5, 5, 4, 4], 10: [4, 2], 11: [5, 3, 3], 12: [5, 2] };

// ------------------------------------------------------------------ the calendar
const PT = 36, CS = 29, MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const MLEN = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
function makeCal(firstDow) {
  const cells = [], labels = []; let dow = firstDow, y = 318;
  for (let q = 0; q < 4; q++) {
    let rows = 0;
    for (let k = 0; k < 3; k++) {
      const m = q * 3 + k, x0 = 120 + k * (7 * PT + 42);
      labels.push({ s: MONTHS[m], x: x0, y: y + 14 });
      let row = 0;
      for (let d = 1; d <= MLEN[m]; d++) {
        cells.push({ x: x0 + dow * PT + PT / 2, y: y + 44 + row * PT + PT / 2, m, d, dow });
        dow = (dow + 1) % 7; if (dow === 0 && d < MLEN[m]) row++;
      }
      rows = Math.max(rows, row + 1);
    }
    y += 44 + rows * PT + 22;
  }
  return { cells, labels };
}
const Y1 = makeCal(4), Y2 = makeCal(5);         // 2026 starts on a Thursday, 2027 on a Friday
const TUE = 68, GOLD = 198, TMRW = 180;         // second Tuesday of March; the day you remember; tomorrow
function view(L, cx, cy, s, fn, sx = 540, sy = 740) {   // camera: world point (cx, cy) shown at screen (sx, sy)
  for (const c of [L.b, L.f]) { c.save(); c.translate(sx, sy); c.scale(s, s); c.translate(-cx, -cy); }
  fn(); L.b.restore(); L.f.restore();
}
function square(L, x, y, size, o = {}) {        // one day
  const a = o.a === undefined ? 1 : o.a; if (a <= .004 || size <= .1) return;
  const r = size * .2, lw = o.lw || size * .075, c = o.color || C.white;
  if (o.fill) alpha(L.b, a, () => fillR(L.b, x - size / 2, y - size / 2, size, size, r, o.fill));
  if (o.glow) alpha(L.f, a, () => fillR(L.f, x - size / 2, y - size / 2, size, size, r, o.glow));
  alpha(L.f, a, () => strokeR(L.f, x - size / 2, y - size / 2, size, size, r, c, lw));
  if (o.face) alpha(L.f, a, () => {
    for (const d of [-1, 1]) dot(L.f, x + d * size * .17, y - size * .08, size * .055, c);
    L.f.fillStyle = c; L.f.fillRect(x - size * .15, y + size * .15, size * .3, size * .06);
  });
}
function monthLabels(L, cal, a) { alpha(L.f, a, () => cal.labels.forEach(l => text(L.f, l.s, l.x + 3, l.y, 25, { align: 'left', w: 800, color: C.dim }))); }
function topLine(L, big, small, o = {}) {       // counter above the calendar
  const w1 = measure(L.f, big, 84, 900), w2 = measure(L.f, small, 40, 700), x = 540 - (w1 + 18 + w2) / 2;
  alpha(L.f, o.a === undefined ? 1 : o.a, () => {
    text(L.f, big, x, 252, 84, { align: 'left', w: 900, color: o.color || C.white });
    text(L.f, small, x + w1 + 18, 264, 40, { align: 'left', w: 700, color: C.dim });
  });
}
const RF = 'rgba(255,74,61,.2)', WF = 'rgba(255,246,238,.14)', GF = 'rgba(255,200,77,.95)';

// ------------------------------------------------------------------ 0-1: 365 squares become one, stamped 365 times
function year(L, t, T) {
  const live = lerp(38, 365, eio(prog(T, 0, 1.9))), c0 = S.one, back0 = S.times0, back1 = S.times1;
  const z = eo(prog(T, 0, 1.5)), s = lerp(2.7, 1, z), cx = lerp(300, 540, z), cy = lerp(430, 740, z);
  const n = T < back0 ? 0 : lerp(1, 365, prog(T, back0, back1 - back0));
  if (T < c0) topLine(L, String(Math.floor(live)), 'days this year', { a: prog(T, .35, .3) });
  else if (T < back0) topLine(L, '1', 'day', { color: C.red });
  else topLine(L, String(Math.floor(n)), 'times', { color: C.red });
  view(L, cx, cy, s, () => {
    monthLabels(L, Y1, (1 - prog(T, c0, .2)) + prog(T, back0, .6));
    Y1.cells.forEach((c, i) => {
      if (T < c0 + .75) {
        const p = eio(prog(T, c0 + rnd(i, 7) * .18, .42)); if (p >= 1) return;
        const on = i < live, hot = on ? Math.exp(-Math.max(0, live - i) / 14) : 0;
        square(L, lerp(c.x, 540, p), lerp(c.y, 740, p), CS, { a: on ? 1 : .22, fill: on ? WF : null, glow: hot > .05 && T < 2 ? `rgba(255,246,238,${hot * .9})` : null });
      }
      if (T >= back0 && i < n) {                 // stamped back, all the same
        const p = eo(prog(T, back0 + (back1 - back0) * i / 365, .3));
        square(L, lerp(540, c.x, p), lerp(740, c.y, p), lerp(90, CS, p), { color: C.red, fill: RF, face: true });
      }
    });
  });
  const p = pop(T, c0 + .3, .4) * (1 - eio(prog(T, back1 - .25, .3)));
  if (p > 0) {
    const hit = T >= back0 && T < back1 ? 1 + .05 * Math.abs(Math.sin(T * 38)) : 1;
    for (const c of [L.b, L.f]) { c.save(); c.translate(540, 740); c.scale(p * hit, p * hit); c.translate(-540, -740); }
    fillR(L.b, 370, 570, 340, 340, 62, '#1a0c09'); strokeR(L.f, 370, 570, 340, 340, 62, C.red, 11);
    you(L, 540, 735, 88, 'bored', T);
    L.b.restore(); L.f.restore();
  }
}
// ------------------------------------------------------------------ 2-3: dive to the second Tuesday of March: empty
function dayBox(L, label, color, a = 1, lw = 9) {
  alpha(L.b, a, () => fillR(L.b, 160, 330, 760, 760, 120, 'rgba(18,10,7,.9)'));
  alpha(L.f, a, () => { strokeR(L.f, 160, 330, 760, 760, 120, color, lw); if (label) text(L.f, label, 540, 268, 54, { w: 900, color }); });
}
function dive(L, t, T) {
  const c = Y1.cells[TUE], a = eio(prog(T, S.what, .9)), b = eio(prog(T, S.march, .62)), full = 760 / CS;
  const s = Math.exp(lerp(lerp(0, Math.log(3.1), a), Math.log(full), b));
  const mx = c.x + lerp(20, 0, b), my = c.y + lerp(30, 0, b), k = Math.max(a, b);
  const cx = lerp(540, mx, eio(prog(T, S.what, .8))), cy = lerp(740, my, eio(prog(T, S.what, .8)));
  const red = 1 - prog(T, S.what - .3, .4);
  const inBox = prog(T, S.march + .55, .15);
  if (inBox < 1) view(L, cx, cy, s, () => {
    monthLabels(L, Y1, 1);
    alpha(L.f, a * (1 - b), () => 'SMTWTFS'.split('').forEach((ch, i) => text(L.f, ch, Y1.labels[2].x + i * PT + PT / 2, Y1.labels[2].y + 22, 11, { w: 800, color: i === 2 ? C.white : C.dim })));
    Y1.cells.forEach((q, i) => {
      if (Math.abs(q.x - cx) * s > 900 || Math.abs(q.y - cy) * s > 1500) return;
      const hit = i === TUE && T > S.tuesday + .22, first = i === TUE - 7 && T > S.tuesday - .1 && T < S.tuesday + .22, m = q.m === 2;
      square(L, q.x, q.y, CS, { color: red > .5 ? C.red : C.white, fill: red > .5 ? RF : hit ? '#120a07' : WF, face: red > .5, a: lerp(1, i === TUE ? 1 : m ? .55 : .25, a), glow: first ? 'rgba(255,246,238,.75)' : null, lw: hit ? lerp(3.4, .5, b) : CS * .07 });
      if (m && a > .4 && !(i === TUE && b > .2)) text(L.f, String(q.d), q.x, q.y + .5, 12, { w: 700, color: hit || first ? C.white : C.dim, alpha: a });
    });
  }, 540, lerp(740, 710, k));
  if (inBox > 0) {
    dayBox(L, 'TUESDAY, MARCH 10', C.white, inBox);
    const q = prog(T, S.march + .75, .25);
    text(L.f, 'What I did:', 236, 440, 50, { align: 'left', w: 700, color: C.dim, alpha: q });
    if (q > 0 && ((T - S.march) * 1.9) % 1 < .55) L.f.fillStyle = C.white, L.f.fillRect(238, 520, 7, 76);
  }
}
// ------------------------------------------------------------------ 4: the loop: wake, phone, tomorrow, again
function angle(T) {   // where "you" is on the ring, in turns (0 = top)
  const A = S.woke, B = S.phone, E = S.start;
  if (T < A) return lerp(-.17, 0, eio(prog(T, A - .3, .3)));
  if (T < B) return lerp(0, 1 / 3, eio(prog(T, B - .45, .45)));
  if (T < E) return lerp(1 / 3, 2 / 3, eio(prog(T, E - .4, .4)));
  const u = Math.max(0, T - S.laps); return 2 / 3 + u * .55 + u * u * u * 1.05;
}
function loop(L, t, T) {
  const th = angle(T), laps = Math.max(0, Math.floor(th + 1e-6)), R = 235, cx = 540, cy = 705, out = eio(prog(T, S.pull, .55)), spin = prog(T, S.laps, 1.2);
  const s = Math.exp(lerp(0, Math.log(CS / 760), out)), c = Y1.cells[TUE];
  if (out > 0) {                                  // pull out: the same square, everywhere
    const full = 760 / CS * s; view(L, lerp(c.x, 540, out), lerp(c.y, 740, out), full, () => {
      monthLabels(L, Y1, out);
      Y1.cells.forEach((q, i) => { if (Math.abs(q.x - lerp(c.x, 540, out)) * full < 800) square(L, q.x, q.y, CS, { color: C.red, fill: RF, face: true }); });
    }, 540, lerp(710, 740, out));
    if (out > .45) return;
  }
  alpha(L.b, 1 - out * 2.2, () => alpha(L.f, 1 - out * 2.2, () => {
    for (const k of [L.b, L.f]) { k.save(); k.translate(540, 710); k.scale(s, s); k.translate(-540, -710); }
    const day = 9 + laps, d = Y1.cells[59 + day] || Y1.cells[364], NAMES = ['SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY'];
    dayBox(L, `${NAMES[d.dow]}, ${['MARCH', 'APRIL'][d.m - 2] || 'MAY'} ${d.d}`, T > S.start ? C.red : C.white);
    const at3 = i => { const a = (i / 3) * TAU - Math.PI / 2; return [cx + Math.cos(a) * R, cy + Math.sin(a) * R]; };
    const drawn = clamp(th + .17, 0, 1);
    halo(L.f, k => k.arc(cx, cy, R, 0, TAU), { w: 5, color: C.faint, halo: 0 });
    if (drawn > 0) halo(L.f, k => k.arc(cx, cy, R, -Math.PI / 2 - .17 * TAU, -Math.PI / 2 + (drawn - .17) * TAU), { w: 9, color: C.red });
    const times = [S.woke, S.phone - .12, S.start];
    for (let i = 0; i < 3; i++) {
      const p = pop(T, times[i]); if (p <= 0) continue;
      const near = Math.exp(-Math.pow((((th - i / 3) % 1 + 1.5) % 1 - .5) * 9, 2)), [x, y] = at3(i);
      const ox = [0, 92, 24][i], oy = [-40, 30, 150][i];
      for (const k of [L.b, L.f]) { k.save(); k.translate(x + ox, y + oy); k.scale(p * (1 + .12 * near), p * (1 + .12 * near)); }
      if (i === 0) { fillR(L.b, -62, -62, 124, 124, 62, '#1a100c'); clock(L.f, 0, 0, 58, 420); for (const d of [-1, 1]) seg(L.f, d * 40, -58, d * 60, -40, { w: 12 }); }
      if (i === 1) { fillR(L.b, -48, -84, 96, 168, 22, '#1a100c'); strokeR(L.f, -48, -84, 96, 168, 22, C.white, 6); for (let j = 0; j < 3; j++) fillR(L.f, -30, -58 + ((j * 44 - T * 90) % 132 + 132) % 132 * .85, 60, 26, 7, 'rgba(255,246,238,.55)'); }
      if (i === 2) { fillR(L.b, -128, -52, 256, 104, 40, '#fff3e8'); text(L.b, 'tomorrow', 0, 3, 48, { w: 900, color: C.ink }); }
      L.b.restore(); L.f.restore();
    }
    const n = spin > 0 ? 7 : 1, v = T > S.laps ? .55 + 3.15 * Math.pow(T - S.laps, 2) : 0;
    for (let j = n - 1; j >= 0; j--) {
      const a = (th - j * v * .014) * TAU - Math.PI / 2, x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * R;
      if (j) alpha(L.f, .32 * (1 - j / n) * spin, () => dot(L.f, x, y, 44, C.red)); else you(L, x, y, 50 * pop(T, S.there - .12), T > S.start ? 'tired' : 'bored', T);
    }
    text(L.f, laps < 1 ? 'DAY 1' : `DAY ${laps + 1}`, cx, cy, 62, { w: 900, color: C.red, alpha: prog(T, S.start, .2) });
    L.b.restore(); L.f.restore();
  }));
}
// ------------------------------------------------------------------ 5: the squares slide into one line, and it goes out
function blur(L, t, T) {
  const gone = eio(prog(T, S.whole, S.gone + .25 - S.whole)), x0 = 150, x1 = 760, y1 = 640;
  monthLabels(L, Y1, 1 - prog(T, S.blur, .2));
  if (gone < 1) Y1.cells.forEach((c, i) => {
    const u = i / 364, p = eio(prog(T, S.blur + rnd(i, 3) * .25, .75)), size = lerp(CS, 13, p); if (p >= 1) return;
    square(L, lerp(c.x, lerp(x0, x1, u), p), lerp(c.y, y1, p), size, { color: C.red, fill: RF, face: p < .4, a: 1 - prog(p, .8, .2) * .6 });
  });
  const la = prog(T, S.blur + .55, .35), xs = lerp(x0, x1, gone);
  if (la > 0 && gone < .995) alpha(L.f, la * (1 - gone * .3), () => seg(L.f, xs, y1, x1, y1, { w: lerp(13, 5, gone), color: C.red }));
  alpha(L.f, prog(T, S.look, .3), () => {
    text(L.f, 'JANUARY', x0, y1 - 62, 38, { align: 'left', w: 800, color: C.dim, alpha: 1 - gone * 1.6 });
    text(L.f, 'NOW', 860, y1 - 170, 38, { w: 800, color: C.dim });
  });
  const p = pop(T, S.look); if (p > 0) you(L, 860, y1, 84 * p, T > S.gone - .1 ? 'sad' : 'neutral', T);
}
// ------------------------------------------------------------------ 6: one gold day, opened up
function clipBox(L, fn) { for (const c of [L.b, L.f]) { c.save(); rrect(c, 166, 336, 748, 748, 114); c.clip(); } fn(); L.b.restore(); L.f.restore(); }
function trip(L, T) {
  const { b, f } = L, hy = 690;
  circle(f, 540, hy - 95, 74, { w: 7, color: C.gold }); for (let i = -4; i <= 4; i++) { const a = -Math.PI / 2 + i * .34; seg(f, 540 + Math.cos(a) * 105, hy - 95 + Math.sin(a) * 105, 540 + Math.cos(a) * 138, hy - 95 + Math.sin(a) * 138, { w: 6, color: C.gold }); }
  for (const pts of [[[140, hy], [280, 560], [380, hy - 10]], [[700, hy - 10], [820, 540], [960, hy]]]) { b.beginPath(); b.moveTo(...pts[0]); b.lineTo(...pts[1]); b.lineTo(...pts[2]); b.closePath(); b.fillStyle = '#1a100c'; b.fill(); drawOn(f, pts, 1, { w: 6 }); }
  seg(f, 140, hy, 940, hy, { w: 5 });
  drawOn(f, [[520, hy], [230, 1100]], 1, { w: 7 }); drawOn(f, [[560, hy], [850, 1100]], 1, { w: 7 });
  for (let i = 0; i < 6; i++) { const u = ((i / 6 + T * .9) % 1), v = u * u, v2 = Math.pow(Math.min(1, u + .07), 2); seg(f, 540, hy + v * 420, 540, hy + v2 * 420, { w: 3 + v * 12, halo: 0, color: C.dim }); }
  const y = 925 + Math.sin(T * 16) * 3;           // little car seen from behind
  you(L, 540, y - 70, 58, 'happy', T, { arms: 'up' });
  fillR(b, 420, y - 22, 240, 108, 34, '#241712'); strokeR(f, 420, y - 22, 240, 108, 34, C.white, 7);
  for (const d of [-1, 1]) { fillR(f, 540 + d * 82 - 20, y + 10, 40, 22, 9, C.gold); fillR(f, 540 + d * 78 - 24, y + 86, 48, 30, 9, C.white); }
}
function bike(L, t, T) {
  const { b, f } = L, w = Math.sin(T * 9) * .09 * Math.exp(-t * .9), gy = 965;
  seg(f, 140, gy, 940, gy, { w: 6 });
  for (let i = 0; i < 6; i++) { const x = 1000 - ((i * 170 + T * 420) % 1020); seg(f, x, gy + 42, x + 70, gy + 42, { w: 5, color: C.faint, halo: 0 }); }
  for (const c of [b, f]) { c.save(); c.translate(540, gy); c.rotate(w); c.translate(-540, -gy); }
  for (const x of [415, 665]) { circle(f, x, gy - 86, 80, { w: 8 }); for (let i = 0; i < 4; i++) { const a = T * 7 + i * Math.PI / 4; seg(f, x - Math.cos(a) * 74, gy - 86 - Math.sin(a) * 74, x + Math.cos(a) * 74, gy - 86 + Math.sin(a) * 74, { w: 2.5, halo: 0, color: C.dim }); } }
  drawOn(f, [[415, gy - 86], [490, gy - 210], [628, gy - 210], [530, gy - 86], [415, gy - 86]], 1, { w: 9, color: C.gold }); drawOn(f, [[530, gy - 86], [482, gy - 232]], 1, { w: 9, color: C.gold });
  drawOn(f, [[665, gy - 86], [620, gy - 262], [580, gy - 274]], 1, { w: 9, color: C.gold }); seg(f, 446, gy - 236, 520, gy - 236, { w: 14 });
  you(L, 490, gy - 330, 86, t < .35 ? 'wow' : 'happy', T, { arms: 'wide' });
  b.restore(); f.restore();
}
function jump(L, T) {
  const { b, f } = L, wy = 940, p = prog(T, S.did, S.splash - S.did), up = prog(T, S.splash + .22, .35);
  drawOn(f, [[250, 1100], [250, 600]], 1, { w: 10 }); drawOn(f, [[330, 1100], [330, 600]], 1, { w: 10 });
  for (let y = 660; y < 1060; y += 62) seg(f, 250, y, 330, y, { w: 6, halo: 0 });
  const bend = p > 0 ? Math.sin(prog(T, S.did, .7) * 22) * 18 * (1 - prog(T, S.did, .7)) : Math.sin(T * 30) * 2.5;
  halo(f, k => { k.moveTo(160, 596); k.lineTo(340, 596); k.quadraticCurveTo(450, 596, 540, 596 + bend); }, { w: 14 });
  if (p <= 0) you(L, 492 + Math.sin(T * 47) * 5, 498, 78, 'wow', T);
  else if (p < 1) you(L, lerp(492, 720, p), 498 - Math.sin(p * Math.PI) * 150 * (1 - p * .4) + p * p * (wy - 498), 78, 'strain', T, { arms: 'up', rot: p * TAU });
  else if (up > 0) you(L, 720, wy + 70 - eob(up) * 92 + Math.sin(T * 5) * 7, 78, 'happy', T, { arms: 'up' });
  b.fillStyle = 'rgba(60,36,20,.9)'; b.beginPath(); b.moveTo(140, 1100); for (let x = 140; x <= 940; x += 20) b.lineTo(x, wy + 12 + Math.sin(x * .03 + T * 5) * 10); b.lineTo(940, 1100); b.fill();
  for (let j = 0; j < 3; j++) halo(f, k => { for (let x = 140; x <= 940; x += 16) k[x === 140 ? 'moveTo' : 'lineTo'](x, wy + 12 + j * 46 + Math.sin(x * .03 + T * (5 - j) + j) * 10); }, { w: 7 - j * 1.5, color: j ? C.dim : C.white, halo: j ? 0 : .15 });
  const s = T - S.splash; if (s > 0 && s < 1) for (let i = 0; i < 26; i++) { const vx = (rnd(i, 31) - .5) * 620, vy = -380 - rnd(i, 32) * 640; dot(f, 720 + vx * s, wy + vy * s + 1500 * s * s, 5 + rnd(i, 33) * 9, i % 3 ? C.white : C.gold); }
}
function remember(L, t, T) {
  const p0 = pop(T, S.oneday, .5), open = eio(prog(T, S.trip - .32, .34));
  if (open <= 0) {
    const s = 150 * p0 * (1 + .05 * Math.sin(T * 6)); if (p0 <= 0) return;
    for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + T * .5, r = 140 + 12 * Math.sin(T * 4 + i); seg(L.f, 540 + Math.cos(a) * r, 710 + Math.sin(a) * r, 540 + Math.cos(a) * (r + 34), 710 + Math.sin(a) * (r + 34), { w: 6, color: C.gold }); }
    square(L, 540, 710, s, { color: C.gold, glow: GF }); ripple(L.f, 540, 710, T, S.oneday, { color: C.gold, r0: 90, r1: 420 }); return;
  }
  const sc = lerp(.2, 1, open);
  for (const c of [L.b, L.f]) { c.save(); c.translate(540, 710); c.scale(sc, sc); c.translate(-540, -710); }
  dayBox(L, '', C.gold, 1, 11);
  clipBox(L, () => { if (T < S.first) trip(L, T); else if (T < S.scared) bike(L, T - S.first, T); else jump(L, T); });
  for (const t0 of [S.trip, S.first, S.scared]) if (T >= t0 && T < t0 + .16) alpha(L.f, .55 * (1 - prog(T, t0, .16)), () => fillR(L.f, 160, 330, 760, 760, 120, C.gold));
  L.b.restore(); L.f.restore();
}
// ------------------------------------------------------------------ 7: the drop: hundreds of grey days, one gold
function drop(L, t, T) {
  const c = Y1.cells[GOLD], z = eo(prog(T, S.drop, .75)), s = Math.exp(lerp(Math.log(760 / CS), 0, z)), keep = eio(prog(T, S.still, .7));
  const cx = c.x + (540 - c.x) * z / s, cy = c.y + (740 - c.y) * z / s, sy = lerp(710, 740, z);
  view(L, cx, cy, s, () => {
    monthLabels(L, Y1, 1 - keep);
    Y1.cells.forEach((q, i) => {
      if (i === GOLD || Math.abs(q.x - cx) * s > 700 || Math.abs(q.y - cy) * s > 1200) return;
      square(L, q.x, q.y + keep * keep * (120 + 380 * rnd(i, 41)), CS, { a: .42 * (1 - keep), fill: 'rgba(255,246,238,.12)' });
    });
    const gx = lerp(c.x, 540, keep), gy = lerp(c.y, 700, keep), size = CS * (1 + .12 * Math.sin(T * 6)) * lerp(1.25, 9, eob(keep, 1.2)) * lerp(.8, 1, z);
    for (let i = 0; i < 14; i++) { const a = i / 14 * TAU + T * .4, r = size * .82 + 6 + 3 * Math.sin(T * 5 + i); seg(L.f, gx + Math.cos(a) * r, gy + Math.sin(a) * r, gx + Math.cos(a) * (r + 16 + size * .16), gy + Math.sin(a) * (r + 16 + size * .16), { w: 3.5 + keep * 4, color: C.gold }); }
    square(L, gx, gy, size, { color: C.gold, glow: GF });
    if (keep > .5) alpha(L.f, prog(keep, .5, .4), () => { const e = { w: 11, color: C.ink, halo: 0 }; for (const d of [-1, 1]) halo(L.f, k => k.arc(gx + d * 46, gy - 14, 20, Math.PI * 1.1, Math.PI * 1.9), e); halo(L.f, k => { k.moveTo(gx - 48, gy + 34); k.quadraticCurveTo(gx, gy + 88, gx + 48, gy + 34); }, e); });
    ripple(L.f, gx, gy, T, S.drop + .1, { color: C.gold, r0: 30, r1: 760, dur: 1.1 }); ripple(L.f, gx, gy, T, S.still + .3, { color: C.gold, r0: 120, r1: 560 });
  }, 540, sy);
  const tag = (i, t0, color, dx, dy) => {
    const p = pop(T, t0) * (1 - prog(T, S.still - .05, .2)), q = Y1.cells[i]; if (p <= 0) return;
    drawOn(L.f, [[q.x, q.y], [q.x + dx, q.y + dy]], p, { w: 5, color });
    at(L.f, q.x + dx, q.y + dy, p, 0, () => pill(L.f, 0, 0, '24 hours', { size: 46, fill: C.ink, stroke: color, color, lw: 5 }));
  };
  tag(40, S.same, C.white, -10, -112); tag(GOLD, S.same + .28, C.gold, 190, 130);
}
// ------------------------------------------------------------------ 8: the big list crumbles, one square is enough
let SNAP = null;
const RES = ['Wake up at 5', 'Gym every day', 'New diet', 'Learn Spanish', 'Quit sugar', 'Read 50 books'];
function resList(L, T, shown) {
  card(L, 540, 720, 700, 800); text(L.f, 'NEW YEAR, NEW LIFE', 540, 398, 52, { w: 900 });
  seg(L.f, 240, 452, 840, 452, { w: 3, color: C.faint, halo: 0 });
  RES.forEach((r, i) => alpha(L.f, shown ? 1 : prog(T, S.forget + .1 + i * .13, .15), () => { const y = 530 + i * 98; strokeR(L.f, 250, y - 28, 56, 56, 14, C.dim, 4); text(L.f, r, 338, y + 2, 48, { align: 'left', w: 700 }); }));
}
const WX = i => 540 + (i - 3) * 114;
function weekRow(L, y, gold, T, t0, a = 1) {
  for (let i = 0; i < 7; i++) { const g = i === gold ? pop(T, t0) : 0; square(L, WX(i), y - (g ? 20 * Math.sin(Math.PI * prog(T, t0, .35)) : 0), 92 * (g ? lerp(1, 1.12, g) : 1), { a: g ? 1 : a * .55, color: g ? C.gold : C.white, fill: WF, glow: g ? GF : null, lw: 5 }); }
  if (gold >= 0) ripple(L.f, WX(gold), y, T, t0, { color: C.gold, r0: 50, r1: 190, n: 2 });
}
function january(L, t, T) {
  const k = T - S.crumble;
  if (k < 0) resList(L, T); else if (k < 1.1) {
    if (!SNAP) { SNAP = layer(); const q = layer(); resList({ b: SNAP, f: q }, T, true); SNAP.drawImage(q.canvas, 0, 0); }
    const n = 7, m = 9, w = 720 / n, h = 820 / m;
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) {
      const id = j * n + i, d = Math.max(0, k - (m - j) * .025 - rnd(id, 51) * .1), x = 180 + i * w, y = 310 + j * h;
      at(L.f, x + w / 2 + (rnd(id, 52) - .5) * 420 * d, y + h / 2 + 2300 * d * d, 1, (rnd(id, 53) - .5) * 7 * d, () => alpha(L.f, 1 - d * 1.6, () => L.f.drawImage(SNAP.canvas, x, y, w, h, -w / 2, -h / 2, w, h)));
    }
  }
  const a = prog(T, S.startw + .2, .3); if (a > 0) alpha(L.f, a, () => alpha(L.b, a, () => weekRow(L, 700, 3, T, S.diff)));
}
// ------------------------------------------------------------------ 9: three small different days
function house(f, x, y, s, color) { drawOn(f, [[x - s, y], [x, y - s * .85], [x + s, y]], 1, { w: 8, color }); drawOn(f, [[x - s * .75, y - 6], [x - s * .75, y + s * .8], [x + s * .75, y + s * .8], [x + s * .75, y - 6]], 1, { w: 8, color }); strokeR(f, x - s * .2, y + s * .25, s * .4, s * .55, 6, color, 6); }
function road(L, t, T) {
  const f = L.f, p = eio(prog(T, S.other - .05, 1.15)), bez = (u, a, b, c, d) => (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * d;
  const pt = u => [bez(u, 330, 330, 960, 800), bez(u, 1090, 800, 860, 505)], old = [[330, 1090], [330, 460], [640, 460]];
  halo(f, k => { k.moveTo(...old[0]); k.lineTo(330, 560); k.quadraticCurveTo(330, 440, 450, 440); k.lineTo(690, 440); }, { w: 58, color: 'rgba(255,246,238,.13)', halo: 0 });
  halo(f, k => { k.moveTo(...old[0]); k.lineTo(330, 560); k.quadraticCurveTo(330, 440, 450, 440); k.lineTo(690, 440); }, { w: 5, color: C.dim, halo: 0, dash: [26, 26] });
  text(f, 'every day', 360, 372, 40, { w: 700, color: C.dim });
  const pts = []; for (let i = 0; i <= 50; i++) pts.push(pt(i / 50));
  drawOn(f, pts, 1, { w: 5, color: C.faint, halo: 0 }); drawOn(f, pts, p, { w: 15, color: C.gold });
  house(f, 800, 400, 92, p > .97 ? C.gold : C.white);
  for (const [x, y] of [[520, 640], [470, 760], [880, 860], [760, 980]]) { circle(f, x, y, 34, { w: 5, color: C.dim }); seg(f, x, y + 34, x, y + 78, { w: 5, color: C.dim, halo: 0 }); }
  const q = pt(p); you(L, q[0], q[1], 60, p > .15 ? 'happy' : 'neutral', T);
}
function call(L, t, T) {
  const { b, f } = L, sh = Math.sin(T * 60) * 7 * (T < S.miss ? 1 : 0), up = T >= S.miss + .1;
  for (const c of [b, f]) { c.save(); c.translate(540 + sh, 720); c.rotate(sh * .003); c.translate(-540, -720); }
  fillR(b, 300, 300, 480, 840, 78, '#0b0706'); strokeR(f, 300, 300, 480, 840, 78, C.white, 7); fillR(b, 470, 330, 140, 38, 19, '#000');
  circle(f, 540, 560, 104, { w: 7, color: C.gold }); heart(f, 540, 570, 120, C.gold);
  text(f, 'Someone you miss', 540, 735, 44, { w: 800 }); text(f, up ? '0:01' : 'calling...', 540, 795, 36, { w: 600, color: up ? C.gold : C.dim });
  dot(f, 540, 985, 66, up ? C.gold : C.green); halo(f, k => k.arc(540, 1022, 44, Math.PI * 1.22, Math.PI * 1.78), { w: 17, color: C.ink, halo: 0 });
  b.restore(); f.restore();
  for (let i = 0; i < 3; i++) ripple(f, 540, 560, T, S.call + i * .5, { n: 1, r0: 110, r1: 330, color: C.gold });
}
function door(L, t, T) {
  const { b, f } = L, o = eio(prog(T, S.walk + .1, .55)), g = eio(prog(T, S.walk + .5, 1.15)), x0 = 370, x1 = 710, y0 = 420, y1 = 1030;
  seg(f, 150, y1, 930, y1, { w: 6 });
  if (o > 0) { const gr = b.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, '#ffd97a'); gr.addColorStop(1, '#c98a20'); alpha(b, o, () => { b.fillStyle = gr; b.fillRect(x0, y0, x1 - x0, y1 - y0); b.beginPath(); b.moveTo(x0, y1); b.lineTo(x1, y1); b.lineTo(x1 + 130, y1 + 90); b.lineTo(x0 - 130, y1 + 90); b.fillStyle = 'rgba(255,200,77,.3)'; b.fill(); }); }
  strokeR(f, x0, y0, x1 - x0, y1 - y0, 8, C.white, 10);
  const w = (x1 - x0) * Math.cos(o * 1.25), sk = Math.sin(o * 1.25) * 70;    // the door swings on its left hinge
  b.beginPath(); b.moveTo(x0, y0); b.lineTo(x0 + w, y0 - sk * .4); b.lineTo(x0 + w, y1 + sk); b.lineTo(x0, y1); b.closePath(); b.fillStyle = '#1c120e'; b.fill();
  drawOn(f, [[x0, y0], [x0 + w, y0 - sk * .4], [x0 + w, y1 + sk], [x0, y1]], 1, { w: 8 }); dot(f, x0 + w * .84, 735, 13);
  strokeR(f, 420, 315, 240, 78, 16, C.gold, 5); text(f, 'CLASS', 540, 356, 50, { w: 900, color: C.gold });
  you(L, lerp(870, 555, g), lerp(960, 940, g) - Math.abs(Math.sin(g * 14)) * 20, lerp(76, 58, g), g > .1 ? 'happy' : 'neutral', T, { color: g > .75 ? C.ink : C.white });
}
// ------------------------------------------------------------------ 10-13
function weeks(L, t, T) { weekRow(L, 440, 3, T, -9); weekRow(L, 590, 5, T, S.again); weekRow(L, 740, 1, T, S.next); weekRow(L, 890, 4, T, S.week); }
const GOLDS = new Set(Array.from({ length: 52 }, (_, w) => w * 7 + Math.floor(rnd(w, 61) * 7)));
function nextYear(L, t, T) {
  const z = eo(prog(T, S.because - .1, 1)), s = lerp(2.2, 1, z), dv = eio(prog(T, S.tom - .75, .75)), c = Y2.cells[TMRW], fade = eio(prog(T, S.so, .7));
  const lit = lerp(0, 440, prog(T, S.because + .1, 1.85)), n = [...GOLDS].filter(i => i < lit).length, full = 760 / CS, sc = Math.exp(lerp(Math.log(s), Math.log(full), dv));
  const inBox = prog(T, S.tom - .1, .12);
  if (fade < 1) topLine(L, String(n), 'days worth remembering', { a: 1 - fade, color: C.gold });
  if (inBox < 1) view(L, c.x + (540 - c.x) * (1 - dv) / (sc / s), c.y + (740 - c.y) * (1 - dv) / (sc / s), sc, () => {
    monthLabels(L, Y2, 1 - fade);
    Y2.cells.forEach((q, i) => {
      const g = GOLDS.has(i) && i < lit, me = i === TMRW, a = me ? Math.max(fade, .4) : (g ? 1 : .32) * (1 - fade); if (a < .01) return;
      const hot = g ? Math.exp(-(lit - i) / 18) : 0;
      square(L, q.x, q.y, CS * (g ? 1.06 + hot * .5 : 1), { a, color: g && !me ? C.gold : C.white, fill: me ? null : 'rgba(255,246,238,.1)', glow: g && !me ? GF : null, lw: me ? lerp(CS * .075, 9 / full, dv) : undefined });
    });
  }, 540, lerp(740, 710, dv));
  if (inBox > 0) {
    const g = prog(T, S.tom + .75, .5);
    dayBox(L, '', C.white, inBox); if (g > 0) alpha(L.f, g, () => strokeR(L.f, 160, 330, 760, 760, 120, C.gold, 12));
    text(L.f, 'TOMORROW', 540, 268, 54, { w: 900, alpha: inBox, color: g > .5 ? C.gold : C.white });
    text(L.f, 'What I did:', 236, 440, 50, { align: 'left', w: 700, color: C.dim, alpha: prog(T, S.tom + .15, .25) });
    if (((T - S.tom) * 1.9) % 1 < .55) L.f.fillStyle = g > .5 ? C.gold : C.white, L.f.fillRect(238, 520, 7, 76);
  }
}
function follow(L, t, T) {
  const { b, f } = L, t0 = S.follow, tap0 = t0 + 1.15, p = pop(T, t0 - .25, .4), done = T >= tap0;
  for (const c of [b, f]) { c.save(); c.translate(540, 820); c.scale(p, p); c.translate(-540, -820); }
  card(L, 540, 820, 780, 780, { r: 56 });
  for (let i = 0; i < 7; i++) { const g = i === 3, x = 540 + (i - 3) * 88; square(L, x, 700, 68, { a: g ? 1 : .4, color: g ? C.gold : C.white, glow: g ? GF : null, lw: 5 }); }
  you(L, 540, 594 - 46 * Math.abs(Math.sin((T - t0) * 4.4)), 56, 'happy', T, { arms: 'up', color: C.gold });
  text(f, '@lanzofocusjr', 540, 850, 72, { w: 900 }); text(f, 'one different day at a time', 540, 926, 42, { w: 600, color: C.dim });
  at(b, 540, 1070, done && T < tap0 + .12 ? .93 : 1, 0, () => { fillR(b, -240, -60, 480, 120, 60, done ? C.gold : '#fff3e8'); text(b, done ? 'Following  ✓' : 'Follow', 0, 3, 56, { w: 900, color: C.ink }); });
  b.restore(); f.restore(); tap(f, 740, 1100, T, tap0); ripple(f, 540, 1070, T, tap0, { r0: 260, r1: 620, color: C.gold });
}
function overlays() {}
function buildTimeline() {
  const L = D.lines;
  S = {
    capSize: 70,
    one: cue(1, 'one') - .12, times0: L[1][4][1] - .02, times1: L[1][5][1] + .35, what: cue(2, 'what'), tuesday: cue(2, 'tuesday'), march: cue(2, 'march') - .02,
    there: cue(4, 'but'), woke: cue(4, 'woke'), phone: cue(4, 'phone'), start: cue(4, 'start'), laps: cue(4, 'tomorrow') + .45, pull: cue(5, 'the') - .15,
    blur: cue(5, 'they') - .02, look: cue(5, 'so'), whole: cue(5, 'whole'), gone: cue(5, 'disappeared'),
    now: cue(6, 'now'), oneday: cue(6, 'one') - .05, trip: cue(6, 'trip') - .06, first: cue(6, 'first') - .12, scared: cue(6, 'the') - .06, did: cue(6, 'did'), splash: cue(6, 'anyway') + .28,
    drop: D.drop, same: cue(7, 'same'), still: cue(7, 'but') - .02, forget: cue(8, 'so'), crumble: cue(8, 'january') + .5, startw: cue(8, 'start'), diff: cue(8, 'different'),
    take: cue(9, 'take') - .1, other: cue(9, 'other'), call: cue(9, 'call') - .1, miss: cue(9, 'miss'), walk: cue(9, 'walk') - .1,
    weeks: cue(10, 'then') - .1, again: cue(10, 'again'), next: cue(10, 'next'), week: cue(10, 'week'), because: cue(11, 'because'), so: cue(12, 'so'), tom: cue(12, 'tomorrow'), follow: D.end - 3.6
  };
  PANELS = [
    { s: 0, tr: 'cut', still: 1, draw: year }, { s: cue(2, "don't") - .1, tr: 'cut', still: 1, draw: dive }, { s: S.there - .15, tr: 'cut', still: 1, draw: loop }, { s: S.blur, tr: 'cut', still: 1, draw: blur },
    { s: S.now - .1, tr: 'cut', still: 1, draw: remember }, { s: S.drop, tr: 'cut', still: 1, draw: drop }, { s: S.forget - .12, tr: 'U', draw: january },
    { s: S.take, tr: 'L', draw: road }, { s: S.call, tr: 'L', draw: call }, { s: S.walk, tr: 'L', draw: door }, { s: S.weeks, tr: 'U', draw: weeks },
    { s: S.because - .1, tr: 'Z', still: 1, draw: nextYear }, { s: S.follow, tr: 'U', draw: follow }
  ];
  CHUNKS = makeChunks(); CHUNKS.forEach(c => { c.gold = c.t0 >= S.now - .05; c.plain = c.t0 >= S.because - .05 && c.t0 < S.so - .05; });
}
