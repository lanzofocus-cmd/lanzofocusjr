// v06 stunt (generated from shared prelude + body)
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
T.v06 = (P) => {
  const key = room({ key: 2.2 }); S.userData.bloom = { strength: .35, radius: .6, threshold: .92 }; S.userData.blurN = t => ((t > 8.55 && t < 9.9) || (t > 5.0 && t < 7.0)) ? 4 : 1;
  const SZ = -6.2, ROWS = [.3, 1.95, 3.6], RH = 1.5;
  // shelf carcass
  const wood = MAT(0x6a4226, .7, 0), wood2 = MAT(0x57341c, .75, 0);
  const back = new THREE.Mesh(new THREE.BoxGeometry(13.6, 6.0, .2), wood2); back.position.set(0, 3.0, SZ - .55); back.receiveShadow = true; S.add(back);
  for (let r = 0; r <= 3; r++) { const b = new THREE.Mesh(new THREE.BoxGeometry(13.6, .16, 1.3), wood); b.position.set(0, r === 0 ? .15 : ROWS[r - 1] - .08 + (r === 3 ? RH + .16 : 0) * (r === 3 ? 1 : 0) + (r === 3 ? 0 : 0), SZ); if (r === 3) b.position.y = ROWS[2] + RH + .08; b.castShadow = b.receiveShadow = true; S.add(b) }
  for (const sx of [-6.7, 6.7]) { const p = new THREE.Mesh(new THREE.BoxGeometry(.2, 5.6, 1.3), wood); p.position.set(sx, 2.8, SZ); p.castShadow = true; S.add(p) }
  // books
  const COL = [0xb8352f, 0x2f5fa8, 0x2f8a5a, 0xd9a02a, 0x7a3a8a, 0xe8e0d0, 0x2a3a4a, 0xc8602a, 0x4a8a9a, 0x8a2a4a];
  const books = []; let br = 12345; const r2 = () => (br = (br * 16807) % 2147483647) / 2147483647;
  ROWS.forEach((by, ri) => { let x = -6.45; while (x < 6.4) { const w = .2 + r2() * .16, h = 1.0 + r2() * .42, d = .62 + r2() * .12; if (x + w > 6.5) break; const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), MAT(COL[(r2() * COL.length) | 0], .55, 0)); m.castShadow = true; m.receiveShadow = true; const band = new THREE.Mesh(new THREE.BoxGeometry(w + .01, .06, d + .01), MAT(0xe8d8a0, .5, .3)); band.position.y = h * .28; m.add(band); const x0 = x + w / 2, y0 = by + h / 2, z0 = SZ + .2 + d / 2 - .25; m.position.set(x0, y0, z0); S.add(m); const rr = r2(), th = 8.62 + Math.abs(x0) * .018 + ri * .05 + rr * .05; books.push({ m, x0, y0, z0, th, v: new V3((x0 * .12 + (rr - .5) * 3), 2.5 + rr * 4 + (2 - ri) * .6, 7 + rr * 7 + ri * .7), sp: new V3(rr * 9 - 4, r2() * 8 - 4, r2() * 7 - 3.5), w, h, d }); x += w + .01 + r2() * .03 } });
  // highlight strips (per row)
  const hlM = () => new THREE.MeshBasicMaterial({ color: 0xfff23a, transparent: true, opacity: .62, depthWrite: false, blending: THREE.NormalBlending });
  const strips = ROWS.map(by => { const s = new THREE.Mesh(new THREE.BoxGeometry(1, RH * .62, .02), hlM()); s.position.z = SZ + .2 + .86; s.position.y = by + RH * .5; S.add(s); return s });
  const sweeps = [[6.3, -6.3, .5, 2.7], [-6.3, 6.3, 2.7, 4.9], [6.3, -6.3, 4.9, 6.7]];
  const tipAt = t => { for (let i = 0; i < 3; i++) { const [a, b, t0, t1] = sweeps[i]; if (t < t1 || i === 2) { const k = smooth(seg(t, t0, t1)); return { x: lerp(a, b, k), y: ROWS[i] + RH * .52 + (i < 2 || t < 6.7 ? .0 : 0), row: i, k } } } };
  // man + giant highlighter
  const man = humanMan({ skin: 0xc58c63, hair: 0x1a120d, cloth: 0x2d2d33, pants: 0x3a3f4a, shoe: 0xe8e8e8 }); man.rotation.y = Math.PI * .92; S.add(man); const J = man.userData.J;
  const mk = new THREE.Group(); S.add(mk);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(.17, .17, 1, 24), MAT(0xfff23a, .35, .1, { emissive: 0xffe000, emissiveIntensity: .35 })); body.rotation.x = Math.PI / 2; body.castShadow = true; mk.add(body);
  const tip = new THREE.Mesh(new THREE.CylinderGeometry(.09, .17, .32, 24), MAT(0xfff8a0, .3, 0, { emissive: 0xfff23a, emissiveIntensity: .9 })); tip.rotation.x = -Math.PI / 2; mk.add(tip);
  const capb = new THREE.Mesh(new THREE.CylinderGeometry(.19, .19, .5, 24), MAT(0x2a2a30, .4, .3)); capb.rotation.x = Math.PI / 2; mk.add(capb);
  const tipGlow = glow(0xfff23a, 1.6, .9); S.add(tipGlow);
  // payoff: paper confetti
  const burst = mkBurst(new V3(0, 2.6, SZ + 1.5), { cols: [0xfff23a, 0xffffff, 0xffe070], dcols: [0xffffff, 0xfff6c0, 0xfff23a], n: 120, speed: 1.6, light: 18, flat: true, floor: .1, geo: new THREE.PlaneGeometry(.22, .3) });
  const K = [[0, 6.8, 1.5, -2.4, 4.2, 1.1, SZ + .4, 44], [1.6, 3.5, 1.9, 2.0, 1.5, 1.4, -3.5, 55], [2.9, -3.0, 2.0, 2.2, -1.0, 1.8, -4, 55], [4.6, 3.0, 2.6, 2.5, 0, 2.3, -4, 56], [6.0, -2.5, 3.0, 2.6, 0, 2.6, -4, 56], [7.4, 0, 2.6, 4.0, 0, 2.5, -5, 58], [8.5, 0, 2.5, 3.8, 0, 2.8, -5, 62], [9.3, 0, 2.2, 4.4, 0, 3.0, -4, 62], [10.2, 0, 2.0, 5.0, 0, 3.0, -3, 62]];
  const hand = new V3(), T3 = new V3();
  return (u) => {
    const t = CURT, s = Math.sin;
    const tp = tipAt(Math.min(t, 6.7)); const swp = t < 6.7 && t > .5 ? 1 : 0;
    // strips grow
    strips.forEach((st, i) => { const [a, b, t0, t1] = sweeps[i]; const k = smooth(seg(t, t0, t1)); const w = Math.abs(lerp(a, b, k) - a); st.visible = (k > .001 || t > t1) && t < 8.62; st.scale.x = Math.max(.01, w); st.position.x = (a + lerp(a, b, k)) / 2; st.material.opacity = .62 + (t > 7 ? .12 * s(t * 14) * seg(t, 7, 8.6) : 0) });
    // man: shuffles along the shelf, aims the giant marker
    const mx = tp.x * .42; man.position.set(mx, 0, SZ + 3.3); man.rotation.y = Math.PI - .15 * (tp.x - mx) / 6 - 0;
    const vel = (t > .5 && t < 6.7) ? 1 : 0, sh = s(t * 9) * vel;
    man.userData.update(t, 'stand');
    const aimUp = tp.y > 2 ? 1 : 0;
    setJ(man, { rSh: [-1.35, -.5, .15], lSh: [-1.15, .45, -.1], rEl: [-.35], lEl: [-.6], spine: [.08, 0, 0], head: [-.2, 0, 0], rHp: [.35 * sh, 0, -.03], lHp: [-.35 * sh, 0, .03], rKn: [.1 + .25 * Math.max(0, -sh)], lKn: [.1 + .25 * Math.max(0, sh)] });
    man.position.y = Math.abs(sh) * .03; man.updateWorldMatrix(true, true);
    J.rWr.getWorldPosition(hand);
    const t6 = Math.min(t, 6.7); const TIP = new V3(tp.x, t < 6.9 ? tp.y : tp.y, SZ + 1.1);
    const dist = TIP.distanceTo(hand) + .1; mk.position.copy(hand); mk.lookAt(TIP); body.scale.set(1, dist + .9, 1); body.position.z = (dist - .9) / 2; tip.position.z = dist + .1; capb.position.z = -.75;
    tipGlow.position.copy(TIP); tipGlow.visible = t > .45 && t < 6.9; mk.visible = t < 7.6 + .0 || true;
    if (t > 6.9) { // marker lowers
      const k = smooth(seg(t, 6.9, 7.6)); const TIP2 = new V3(lerp(tp.x, mx + .6, k), lerp(tp.y, .5, k), lerp(SZ + 1.1, SZ + 3.9, k)); const d2 = TIP2.distanceTo(hand) + .1; mk.lookAt(TIP2); body.scale.set(1, d2 + .9, 1); body.position.z = (d2 - .9) / 2; tip.position.z = d2 + .1;
    }
    if (t > 8.55) { const q = t - 8.55; setJ(man, { rSh: [-.4, 0, .9], lSh: [-.4, 0, -.9], rEl: [-1.2], lEl: [-1.2], head: [-.3, 0, 0], spine: [-.1, 0, 0] }); man.position.z = SZ + 3.3 + Math.min(q, 1) * 1.4; man.position.y = Math.max(0, .3 * s(q * 6)) }
    // rumble then books launch
    const rum = smooth(seg(t, 6.9, 8.6));
    books.forEach(b => { const m = b.m; if (t < b.th) { m.position.set(b.x0, b.y0 + .03 * rum * s(t * 55 + b.x0 * 3) * (t > 7.6 ? 1.5 : 1), b.z0 + .02 * rum * s(t * 41 + b.x0)); m.rotation.set(0, 0, .012 * rum * s(t * 47 + b.x0 * 2)); const sl = t > 7.6 ? smooth(seg(t, 7.6, b.th)) : 0; m.position.z += .18 * sl } else { const q = t - b.th; let y = b.y0 + b.v.y * q - 4.9 * q * q; let z = b.z0 + .18 + b.v.z * q; let x = b.x0 + b.v.x * q; if (y < .45) y = .45 + Math.abs(s(q * 6 + b.x0)) * .3 * Math.exp(-q * 2); m.position.set(x, y, z); m.rotation.set(b.sp.x * q, b.sp.y * q, b.sp.z * q) } });
    burst(t - 8.62);
    // camera
    setCam(K, t, t > 8.6 ? .07 * Math.exp(-(t - 8.6) * 2) : t > 7.6 ? .012 * rum : 0);
    whiteout(t, t > 8.62 && t < 8.72 ? .3 : 0);
  };
};
})();
