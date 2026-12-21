// v02 stunt (generated from shared prelude + body)
(() => {
// ---- shared helpers (inlined per stunt; scoped inside an IIFE so nothing leaks) ----
const V3 = THREE.Vector3;
const MAT = (c, r = .5, m = .05, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
function room(o = {}) {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom();
  const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -10; sc.right = 10; sc.top = 10; sc.bottom = -16; sc.far = 50; key.target.position.set(0, 0, -4); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9));
  const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -22 + rnd() * 28 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3));
  S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .06, transparent: true, opacity: .6, depthWrite: false })));
  return key;
}
// camera keyframes [t, px,py,pz, lx,ly,lz, fov] -> smooth Catmull-Rom, continuous, no cuts
function camAt(K, t) {
  let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++;
  const a = K[i], b = K[i + 1], p0 = K[Math.max(0, i - 1)], p3 = K[Math.min(K.length - 1, i + 2)];
  const k = cl((t - a[0]) / (b[0] - a[0])), k2 = k * k, k3 = k2 * k, out = [];
  for (let j = 1; j < 8; j++) {
    const m1 = (b[j] - p0[j]) / (b[0] - p0[0]) * (b[0] - a[0]) * .5 * (p0 === a ? 2 : 1), m2 = (p3[j] - a[j]) / (p3[0] - a[0]) * (b[0] - a[0]) * .5 * (p3 === b ? 2 : 1);
    out.push((2 * k3 - 3 * k2 + 1) * a[j] + (k3 - 2 * k2 + k) * m1 + (-2 * k3 + 3 * k2) * b[j] + (k3 - k2) * m2);
  }
  return out;
}
function setCam(K, t, shake = 0) {
  const c = camAt(K, t); CAM.fov = c[6]; CAM.position.set(c[0] + shake * Math.sin(t * 150), c[1] + shake * .8 * Math.sin(t * 131), c[2]); CAM.lookAt(c[3], c[4], c[5]); CAM.updateProjectionMatrix();
}
const smooth = x => { x = cl(x); return x * x * (3 - 2 * x) };
function setJ(f, o) { const J = f.userData.J; for (const k in o) { const v = o[k]; J[k].rotation.set(v[0] || 0, v[1] || 0, v[2] || 0) } }
function whiteout(t, extra = 0) { S.userData.whiteFlash = seg(t, 9.55, 10.08) + extra }
// physical burst: fireball glows, debris with gravity, shockwave ring, point light
function mkBurst(pos, o = {}) {
  const cols = o.cols || [0xffb347, 0xff6a1e, 0xfff0c0], dcols = o.dcols || [0xff9a2a, 0x333333];
  const gl = []; for (let i = 0; i < 14; i++) { const s = glow(cols[i % cols.length], 1, 1); S.add(s); gl.push(s) }
  const deb = []; const n = o.n || 70, dg = o.geo || new THREE.BoxGeometry(.12, .12, .03);
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(dg, MAT(dcols[i % dcols.length], .5, .1, { emissive: o.emis ?? 0, emissiveIntensity: .6 })); m.castShadow = false; S.add(m); deb.push(m) }
  const L = new THREE.PointLight(cols[0], 0, 30); S.add(L); L.position.copy(pos);
  const ring = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ring.position.copy(pos); S.add(ring);
  return e => {
    const on = e > 0; L.intensity = on ? Math.max(0, (o.light ?? 120) * Math.exp(-e * 3)) : 0;
    gl.forEach((s, i) => { s.visible = on && e < 1.6; if (!s.visible) return; const r = (.8 + e * 6) * (.6 + (i % 7) * .12), a = i * 2.4; s.position.set(pos.x + Math.cos(a) * r * .35, pos.y + Math.sin(i * 1.7) * r * .3, pos.z + Math.sin(a) * r * .3); s.scale.setScalar(r * (o.gs ?? .55)); s.material.opacity = Math.max(0, 1 - e / 1.2) * .8 });
    deb.forEach((m, i) => { m.visible = on; if (!on) return; const a = i * 2.39996, sp = (2.5 + (i * 7 % 11) * .5) * (o.speed || 1), up = (3 + (i % 5) * 1.3) * (o.speed || 1); let y = pos.y + up * e - 4.9 * e * e; const gnd = (o.floor ?? .06); if (y < gnd) y = gnd + Math.abs(Math.sin(e * 6 + i)) * .12 * Math.exp(-e * 1.3); m.position.set(pos.x + Math.cos(a) * sp * e * (o.flat ? 1 : .8), y, pos.z + Math.sin(a) * sp * e * .8); m.rotation.set(e * (i % 5 + 2), e * 3 + i, i) });
    ring.material.opacity = on && e < .5 ? (1 - e / .5) * .9 : 0; ring.scale.setScalar(1 + Math.max(0, e) * 14); ring.rotation.x = -Math.PI / 2 * (o.ringFlat ? 1 : 0); ring.lookAt(o.ringFlat ? new V3(pos.x, pos.y + 5, pos.z) : CAM.position);
  };
}
// quick sprite smoke/dust puff pool
function mkPuffs(n, color = 0xdddddd, additive = false) {
  const a = []; for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color, transparent: true, depthWrite: false, opacity: 0, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending })); s.visible = false; S.add(s); a.push(s) }
  return a;
}
T.v02 = (P) => {
  const key = room({}); S.userData.blurN = t => (t > 8.3 && t < 9.4) ? 4 : 1;
  // ---- train car: bench, rail, stanchions, straps
  const bench = new THREE.Group(); S.add(bench);
  const seatM = MAT(0x1f6f5c, .8, 0), frameM = MAT(0xc9d2e0, .25, .9);
  const seat = new THREE.Mesh(new THREE.BoxGeometry(14, .16, .8), seatM); seat.position.set(0, .4, -4.2); seat.castShadow = seat.receiveShadow = true; bench.add(seat);
  const back = new THREE.Mesh(new THREE.BoxGeometry(14, .8, .14), seatM); back.position.set(0, .95, -4.65); back.castShadow = true; bench.add(back);
  for (const x of [-6.8, 6.8]) { const l = new THREE.Mesh(new THREE.BoxGeometry(.14, .35, .7), frameM); l.position.set(x, .18, -4.2); bench.add(l) }
  const rail = new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, 14, 14), frameM); rail.rotation.z = Math.PI / 2; rail.position.set(0, 3.1, -2.2); rail.castShadow = true; S.add(rail);
  for (const x of [-6.6, -3.4, 3.4, 6.6]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, 3.1, 14), frameM); p.position.set(x, 1.55, -2.2); p.castShadow = true; S.add(p) }
  const straps = []; for (let i = 0; i < 7; i++) { const g = new THREE.Group(); g.position.set(-5.2 + i * 1.75 + .85, 3.1, -2.2); const cord = new THREE.Mesh(new THREE.CylinderGeometry(.012, .012, .7, 6), MAT(0x222222, .6, 0)); cord.position.y = -.35; g.add(cord); const ringm = new THREE.Mesh(new THREE.TorusGeometry(.15, .028, 10, 28), MAT(0xe8e8ee, .3, .8)); ringm.position.y = -.85; ringm.castShadow = true; g.add(ringm); S.add(g); straps.push(g) }
  // ---- commuters (heads down on glowing phones)
  const style = [{ skin: 0xf0c8a4, hair: 0x6b4a2a, cloth: 0x7a2f3a, pants: 0x2a2f3a }, { skin: 0x8a5a3c, hair: 0x0e0a08, cloth: 0x3a5f8a, pants: 0x1c1c22 }, { skin: 0xe8b890, hair: 0xb8b0a0, cloth: 0x4a4a52, pants: 0x3a3226 }, { skin: 0x5a3a28, hair: 0x0a0806, cloth: 0xc98a2a, pants: 0x20283a }, { skin: 0xd9a77e, hair: 0x2a1a10, cloth: 0x2f7a6a, pants: 0x2a2a30 }];
  const xs = [-5.2, -2.6, 2.6, 5.2, 0.0], com = [];
  xs.forEach((x, i) => {
    const f = humanMan(style[i]); f.position.set(x, 0, -4.15); S.add(f);
    const ph = new THREE.Mesh(new THREE.BoxGeometry(.2, .36, .02), MAT(0x101018, .2, .5, { emissive: 0x9fd0ff, emissiveIntensity: .9 })); ph.castShadow = false;
    f.userData.J.rWr.add(ph); ph.position.set(.0, -.1, .06); ph.rotation.x = -.5; com.push({ f, x, i, ph });
  });
  // ---- banana man (the star)
  const star = humanMan({ skin: 0xdcae86, hair: 0x2a1c12, cloth: 0xe0a800, pants: 0xe0a800, shoe: 0xf2f2f2 }); star.position.set(0, 0, -2.4); S.add(star);
  const bananaM = MAT(0xcf9400, .5, 0);
  const curve = new THREE.CatmullRomCurve3([new V3(0, .35, -.05), new V3(.04, .8, .06), new V3(.08, 1.15, .06), new V3(.04, 1.42, -.02)]);
  const tubeG = new THREE.TubeGeometry(curve, 40, .3, 32, false); { const p = tubeG.attributes.position; for (let i = 0; i < p.count; i++) { p.setZ(i, p.getZ(i) * .92) } tubeG.computeVertexNormals() }
  const banana = new THREE.Group(); star.add(banana); const bt = new THREE.Mesh(tubeG, bananaM); bt.castShadow = true; banana.add(bt);
  for (let r = 0; r < 5; r++) { const a = r / 5 * Math.PI * 2 + .3; const rib = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([0, .25, .5, .75, 1].map(s => { const pt = curve.getPoint(s); return new V3(pt.x + Math.cos(a) * .305, pt.y, pt.z + Math.sin(a) * .28) })), 30, .008, 5), MAT(0xc9a010, .5, 0)); banana.add(rib) }
  const brownM = MAT(0x4a3418, .7, 0);
  const botCap = new THREE.Mesh(new THREE.SphereGeometry(.2, 20, 14), brownM); botCap.position.set(0, .3, -.05); botCap.scale.set(1, .5, 1); banana.add(botCap);
  for (let k = 0; k < 4; k++) { const a = k / 4 * Math.PI * 2 + .6; const fl = new THREE.Mesh(new THREE.SphereGeometry(.2, 20, 12), MAT(0xd9b040, .6, 0)); fl.scale.set(.45, 1.15, .12); fl.position.set(Math.cos(a) * .27 + .04, 1.42, Math.sin(a) * .25); fl.rotation.set(Math.sin(a) * .45, -a, Math.cos(a) * -.45 + 0); banana.add(fl) }
  // spotlight (payoff)
  const spot = new THREE.SpotLight(0xfff4d0, 0, 30, .35, .45, 1); spot.position.set(0, 9, -1.6); spot.target.position.set(0, 0, -2.4); spot.castShadow = false; S.add(spot, spot.target);
  const cone = new THREE.Mesh(new THREE.CylinderGeometry(.35, 3.0, 9, 40, 1, true), new THREE.MeshBasicMaterial({ color: 0xfff1c0, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); cone.position.set(0, 4.5, -2.4); S.add(cone);
  const pool = new THREE.Mesh(new THREE.CircleGeometry(2.6, 48), new THREE.MeshBasicMaterial({ color: 0xfff1c0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); pool.rotation.x = -Math.PI / 2; pool.position.set(0, .03, -2.4); S.add(pool);
  const burst = mkBurst(new V3(0, 1.6, -2.4), { cols: [0xffe14a, 0xffffff, 0xffb02a], dcols: [0xffd92e, 0xffffff, 0xff5a8a, 0x4ac8ff, 0x7aff8a], emis: 0x555555, n: 90, speed: 1.15, light: 15, flat: true });
  const K = [[0, .75, .95, -.5, 0, 1.0, -2.4, 40], [1.4, .95, 1.0, .4, 0, 1.05, -2.4, 42], [3.0, 2.8, 1.5, 2.6, .3, 1.2, -3.6, 48], [5.0, 4.4, 1.3, -.2, -.4, 1.2, -4.2, 46], [6.6, -2.3, 1.1, -.2, .3, 1.2, -4.2, 44], [8.0, -.8, 1.35, 1.4, 0, 1.4, -3.4, 40], [9.1, 0, 1.45, 2.2, 0, 1.35, -2.4, 36], [10.2, 0, 1.4, 1.6, 0, 1.4, -2.4, 34]];
  return (u) => {
    const t = CURT, s = Math.sin;
    const sway = .05 * s(t * 2.1); straps.forEach((g, i) => { g.rotation.z = sway * 2.2 + .05 * s(t * 2.6 + i); g.rotation.x = .035 * s(t * 1.7 + i * .7) });
    com.forEach(c => {
      const f = c.f, ph = c.i * 1.3; f.userData.update(t, 'stand'); f.position.y = 0; f.userData.J.hips.position.y = .6;
      f.rotation.z = sway * .5;
      setJ(f, { rHp: [-1.5, 0, -.04], lHp: [-1.5, 0, .04], rKn: [1.5], lKn: [1.5], rAn: [0], lAn: [0], rSh: [-.9, .25, .1], lSh: [-.9, -.25, -.1], rEl: [-1.35], lEl: [-1.35], neck: [.5 + .04 * s(t * 1.2 + ph), 0, 0], head: [.28, 0, 0], spine: [.22, 0, 0], lWr: [-.3, 0, 0] });
    });
    const e = seg(t, 0, 8.4), amp = .35 + 1.0 * e, bt_ = t * (4.2 + 2.5 * e);
    star.userData.update(t, 'stand'); star.rotation.y = .5 * s(t * 1.1) * (1 + e); banana.rotation.z = .05 * s(bt_) * amp;
    let jump = 0; if (t > 8.45) { const q = t - 8.45; jump = Math.max(0, .6 * (1 - Math.pow(q / .75 - 1, 2))) * (q < 1.5 ? 1 : 0) }
    star.position.y = Math.abs(s(bt_)) * .09 * amp + jump; star.position.x = .25 * s(t * 1.3) * (1 - e * .4);
    setJ(star, { rSh: [-.2, 0, .9 + .7 * s(bt_) * amp], lSh: [-.2, 0, -.9 - .7 * s(bt_ + 2) * amp], rEl: [-.5 - .5 * s(bt_ + 1) * amp], lEl: [-.5 - .5 * s(bt_ + 3) * amp], rHp: [-.1 + .3 * s(bt_ + 1) * amp, 0, -.05], lHp: [-.1 - .3 * s(bt_ + 1) * amp, 0, .05], rKn: [.2 + .35 * Math.max(0, s(bt_ + 1)) * amp], lKn: [.2 + .35 * Math.max(0, -s(bt_ + 1)) * amp], head: [.05, .2 * s(bt_ * .5), .12 * s(bt_)] });
    if (t > 8.45) setJ(star, { rSh: [-.2, 0, 2.6], lSh: [-.2, 0, -2.6], rEl: [-.1], lEl: [-.1], head: [-.35, 0, 0], rHp: [-.1, 0, -.15], lHp: [-.1, 0, .15] });
    const sp = smooth(seg(t, 8.25, 8.5)); spot.intensity = sp * 45; cone.material.opacity = sp * .06; pool.material.opacity = sp * .18;
    burst(t - 8.7); K[6][5] = 1.35 + star.position.y * .6; K[7][5] = 1.4 + star.position.y * .6;
    setCam(K, t, t > 8.65 ? .09 * Math.exp(-(t - 8.65) * 3) : 0);
    whiteout(t, t > 8.7 && t < 8.82 ? .35 : 0);
  };
};
})();
