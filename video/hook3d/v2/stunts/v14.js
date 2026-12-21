// v14 hook stunt (generated: shared prelude + body)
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
  return (t, o) => {
    let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++; const t0 = K[i][0], t1 = K[i + 1][0], h = t1 - t0, s = cl((t - t0) / h), s2 = s * s, s3 = s2 * s;
    const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
    const v = cols.map((c, j) => h00 * c[i] + h10 * h * tans[j][i] + h01 * c[i + 1] + h11 * h * tans[j][i + 1]);
    if (o) { v[0] += o.x; v[1] += o.y; v[2] += o.z; v[3] += o.x; v[4] += o.y; v[5] += o.z } CAM.position.set(v[0], v[1], v[2]); CAM.lookAt(v[3], v[4], v[5]); CAM.fov = v[6]; CAM.updateProjectionMatrix();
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

// THE CALENDAR THAT RESETS: a man sprints at a giant wall calendar; each time the page is ripped off he is snapped back to the start line. The last sprint hits the calendar and it explodes into paper.
T.v14 = (P) => {
  room(); S.userData.blurN = t => ((t > 2.3 && t < 2.8) || (t > 4.3 && t < 4.8) || (t > 6.2 && t < 6.7) || (t > 8.3 && t < 9.4)) ? 4 : 1;
  const V = THREE.Vector3;
  const man = humanMan({ skin: 0xa9754f, hair: 0x15100c, cloth: 0xf2f2f4, pants: 0x1c2438, shoe: 0xe84a3a }); humanize(man); S.add(man); const J = man.userData.J;
  const SZ = -4.4, CZ = -14, RUNS = [[.9, 2.5], [3.1, 4.5], [5.1, 6.4], [7.0, 8.78]];
  // start line
  const line = new THREE.Mesh(new THREE.BoxGeometry(5, .04, .32), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false })); line.position.set(0, .03, SZ + .25); S.add(line);
  const lglow = new THREE.Mesh(new THREE.PlaneGeometry(5.4, 1.6), new THREE.MeshBasicMaterial({ color: 0x8fc8ff, transparent: true, opacity: .28, blending: THREE.AdditiveBlending, depthWrite: false })); lglow.rotation.x = -Math.PI / 2; lglow.position.set(0, .04, SZ + .25); S.add(lglow);
  const ring = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 48), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })); ring.rotation.x = -Math.PI / 2; ring.position.set(0, .06, SZ); S.add(ring);
  const rflash = glow(0xcfe8ff, 3, 0); rflash.position.set(0, 1.0, SZ); S.add(rflash);
  // calendar
  const CW = 7.2, CH = 8.6, CY = 5.6; const cal = new THREE.Group(); cal.position.set(0, CY, CZ); S.add(cal);
  const board = new THREE.Mesh(new THREE.BoxGeometry(CW + .5, CH + .4, .3), MT(0x2b3350, .5, .1)); board.castShadow = true; board.position.z = -.2; cal.add(board);
  for (let i = 0; i < 14; i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(.24, .05, 10, 24), MT(0xd8dce6, .25, .9)); r.position.set(-CW / 2 + .5 + i * (CW - 1) / 13, CH / 2 + .15, .0); r.castShadow = true; cal.add(r) }
  const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN']; const pages = MONTHS.map((m, k) => {
    const c = document.createElement('canvas'); c.width = 512; c.height = 610; const g = c.getContext('2d'); g.fillStyle = '#f6f1e4'; g.fillRect(0, 0, 512, 610); g.fillStyle = '#d8352f'; g.fillRect(0, 0, 512, 120);
    g.fillStyle = '#fff'; g.font = '900 84px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(m, 256, 62);
    g.fillStyle = '#555'; g.font = '700 26px Arial'; ['M', 'T', 'W', 'T', 'F', 'S', 'S'].forEach((d, i) => g.fillText(d, 52 + i * 68, 150));
    g.fillStyle = '#222'; g.font = '700 34px Arial'; let d = 1; for (let r = 0; r < 5; r++) for (let q = 0; q < 7; q++) { if (d > 30) break; g.fillText(String(d), 52 + q * 68, 205 + r * 76); d++ }
    g.strokeStyle = '#d8352f'; g.lineWidth = 9; g.beginPath(); g.ellipse(52, 205, 34, 28, -.2, 0, 7); g.stroke();
    const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4; const pm = new THREE.Mesh(new THREE.PlaneGeometry(CW, CH), new THREE.MeshStandardMaterial({ map: tx, roughness: .9, color: 0x9a9a9a, side: THREE.DoubleSide })); pm.castShadow = true; pm.receiveShadow = true;
    pm.position.set(0, CY - .1, CZ + .02 + (5 - k) * .014); S.add(pm); return pm });
  const RIP = [2.5, 4.5, 6.4, 8.78];
  // confetti paper for the final burst
  const NP = 150, paper = [], pg = new THREE.PlaneGeometry(.5, .65); for (let i = 0; i < NP; i++) { const m = new THREE.Mesh(pg, new THREE.MeshStandardMaterial({ color: [0xb8b2a0, 0xb8b2a0, 0xb02a26, 0xc8c8c8][i % 4], roughness: .8, side: THREE.DoubleSide, emissive: 0x333333, emissiveIntensity: .3 })); m.castShadow = true; S.add(m); paper.push({ m, a: rnd() * 6.283, sp: 2 + rnd() * 7, up: rnd() * 6, rot: [rnd() * 9, rnd() * 9, rnd() * 9], ox: (rnd() - .5) * 6, oy: (rnd() - .5) * 7 }) }
  const bang = bangFx(0, 0xffd8a0);
  const cam = camRig([[0, 2.0, .9, 1.0, 0, 2.2, -9, 56], [1.7, 2.8, 1.4, -1.4, 0, 1.5, -6.5, 46], [3.3, -2.8, 1.3, -2.6, 0, 1.5, -7, 46], [5.0, 2.5, 1.2, -3.4, 0, 1.6, -8, 46], [6.8, 0, 1.4, .0, 0, 1.9, -9, 50], [8.2, .9, 1.7, -4.4, 0, 2.2, -12, 44], [8.78, 1.5, 1.9, -6.4, 0, 2.5, -13, 40], [9.4, 3.2, 2.8, -3.4, 0, 3.6, -13.5, 52], [10.12, 5.0, 3.6, -.2, 0, 4.0, -13.5, 62]]);
  const sprint = (t, a, b, ex = 1) => { const k = cl((t - a) / (b - a)); return k };
  return u => {
    const t = CURT, e = t - 8.78; let z = SZ, mode = 'brace', run = false, k = 0, ri = -1;
    RUNS.forEach(([a, b], i) => { if (t >= a && t < b) { run = true; k = (t - a) / (b - a); ri = i } });
    const lastR = RUNS.filter(r => t >= r[1]).length;
    const dist = [5.2, 5.2, 5.2, 7.6][Math.max(0, ri)];
    if (run) z = SZ - dist * (ri === 3 ? Math.pow(k, 1.25) : (1 - Math.pow(1 - k, 1.0)) * 1 + 0 * k); else if (t >= 8.78) z = SZ - 7.6;
    man.position.set(0, 0, z); man.rotation.y = Math.PI; man.rotation.x = 0;
    man.userData.update(t, run ? 'stand' : 'brace', {});
    if (run) { const sp = 11 + ri * 1.2; gait(man, t * sp, 1.25, true); J.spine.rotation.x += .28; J.rSh.rotation.z = .18; J.lSh.rotation.z = -.18; J.head.rotation.x = -.15 }
    else if (t < .9) { man.userData.update(t, 'brace', {}); J.spine.rotation.x += .1 }
    if (t > 8.78) { J.spine.rotation.x = -.2; man.position.z = z + .4 * (1 - Math.exp(-e * 5)); J.rSh.rotation.set(-.5, 0, .6); J.lSh.rotation.set(-.5, 0, -.6) }
    // reset flashes at each rip
    let rf = 0, rp = 0; RIP.slice(0, 3).forEach(r => { const s = t - r; if (s > 0 && s < .6) { rf = Math.max(rf, 1 - s / .6); rp = s / .6 } });
    ring.material.opacity = rf * .9; ring.scale.setScalar(.5 + rp * 5); rflash.material.opacity = rf * .8; rflash.scale.setScalar(3 + rp * 3);
    // pages
    pages.forEach((p, k2) => { const r = RIP[k2]; if (r === undefined || t < r) { p.visible = true; p.position.set(0, CY - .1, CZ + .02 + (5 - k2) * .014); p.rotation.set(0, 0, 0); return }
      const s = t - r; if (k2 === 3) { p.visible = false; return } p.visible = s < 1.4; const spd = k2 % 2 ? -1 : 1; p.position.set(CZ * 0 + spd * 2.5 * s * (1 + s), CY - .1 + 3.2 * s - 6 * s * s, CZ + .02 + 3.5 * s + (5 - k2) * .014); p.rotation.set(-.9 * s, spd * .8 * s, spd * 1.6 * s) });
    // final burst
    paper.forEach((q, i) => { const m = q.m; m.visible = e > 0; if (e <= 0) return; const s = e; const vx = Math.cos(q.a) * q.sp, vz = 4 + Math.abs(Math.sin(q.a)) * q.sp * .9; let y = CY + q.oy * .5 + q.up * s - 6.5 * s * s; if (y < .08) y = .08 + .04 * Math.sin(s * 9 + i); m.position.set(q.ox * .6 + vx * s * .55, y, CZ + .3 + vz * s * .5 * Math.exp(-s * .4)); m.rotation.set(q.rot[0] + s * 4, q.rot[1] + s * 3, q.rot[2] + s * 5 * (y > .1 ? 1 : 0)) });
    bang(e, new V(0, 3.0, CZ + 1.3), 1.6);
    cam(t); if (e > 0 && e < .6) shake(.16 * Math.exp(-e * 4), 90); RIP.slice(0, 3).forEach(r => { const s = t - r; if (s > 0 && s < .3) shake(.05 * (1 - s / .3), 100) });
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (e > 0 && e < .1 ? .5 : 0);
  };
};

})();
