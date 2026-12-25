// Shared by every motion story (loaded by render.js between engine.js and the story): the "you" character, phone/card
// props, captions, panel transitions and the compositor. A story defines PANELS via buildTimeline(), CHUNK_SIZES, RED_WORDS
// and overlays(fx, base, T).
'use strict';
let D = null, S = null, PANELS = null, CHUNKS = null;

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

function makeChunks() {
  const out = [];
  for (const [line, sizes] of Object.entries(CHUNK_SIZES)) {
    let k = 0; for (const n of sizes) { const ws = D.lines[line].slice(k, k + n); k += n; if (ws.length) out.push({ t0: ws[0][1], last: ws[ws.length - 1][1], words: ws }); }
  }
  out.sort((a, b) => a.t0 - b.t0);
  out.forEach((c, i) => c.end = Math.min(i + 1 < out.length ? out[i + 1].t0 - .05 : 1e9, c.last + 1.1));
  return out;
}
const wordColor = (word, chunk) => { const k = word.toLowerCase().replace(/[^a-z0-9']/g, ''); return !chunk.plain && RED_WORDS.has(k) ? (chunk.gold ? C.gold : C.red) : C.white; };
function captions(u, T) {
  let cur = null; for (const c of CHUNKS) if (T >= c.t0 - .06) cur = c;
  if (!cur || T >= cur.end) return;
  const size = S.capSize || 62, space = measure(u, ' ', size, 800), lines = [[]]; let w = 0;
  for (const [word, t] of cur.words) {
    const ww = measure(u, word, size, 800);
    if (w && w + space + ww > 900) { lines.push([]); w = 0; }
    lines[lines.length - 1].push([word, t, ww]); w += (w ? space : 0) + ww;
  }
  const widths = lines.map(l => l.reduce((a, x) => a + x[2], 0) + space * (l.length - 1)), lh = size * 1.26, bw = Math.max(...widths) + 64, bh = lines.length * lh + 26;
  const cy = 1495, top = cy - bh / 2;
  fillR(u, 540 - bw / 2, top, bw, bh, 26, 'rgba(8,4,3,.66)');
  lines.forEach((l, li) => {
    let x = 540 - widths[li] / 2;
    for (const [word, t, ww] of l) {
      const p = prog(T, t - .06, .14);
      if (p > 0) text(u, word, x, top + 13 + lh * li + lh / 2 + (1 - eo(p)) * 16, size, { align: 'left', w: 800, alpha: p, color: wordColor(word, cur) });
      x += ww + space;
    }
  });
}

// ------------------------------------------------------------------ compositor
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
  let push = p.still ? 1 : 1 + .035 * prog(T, p.s, next - p.s);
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
  overlays(fx, base, T); captions(ui, T);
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
