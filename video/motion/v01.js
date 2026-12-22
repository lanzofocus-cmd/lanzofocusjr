// Video 336, everything after the intro (from the beat drop). One animated panel per phrase; every move is tied to
// the word the narrator says. All drawn (no photos): glowing line art, counters, gauges, phone screens, and a little
// "you" character with a face. D = data.json from motion/prep.py (word times, drop, song beats).
'use strict';
let D = null, S = null, PANELS = null, CHUNKS = null, TEAR = null;

function cue(line, word, n = 0) {
  let k = 0;
  for (const [w, t] of D.lines[line]) if (w.toLowerCase().replace(/[^a-z']/g, '') === word && k++ === n) return t;
  throw new Error('no cue ' + line + ' ' + word);
}

// ------------------------------------------------------------------ helpers for this story
// the "you" character: a glowing ball with a face and little arms. y is its centre.
function you(L, x, y, r, mood, T, o = {}) {
  const color = o.color || C.white, f = L.f, b = L.b, ctxs = b === f ? [b] : [b, f];
  for (const c of ctxs) { c.save(); c.translate(x, y); if (o.rot) c.rotate(o.rot); c.scale(o.sx || 1, o.sy || 1); }
  const lw = r * .085, ink = { w: lw * .85, color, halo: .1 }, arms = o.arms || 'down';
  if (b !== f) { f.save(); f.globalCompositeOperation = 'destination-out'; dot(f, 0, 0, r + lw * .5, '#000'); f.restore(); }
  for (const d of [-1, 1]) {
    const up = arms === 'up' || (arms === 'one' && d > 0);
    let mid = [d * r * 1.2, r * .34], tip = [d * r * 1.2, r * .66];
    if (up) { mid = [d * r * 1.26, -r * .16]; tip = [d * r * 1.42, -r * .74 + Math.sin(T * 9 + d) * r * .05]; }
    if (arms === 'wide') { mid = [d * r * 1.26, -r * .02]; tip = [d * r * 1.56, -r * .24]; }
    drawOn(f, [[d * r * .92, r * .1], mid, tip], 1, { w: lw, color });
    dot(f, tip[0], tip[1], lw * .95, color);
  }
  dot(b, 0, 0, r, '#261912');
  circle(f, 0, 0, r, { w: lw, color });
  const ex = r * .33, ey = -r * .12, er = r * .095, blink = ((T + 1.3) % 2.9) < .09;
  for (const d of [-1, 1]) {
    const px = d * ex;
    if (mood === 'happy') halo(f, k => k.arc(px, ey + er * .7, er * 1.5, Math.PI * 1.12, Math.PI * 1.88), ink);
    else if (mood === 'tired' || mood === 'bored') {
      seg(f, px - er * 1.5, ey, px + er * 1.5, ey, ink); f.beginPath(); f.arc(px + (mood === 'bored' ? er * .5 : 0), ey + lw * .35, er * 1.05, 0, Math.PI); f.fillStyle = color; f.fill();
    } else if (mood === 'strain') drawOn(f, [[px + d * er * 1.3, ey - er], [px - d * er * .8, ey], [px + d * er * 1.3, ey + er]], 1, ink);
    else if (mood === 'wow') { circle(f, px, ey, er * 1.75, ink); dot(f, px, ey, er * .75, color); }
    else if (blink) seg(f, px - er, ey, px + er, ey, ink);
    else dot(f, px, ey, er * 1.3, color);
    // eyebrows carry the mood
    if (mood === 'sad') seg(f, px - d * er * 1.5, ey - er * 3.3, px + d * er * 1.6, ey - er * 2.3, ink);
    if (mood === 'smirk') seg(f, px - d * er * 1.5, ey - er * (d > 0 ? 3.2 : 2.3), px + d * er * 1.6, ey - er * (d > 0 ? 3.7 : 2.7), ink);
  }
  const my = r * .32, mw = r * .36;
  if (mood === 'happy') { f.beginPath(); f.moveTo(-mw, my - r * .07); f.quadraticCurveTo(0, my + r * .46, mw, my - r * .07); f.closePath(); f.fillStyle = color; f.fill(); }
  else if (mood === 'smirk') halo(f, k => { k.moveTo(-mw * .7, my + r * .08); k.quadraticCurveTo(mw * .2, my + r * .18, mw * .85, my - r * .08); }, ink);
  else if (mood === 'sad') halo(f, k => { k.moveTo(-mw * .72, my + r * .14); k.quadraticCurveTo(0, my - r * .12, mw * .72, my + r * .14); }, ink);
  else if (mood === 'wow') { f.beginPath(); f.ellipse(0, my + r * .08, r * .16, r * .2, 0, 0, TAU); f.fillStyle = color; f.fill(); }
  else if (mood === 'strain') drawOn(f, [[-mw * .8, my], [-mw * .4, my - r * .07], [0, my + r * .04], [mw * .4, my - r * .07], [mw * .8, my]], 1, ink);
  else seg(f, -mw * .5, my + r * .05, mw * .5, my + (mood === 'bored' ? -r * .02 : r * .05), ink);
  for (const c of ctxs) c.restore();
}
function beatPhase(T) {   // 0..1 between the song's kicks
  let i = -1; while (i + 1 < D.beats.length && D.beats[i + 1] <= T) i++;
  if (i < 0 || i + 1 >= D.beats.length) return (((T - D.drop) / .789) % 1 + 1) % 1;
  return (T - D.beats[i]) / (D.beats[i + 1] - D.beats[i]);
}
function zzz(f, x, y, T, t0) {   // little sleepy z's floating up
  if (T < t0) return;
  for (let i = 0; i < 3; i++) { const a = ((T - t0) * .9 + i / 3) % 1; text(f, 'z', x + i * 14 + a * 60, y - a * 150, 36 + a * 30, { w: 900, alpha: Math.sin(a * Math.PI) }); }
}
function card(L, x, y, w, h, o = {}) {   // dark glass card with a glowing outline
  const r = o.r || 34;
  fillR(L.b, x - w / 2, y - h / 2, w, h, r, o.fill || 'rgba(31,21,17,.96)');
  strokeR(L.f, x - w / 2, y - h / 2, w, h, r, o.stroke || C.white, o.lw || 4.5);
}
function checklist(L, x, y, w, rows, T, times, o = {}) {
  const h = 130 + rows.length * 92;
  card(L, x, y, w, h, { stroke: o.stroke });
  const f = L.f, top = y - h / 2, left = x - w / 2;
  text(f, o.title || 'TODAY', left + 44, top + 62, 46, { align: 'left', w: 900, color: o.titleColor || C.white });
  seg(f, left + 40, top + 108, left + w - 40, top + 108, { w: 3, color: C.faint, halo: 0 });
  rows.forEach((r, i) => {
    const yy = top + 160 + i * 92, done = times ? prog(T, times[i], .22) : 0;
    strokeR(f, left + 44, yy - 28, 56, 56, 14, done > 0 ? C.white : C.dim, 4);
    check(f, left + 72, yy, 34, done, C.gold);
    text(f, r, left + 132, yy + 2, 44, { align: 'left', w: 700, color: done > 0 ? C.white : C.dim });
    if (times) ripple(f, left + 72, yy, T, times[i], { r0: 24, r1: 90, n: 2, dur: .5 });
  });
}
function phoneBody(L, x, y, w, h) {
  fillR(L.b, x - w / 2, y - h / 2, w, h, 78, '#0b0706');
  strokeR(L.f, x - w / 2, y - h / 2, w, h, 78, C.white, 6);
  strokeR(L.b, x - w / 2 + 16, y - h / 2 + 16, w - 32, h - 32, 64, 'rgba(255,246,238,.14)', 2);
  fillR(L.b, x - 72, y - h / 2 + 30, 144, 40, 20, '#000');
  text(L.f, '2:14', x - w / 2 + 92, y - h / 2 + 52, 30, { w: 700 });
  battery(L.f, x + w / 2 - 82, y - h / 2 + 50, 50, 24, 9, { lw: 3 });
  const hy = y - h / 2 + 140;   // header: the friend
  circle(L.f, x - w / 2 + 92, hy, 40, { w: 4 });
  dot(L.f, x - w / 2 + 92, hy - 9, 12); halo(L.f, k => k.arc(x - w / 2 + 92, hy + 30, 22, Math.PI * 1.15, Math.PI * 1.85), { w: 9, halo: 0 });
  text(L.f, 'Best friend', x - w / 2 + 156, hy - 8, 40, { align: 'left', w: 800 });
  text(L.f, 'active now', x - w / 2 + 156, hy + 30, 27, { align: 'left', w: 600, color: C.green });
  seg(L.f, x - w / 2 + 34, hy + 68, x + w / 2 - 34, hy + 68, { w: 2.5, color: C.faint, halo: 0 });
}
function bubble(L, x, y, s, side, o = {}) {   // x = the bubble's outer edge, y = its middle
  const size = o.size || 40, w = measure(L.b, s, size, 700) + 62, h = size * 2.05, bx = side === 'r' ? x - w : x;
  const c = L.b, fill = side === 'r' ? '#fff3e8' : '#34251e';
  fillR(c, bx, y - h / 2, w, h, h * .46, fill);
  c.beginPath();
  if (side === 'r') { c.moveTo(bx + w - 30, y + h / 2 - 14); c.quadraticCurveTo(bx + w, y + h / 2 + 2, bx + w + 16, y + h / 2); c.quadraticCurveTo(bx + w - 2, y + h / 2 - 8, bx + w - 4, y + h / 2 - 34); }
  else { c.moveTo(bx + 30, y + h / 2 - 14); c.quadraticCurveTo(bx, y + h / 2 + 2, bx - 16, y + h / 2); c.quadraticCurveTo(bx + 2, y + h / 2 - 8, bx + 4, y + h / 2 - 34); }
  c.fillStyle = fill; c.fill();
  text(c, s, bx + w / 2, y + 2, size, { w: 700, color: side === 'r' ? C.ink : C.white });
  return w;
}
function typingDots(L, x, y, T) {
  fillR(L.b, x, y - 34, 128, 68, 34, '#34251e');
  for (let i = 0; i < 3; i++) dot(L.b, x + 36 + i * 28, y - 7 * Math.max(0, Math.sin(T * 11 - i * .9)), 9, C.white);
}
function speech(L, x, y, s, T, t0, o = {}) {   // big speech bubble with a tail
  const p = pop(T, t0); if (p <= 0) return;
  const size = o.size || 74, w = measure(L.b, s, size, 900) + 90, h = size * 1.9;
  for (const [c, fill] of [[L.b, true], [L.f, false]]) at(c, x, y, p, o.rot || 0, () => {
    if (fill) {
      fillR(c, -w / 2, -h / 2, w, h, 46, o.fill || '#fff3e8');
      c.beginPath(); c.moveTo(-w * .26, h / 2 - 4); c.lineTo(-w * .38, h / 2 + 56); c.lineTo(-w * .1, h / 2 - 4); c.closePath(); c.fillStyle = o.fill || '#fff3e8'; c.fill();
      text(c, s, 0, 4, size, { w: 900, color: o.color || C.ink });
    } else strokeR(c, -w / 2 - 12, -h / 2 - 12, w + 24, h + 24, 56, o.ring || C.white, 3);
  });
}
function trampoline(f, x, y, w, sink, o = {}) {   // side view; y = resting mat height, sink = how far the middle is down
  const l = x - w / 2, r = x + w / 2, h = o.legs || 190;
  for (const [px, d] of [[l, -1], [r, 1]]) {
    seg(f, px, y, px + d * h * .18, y + h, { w: 10 });
    seg(f, px + d * h * .18, y + h, px - d * h * .14, y + h, { w: 10 });
    circle(f, px, y, 13, { w: 7 });
    const zz = []; for (let i = 0; i <= 8; i++) zz.push([px - d * (16 + i * 8), y + (i % 2 ? 13 : -13) * (i % 8 ? 1 : 0) + sink * .04 * i / 8]);
    drawOn(f, zz, 1, { w: 4, halo: .08 });
  }
  halo(f, k => { k.moveTo(l + 80, y + sink * .05); k.quadraticCurveTo(x, y + 2 * sink, r - 80, y + sink * .05); }, { w: 15, color: o.color || C.white });
}
function speedLines(f, x, top, h, spread, T, a, color = C.white) {
  alpha(f, a, () => { for (let i = 0; i < 18; i++) {
    const xx = x + (rnd(i, 21) - .5) * spread, ph = (rnd(i, 22) + T * (1.6 + rnd(i, 23))) % 1, len = 60 + rnd(i, 24) * 150, yy = top + ph * h;
    seg(f, xx, yy, xx, yy + len, { w: 3 + rnd(i, 25) * 4, color, halo: .08 });
  } });
}
function couch(L, x, y) {   // line-art sofa; y = seat height
  const b = L.b, f = L.f, part = (px, py, w, h, r) => { fillR(b, px, py, w, h, r, '#1c120e'); strokeR(f, px, py, w, h, r, C.white, 5); };
  part(x - 350, y - 175, 700, 230, 66);
  part(x - 390, y - 40, 112, 215, 46); part(x + 278, y - 40, 112, 215, 46);
  part(x - 280, y + 35, 560, 118, 34);
  seg(f, x, y + 45, x, y + 143, { w: 4, halo: 0, color: C.dim });
  for (const d of [-1, 1]) seg(f, x + d * 330, y + 178, x + d * 330, y + 214, { w: 10 });
}
function bookIcon(f, x, y, s, T) {
  drawOn(f, [[x, y + s * .5], [x - s * .78, y + s * .3], [x - s * .78, y - s * .36], [x, y - s * .16], [x + s * .78, y - s * .36], [x + s * .78, y + s * .3], [x, y + s * .5], [x, y - s * .16]], 1, { w: 6 });
  for (const d of [-1, 1]) for (let i = 0; i < 2; i++) seg(f, x + d * s * .18, y + i * s * .2, x + d * s * .6, y - s * .1 + i * s * .2, { w: 3.5, halo: 0 });
  for (let i = -1; i <= 1; i++) seg(f, x + i * s * .3, y - s * .48, x + i * s * .48, y - s * .78 - 5 * Math.sin(T * 8 + i), { w: 5, color: C.gold });
}

// ------------------------------------------------------------------ panels
function plansThen(L, t, T) {
  const { b, f } = L, t0 = D.drop, tw = cue(2, 'wake'), tp = cue(2, 'plans');
  const P = .86 + .14 * eob(prog(T, t0, .36));   // everything is already there on the drop, and springs out
  at(f, 900, 558, P, 0, () => sun(f, 0, 0, 50, T));
  const ring = T < tw + .25 ? Math.sin(T * 70) * 7 : 0;
  at(f, 640 + ring, 604, P, 0, () => clock(f, 0, 0, 94, 6 * 60));
  text(f, '6:00 AM', 640, 739, 40, { w: 800 });
  if (T < tw + .25) for (const d of [-1, 1]) halo(f, k => k.arc(640, 604, 128, d > 0 ? -.55 : Math.PI + .15, d > 0 ? -.15 : Math.PI + .55), { w: 6 });
  const hop = Math.sin(Math.PI * beatPhase(T)) * 88 * Math.max(.3, 1 - .7 * prog(T, tp, .6));
  const land = 1 - Math.min(1, hop / 30);
  you(L, 285, 1200 - hop, 160 * P, 'happy', T, { arms: 'up', sx: 1 + .08 * land, sy: 1 - .08 * land });
  halo(f, k => k.ellipse(285, 1372, 150 - hop * .55, 16, 0, 0, TAU), { w: 4, color: C.dim });
  leader(f, 285, 1015 - hop * .5, 285, 930, 'you', T, t0 + .35);
  const times = [tw, tw + .2, cue(2, 'with'), tp];
  for (const c of [b, f]) { c.save(); c.translate(770, 1040); c.scale(P, P); c.translate(-770, -1040); }
  checklist(L, 770, 1040, 500, ['Gym', 'Study', 'Call mom', 'Build it'], T, times, { stroke: T >= tp ? C.gold : C.white });
  b.restore(); f.restore();
  ripple(f, 770, 1040, T, tp, { r0: 120, r1: 520, color: C.gold });
  popPill(f, 930, 790, '4 / 4', T, tp + .04, { fill: C.gold, stroke: null, color: C.ink, size: 42, rot: .1 });
}

function plansNow(L, t, T) {
  const { b, f } = L, tg = cue(2, 'get'), td = cue(2, 'day'), tn = S.plansN;
  const sag = prog(T, tg - .2, .8);
  you(L, 290, 1195 + sag * 22, 160, 'tired', T, { arms: 'down', sy: 1 - .09 * sag + .012 * Math.sin(T * 2.4), sx: 1 + .06 * sag });
  halo(f, k => k.ellipse(290, 1375, 170, 16, 0, 0, TAU), { w: 4, color: C.dim });
  zzz(f, 410, 1060, T, td - .2);
  const q = eio(prog(T, tg - .1, td - tg + .5)), mins = lerp(7 * 60, 23 * 60 + 40, q);
  if (q < .55) alpha(f, 1 - q * 1.8, () => sun(f, 790 + q * 190, 480 + q * 130, 38, T));
  else alpha(f, (q - .55) * 2.4, () => moon(f, 912, 505, 42));
  clock(f, 790, 685, 128, mins);
  const hh = Math.floor(mins / 60), mm = Math.floor(mins % 60);
  text(f, `${hh % 12 || 12}:${String(mm).padStart(2, '0')} ${hh < 12 ? 'AM' : 'PM'}`, 790, 862, 46, { w: 800 });
  strokeR(f, 620, 910, 340, 26, 13, C.white, 3.5);
  fillR(b, 626, 916, Math.max(2, 328 * q), 14, 7, q > .8 ? C.red : C.white);
  checklist(L, 792, 1140, 430, ['—', '—'], T, null, { stroke: C.dim, titleColor: C.dim });
  popPill(f, 790, 1335, 'just getting by', T, td - .05, { fill: C.red, stroke: null, size: 40, rot: -.05 });
  ripple(f, 790, 685, T, td, { r0: 130, r1: 330, color: C.red });
}

function textThen(L, t, T) {
  const { b, f } = L, t0 = S.textT, ts = cue(3, 'first'), tr = ts + .42;
  phoneBody(L, 540, 925, 620, 920);
  const msg = 'yo! you free today?', n = Math.floor(msg.length * prog(T, t0 + .06, ts - t0 - .1));
  strokeR(f, 265, 1285, 470, 76, 38, C.white, 3);
  if (T < ts) text(f, msg.slice(0, n) + (Math.floor(T * 3) % 2 ? '|' : ''), 300, 1325, 36, { align: 'left', w: 600 });
  else text(f, 'Message', 300, 1325, 36, { align: 'left', w: 600, color: C.dim });
  circle(f, 787, 1323, 36, { w: 4 }); arrow(f, 787, 1341, 787, 1305, 1, { w: 5, head: 18 });
  tap(f, 787, 1323, T, ts);
  if (T >= ts) { const q = eo(prog(T, ts, .25)); bubble(L, 812, lerp(1323, 760, q), msg, 'r', { size: 38 }); }
  if (T >= ts + .12 && T < tr) typingDots(L, 275, 885, T);
  if (T >= tr) at(b, 275, 885, pop(T, tr, .3), 0, () => bubble({ b }, 0, 0, "YES!! let's go", 'l', { size: 40 }));
  for (let i = 0; i < 7; i++) {
    const a = T - tr - i * .05; if (a <= 0 || a > 1.1) continue;
    alpha(f, 1 - a / 1.1, () => heart(f, 420 + rnd(i, 3) * 320 + Math.sin(a * 7 + i) * 18, 880 - a * (240 + rnd(i, 5) * 220), 34 + rnd(i, 4) * 36));
  }
  popPill(f, 540, 1140, 'you texted first', T, ts + .1, { fill: C.gold, stroke: null, color: C.ink, size: 38 });
}

function textNow(L, t, T) {
  const { b, f } = L, t1 = cue(3, 'leave') - .08, tr = cue(3, 'read');
  const times = [t1, t1 + .28, t1 + .54];
  let shake = 0; for (const x of times) if (T >= x) shake += Math.sin((T - x) * 85) * 11 * Math.exp(-(T - x) / .08);
  for (const c of [b, f]) { c.save(); c.translate(shake, 0); }
  phoneBody(L, 540, 925, 620, 920);
  ['you good?', 'miss u man', 'u there??'].forEach((m, i) => { const p = pop(T, times[i], .3); if (p > 0) at(b, 275, 730 + i * 125, p, 0, () => bubble({ b }, 0, 0, m, 'l', { size: 42 })); });
  const count = times.filter(x => T >= x).length;
  if (count) {
    const x = 840, y = 478;
    at(f, x, y, pop(T, times[count - 1], .3), 0, () => { dot(f, 0, 0, 50, C.red); text(f, String(count), 0, 3, 54, { w: 900 }); });
    ripple(f, x, y, T, times[count - 1], { r0: 50, r1: 150, color: C.red, n: 2, dur: .5 });
  }
  const q = prog(T, tr - .05, .2);
  if (q > 0) {
    alpha(b, q * .66, () => fillR(b, 250, 670, 580, 380, 30, '#0b0706'));
    text(f, 'Read 2:14 AM', 290, 1070, 46, { align: 'left', w: 800, color: C.red, alpha: q });
    strokeR(f, 265, 1285, 470, 76, 38, C.faint, 3); text(f, 'no reply', 300, 1325, 36, { align: 'left', w: 600, color: C.dim });
  }
  b.restore(); f.restore();
  if (q > 0) stamp(f, 540, 1185, 'ON READ', T, tr + .02, { size: 84, angle: -.1 });
}

function sayThen(L, t, T) {
  const { b, f } = L, t0 = S.sayT, tw = cue(4, 'watch');
  const jump = Math.sin(prog(T, tw - .1, .45) * Math.PI) * 90;
  you(L, 330, 1170 - jump, 180 * pop(T, t0 - .05, .4), T >= tw - .1 ? 'smirk' : 'happy', T, { arms: 'one' });
  halo(f, k => k.ellipse(330, 1372, 175 - jump * .5, 17, 0, 0, TAU), { w: 4, color: C.dim });
  speech(L, 700, 620, 'watch me.', T, tw - .04, { rot: -.04 });
  ripple(f, 700, 620, T, tw, { r0: 150, r1: 520, color: C.gold });
  const p = prog(T, t0 + .1, .3);
  alpha(f, p, () => { drawOn(f, [[650, 860], [650, 1230], [1010, 1230]], 1, { w: 5 }); for (let i = 1; i < 4; i++) seg(f, 660, 1230 - i * 92, 1010, 1230 - i * 92, { w: 2, color: C.faint, halo: 0, dash: [8, 16] }); });
  const head = drawOn(f, [[662, 1215], [730, 1180], [790, 1195], [860, 1080], [915, 1100], [995, 890]], eo(prog(T, t0 + .2, 1.0)), { w: 11, color: C.gold });
  if (p > 0) { dot(f, head[0], head[1], 17, C.gold); ripple(f, head[0], head[1], T, tw + .3, { r0: 20, r1: 110, color: C.gold, n: 2 }); }
}

function sayNow(L, t, T) {
  const { b, f } = L, tm = cue(4, 'maybe'), tl = cue(4, 'later'), t0 = S.sayN;
  couch(L, 540, 1190);
  you(L, 540, 1170, 148, 'bored', T, { arms: 'down', sy: .88 + .012 * Math.sin(T * 2.2), sx: 1.07, rot: -.08 });
  speech(L, 690, 670, 'maybe later…', T, tm - .03, { size: 62, fill: '#4a3a32', color: C.white, ring: C.dim });
  const taps = [tm + .06, tl, tl + .34], n = taps.filter(x => T >= x).length;
  const press = taps.some(x => T >= x && T < x + .12) ? .9 : 1;
  at(f, 270, 545, pop(T, t0 + .1) * press, 0, () => pill(f, 0, 0, 'SNOOZE', { size: 50, h: 108, padX: 46, w: 900 }));
  for (const x of taps) tap(f, 410, 612, T, x);
  if (n) popPill(f, 430, 468, '×' + n, T, taps[n - 1], { fill: C.red, stroke: null, size: 40 });
  // a calendar page that flips on every snooze
  const days = ['MON', 'TUE', 'WED', 'THU'], last = n ? taps[n - 1] : t0, flip = prog(T, last, .18);
  const x = 885, y = 860, w = 230, h = 250, sy = n ? Math.max(.04, flip) : pop(T, t0 + .14);
  for (const c of [b, f]) { c.save(); c.translate(x, y - h / 2); c.scale(1, sy); c.translate(-x, -(y - h / 2)); }
  card(L, x, y, w, h, { r: 24 });
  fillR(b, x - w / 2 + 6, y - h / 2 + 6, w - 12, 62, 18, C.red);
  text(f, days[n], x, y - h / 2 + 40, 40, { w: 900 });
  text(f, n ? 'later' : 'today', x, y + 34, 56, { w: 900, color: n ? C.red : C.white });
  b.restore(); f.restore();
}

function weekCells(f, b, T, x0, y0, cw, ch, gap, row, times) {
  for (let i = 0; i < 7; i++) {
    const x = x0 + i * (cw + gap), y = y0 + row * (ch + gap);
    fillR(b, x, y, cw, ch, 18, 'rgba(42,28,22,.95)');
    strokeR(f, x, y, cw, ch, 18, C.dim, 3);
    const q = prog(T, times(i), .16);
    if (q > 0) { alpha(b, q * .28, () => fillR(b, x, y, cw, ch, 18, C.red)); cross(f, x + cw / 2, y + ch / 2, cw * .27, q, C.red, cw * .1); }
  }
}
function month(L, t, T) {
  const { b, f } = L, t1 = cue(5, 'one'), tb = cue(5, 'became'), tm = cue(5, 'month');
  const cw = 118, gap = 15, q = eio(prog(T, tb - .06, .42));
  const x0 = 540 - (7 * cw + 6 * gap) / 2, y0 = lerp(760, 590, q), ch = lerp(190, 112, q);
  const big = T >= tm - .06;
  popPill(f, 540, 500, big ? 'ONE BAD MONTH' : 'one bad week', T, big ? tm - .06 : t1, big ? { fill: C.red, stroke: null, size: 58, w: 900 } : { size: 46 });
  'MTWTFSS'.split('').forEach((d, i) => text(f, d, x0 + i * (cw + gap) + cw / 2, y0 - 32, 34, { w: 800, color: C.dim, alpha: prog(T, t1 - .1, .2) }));
  weekCells(f, b, T, x0, y0, cw, ch, gap, 0, i => t1 + .02 + i * .075);
  for (let r = 1; r < 5; r++) {
    const a = prog(T, tb + r * .035, .2); if (a <= 0) continue;
    for (const c of [b, f]) { c.save(); c.globalAlpha *= a; c.translate(0, (1 - eo(a)) * 90); }
    weekCells(f, b, T, x0, y0, cw, ch, gap, r, i => tb + .2 + r * .09 + i * .024);
    b.restore(); f.restore();
  }
  ripple(f, 540, 900, T, tm, { r0: 200, r1: 800, color: C.red });
  // you, watching the crosses pile up
  you(L, 540, 1325, 62 * pop(T, t1 + .1), T >= tm ? 'sad' : 'tired', T, { arms: 'down' });
}

function whoCard(L, T) {   // a snapshot of you, the way you see yourself now
  const w = 640, h = 768, x = 540, y = 900, b = L.b, f = L.f, ctxs = b === f ? [b] : [b, f];
  for (const c of ctxs) { c.save(); c.translate(x, y); c.rotate(-.045); c.translate(-x, -y); }
  b.save(); b.shadowColor = 'rgba(0,0,0,.6)'; b.shadowBlur = 50; b.shadowOffsetY = 26; fillR(b, x - w / 2, y - h / 2, w, h, 16, C.paper); b.restore();
  fillR(b, x - w / 2 + 24, y - h / 2 + 24, w - 48, h - 160, 6, '#140c09');
  you(L, x, y - 70, 168, 'sad', T, { arms: 'down', sy: .96 });
  halo(f, k => k.ellipse(x, y + 118, 160, 15, 0, 0, TAU), { w: 4, color: C.dim });
  text(b, 'just me', x, y + h / 2 - 66, 52, { w: 800, color: '#2a1c15' });
  for (const c of ctxs) c.restore();
}
function who(L, t, T) {
  const { b, f } = L, t0 = S.who, tk = cue(5, 'started'), tw = cue(5, 'who');
  alpha(f, .2, () => { for (let r = 0; r < 6; r++) for (let i = 0; i < 7; i++) cross(f, 120 + i * 140, 520 + r * 170, 30, 1, C.red, 10); });
  const q = eob(prog(T, t0, .42), 1.3);
  for (const c of [b, f]) { c.save(); c.translate(0, (1 - q) * -900); }
  whoCard(L, T);
  b.restore(); f.restore();
  const thoughts = [['lazy', 190, 565, -.1], ['behind', 880, 660, .08], ['not enough', 225, 1215, .06], ['always like this', 790, 1310, -.06]];
  thoughts.forEach(([s, x, y, rot], i) => popPill(f, x, y + Math.sin(T * 2.4 + i * 2) * 10, s, T, tk + i * .3, { fill: 'rgba(30,18,14,.94)', size: 40, rot }));
  stamp(f, 540, 1065, 'WHO I AM', T, tw - .02, { size: 100, angle: -.2 });
  ripple(f, 540, 1065, T, tw + .1, { r0: 200, r1: 640, color: C.red });
}

function makeTear() {   // the snapshot + stamp as one picture, so it can be ripped in two
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d');
  whoCard({ b: c, f: c }, 0); stamp(c, 540, 1065, 'WHO I AM', 10, 0, { size: 100, angle: -.2 }); return cv;
}
function notPanel(L, t, T) {
  const { b, f } = L, tn = cue(6, 'not');
  if (!TEAR) TEAR = makeTear();
  const q = prog(T, tn - .02, .55);
  const zig = []; for (let i = 0; i <= 12; i++) zig.push([540 + (i % 2 ? 34 : -34), 380 + i * 90]);
  for (const side of [-1, 1]) {
    b.save(); b.translate(side * eo(q) * 430, q * q * 760); b.translate(540, 900); b.rotate(side * q * .55); b.translate(-540, -900);
    b.globalAlpha *= 1 - .65 * q; b.beginPath(); b.moveTo(zig[0][0], zig[0][1]); for (const p of zig) b.lineTo(p[0], p[1]);
    b.lineTo(540 + side * 700, 1460); b.lineTo(540 + side * 700, 380); b.closePath(); b.clip(); b.drawImage(TEAR, 0, 0); b.restore();
  }
  if (T >= tn - .02) {
    const s = pop(T, tn - .02, .3);
    at(f, 540, 860, s, 0, () => { text(f, "IT'S", 0, -105, 150, { w: 900 }); text(f, 'NOT.', 0, 85, 230, { w: 900, color: C.gold }); });
    ripple(f, 540, 880, T, tn, { r0: 150, r1: 900, color: C.gold });
  }
}

function keyed(T, keys) {   // piecewise-eased value from [time, value] pairs
  if (T <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (T < keys[i][0]) return lerp(keys[i - 1][1], keys[i][1], eio((T - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0])));
  return keys[keys.length - 1][1];
}
function tramp(L, t, T) {
  const { b, f } = L, t0 = S.tramp, tg = cue(7, 'goes'), tdn = cue(7, 'down'), ts = cue(7, 'sends'), tu = cue(7, 'up');
  popPill(f, 540, 480, 'how a trampoline works', T, t0 + .1, { size: 40 });
  // height over time: down first, then up
  drawOn(f, [[140, 570], [140, 930], [960, 930]], prog(T, t0, .35), { w: 5 });
  seg(f, 150, 740, 960, 740, { w: 2.5, color: C.faint, halo: 0, dash: [10, 18] });
  text(f, 'start', 950, 712, 32, { align: 'right', w: 700, color: C.dim, alpha: prog(T, t0 + .2, .2) });
  const pts = [[160, 740], [300, 740], [400, 790], [500, 880], [590, 890], [670, 830], [740, 720], [830, 630], [930, 575]];
  const p = keyed(T, [[t0, 0], [tg, .16], [tdn + .12, .48], [ts - .05, .56], [tu + .15, 1]]);
  const head = drawOn(f, pts, p, { w: 11, color: p > .62 ? C.gold : C.white });
  if (p > 0) dot(f, head[0], head[1], 18, p > .62 ? C.gold : C.white);
  popPill(f, 430, 985, 'DOWN', T, tdn, { fill: C.red, stroke: null, size: 40, w: 900 });
  popPill(f, 830, 560, 'UP', T, tu, { fill: C.gold, stroke: null, color: C.ink, size: 46, w: 900 });
  // you on the trampoline
  const sink = T < ts ? 92 * eio(prog(T, tg, tdn - tg + .25)) : 92 * Math.cos((T - ts) * 17) * Math.exp(-(T - ts) / .2);
  const rise = 96 * eo(prog(T, ts, .75)), r = 78;
  you(L, 540, 1262 + sink - r - 6 - rise, r * prog(T, t0, .2), T >= ts ? 'wow' : (sink > 45 ? 'strain' : 'smirk'), T,
    { arms: T >= ts ? 'up' : 'wide', color: T >= ts ? C.gold : C.white });
  trampoline(f, 540, 1262, 660, sink);
  if (T >= ts) speedLines(f, 540, 1080, 120, 150, T, (1 - prog(T, ts + .3, .5)) * .5, C.gold);
  ripple(f, 540, 1270, T, ts, { r0: 90, r1: 420, color: C.gold });
}

function deeper(L, t, T) {
  const { b, f } = L, t0 = S.deeper, td = cue(7, 'deeper'), th = cue(7, 'harder'), tt = cue(7, 'throws'), tbk = cue(7, 'back');
  const depth = keyed(T, [[t0, .08], [td, .14], [th - .1, .92]]), high = T < th ? .08 : keyed(T, [[th, .08], [tt, .35], [tt + .25, 1]]);
  at(f, 300, 588, pop(T, t0 + .05), 0, () => gauge(f, 0, 0, 148, depth, 'HOW DEEP'));
  at(f, 780, 588, pop(T, t0 + .14), 0, () => gauge(f, 0, 0, 148, high, 'HOW HIGH', { zone: C.gold }));
  const charge = eio(prog(T, td - .1, tt - td));
  const sink = T < tt ? 190 * charge : 190 * Math.cos((T - tt) * 15) * Math.exp(-(T - tt) / .26);
  const q = prog(T, tt, .7), rise = 1650 * q * q * .6 + 700 * q * .4, r = 104;
  const tremble = T < tt && charge > .6 ? Math.sin(T * 80) * 6 * charge : 0;
  you(L, 540 + tremble, 1150 + sink - r - 6 - rise, r, T >= tt ? 'wow' : (charge > .45 ? 'strain' : 'tired'), T,
    { arms: T >= tt ? 'up' : 'wide', color: T >= tt ? C.gold : (charge > .75 ? C.red : C.white) });
  trampoline(f, 540, 1150, 780, sink, { color: T >= tt ? C.gold : (charge > .75 ? C.red : C.white) });
  if (T >= tt) { speedLines(f, 540, 570, 520, 420, T, 1 - prog(T, tt + .45, .5), C.gold); ripple(f, 540, 1160, T, tt, { r0: 120, r1: 700, color: C.gold }); }
  popPill(f, 540, 818, 'it throws you back', T, tbk - .12, { fill: C.gold, stroke: null, color: C.ink, size: 46, w: 900 });
}

function todo(L, t, T) {
  const { b, f } = L, t0 = S.todo, tmon = cue(8, 'monday'), tg = cue(8, 'get'), tr = cue(8, 'reply'), tms = cue(8, 'message'), to = cue(8, 'open'), tbk = cue(8, 'book');
  const out = prog(T, tg - .3, .26);
  if (out < 1) {   // the Monday page
    const p = pop(T, t0 + .03);
    for (const c of [b, f]) { c.save(); c.translate(540, 850); c.scale(p * (1 - out), p * (1 - out)); c.translate(-540, -850); }
    card(L, 540, 850, 560, 600, { r: 40 });
    fillR(b, 268, 558, 544, 130, 34, C.red);
    text(f, 'MONDAY', 540, 625, 84, { w: 900 });
    text(f, 'new week,', 540, 815, 60, { w: 700, color: C.dim }); text(f, 'new me?', 540, 900, 84, { w: 900, color: C.dim });
    cross(f, 540, 880, 210, prog(T, tmon - .02, .3), C.red, 34);
    b.restore(); f.restore();
    if (out < .5) stamp(f, 540, 1135, "DON'T WAIT", T, tmon + .18, { size: 80, angle: -.1 });
  }
  const rows = [['Get up.', tg, tg + .34], ['Reply.', tr, tms + .08], ['Open the book.', to, tbk + .1]];
  if (T >= tg - .28) popPill(f, 540, 475, 'TODAY', T, tg - .26, { fill: C.gold, stroke: null, color: C.ink, size: 52, w: 900 });
  rows.forEach(([label, on, done], i) => {
    const appear = prog(T, tg - .24 + i * .07, .3); if (appear <= 0) return;
    const y = 680 + i * 280, active = T >= on - .05, s = active ? 1 + .045 * Math.exp(-Math.max(0, T - on) / .25) : 1, dx = (1 - eo(appear)) * (i % 2 ? -900 : 900);
    for (const c of [b, f]) { c.save(); c.translate(540 + dx, y); c.scale(s, s); c.translate(-540, -y); c.globalAlpha *= active ? 1 : .42; }
    card(L, 540, y, 920, 244, { stroke: active && T < done + .3 ? C.gold : C.white });
    fillR(b, 108, y - 94, 188, 188, 24, '#0b0706');
    strokeR(f, 108, y - 94, 188, 188, 24, C.white, 3);
    if (i === 0) {   // a ringing alarm clock
      const ringing = active && T < on + .5 ? Math.sin(T * 65) * 5 : 0;
      clock(f, 202 + ringing, y + 8, 56, 6 * 60);
      for (const d of [-1, 1]) seg(f, 202 + d * 40 + ringing, y - 62, 202 + d * 68 + ringing, y - 40, { w: 9 });
    }
    if (i === 1) { fillR(b, 126, y - 54, 130, 56, 28, '#fff3e8'); text(b, 'u free?', 191, y - 24, 30, { w: 800, color: C.ink }); fillR(b, 150, y + 18, 130, 50, 25, '#3b2b23'); text(b, 'yes!', 215, y + 44, 28, { w: 800 }); }
    if (i === 2) bookIcon(f, 202, y + 16, 90, T);
    text(f, label, 330, y - (i === 1 ? 22 : 0), 62, { align: 'left', w: 900 });
    if (i === 1) text(f, T >= tms ? 'sent ✓✓' : 'to that message', 330, y + 48, 38, { align: 'left', w: 600, color: T >= tms ? C.green : C.dim });
    circle(f, 915, y, 54, { w: 5 });
    if (T >= done) { dot(f, 915, y, 54 * pop(T, done, .25), C.gold); check(f, 915, y, 46, prog(T, done, .2), C.ink); }
    b.restore(); f.restore();
    ripple(f, 915 + dx, y, T, done, { r0: 60, r1: 240, color: C.gold, n: 2, dur: .6 });
  });
}

function bounce(L, t, T) {
  const { b, f } = L, t0 = S.bounce, tf = cue(9, 'first'), tbn = cue(9, 'bounce');
  const sink = T < tf ? 150 * eio(prog(T, t0, tf - t0)) : 150 * Math.cos((T - tf) * 14) * Math.exp(-(T - tf) / .3);
  const rise = 330 * eob(prog(T, tf, .8), .8), r = 190;
  alpha(f, prog(T, tf, .2), () => { for (let i = 0; i < 14; i++) { const a = -Math.PI / 2 + (i - 6.5) * .42; const len = 70 + 40 * Math.sin(T * 9 + i); seg(f, 540 + Math.cos(a) * 340, 740 + Math.sin(a) * 340, 540 + Math.cos(a) * (340 + len), 740 + Math.sin(a) * (340 + len), { w: 8, color: C.gold }); } });
  you(L, 540, 1262 + sink - r - 6 - rise, r, T < tf ? 'strain' : 'happy', T, { arms: T < tf ? 'wide' : 'up', color: C.gold });
  trampoline(f, 540, 1262, 780, sink, { color: C.gold });
  if (T >= tf) speedLines(f, 540, 950, 260, 360, T, 1 - prog(T, tf + .5, .5), C.gold);
  popPill(f, 840, 500, 'bounce #1', T, tbn, { fill: C.gold, stroke: null, color: C.ink, size: 46, w: 900, rot: .08 });
  ripple(f, 540, 740, T, tbn, { r0: 220, r1: 800, color: C.gold });
}

function follow(L, t, T) {
  const { b, f } = L, t0 = S.follow, tap0 = cue(10, 'more');
  const p = pop(T, t0 + .04, .45);
  for (const c of [b, f]) { c.save(); c.translate(540, 880); c.scale(p, p); c.translate(-540, -880); }
  card(L, 540, 880, 780, 760, { r: 56 });
  const hop = Math.abs(Math.sin((T - t0) * 4.4));
  you(L, 540, 668 - 66 * hop, 62, 'happy', T, { arms: 'up', color: C.gold });
  trampoline(f, 540, 742, 270, 22 * Math.max(0, 1 - hop * 3), { color: C.gold, legs: 66 });
  text(f, '@lanzofocusjr', 540, 975, 68, { w: 900 });
  text(f, 'one bounce at a time', 540, 1045, 40, { w: 600, color: C.dim });
  const done = T >= tap0, s = done && T < tap0 + .12 ? .93 : 1;
  at(b, 540, 1150, s, 0, () => fillR(b, -240, -60, 480, 120, 60, done ? C.gold : '#fff3e8'));
  text(b, done ? 'Following  ✓' : 'Follow', 540, 1153, 56, { w: 900, color: C.ink });
  b.restore(); f.restore();
  tap(f, 772, 1196, T, tap0);
  ripple(f, 540, 1150, T, tap0, { r0: 260, r1: 620, color: C.gold });
}

// ------------------------------------------------------------------ overlays that stay on screen
function hud(f, b, T) {   // "YOU" battery: drains through the "now you" lines, recharges after the bounce
  if (T >= S.follow - .1) return;
  const L = [[D.drop, 100], [cue(2, 'now'), 70], [cue(3, 'now'), 48], [cue(4, 'now'), 30], [cue(5, 'month'), 14], [cue(5, 'who'), 3],
    [cue(7, 'back'), 55], [cue(8, 'get') + .34, 68], [cue(8, 'message') + .08, 80], [cue(8, 'book') + .1, 90], [cue(9, 'bounce'), 100]];
  let i = 0; while (i + 1 < L.length && T >= L[i + 1][0]) i++;
  const [tc, v] = L[i], prev = i ? L[i - 1][1] : v, level = lerp(prev, v, eo(prog(T, tc, .5))), diff = v - prev;
  const col = level <= 30 ? C.red : (T >= L[6][0] ? C.gold : C.white);
  const bump = i && T < tc + .3 ? 1 + .09 * Math.sin((T - tc) / .3 * Math.PI) : 1;
  const blink = level <= 6 && T < L[6][0] ? .62 + .38 * Math.sin(T * 14) : 1;
  const p = .86 + .14 * eob(prog(T, D.drop, .36));
  for (const c of [b, f]) { c.save(); c.translate(540, 278); c.scale(p * bump, p * bump); c.translate(-540, -278); }
  fillR(b, 285, 226, 510, 104, 52, 'rgba(24,15,11,.92)');
  strokeR(f, 285, 226, 510, 104, 52, C.faint, 3);
  text(f, 'YOU', 372, 281, 46, { w: 900 });
  alpha(f, blink, () => { battery(f, 527, 278, 156, 66, level, { color: col }); text(f, Math.round(level) + '%', 765, 281, 46, { align: 'right', w: 900, color: col }); });
  b.restore(); f.restore();
  if (i && diff && T < tc + 1.0) {
    const a = T - tc;
    text(f, (diff > 0 ? '+' : '−') + Math.abs(diff) + '%', 892, 278 - a * 44, 46, { w: 900, color: diff > 0 ? C.gold : C.red, alpha: 1 - prog(T, tc + .55, .45) });
  }
}
function thenNow(f, b, T) {
  if (T >= S.month - .12) return;
  const ev = [[D.drop, 0], [S.plansN + .12, 1], [S.textT + .1, 0], [S.textN + .12, 1], [S.sayT + .1, 0], [S.sayN + .12, 1]];
  let i = 0; while (i + 1 < ev.length && T >= ev[i + 1][0]) i++;
  const state = ev[i][1], prevS = i ? ev[i - 1][1] : state, pos = lerp(prevS, state, eio(prog(T, ev[i][0], .22)));
  const out = 1 - prog(T, S.month - .32, .2);
  alpha(f, out * prog(T, D.drop + .1, .2), () => alpha(b, out, () => {
    fillR(b, 310, 362, 460, 76, 38, 'rgba(24,15,11,.92)');
    strokeR(f, 310, 362, 460, 76, 38, C.faint, 3);
    fillR(b, 316 + pos * 226, 368, 222, 64, 32, pos > .5 ? C.red : '#fff3e8');
    text(f, 'USED TO', 427, 402, 34, { w: 900, color: pos < .5 ? C.ink : C.dim });
    text(f, 'NOW', 653, 402, 34, { w: 900, color: pos > .5 ? C.white : C.dim });
  }));
}
const RED_WORDS = new Set(['plans', 'day', 'first', 'read', 'watch', 'me', 'later', 'month', 'am', 'not', 'down', 'up', 'sink', 'back', 'monday', 'bounce', 'lanzofocus']);
const CHUNK_SIZES = { 2: [5, 2, 4, 3], 3: [5, 4, 2], 4: [4, 2, 3, 2], 5: [3, 4, 4, 3, 3], 6: [2], 7: [4, 5, 4, 3, 3], 8: [5, 2, 4, 3], 9: [4], 10: [4] };
function makeChunks() {
  const out = [];
  for (const [line, sizes] of Object.entries(CHUNK_SIZES)) {
    let k = 0; for (const n of sizes) { const ws = D.lines[line].slice(k, k + n); k += n; if (ws.length) out.push({ t0: ws[0][1], last: ws[ws.length - 1][1], words: ws }); }
  }
  out.sort((a, b) => a.t0 - b.t0);
  out.forEach((c, i) => c.end = Math.min(i + 1 < out.length ? out[i + 1].t0 - .05 : 1e9, c.last + 1.1));
  return out;
}
function captions(u, T) {
  let cur = null; for (const c of CHUNKS) if (T >= c.t0 - .06) cur = c;
  if (!cur || T >= cur.end) return;
  const size = 62, space = measure(u, ' ', size, 800), lines = [[]]; let w = 0;
  for (const [word, t] of cur.words) {
    const ww = measure(u, word, size, 800);
    if (w && w + space + ww > 900) { lines.push([]); w = 0; }
    lines[lines.length - 1].push([word, t, ww]); w += (w ? space : 0) + ww;
  }
  const widths = lines.map(l => l.reduce((a, x) => a + x[2], 0) + space * (l.length - 1)), lh = 78, bw = Math.max(...widths) + 64, bh = lines.length * lh + 26;
  const cy = 1495, top = cy - bh / 2;
  fillR(u, 540 - bw / 2, top, bw, bh, 26, 'rgba(8,4,3,.66)');
  lines.forEach((l, li) => {
    let x = 540 - widths[li] / 2;
    for (const [word, t, ww] of l) {
      const p = prog(T, t - .06, .14);
      if (p > 0) text(u, word, x, top + 13 + lh * li + lh / 2 + (1 - eo(p)) * 16, size, { align: 'left', w: 800, alpha: p, color: RED_WORDS.has(word.toLowerCase().replace(/[^a-z']/g, '')) ? C.red : C.white });
      x += ww + space;
    }
  });
}

// ------------------------------------------------------------------ timeline and compositor
function buildTimeline() {
  S = {
    plansN: cue(2, 'now') - .1, textT: cue(3, 'you') - .14, textN: cue(3, 'now') - .1, sayT: cue(4, 'you') - .12, sayN: cue(4, 'now') - .1,
    month: cue(5, 'one') - .14, who: cue(5, 'and') - .1, not: cue(6, "it's") - .1, tramp: cue(7, 'a') - .12, deeper: cue(7, 'the') - .1,
    todo: cue(8, 'so') - .12, bounce: cue(9, "that's") - .12, follow: cue(10, 'follow') - .16
  };
  PANELS = [
    { s: D.drop, tr: 'cut', draw: plansThen }, { s: S.plansN, tr: 'L', draw: plansNow }, { s: S.textT, tr: 'U', draw: textThen },
    { s: S.textN, tr: 'L', draw: textNow }, { s: S.sayT, tr: 'U', draw: sayThen }, { s: S.sayN, tr: 'L', draw: sayNow },
    { s: S.month, tr: 'U', draw: month }, { s: S.who, tr: 'Z', draw: who }, { s: S.not, tr: 'cut', draw: notPanel },
    { s: S.tramp, tr: 'U', draw: tramp }, { s: S.deeper, tr: 'Z', draw: deeper }, { s: S.todo, tr: 'U', draw: todo },
    { s: S.bounce, tr: 'Z', draw: bounce }, { s: S.follow, tr: 'L', draw: follow }
  ];
  CHUNKS = makeChunks();
}

let cv = null, m = null, base, fx, ui, bl, bl2;
const TR = .34;
function layer(w = W, h = H) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d'); }
window.init = async (data) => {
  D = data;
  await Promise.all([500, 600, 700, 800, 900].map(w => document.fonts.load(`${w} 40px Inter`)));
  cv = document.getElementById('c'); m = cv.getContext('2d');
  base = layer(); fx = layer(); ui = layer(); bl = layer(270, 480); bl2 = layer(270, 480);
  buildTimeline();
};

function drawPanel(i, T, dx, dy, sc, a) {
  if (a <= .004) return;
  const p = PANELS[i], next = PANELS[i + 1] ? PANELS[i + 1].s : D.end;
  let push = 1 + .035 * prog(T, p.s, next - p.s);
  let last = -1; for (const beat of D.beats) if (beat <= T && beat > D.drop + .5) last = beat;
  if (last > 0) push *= 1 + .012 * Math.exp(-(T - last) / .11);
  for (const c of [base, fx]) { c.save(); c.globalAlpha = a; c.translate(540 + dx, 900 + dy); c.scale(sc * push, sc * push); c.translate(-540, -900); }
  p.draw({ b: base, f: fx }, T - p.s, T);
  base.restore(); fx.restore();
}

window.render = (T) => {
  for (const c of [base, fx, ui]) { c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, W, H); c.globalAlpha = 1; }
  let k = 0; for (let i = 0; i < PANELS.length; i++) if (T >= PANELS[i].s - TR / 2) k = i;
  const P = PANELS[k], moving = k > 0 && P.tr !== 'cut' && T < P.s + TR / 2;
  let vx = 0, vy = 0;
  if (moving) {
    const ease = x => eio(prog(x, P.s - TR / 2, TR)), q = ease(T), v = (ease(T + 1 / 60) - ease(T - 1 / 60)) * 30;
    if (P.tr === 'L') { drawPanel(k - 1, T, -q * W, 0, 1, 1); drawPanel(k, T, (1 - q) * W, 0, 1, 1); vx = v * W; }
    if (P.tr === 'U') { drawPanel(k - 1, T, 0, -q * 1500, 1, 1 - q * .6); drawPanel(k, T, 0, (1 - q) * 1500, 1, .4 + .6 * q); vy = v * 1500; }
    if (P.tr === 'Z') { drawPanel(k - 1, T, 0, 0, 1 + q * .6, 1 - q); drawPanel(k, T, 0, 0, .7 + .3 * q, q); }
  } else if (k > 0 && P.tr === 'cut' && T < P.s) drawPanel(k - 1, T, 0, 0, 1, 1);
  else drawPanel(k, T, 0, 0, 1, 1);
  hud(fx, base, T); thenNow(fx, base, T); captions(ui, T);
  compose(T, vx, vy);
};

function compose(T, vx, vy) {
  m.globalCompositeOperation = 'source-over'; m.globalAlpha = 1;
  m.drawImage(background(), 0, 0);
  particles(m, T, vx * .012, vy * .012);
  const speed = Math.abs(vx) + Math.abs(vy);
  const lay = c => {
    if (speed < 900) { m.drawImage(c.canvas, 0, 0); return; }
    const n = 15; for (let i = 0; i < n; i++) { m.globalAlpha = 1 / (i + 1); m.drawImage(c.canvas, vx * .0014 * (i - 7), vy * .0014 * (i - 7)); } m.globalAlpha = 1;
  };
  lay(base);
  bl.clearRect(0, 0, 270, 480); bl.drawImage(fx.canvas, 0, 0, 270, 480); bl.drawImage(ui.canvas, 0, 0, 270, 480);
  bl2.clearRect(0, 0, 270, 480); bl2.filter = 'blur(5px)'; bl2.drawImage(bl.canvas, 0, 0); bl2.filter = 'none';
  m.globalCompositeOperation = 'lighter'; m.globalAlpha = .62; m.drawImage(bl2.canvas, 0, 0, W, H);
  m.globalAlpha = 1; m.globalCompositeOperation = 'source-over';
  lay(fx); m.drawImage(ui.canvas, 0, 0);
}
