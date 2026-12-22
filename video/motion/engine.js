// Motion engine: deterministic canvas frames in the style of the user's battery-explainer reference
// (warm near-black, glowing line art, one red accent, counting numbers, sliding camera). No photos.
// Every frame is a pure function of the video time T, so frames can be rendered in any order / in parallel.
'use strict';
const W = 1080, H = 1920;
const C = {
  white: '#fff6ee', dim: 'rgba(255,246,238,.5)', faint: 'rgba(255,246,238,.2)', red: '#ff4a3d',
  gold: '#ffc84d', green: '#4be08f', ink: '#150d09', card: '#1d1410', paper: '#ece5da'
};

// ------------------------------------------------------------------ maths
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, p) => a + (b - a) * p;
const prog = (t, t0, d = .35) => clamp((t - t0) / d);
const eio = p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
const eo = p => 1 - Math.pow(1 - clamp(p), 3);
const eob = (p, s = 2) => { p = clamp(p); return p === 0 ? 0 : 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2); };
const pop = (t, t0, d = .38) => t < t0 ? 0 : eob((t - t0) / d);
const rnd = (i, k = 1) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };
const TAU = Math.PI * 2;

// ------------------------------------------------------------------ canvas helpers
function at(c, x, y, s, rot, fn) { if (s <= 0.001) return; c.save(); c.translate(x, y); if (rot) c.rotate(rot); if (s !== 1) c.scale(s, s); fn(); c.restore(); }
function alpha(c, a, fn) { if (a <= 0.004) return; c.save(); c.globalAlpha *= clamp(a); fn(); c.restore(); }
const font = (size, weight = 800) => `${weight} ${size}px Inter`;
function text(c, s, x, y, size, o = {}) {
  c.save(); c.font = font(size, o.w || 800); c.textAlign = o.align || 'center'; c.textBaseline = o.base || 'middle';
  if (o.alpha !== undefined) c.globalAlpha *= clamp(o.alpha);
  if (o.stroke) { c.lineWidth = o.stroke; c.strokeStyle = o.strokeColor || C.ink; c.lineJoin = 'round'; c.strokeText(s, x, y); }
  c.fillStyle = o.color || C.white; c.fillText(s, x, y); c.restore();
}
function measure(c, s, size, w = 800) { c.save(); c.font = font(size, w); const m = c.measureText(s).width; c.restore(); return m; }
function rrect(c, x, y, w, h, r) { c.beginPath(); c.roundRect(x, y, w, h, Math.max(0, Math.min(r, w / 2, h / 2))); }
function strokeR(c, x, y, w, h, r, color = C.white, lw = 5) { rrect(c, x, y, w, h, r); c.lineWidth = lw; c.strokeStyle = color; c.stroke(); }
function fillR(c, x, y, w, h, r, color) { rrect(c, x, y, w, h, r); c.fillStyle = color; c.fill(); }

// soft wide band + crisp core, the reference's line look (bloom is added at composite time)
function halo(c, path, o = {}) {
  const lw = o.w || 6;
  c.save(); c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = o.color || C.white;
  const a = c.globalAlpha;
  if (o.halo !== 0) { c.globalAlpha = a * (o.halo || .15); c.lineWidth = lw * 3.2; c.beginPath(); path(c); c.stroke(); }
  c.globalAlpha = a; c.lineWidth = lw; if (o.dash) c.setLineDash(o.dash); if (o.offset) c.lineDashOffset = o.offset;
  c.beginPath(); path(c); c.stroke(); c.restore();
}
const seg = (c, x1, y1, x2, y2, o) => halo(c, k => { k.moveTo(x1, y1); k.lineTo(x2, y2); }, o);
const circle = (c, x, y, r, o) => halo(c, k => k.arc(x, y, r, 0, TAU), o);
function dot(c, x, y, r, color = C.white) { c.beginPath(); c.arc(x, y, r, 0, TAU); c.fillStyle = color; c.fill(); }

// polyline drawn progressively; returns the head point
function drawOn(c, pts, p, o = {}) {
  let L = 0; const d = [];
  for (let i = 1; i < pts.length; i++) { d.push(Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); L += d[i - 1]; }
  let rem = L * clamp(p); const out = [pts[0]];
  for (let i = 1; i < pts.length && rem > 0.01; i++) {
    const q = Math.min(1, rem / d[i - 1]);
    out.push([lerp(pts[i - 1][0], pts[i][0], q), lerp(pts[i - 1][1], pts[i][1], q)]); rem -= d[i - 1];
  }
  if (out.length > 1) halo(c, k => { k.moveTo(out[0][0], out[0][1]); for (const q of out.slice(1)) k.lineTo(q[0], q[1]); }, o);
  return out[out.length - 1];
}
function arrow(c, x1, y1, x2, y2, p, o = {}) {
  if (p <= 0) return;
  const h = drawOn(c, [[x1, y1], [x2, y2]], p, o), a = Math.atan2(y2 - y1, x2 - x1), L = o.head || 34;
  drawOn(c, [[h[0] - Math.cos(a - .6) * L, h[1] - Math.sin(a - .6) * L], h, [h[0] - Math.cos(a + .6) * L, h[1] - Math.sin(a + .6) * L]], 1, o);
}
function ripple(c, x, y, t, t0, o = {}) {
  const n = o.n || 3, dur = o.dur || .9, r0 = o.r0 || 40, r1 = o.r1 || 260;
  for (let i = 0; i < n; i++) {
    const p = (t - t0 - i * .12) / dur; if (p <= 0 || p >= 1) continue;
    c.save(); c.globalAlpha *= (1 - p) * .6; c.lineWidth = lerp(8, 1.5, p); c.strokeStyle = o.color || C.white;
    c.beginPath(); c.arc(x, y, lerp(r0, r1, eo(p)), 0, TAU); c.stroke(); c.restore();
  }
}
function pill(c, x, y, s, o = {}) {
  const size = o.size || 38, h = o.h || size * 1.85, w = measure(c, s, size, o.w || 700) + (o.padX || 30) * 2;
  if (o.fill) fillR(c, x - w / 2, y - h / 2, w, h, h / 2, o.fill);
  if (o.stroke !== null) strokeR(c, x - w / 2, y - h / 2, w, h, h / 2, o.stroke || C.white, o.lw || 3.5);
  text(c, s, x, y + 1, size, { w: o.w || 700, color: o.color || C.white }); return w;
}
// a pill that pops in at time t0
function popPill(c, x, y, s, t, t0, o = {}) { const p = pop(t, t0); if (p > 0) at(c, x, y, p, o.rot || 0, () => pill(c, 0, 0, s, o)); }
function leader(c, x1, y1, x2, y2, label, t, t0, o = {}) {
  const p = prog(t, t0, .3); if (p <= 0) return;
  dot(c, x1, y1, 8); drawOn(c, [[x1, y1], [x2, y2]], p, { w: 3.5 });
  alpha(c, prog(t, t0 + .2, .2), () => text(c, label, x2, y2 + (y2 > y1 ? 34 : -30), o.size || 40, { w: 700 }));
}
function check(c, x, y, r, p, color = C.white) { if (p > 0) drawOn(c, [[x - r * .55, y + r * .02], [x - r * .14, y + r * .42], [x + r * .6, y - r * .4]], p, { w: r * .24, color, halo: .12 }); }
function cross(c, x, y, r, p, color = C.red, w) {
  if (p <= 0) return; const o = { w: w || r * .24, color };
  drawOn(c, [[x - r, y - r], [x + r, y + r]], clamp(p * 2), o); if (p > .5) drawOn(c, [[x + r, y - r], [x - r, y + r]], clamp(p * 2 - 1), o);
}
function bolt(c, x, y, s, color = C.white) {
  c.save(); c.translate(x, y); c.scale(s / 100, s / 100); c.beginPath();
  c.moveTo(12, -52); c.lineTo(-28, 8); c.lineTo(-2, 8); c.lineTo(-12, 52); c.lineTo(28, -8); c.lineTo(2, -8); c.closePath();
  c.fillStyle = color; c.fill(); c.restore();
}
function heart(c, x, y, s, color = C.red) {
  c.save(); c.translate(x, y); c.scale(s / 100, s / 100); c.beginPath(); c.moveTo(0, 34);
  c.bezierCurveTo(-62, -10, -34, -60, 0, -28); c.bezierCurveTo(34, -60, 62, -10, 0, 34); c.fillStyle = color; c.fill(); c.restore();
}
function battery(c, x, y, w, h, level, o = {}) {
  const color = o.color || (level <= 30 ? C.red : C.white);
  strokeR(c, x - w / 2, y - h / 2, w, h, h * .28, color, o.lw || Math.max(4, h * .075));
  fillR(c, x + w / 2 + h * .08, y - h * .18, h * .11, h * .36, h * .055, color);
  const pad = h * .15, fw = (w - pad * 2) * clamp(level / 100);
  if (level > 0) fillR(c, x - w / 2 + pad, y - h / 2 + pad, Math.max(fw, h * .09), h - pad * 2, h * .14, color);
}
function clock(c, x, y, r, mins, o = {}) {
  circle(c, x, y, r, { w: 6 });
  for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; seg(c, x + Math.sin(a) * r * .8, y - Math.cos(a) * r * .8, x + Math.sin(a) * r * .9, y - Math.cos(a) * r * .9, { w: 4, halo: 0 }); }
  const ha = (mins % 720) / 720 * TAU, ma = (mins % 60) / 60 * TAU;
  seg(c, x, y, x + Math.sin(ha) * r * .46, y - Math.cos(ha) * r * .46, { w: 9, halo: 0 });
  seg(c, x, y, x + Math.sin(ma) * r * .72, y - Math.cos(ma) * r * .72, { w: 6, halo: 0, color: o.hand || C.white });
  dot(c, x, y, 9);
}
function sun(c, x, y, r, t) {
  circle(c, x, y, r, { w: 7 });
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + t * .5; seg(c, x + Math.cos(a) * r * 1.4, y + Math.sin(a) * r * 1.4, x + Math.cos(a) * r * 1.75, y + Math.sin(a) * r * 1.75, { w: 6 }); }
}
function moon(c, x, y, r, color = C.white) {
  halo(c, k => { k.arc(x, y, r, -Math.PI * .35, Math.PI * 1.05, false); k.quadraticCurveTo(x - r * .1, y - r * .1, x + r * Math.cos(-Math.PI * .35), y + r * Math.sin(-Math.PI * .35)); }, { w: 6, color });
}
function gauge(c, x, y, r, v, label, o = {}) {
  const a0 = Math.PI * .8, a1 = Math.PI * 2.2;
  halo(c, k => k.arc(x, y, r, a0, a1), { w: 7 });
  halo(c, k => k.arc(x, y, r, lerp(a0, a1, .72), a1), { w: 7, color: o.zone || C.red });
  for (let i = 0; i <= 10; i++) { const a = lerp(a0, a1, i / 10); seg(c, x + Math.cos(a) * r * .76, y + Math.sin(a) * r * .76, x + Math.cos(a) * r * .87, y + Math.sin(a) * r * .87, { w: 3.5, halo: 0 }); }
  const a = lerp(a0, a1, clamp(v));
  seg(c, x, y, x + Math.cos(a) * r * .72, y + Math.sin(a) * r * .72, { w: 9, color: C.red }); dot(c, x, y, 16);
  text(c, label, x, y + r * .95, o.size || 42, { w: 800 });
}
// stamp slams down at t0
function stamp(c, x, y, s, t, t0, o = {}) {
  if (t < t0) return;
  const p = clamp((t - t0) / .14), sc = lerp(2.3, 1, p * p), after = Math.max(0, t - t0 - .14);
  const jx = p >= 1 ? Math.sin(after * 90) * 9 * Math.exp(-after / .09) : 0;
  at(c, x + jx, y, sc, o.angle === undefined ? -.16 : o.angle, () => alpha(c, p, () => {
    const size = o.size || 96, w = measure(c, s, size, 900) + 76, h = size * 1.55;
    fillR(c, -w / 2, -h / 2, w, h, 20, 'rgba(20,6,4,.55)');
    strokeR(c, -w / 2, -h / 2, w, h, 20, o.color || C.red, 11); strokeR(c, -w / 2 + 16, -h / 2 + 16, w - 32, h - 32, 11, o.color || C.red, 3.5);
    text(c, s, 0, 5, size, { w: 900, color: o.color || C.red });
  }));
}
// finger tap: a touch dot slides up and presses at t0
function tap(c, x, y, t, t0) {
  if (t < t0 - .3 || t > t0 + .45) return;
  const p = prog(t, t0 - .3, .28), yy = y + (1 - eo(p)) * 150, press = (t >= t0 && t < t0 + .14) ? .8 : 1;
  ripple(c, x, y, t, t0, { r0: 30, r1: 150, n: 2, dur: .45 });
  at(c, x, yy, press, 0, () => alpha(c, Math.min(1, p * 2) * (1 - prog(t, t0 + .3, .15)), () => { dot(c, 0, 0, 30, 'rgba(255,246,238,.92)'); circle(c, 0, 0, 46, { w: 4 }); }));
}

// ------------------------------------------------------------------ background
let _bg = null;
function background() {
  if (_bg) return _bg;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d');
  const g = c.createRadialGradient(540, 820, 60, 540, 900, 1250);
  g.addColorStop(0, '#20150f'); g.addColorStop(.55, '#120b08'); g.addColorStop(1, '#070403');
  c.fillStyle = g; c.fillRect(0, 0, W, H); return (_bg = cv);
}
function particles(c, T, vx, vy) {
  c.save();
  for (let i = 0; i < 130; i++) {
    const x = ((rnd(i) * W + T * 14 * (rnd(i, 3) - .5)) % W + W) % W, y = ((rnd(i, 2) * H - T * (7 + rnd(i, 4) * 18)) % H + H) % H;
    const r = .8 + rnd(i, 5) * 2, a = (.1 + .38 * rnd(i, 6)) * (.65 + .35 * Math.sin(T * 2.2 + i));
    c.globalAlpha = a; c.strokeStyle = C.white; c.lineWidth = r * 1.6; c.lineCap = 'round';
    c.beginPath(); c.moveTo(x, y); c.lineTo(x - vx * (1 + r), y - vy * (1 + r) + .01); c.stroke();
  }
  for (let i = 0; i < 14; i++) {
    const x = ((rnd(i, 11) * W + T * 22 * (rnd(i, 13) - .5)) % W + W) % W, y = ((rnd(i, 12) * H - T * (10 + rnd(i, 14) * 20)) % H + H) % H;
    c.globalAlpha = .035 + .03 * rnd(i, 15); dot(c, x, y, 9 + rnd(i, 16) * 20);
  }
  c.restore();
}
