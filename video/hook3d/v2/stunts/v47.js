(() => {
const V3 = THREE.Vector3;
const mat = (c, r = .5, m = 0, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
const add = (par, geo, m, pos = [0, 0, 0], rot = [0, 0, 0], sc = [1, 1, 1]) => { const o = new THREE.Mesh(geo, m); o.position.set(...pos); o.rotation.set(...rot); o.scale.set(...sc); o.castShadow = o.receiveShadow = true; par.add(o); return o };
const lathe = (pr, seg = 40) => new THREE.LatheGeometry(pr.map(p => new THREE.Vector2(p[0], p[1])), seg);
const mix = (a, b, k) => new THREE.Color(a).lerp(new THREE.Color(b), cl(k));
const sm = (a, b, x) => { const k = seg(x, a, b); return k * k * (3 - 2 * k) };
function stage(o = {}) {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2); S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
  return key;
}
// continuous camera through keyframes [t,[pos],[look],fov] (Catmull-Rom, no cuts)
function rig(K) {
  const cr = (a, b, c, d, k) => .5 * (2 * b + (-a + c) * k + (2 * a - 5 * b + 4 * c - d) * k * k + (-a + 3 * b - 3 * c + d) * k * k * k);
  return t => {
    let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++;
    const k = cl((t - K[i][0]) / (K[i + 1][0] - K[i][0])), g = j => K[Math.max(0, Math.min(K.length - 1, j))];
    const f = (idx, c) => cr(g(i - 1)[idx][c], g(i)[idx][c], g(i + 1)[idx][c], g(i + 2)[idx][c], k);
    CAM.position.set(f(1, 0), f(1, 1), f(1, 2)); CAM.lookAt(f(2, 0), f(2, 1), f(2, 2));
    CAM.fov = cr(g(i - 1)[3], g(i)[3], g(i + 1)[3], g(i + 2)[3], k); CAM.updateProjectionMatrix();
  };
}
const sparks = (n, col = 0xffd27a, size = .35) => { const a = []; for (let i = 0; i < n; i++) { const s = glow(col, size, 0); s.visible = false; S.add(s); a.push(s) } return a };
const whiteout = t => { S.userData.whiteFlash = seg(t, 9.55, 10.08) };
const vtxBend = (g, f) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = f(p.getX(i), p.getY(i), p.getZ(i)); p.setXYZ(i, v[0], v[1], v[2]) } g.computeVertexNormals(); return g };
const txt = (lines, w = 512, h = 512, bg = '#f4f1e8', fg = '#222', font = 'bold 90px Arial') => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = fg; g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle'; lines.forEach((l, i) => g.fillText(l, w / 2, h / 2 + (i - (lines.length - 1) / 2) * 100)); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t };
function longHair(m, c = 0x5a2d12) { const hm = mat(c, .45, .05); const h = m.userData.J.head;
  add(h, new THREE.SphereGeometry(.1, 24, 18), hm, [0, .0, -.05], [0, 0, 0], [1.1, 2.2, .95]); add(h, new THREE.SphereGeometry(.07, 16, 12), hm, [.095, .05, .01], [0, 0, 0], [.6, 1.6, .9]); add(h, new THREE.SphereGeometry(.07, 16, 12), hm, [-.095, .05, .01], [0, 0, 0], [.6, 1.6, .9]); }
const pk = (a, b, k) => { k = cl(k); k = k * k * (3 - 2 * k); return a + (b - a) * k };
T.v47 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.7 && t < 9.5)) ? 4 : 1;
  const WZ = -.75, PGZ = -1.93;
  const wom = humanMan({ skin: 0xb98562, hair: 0x2a1a14, cloth: 0x8a5a9a, pants: 0x2a2f45, shoe: 0xf0f0f0, stubble: false }); longHair(wom, 0x2a1a14); wom.position.set(0, 0, WZ); wom.rotation.y = Math.PI; S.add(wom);
  const J = wom.userData.J;
  // giant pen in right hand
  const penG = new THREE.Group(); J.rWr.add(penG); penG.rotation.set(-.35, 0, 0);
  add(penG, new THREE.CylinderGeometry(.03, .03, 1.5, 16), mat(0xe8c14a, .25, .9), [0, -.45, 0]); add(penG, new THREE.CylinderGeometry(.03, .004, .22, 14), mat(0x20202a, .3, .8), [0, -1.3, 0]); add(penG, new THREE.CylinderGeometry(.034, .034, .5, 16), mat(0x1a2a6a, .35, .3), [0, .0, 0]);
  const tipO = new THREE.Object3D(); tipO.position.set(0, -1.42, 0); penG.add(tipO);
  // book on easel
  const book = new THREE.Group(); book.position.set(0, 0, 0); S.add(book);
  add(book, new THREE.BoxGeometry(2.7, 3.2, .14), mat(0x5a1f2a, .55, .1), [0, 1.8, PGZ - .32]); add(book, new THREE.BoxGeometry(2.35, 2.95, .3), mat(0xb9ae94, 1), [0, 1.8, PGZ - .13]);
  for (const sx of [-1, 1]) add(book, new THREE.CylinderGeometry(.07, .09, 3.0, 10), mat(0x8a93a8, .3, .8), [sx * 1.1, 1.5, PGZ - .8], [-.2, 0, 0]);
  add(book, new THREE.BoxGeometry(2.8, .1, .5), mat(0x8a93a8, .3, .8), [0, .3, PGZ - .1]);
  const CW = 1024, CH = 1280, pc = document.createElement('canvas'); pc.width = CW; pc.height = CH; const pg = pc.getContext('2d'); const ptex = new THREE.CanvasTexture(pc); ptex.colorSpace = THREE.SRGBColorSpace; ptex.anisotropy = 4;
  const PW = 2.2, PH = 2.8, PCX = 0, PCY = 1.8; const pageM = new THREE.MeshBasicMaterial({ map: ptex, color: 0x8d887a }); const page = add(book, new THREE.PlaneGeometry(PW, PH), pageM, [PCX, PCY, PGZ + .04]); page.castShadow = false;
  const NL = 8, LT0 = .8, LDT = 1.0, LY0 = 2.45, LDY = .16, LW = 1.5, LX0 = -.75;
  const ink = (l, s) => [LX0 + LW * s + .028 * Math.cos(s * 150), LY0 - LDY * l + .045 * Math.sin(s * 150) * (.6 + .4 * Math.sin(s * 21 + l))];
  const toPx = (x, y) => [(x - PCX) / PW * CW + CW / 2, (1 - ((y - PCY) / PH + .5)) * CH];
  const tipAt = (t) => { const l = Math.min(NL - 1, Math.max(0, Math.floor((t - LT0) / LDT))); const s = cl((t - LT0 - l * LDT) / (LDT * .82)); const [x, y] = ink(l, s); const lift = t < LT0 - .3 || t > LT0 + NL * LDT ? .35 : (s >= 1 ? .08 : 0); return new V3(x, y, PGZ + .03 + lift * (t > LT0 + NL * LDT ? 1 : 1)) };
  const drawPage = (t) => { pg.fillStyle = '#f6efdc'; pg.fillRect(0, 0, CW, CH); pg.strokeStyle = 'rgba(80,120,190,.35)'; pg.lineWidth = 2; for (let i = 0; i < 24; i++) { pg.beginPath(); pg.moveTo(40, 150 + i * 46); pg.lineTo(CW - 40, 150 + i * 46); pg.stroke() } pg.strokeStyle = 'rgba(220,70,70,.5)'; pg.beginPath(); pg.moveTo(110, 0); pg.lineTo(110, CH); pg.stroke();
    pg.strokeStyle = '#1b2d86'; pg.lineWidth = 6; pg.lineCap = 'round'; pg.lineJoin = 'round'; const pulse = t > 8.8 ? Math.min(1, (t - 8.8) / .3) : 0;
    if (pulse) { pg.strokeStyle = `rgb(${27 + 228 * pulse},${45 + 170 * pulse},${134 - 50 * pulse})` }
    for (let l = 0; l < NL; l++) { const p = cl((t - LT0 - l * LDT) / (LDT * .82)); if (p <= 0) continue; pg.beginPath(); const n = Math.floor(260 * p); for (let k = 0; k <= n; k++) { const [x, y] = ink(l, k / 260); const [px, py] = toPx(x, y); k ? pg.lineTo(px, py) : pg.moveTo(px, py) } pg.stroke() }
    ptex.needsUpdate = true };
  // IK for the right arm
  const q0 = [-1.35, -.1, .05, -.9]; const tmp = new V3();
  const tipW = (q) => { J.rSh.rotation.set(q[0], q[1], q[2]); J.rEl.rotation.set(q[3], 0, 0); wom.updateMatrixWorld(true); return tipO.getWorldPosition(tmp).clone() };
  const solve = (target) => { const q = q0.slice(); for (let it = 0; it < 22; it++) { const p0 = tipW(q); const e = target.clone().sub(p0); if (e.length() < .01) break; const Jc = []; for (let k = 0; k < 4; k++) { q[k] += .02; Jc.push(tipW(q).sub(p0).multiplyScalar(1 / .02)); q[k] -= .02 }
      // damped least squares via transpose with step scaling
      const g = Jc.map(c => c.dot(e)); const Jg = new V3(); for (let k = 0; k < 4; k++) Jg.addScaledVector(Jc[k], g[k]); const a = e.dot(Jg) / Math.max(1e-6, Jg.dot(Jg)); for (let k = 0; k < 4; k++) q[k] += a * g[k] * .9; q[0] = cl(q[0], -2.6, .2); q[3] = cl(q[3], -2.6, -.05) } return q };
  // smoke
  const NS = 46, smoke = []; for (let i = 0; i < NS; i++) { const s = glow(0x1c1230, 1, 0); s.material.blending = THREE.NormalBlending; S.add(s); smoke.push(s) }
  const cloud = []; for (let i = 0; i < 14; i++) { const s = glow(0x20143a, 1, .0); s.material.blending = THREE.NormalBlending; S.add(s); cloud.push(s) }
  const gold = sparks(70, 0xffe39a, .35);
  const sheets = []; const sheetM = mat(0xfff6e0, .8, 0, { side: THREE.DoubleSide, emissive: 0xffe9a8, emissiveIntensity: .2 }); for (let i = 0; i < 26; i++) { const m = add(S, new THREE.PlaneGeometry(.7, .95), sheetM); m.visible = false; sheets.push({ m, x: (rnd() - .5) * 2.2, y: .6 + rnd() * 2.6, v: new V3((rnd() - .5) * 5, 1 + rnd() * 6, 2 + rnd() * 7), w: new V3(rnd() * 6 - 3, rnd() * 6 - 3, rnd() * 6 - 3) }) }
  const burst = glow(0xffe6a0, 9, 0); burst.position.set(0, 1.8, PGZ + .4); S.add(burst);
  const HEAD = new V3(0, 2.25, WZ);
  const bez = (a, b, c, k) => a.clone().multiplyScalar((1 - k) * (1 - k)).addScaledVector(b, 2 * (1 - k) * k).addScaledVector(c, k * k);
  const cam = rig([[-2, [1.5, 2.7, 2.3], [-.2, 2.5, -1.6], 54], [0, [1.5, 2.7, 2.3], [-.2, 2.5, -1.6], 54], [1.6, [2.9, 2.6, .5], [-.1, 2.4, -1.4], 54], [3.2, [4.0, 2.2, -1.4], [0, 2.2, -1.6], 52], [4.8, [1.6, 1.8, -.2], [.2, 1.9, -1.9], 50], [6.4, [-.5, 2.1, 3.2], [0, 2.1, -1.8], 52], [7.8, [-1.7, 3.0, 1.4], [0, 2.5, -1.2], 52], [8.9, [.2, 2.2, 4.2], [0, 2.0, -1.8], 56], [10.2, [.2, 2.2, 3.4], [0, 2.1, -1.8], 58], [12, [.2, 2.2, 3.4], [0, 2.1, -1.8], 58]]);
  return (u) => {
    const t = CURT; whiteout(t); const e = t - 8.85;
    drawPage(t);
    wom.userData.update(t, 'stand', {}); const calm = sm(8.4, 9.2, t);
    const tgt = tipAt(Math.min(t, 8.8)); const q = solve(tgt); J.rSh.rotation.set(q[0] * (1 - calm) + calm * -.25, q[1] * (1 - calm), q[2]); J.rEl.rotation.set(q[3] * (1 - calm) + calm * -.3, 0, 0);
    J.lSh.rotation.set(-.8 * (1 - calm) - .1 * calm, 0, -.35); J.lEl.rotation.set(-.4, 0, 0); J.spine.rotation.x = .1 * (1 - calm); J.neck.rotation.x = .12 * (1 - calm) - .1 * calm; J.head.rotation.x = -.15 * calm; wom.updateMatrixWorld(true);
    // smoke streams from head to the pen tip
    smoke.forEach((s, i) => { const per = 1.7, off = i / NS * per; const age = ((t + off) % per) / per; const tc = t - age * per; const k = age; const dest = tipAt(Math.min(t + (1 - age) * per, 8.8)); dest.z = PGZ + .06;
      const mid = new V3(HEAD.x + Math.sin(i * 2.3) * .5, 3.6 - .4 * Math.cos(i), WZ - .3 - (i % 4) * .1); const p = bez(HEAD.clone().add(new V3(Math.sin(i * 1.7) * .15, .1, 0)), mid, dest, k);
      const alive = t > .05 && t < 8.85 && !(t > 8.0 && (i % 3)) ; s.visible = alive; if (!alive) return; s.position.copy(p); s.scale.setScalar(.25 + .35 * Math.sin(k * Math.PI)); s.material.opacity = (k < .12 ? k / .12 : 1) * (k > .85 ? (1 - k) / .15 : 1) * .75 * (1 - .6 * sm(5, 8.6, t)); s.material.color.set(mix(0x1c1230, 0x44305e, k)) });
    const cs = (1 - sm(.6, 8.4, t)) * 1.0 + .04; cloud.forEach((s, i) => { s.visible = t < 8.9; if (!s.visible) return; const a = i / 14 * Math.PI * 2; s.position.set(HEAD.x + Math.cos(a) * .35 * cs, HEAD.y + .6 + (i % 3) * .2 * cs + Math.sin(t * 1.3 + i) * .05, WZ + Math.sin(a) * .3 * cs); s.scale.setScalar((.55 + (i % 4) * .15) * (cs * 1.1 + .1)); s.material.opacity = .7 * Math.min(1, cs * 1.4) });
    gold.forEach((s, i) => { s.visible = e > 0 && e < 1.3; if (!s.visible) return; const a = i * 2.4, sp = 1.5 + (i % 8) * .6; s.position.set(Math.cos(a) * sp * e * (i % 2 ? 1 : -1) * .8, 1.8 + Math.sin(a * 1.3) * sp * e * .8 + 1 * e, PGZ + .3 + e * (1 + i % 5)); s.material.opacity = 1 - e / 1.3 });
    burst.material.opacity = e > 0 && e < .6 ? 1 - e / .6 : 0; burst.visible = burst.material.opacity > 0; burst.scale.setScalar(6 + e * 10);
    sheets.forEach(s => { s.m.visible = e > 0; if (e <= 0) return; let y = s.y + s.v.y * e - 4 * e * e; if (y < .05) y = .05; s.m.position.set(s.x + s.v.x * e, y, PGZ + .1 + s.v.z * e); s.m.rotation.set(s.w.x * e, s.w.y * e, s.w.z * e) });
    cam(t);
  };
};
})();
