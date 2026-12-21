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
T.v45 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.7 && t < 9.5)) ? 4 : 1;
  const LX = [-1.5, 1.5], HZ = -6.2, HY = 3.5, BR = .26;
  const man = humanMan({ skin: 0x6b4430, hair: 0x0e0a08, cloth: 0xe0a21a, pants: 0x1f2a4a, shoe: 0xf2f2f2 }); const wom = humanMan({ skin: 0xe6b394, hair: 0x6a3418, cloth: 0xd2d2d8, pants: 0x14141c, shoe: 0xd8352f, stubble: false }); longHair(wom, 0x6a3418);
  [man, wom].forEach((m, i) => { m.position.set(LX[i], 0, -1.6); m.rotation.y = Math.PI; S.add(m) });
  // ball texture
  const bc = document.createElement('canvas'); bc.width = 512; bc.height = 256; { const g = bc.getContext('2d'); g.fillStyle = '#e8641a'; g.fillRect(0, 0, 512, 256); g.strokeStyle = '#1a0d06'; g.lineWidth = 7; g.beginPath(); for (const x of [0, 128, 256, 384, 512]) { g.moveTo(x, 0); g.lineTo(x, 256) } g.moveTo(0, 128); g.lineTo(512, 128); g.stroke(); g.beginPath(); g.arc(64, 128, 70, -1.2, 1.2); g.arc(448, 128, 70, Math.PI - 1.2, Math.PI + 1.2); g.stroke() }
  const bt = new THREE.CanvasTexture(bc); bt.colorSpace = THREE.SRGBColorSpace; const ballM = new THREE.MeshStandardMaterial({ map: bt, roughness: .75, metalness: 0 }); const bgeo = new THREE.SphereGeometry(BR, 28, 20);
  // hoops
  const nets = []; const counters = [];
  LX.forEach((x, i) => { const g = new THREE.Group(); g.position.set(x, 0, HZ); S.add(g);
    add(g, new THREE.CylinderGeometry(.12, .15, HY + 1.2, 16), mat(0x9aa4b8, .3, .8), [(i ? 1 : -1) * 1.45, (HY + 1.2) / 2, -.6]); add(g, new THREE.BoxGeometry(1.45, .12, .12), mat(0x9aa4b8, .3, .8), [(i ? 1 : -1) * .72, HY + .1, -.6]); add(g, new THREE.BoxGeometry(2.3, 1.45, .1), mat(0xcfe8ff, .08, .2, { transparent: true, opacity: .5 }), [0, HY + .55, -.55]); add(g, new THREE.BoxGeometry(.9, .6, .11), mat(0xffffff, .3, 0, { transparent: true, opacity: .0 }), [0, HY + .3, -.55]);
    add(g, new THREE.BoxGeometry(1.1, .06, .13), mat(0xff3a2a, .4), [0, HY + .05, -.55]); 
    add(g, new THREE.TorusGeometry(.46, .035, 12, 40), mat(0xff3a2a, .35, .3), [0, HY, 0], [Math.PI / 2, 0, 0]);
    const net = add(g, new THREE.CylinderGeometry(.44, .24, .7, 16, 5, true), new THREE.MeshBasicMaterial({ color: 0xffffff, wireframe: true, transparent: true, opacity: .85 }), [0, HY - .36, 0]); net.castShadow = false; nets.push(net);
    const c = document.createElement('canvas'); c.width = 512; c.height = 256; const tx = new THREE.CanvasTexture(c); const pn = add(g, new THREE.PlaneGeometry(2.8, 1.4), new THREE.MeshBasicMaterial({ map: tx, toneMapped: false }), [0, HY + 2.3, -1.0]); pn.castShadow = false; counters.push({ c, tx, g: c.getContext('2d') }); });
  const drawCnt = (o, label, val, col) => { const g = o.g; g.fillStyle = '#080c1c'; g.fillRect(0, 0, 512, 256); g.strokeStyle = col; g.lineWidth = 10; g.strokeRect(8, 8, 496, 240); g.fillStyle = col; g.font = 'bold 150px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = col; g.shadowBlur = 26; g.fillText(val, 256, 140); g.font = 'bold 40px Arial'; g.shadowBlur = 8; g.fillText(label, 256, 38); o.tx.needsUpdate = true };
  // shots
  const shots = []; LX.forEach((x, lane) => { const per = lane ? .62 : .5, off = lane ? .45 : .2; for (let k = 0; off + k * per < 8.4; k++) { const t0 = off + k * per; shots.push({ lane, t0, miss: lane === 1 && k % 2 === 1, id: shots.length, T: .88, mesh: add(S, bgeo, ballM) }) } });
  const hold = (lane) => { const m = lane ? wom : man; m.updateMatrixWorld(true); const a = new V3(), b = new V3(); m.userData.J.rWr.getWorldPosition(a); m.userData.J.lWr.getWorldPosition(b); return a.add(b).multiplyScalar(.5).add(new V3(0, .02, -.1)) };
  const hash = (i, s) => { const x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x) };
  const REL = shots.map(() => new V3()); const cacheT = {}; const g = 9.8;
  const simBall = (sh, t) => { const e0 = REL[sh.id].clone(); const tx = LX[sh.lane]; const tgt = new V3(tx + (sh.miss ? .46 * (sh.id % 2 ? 1 : -1) : 0), HY + (sh.miss ? .1 : 0), HZ - (sh.miss ? .2 : 0)); const T = sh.T;
    const v = new V3(tgt.x - e0.x, tgt.y - e0.y + .5 * g * T * T, tgt.z - e0.z).multiplyScalar(1 / T); const p = e0.clone(); const dt = 1 / 120; let tt = sh.t0, bounced = false, hitDone = false, exploded = false;
    while (tt < t) { tt += dt; v.y -= g * dt; p.addScaledVector(v, dt);
      if (sh.miss && !hitDone && tt >= sh.t0 + T) { hitDone = true; v.set(v.x * -.8 + (hash(sh.id, 1) - .5) * 2, 3.2, 3.4 + hash(sh.id, 2) * 1.5) }
      if (!exploded && tt >= 8.85) { exploded = true; v.set((hash(sh.id, 3) - .5) * 9, 6 + hash(sh.id, 4) * 6, (hash(sh.id, 5) - .5) * 9) }
      if (p.y < BR) { p.y = BR; if (!bounced) { bounced = true; v.x += (hash(sh.id, 6) - .5) * 3; v.z += (hash(sh.id, 7) - .35) * 3 } v.y = Math.abs(v.y) * .6; if (v.y < .8) v.y = 0; v.x *= .86; v.z *= .86 }
      if (p.y < BR + .01 && v.y === 0) { v.x *= .985; v.z *= .985 }
      if (Math.abs(p.x) > 10.5) v.x *= -.5; if (p.z < -24.8) v.z *= -.5 } return p };
  const poseArms = (m, tt, J) => { // shooter cycle around release time tt (=t - t0)
    let sx, ex, jump = 0, kn = .06; if (tt < -.5) { sx = -.8; ex = -1.9 } else if (tt < 0) { const k = (tt + .5) / .5; sx = pk(-.8, -2.0, k); ex = pk(-1.9, -1.7, k); kn = pk(.06, .55, k) } else if (tt < .25) { const k = tt / .25; sx = pk(-2.0, -2.9, k); ex = pk(-1.7, -.1, k); jump = Math.sin(Math.PI * Math.min(1, (tt + .15) / .45)) * .18; kn = pk(.55, .1, k) } else { const k = (tt - .25) / .35; sx = pk(-2.9, -.8, k); ex = pk(-.1, -1.9, k) }
    return [sx, ex, jump, kn] };
  const burstRing = add(S, new THREE.RingGeometry(.9, 1, 60), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide }), [0, .08, -3], [-Math.PI / 2, 0, 0]); burstRing.castShadow = false;
  const cam = rig([[-2, [-1.5, 3.0, -3.8], [-1.5, 3.4, -6.2], 50], [0, [-1.5, 3.0, -3.8], [-1.5, 3.4, -6.2], 50], [1.4, [-3.4, 2.6, -2.4], [-1.5, 3.0, -5.6], 52], [3.0, [-3.6, 1.9, 1.6], [-1.2, 2.3, -3.0], 54], [4.6, [0, 2.8, 3.6], [0, 2.5, -4], 58], [6.0, [3.8, 2.0, .8], [1.5, 2.4, -3.8], 56], [7.4, [.6, 5.0, 3.4], [0, 1.2, -3.5], 58], [8.5, [0, 2.4, 4.6], [0, 2.4, -4.0], 60], [9.4, [0, 2.0, 3.0], [0, 3.0, -4.0], 64], [12, [0, 2.0, 2.4], [0, 3.4, -4.0], 66]]);
  return (u) => {
    const t = CURT; whiteout(t);
    [man, wom].forEach((m, lane) => { let tt = 99; shots.forEach(s => { if (s.lane === lane) { const d = t - s.t0; if (d > -.55 && d < .6) tt = d } });
      const pose = tt === 99 ? [-.8, -1.9, 0, .06] : poseArms(m, tt); m.userData.update(t, 'stand', {}); const J = m.userData.J;
      const sx = t > 8.85 ? -.3 : pose[0], ex = t > 8.85 ? -.3 : pose[1]; J.rSh.rotation.set(sx, 0, .15); J.lSh.rotation.set(sx, 0, -.15); J.rEl.rotation.set(ex, 0, 0); J.lEl.rotation.set(ex, 0, 0); J.rKn.rotation.x = pose[3]; J.lKn.rotation.x = pose[3]; J.rHp.rotation.x = -pose[3] * .55; J.lHp.rotation.x = -pose[3] * .55; J.neck.rotation.x = -.25;
      m.position.y = pose[2] + (pose[3] - .06) * -.22; m.updateMatrixWorld(true); });
    shots.forEach(s => { const m = s.mesh; const d = t - s.t0; const mm = s.lane ? wom : man;
      if (d < -.55) { m.visible = false; return } m.visible = true;
      if (d < 0) { m.position.copy(hold(s.lane)); m.rotation.set(0, 0, 0); return }
      if (REL[s.id].lengthSq() === 0 || cacheT[s.id] !== 1) { /* release point fixed at the moment of release: approximate from the pose at t0 */ const sv = CURT; const tt0 = s.t0; REL[s.id].set(LX[s.lane], 2.15 + .15, -1.6 - .55); cacheT[s.id] = 1 }
      const p = simBall(s, t); m.position.copy(p); m.rotation.set(t * 3 + s.id, t * 2, 0); });
    nets.forEach((n, i) => { let sw = 0; shots.forEach(s => { if (s.lane === i && !s.miss) { const d = t - (s.t0 + s.T); if (d > 0 && d < .6) sw = Math.max(sw, Math.sin(d * 25) * Math.exp(-d * 6)) } }); n.scale.set(1 + sw * .2, 1 + Math.abs(sw) * .25, 1 + sw * .2) });
    drawCnt(counters[0], 'MADE', String(Math.min(100, Math.floor(100 * sm(.4, 8.8, t)))), '#ffb02a'); drawCnt(counters[1], 'MADE', String(Math.floor(50 * sm(.4, 8.8, t))), '#7fd2ff');
    const e = t - 8.85; burstRing.material.opacity = e > 0 && e < .6 ? (1 - e / .6) * .9 : 0; burstRing.scale.setScalar(.5 + Math.max(0, e) * 22);
    cam(t);
  };
};
})();
