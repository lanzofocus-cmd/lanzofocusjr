// v10 hook stunt (generated: shared prelude + body)
(() => {
const V3 = THREE.Vector3;
const MT = (c, r = .5, m = .05, e = 0, ec = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, emissive: ec || 0, emissiveIntensity: e });
function room(o = {}) {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -11; sc.right = 11; sc.top = 11; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2); S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 260, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
  return { key, rim };
}
function txt(text, w = 512, h = 256, o = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  if (o.bg) { g.fillStyle = o.bg; g.fillRect(0, 0, w, h) }
  g.font = `${o.weight || 900} ${o.size || 160}px ${o.font || 'Arial'}, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = o.color || '#fff';
  if (o.stroke) { g.lineWidth = o.sw || 8; g.strokeStyle = o.stroke; g.strokeText(text, w / 2, h / 2 + (o.dy || 0)) }
  g.fillText(text, w / 2, h / 2 + (o.dy || 0)); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
// keyframed camera: rows [t, px,py,pz, lx,ly,lz, fov], smooth Catmull-Rom (no stops at keys)
function camRig(K) {
  const n = K.length, col = i => K.map(r => r[i]);
  const ch = c => c.map((v, i) => { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); return (c[b] - c[a]) / ((K[b][0] - K[a][0]) || 1) });
  const cols = [], tans = []; for (let i = 1; i < 8; i++) { cols.push(col(i)); tans.push(ch(col(i))) }
  return t => {
    let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++; const t0 = K[i][0], t1 = K[i + 1][0], h = t1 - t0, s = cl((t - t0) / h), s2 = s * s, s3 = s2 * s;
    const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
    const v = cols.map((c, j) => h00 * c[i] + h10 * h * tans[j][i] + h01 * c[i + 1] + h11 * h * tans[j][i + 1]);
    CAM.position.set(v[0], v[1], v[2]); CAM.lookAt(v[3], v[4], v[5]); CAM.fov = v[6]; CAM.updateProjectionMatrix();
  };
}
function shake(a, f = 120) { CAM.position.x += a * Math.sin(CURT * f); CAM.position.y += a * .8 * Math.sin(CURT * f * 1.3 + 1); CAM.updateProjectionMatrix() }
// debris pool: n pieces; at(e, origin, speed) places them ballistically from t=e after burst (floor bounce)
function debris(n, geo, cols, size = 1) {
  const g = new THREE.Group(); S.add(g); const ms = [], ph = [];
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(geo, MT(cols[i % cols.length], .4, .1, .25, cols[i % cols.length])); m.castShadow = true; m.scale.setScalar(size * (.5 + rnd())); g.add(m); ms.push(m); ph.push([rnd() * 6.28, .4 + rnd(), rnd() * 6.28, rnd()]) }
  return { g, at(e, o, spd = 6, up = 6, gy = 9.8, floor = .1) {
    ms.forEach((m, i) => { m.visible = e > 0; if (e <= 0) return; const p = ph[i], a = p[0], s = spd * p[1];
      let y = o.y + up * p[3] * e - .5 * gy * e * e; let vy = up * p[3] - gy * e; if (y < floor) { const tb = (up * p[3] + Math.sqrt(Math.max(0, up * p[3] * up * p[3] + 2 * gy * (o.y - floor)))) / gy; const e2 = e - tb; const v0 = (up * p[3] - gy * tb) * -.4; y = floor + Math.max(0, v0 * e2 - .5 * gy * e2 * e2) }
      m.position.set(o.x + Math.cos(a) * s * e * .8, y, o.z + Math.sin(a) * s * e * .8); m.rotation.set(e * 5 * p[1] + p[2], e * 3 * p[0], p[2]) }) } };
}
function bangFx(o, color = 0xffc070) { // sprite fireball: show(e,pos,scale)
  const sp = []; for (let i = 0; i < 10; i++) { const s = glow(i < 5 ? color : 0xffffff, 1, 0); S.add(s); sp.push(s) }
  const L = new THREE.PointLight(color, 0, 30); S.add(L);
  return (e, p, sc = 1) => { L.position.copy(p); L.intensity = e > 0 ? 120 * Math.exp(-e * 4) * sc : 0; sp.forEach((s, i) => { s.visible = e > 0; if (e <= 0) return; const k = i % 5, r = (.6 + e * 7) * (.6 + k * .18) * sc; const a = k * 1.9 + i;
    s.position.set(p.x + Math.cos(a) * r * .25, p.y + Math.sin(a * 1.7) * r * .2, p.z + Math.sin(a) * r * .25); s.scale.setScalar(r * 2); s.material.opacity = Math.max(0, .9 - e * 1.8) }) };
}
// simple gait on a humanMan after userData.update(): ph = phase rad, amp 0..1
function gait(f, ph, amp = 1, arms = true) {
  const J = f.userData.J, s = Math.sin(ph), c = Math.cos(ph);
  J.rHp.rotation.x = -.55 * s * amp; J.lHp.rotation.x = .55 * s * amp; J.rKn.rotation.x = .08 + Math.max(0, .9 * Math.sin(ph + 1.2)) * amp; J.lKn.rotation.x = .08 + Math.max(0, .9 * Math.sin(ph + 1.2 + Math.PI)) * amp;
  J.rAn.rotation.x = -.05; J.lAn.rotation.x = -.05;
  if (arms) { J.rSh.rotation.x = .08 + .55 * s * amp; J.lSh.rotation.x = .08 - .55 * s * amp; J.rEl.rotation.x = -.5 - .3 * amp; J.lEl.rotation.x = -.5 - .3 * amp }
  J.hips.position.y = .98 - .03 * amp + Math.abs(c) * .035 * amp; J.spine.rotation.x = .08 * amp; J.hips.rotation.y = .1 * s * amp; J.spine.rotation.y = -.12 * s * amp;
}
function humanize(f) { f.traverse(o => { if (o.isMesh) { o.material.envMapIntensity = .35; if (o.material.roughness < .5) o.material.roughness = .6 } }) }

// THE KID PAID TO DRAW: a kid scribbles with a giant crayon on a wall-size sheet; giant gold coins start to rain, bury the floor, the drawing greys out, a monster coin slams down.
T.v10 = (P) => {
  room(); S.userData.blurN = t => (t > 8.4 && t < 9.4) ? 4 : 1;
  const V = THREE.Vector3;
  const f = humanMan({ skin: 0xb9805a, hair: 0x14100d, cloth: 0xf0c030, pants: 0x3a5f9a, shoe: 0xe8e8ee, stubble: false }); humanize(f); f.rotation.y = Math.PI; f.scale.setScalar(.82); S.add(f);
  const J = f.userData.J, PZ = -6.5, PW = 5.6, PH = 7, PY0 = .35;
  // paper board on easel (hinged at the bottom)
  const bg = new THREE.Group(); bg.position.set(0, PY0, PZ); S.add(bg);
  const cv = document.createElement('canvas'); cv.width = 448; cv.height = 560; const g2 = cv.getContext('2d'); const ptex = new THREE.CanvasTexture(cv); ptex.colorSpace = THREE.SRGBColorSpace; ptex.anisotropy = 4;
  const paper = new THREE.Mesh(new THREE.BoxGeometry(PW, PH, .12), [MT(0x8a8574, .8), MT(0x8a8574, .8), MT(0x8a8574, .8), MT(0x8a8574, .8), new THREE.MeshStandardMaterial({ map: ptex, roughness: .9, color: 0x9a9a9a }), MT(0x8a8574, .8)]); paper.position.y = PH / 2; paper.castShadow = true; paper.receiveShadow = true; bg.add(paper);
  for (const sx of [-1, 1]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(.25, PH + 1.4, .25), MT(0xb98a54, .6)); leg.position.set(sx * (PW / 2 + .25), (PH + 1.4) / 2 - .35, -.4); leg.castShadow = true; leg.rotation.x = -.05; bg.add(leg) }
  const bar = new THREE.Mesh(new THREE.BoxGeometry(PW + .8, .25, .3), MT(0xb98a54, .6)); bar.position.set(0, .9, -.05); bar.castShadow = true; bg.add(bar);
  // crayon
  const cr = new THREE.Group(); { const wax = MT(0xe03a2e, .55); const body = new THREE.Mesh(new THREE.CylinderGeometry(.11, .11, 1.3, 20), wax); body.position.y = -.65; body.castShadow = true; cr.add(body);
    const band = new THREE.Mesh(new THREE.CylinderGeometry(.115, .115, .7, 20), MT(0xf5efe0, .7)); band.position.y = -.5; cr.add(band);
    const tip = new THREE.Mesh(new THREE.ConeGeometry(.11, .26, 20), wax); tip.position.y = -1.43; tip.rotation.x = Math.PI; cr.add(tip); }
  cr.position.set(0, -.06, 0); J.rWr.add(cr); const tipO = new THREE.Object3D(); tipO.position.set(0, -1.56, 0); cr.add(tipO);
  // kid pose (also used offline to precompute strokes)
  let kz = -5.2; const drawing = t => (t > .15 && t < 4.1) ? 1 : (t > 5.4 && t < 8.55 ? .6 : 0);
  const pose = (t) => {
    const e = t - 8.75, d = drawing(t), look = io(seg(t, 4.2, 4.6)) * (1 - io(seg(t, 5.0, 5.5)));
    f.position.set(0 + .12 * Math.sin(t * 1.3), 0, kz); f.rotation.y = Math.PI; f.userData.update(t, 'stand', {});
    const sw = Math.sin(t * 2.1), sw2 = Math.sin(t * 3.4 + 1), slump = io(seg(t, 5.5, 7.5));
    const a = d > 0 ? d : 0;
    J.rSh.rotation.set(lerp(-.5, -1.52 + .22 * sw2 - .06 * slump, a), lerp(0, -.38 * sw, a), .1); J.rEl.rotation.x = lerp(-.25, -.18, a); J.rWr.rotation.set(lerp(0, -.1, a), 0, 0);
    J.head.rotation.set(-.35 * look + .25 * slump, .15 * sw * a, 0); J.spine.rotation.x = .05 + .22 * slump; J.lSh.rotation.set(.1, 0, -.12 - .1 * a * Math.sin(t * 2.1 + 1.5));
    if (e > 0) { J.rSh.rotation.set(-.4 - .6 * Math.exp(-e * 5), 0, .5); J.lSh.rotation.set(-.4, 0, -.5); J.rEl.rotation.x = -.8; J.lEl.rotation.x = -.8; J.head.rotation.x = -.15 }
  };
  // calibrate so the crayon tip meets the paper, then precompute strokes
  pose(1.5); f.updateMatrixWorld(true); const wp = new V(); tipO.getWorldPosition(wp); kz += (PZ + .09 - wp.z) * .98; pose(1.5); f.updateMatrixWorld(true); tipO.getWorldPosition(wp); kz += (PZ + .09 - wp.z);
  const strokes = []; let prev = null; for (let t = 0; t < 8.6; t += 1 / 45) { pose(t); f.updateMatrixWorld(true); tipO.getWorldPosition(wp); const on = drawing(t) > 0 && wp.z < PZ + .4 && Math.abs(wp.x) < PW / 2 - .1 && wp.y > PY0 + .3 && wp.y < PY0 + PH - .2; if (on) strokes.push([t, (wp.x + PW / 2) / PW * 448, 560 - (wp.y - PY0) / PH * 560, prev ? 1 : 0]); prev = on ? 1 : 0; if (!on) prev = 0 }
  const COLS = [[0, '#e03a2e'], [1.2, '#f2b81a'], [2.2, '#2f7fe0'], [3.1, '#2fa86a'], [4.4, '#e03a2e']];
  const cc = document.createElement('canvas'); cc.width = 448; cc.height = 560; const g3 = cc.getContext('2d');
  const base = () => { g3.fillStyle = '#efe6d0'; g3.fillRect(0, 0, 448, 560); g3.lineCap = g3.lineJoin = 'round';
    g3.fillStyle = '#f7c21a'; g3.beginPath(); g3.arc(350, 100, 48, 0, 7); g3.fill(); g3.strokeStyle = '#f7a21a'; g3.lineWidth = 9; for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; g3.beginPath(); g3.moveTo(350 + Math.cos(a) * 62, 100 + Math.sin(a) * 62); g3.lineTo(350 + Math.cos(a) * 92, 100 + Math.sin(a) * 92); g3.stroke() }
    g3.fillStyle = '#d9473a'; g3.fillRect(60, 360, 150, 110); g3.fillStyle = '#7a3a22'; g3.beginPath(); g3.moveTo(40, 362); g3.lineTo(135, 280); g3.lineTo(230, 362); g3.closePath(); g3.fill(); g3.fillStyle = '#4a8fe0'; g3.fillRect(100, 395, 40, 40); g3.fillStyle = '#5a3a1a'; g3.fillRect(160, 410, 34, 60);
    g3.fillStyle = '#6a3f1e'; g3.fillRect(330, 330, 24, 140); g3.fillStyle = '#35a860'; for (const [x, y, r] of [[342, 300, 52], [305, 335, 38], [380, 335, 38]]) { g3.beginPath(); g3.arc(x, y, r, 0, 7); g3.fill() }
    g3.strokeStyle = '#3aa860'; g3.lineWidth = 8; g3.beginPath(); g3.moveTo(0, 478); for (let x = 0; x <= 448; x += 28) g3.lineTo(x, 478 + (x / 28 % 2 ? 12 : -4)); g3.stroke();
    for (let i = 0; i < 7; i++) { const x = 30 + i * 62, y = 515; g3.fillStyle = ['#e94b8a', '#f7c21a', '#7a5ae0'][i % 3]; g3.beginPath(); g3.arc(x, y, 14, 0, 7); g3.fill() } };
  const paintTo = t => { base(); g3.lineWidth = 15; let cp = null, c = '#e03a2e';
    for (let i = 0; i < strokes.length; i++) { const s = strokes[i]; if (s[0] > t) break; for (const [ct, cc2] of COLS) if (s[0] >= ct) c = cc2;
      if (s[3] && cp) { g3.strokeStyle = c; g3.beginPath(); g3.moveTo(cp[1], cp[2]); g3.lineTo(s[1], s[2]); g3.stroke() } cp = s }
    const grey = io(seg(t, 5.0, 8.4)); g2.filter = grey > 0 ? `grayscale(${grey}) brightness(${1 - .4 * grey})` : 'none'; g2.drawImage(cc, 0, 0); g2.filter = 'none'; ptex.needsUpdate = true };
  // coins
  const NC = 96, coinG = new THREE.CylinderGeometry(.8, .8, .2, 40), coinM = new THREE.MeshStandardMaterial({ color: 0xf0b92a, roughness: .28, metalness: .75, emissive: 0x6a4200, emissiveIntensity: .18 });
  const ctex = txt('$', 256, 256, { size: 190, color: '#a8740c', bg: '#f2b92a', weight: 900 }); const faceM = new THREE.MeshStandardMaterial({ color: 0xffd25a, roughness: .3, metalness: .6, map: ctex, emissive: 0x6a4200, emissiveIntensity: .2 });
  const coins = [], cellH = {}; for (let i = 0; i < NC + 1; i++) {
    const big = i === NC; const m = new THREE.Mesh(coinG, [coinM, faceM, faceM]); m.castShadow = true; m.receiveShadow = true; S.add(m);
    let x, z, ts, rest, rot, tilt = 0; if (big) { x = 0; z = -2.6; ts = 7.6; rest = .45; m.scale.set(2.4, 2.4, 2.4) } else {
      const k = i / NC; ts = i === 0 ? 4.25 : 4.8 + Math.pow(k, 1.1) * 3.5; do { x = (rnd() - .5) * 7.6; z = -1.3 - rnd() * 5.0 } while (Math.hypot(x - .1, z + 5.2) < 1.7 || (Math.abs(x) < 1.7 && z > -5.0) || z < -5.7 && Math.abs(x) > 3);
      const key = Math.round(x / 1.5) + ',' + Math.round(z / 1.5); cellH[key] = (cellH[key] || 0) + 1; rest = .12 + (cellH[key] - 1) * .22; tilt = (rnd() - .5) * .35 * (cellH[key] > 1 ? 1.6 : 1) }
    coins.push({ m, x, z, ts, rest, rot: rnd() * 6.28, tilt, big, tl: rnd() * 6.28, spin: 3 + rnd() * 6, H: big ? 17 : 11 + rnd() * 3 });
  }
  const BANG = 8.78, shock = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })); shock.rotation.x = -Math.PI / 2; shock.position.set(0, .08, -2.6); S.add(shock);
  const bang = bangFx(0, 0xffd27a); const pieces = [0, 1].map(i => { const p = new THREE.Mesh(new THREE.CylinderGeometry(.11, .11, .6, 14), MT(0xe03a2e, .55)); p.castShadow = true; S.add(p); return p });
  const cam = camRig([[0, 1.7, 1.9, -4.1, .1, 1.95, -6.5, 40], [1.7, 3.5, 2.3, -1.2, 0, 2.2, -6, 50], [3.8, -3.4, 1.9, .2, 0, 1.6, -5.5, 50], [5.5, 2.6, 3.6, 1.6, 0, 1.2, -4.4, 54], [7.5, .8, 4.4, 2.4, 0, 1.2, -4.9, 52], [8.55, 1.6, 3.8, 1.6, 0, 1.5, -5.0, 44], [9.1, 2.6, 4.4, 3.6, 0, 1.2, -4.2, 56], [10.12, 0, 5.2, 6.0, 0, 1.0, -4.5, 62]]);
  let lastPaint = -1;
  return u => {
    const t = CURT, e = t - BANG; pose(t);
    const q = Math.floor(t * 20) / 20; if (q !== lastPaint) { paintTo(t); lastPaint = q }
    // crayon snap
    cr.visible = e < 0; pieces.forEach((p, i) => { p.visible = e > 0; if (e > 0) { const wp2 = new V(); tipO.getWorldPosition(wp2); p.position.set(.5 + (i ? .6 : -.1) * e * 3, 1.8 + 3 * e - 4.9 * e * e + (i ? .2 : 0), -4.2 + (i ? 1 : .2) * e * 3); p.rotation.set(e * 9 * (i ? 1 : -1), 0, e * 6) } });
    // coins
    coins.forEach(c => { const m = c.m; const tf = Math.sqrt(2 * (c.H - c.rest) / 22); const s = t - c.ts; if (s < 0) { m.visible = false; return } m.visible = true; let y, rx = c.tilt, ry = c.rot + s * c.spin * .3;
      if (c.big) { const k = cl((t - 7.6) / 1.18); y = c.rest + c.H * (1 - k * k); m.position.set(c.x, y, c.z); m.rotation.set(0, ry * .2, 0); if (e > 0) { m.position.y = c.rest + .05 * Math.exp(-e * 8) * Math.abs(Math.sin(e * 30)) } return }
      if (s < tf) { y = c.rest + c.H - .5 * 22 * s * s + 0; y = c.H + c.rest - .5 * 22 * s * s; rx = c.tilt + Math.sin(s * c.spin + c.tl) * .9 * (1 - s / tf * .8) } else { const b = s - tf, v0 = 22 * tf * .3; y = c.rest + Math.max(0, v0 * b - 11 * b * b); const k = Math.exp(-b * 3); rx = c.tilt + Math.sin(b * 14 + c.tl) * .5 * k }
      if (e > 0) { y += 1.7 * Math.exp(-e * 2.6) * Math.abs(Math.sin(e * 9 + c.tl)) * (1 - Math.hypot(c.x, c.z + 2.6) / 14) }
      m.position.set(c.x, y, c.z); m.rotation.set(rx, ry, c.tilt * 2); if (e > 0) m.rotation.z += e * Math.sin(c.tl) * 2 });
    // impact
    shock.material.opacity = e > 0 && e < .6 ? (1 - e / .6) * .9 : 0; shock.scale.setScalar(1 + Math.max(0, e) * 14); bang(e, new V(0, 1.2, -2.6), .9);
    // kid blown back on impact
    if (e > 0) { f.position.z = kz + 1.2 * (1 - Math.exp(-e * 4)); f.position.y = .5 * Math.sin(Math.min(e, .6) / .6 * Math.PI); f.rotation.x = -.5 * (1 - Math.exp(-e * 5)); f.rotation.y = Math.PI }
    if (t > 4.2 && t < 4.35) { } cam(t); if (e > 0 && e < .7) shake(.16 * Math.exp(-e * 3), 80); if (t > 4.25 && t < 4.5) shake(.03, 90);
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (e > 0 && e < .1 ? .5 : 0);
  };
};

})();
