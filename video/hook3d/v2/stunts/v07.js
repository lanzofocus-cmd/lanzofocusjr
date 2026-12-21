// v07 stunt (generated from shared prelude + body)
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
T.v07 = (P) => {
  const key = room({ key: 2.0 }); S.userData.blurN = t => (t > 8.4 && t < 9.5) ? 4 : 1; S.userData.bloom = { strength: .34, radius: .6, threshold: .9 };
  const deskM = MAT(0xc9a56a, .6, 0), legM = MAT(0x9aa4b8, .3, .8), chairM = MAT(0x2f4a7a, .6, 0);
  const PS = [[0, -5.6], [-1.5, -5.25], [1.5, -5.25], [-3.0, -4.9], [3.0, -4.9]], STY = [{ skin: 0xe2b48e, hair: 0x3a2414, cloth: 0xdfe4ee, pants: 0x2a3550 }, { skin: 0x8a5a3c, hair: 0x0e0a08, cloth: 0xc86a4a, pants: 0x30343c }, { skin: 0xf0c8a4, hair: 0xb89050, cloth: 0x4a7a5a, pants: 0x2a2f3a }, { skin: 0xc58c63, hair: 0x1a120d, cloth: 0x7a6aa8, pants: 0x3a3226 }, { skin: 0x5a3a28, hair: 0x0a0806, cloth: 0xe8c04a, pants: 0x20283a }];
  const folk = PS.map(([x, z], i) => {
    const f = humanMan(STY[i]); f.position.set(x, 0, z); S.add(f);
    const desk = new THREE.Group(); desk.position.set(x, 0, z + 1.0); S.add(desk);
    const top = new THREE.Mesh(new THREE.BoxGeometry(1.1, .07, .8), deskM); top.position.y = .78; top.castShadow = top.receiveShadow = true; desk.add(top);
    for (const [lx, lz] of [[-.5, -.33], [.5, -.33], [-.5, .33], [.5, .33]]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, .78, 8), legM); l.position.set(lx, .39, lz); desk.add(l) }
    const paper = new THREE.Mesh(new THREE.BoxGeometry(.5, .012, .65), MAT(0xffffff, .8, 0)); paper.position.set(0, .83, .02); paper.rotation.y = .08; desk.add(paper);
    const ch = new THREE.Group(); ch.position.set(x, 0, z - .08); S.add(ch);
    const seat = new THREE.Mesh(new THREE.BoxGeometry(.5, .07, .5), chairM); seat.position.y = .46; seat.castShadow = true; ch.add(seat);
    const bk = new THREE.Mesh(new THREE.BoxGeometry(.5, .5, .06), chairM); bk.position.set(0, .8, -.26); bk.castShadow = true; ch.add(bk);
    for (const [lx, lz] of [[-.24, -.22], [.24, -.22], [-.24, .22], [.24, .22]]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(.02, .02, .46, 8), legM); l.position.set(lx, .23, lz); ch.add(l) }
    const pen = new THREE.Mesh(new THREE.CylinderGeometry(.014, .014, .2, 8), MAT(0xffd23a, .4, 0)); pen.rotation.x = 2.2; pen.position.set(0, -.1, .06); f.userData.J.rWr.add(pen);
    return { f, i };
  });
  // floor vents with glow
  const vents = [[-3.4, -2.8], [3.4, -2.8], [0, -2.4]].map(([x, z]) => { const g = new THREE.Group(); g.position.set(x, .02, z); const grille = new THREE.Mesh(new THREE.BoxGeometry(1.1, .06, .7), MAT(0x2a2f3a, .4, .7)); grille.receiveShadow = true; g.add(grille); const ember = new THREE.Mesh(new THREE.BoxGeometry(.95, .02, .55), new THREE.MeshBasicMaterial({ color: 0x8a2a14 })); ember.position.y = .04; g.add(ember); const gl = glow(0xff6a30, 1.8, .4); gl.position.y = .2; g.add(gl); S.add(g); return { g, x, z, gl } });
  // smoke volume (sprites) + jets
  const N = 170, vol = []; for (let i = 0; i < N; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: 0x4c4f58, transparent: true, depthWrite: false, opacity: 0 })); const r = [rnd(), rnd(), rnd(), rnd()]; s.userData = { x: (r[0] - .5) * 15, y0: r[1] * 3.6 + .2, z: -8.5 + r[2] * 10.5, sz: 2.8 + r[3] * 3.2, ph: r[0] * 20 }; S.add(s); vol.push(s) }
  const J_N = 44, jets = mkPuffs(J_N, 0x6a6d76);
  // alarm beacon on back wall
  const beacon = new THREE.Group(); beacon.position.set(0, 4.2, -8.9); S.add(beacon); const bbase = new THREE.Mesh(new THREE.CylinderGeometry(.35, .4, .2, 20), MAT(0x333333, .5, .5)); beacon.add(bbase); const bdome = new THREE.Mesh(new THREE.SphereGeometry(.34, 20, 14, 0, 6.3, 0, 1.6), new THREE.MeshBasicMaterial({ color: 0xff2a1a })); bdome.position.y = .1; beacon.add(bdome);
  const bl = new THREE.SpotLight(0xff2a1a, 0, 40, .5, .5, 1); bl.position.set(0, 4.2, -8.7); const bt = new THREE.Object3D(); bt.position.set(0, 1.4, 0); S.add(bl, bt); bl.target = bt; const bglow = glow(0xff2a1a, 3, 0); bglow.position.set(0, 4.4, -8.6); S.add(bglow);
  const exitS = label('EXIT', '#3dff8a', 90); exitS.visible = true; exitS.position.set(5.6, 3.4, -8.8); exitS.scale.set(3.4, .85, 1); S.add(exitS);
  const burst = mkBurst(new V3(0, 1.0, -3.6), { cols: [0xffa060, 0xff6a30, 0xffe0b0], dcols: [0x555555, 0xffa030], n: 24, speed: 1.2, light: 20, flat: true, floor: .1, geo: new THREE.BoxGeometry(.04, .04, .04) });
  const BL = new THREE.PointLight(0xff5030, 0, 18); BL.position.set(0, 3.5, -7.5); S.add(BL);
  const KT = new V3(0, 1.25, -5.45), k0 = 6.2 * Math.tan(20 * Math.PI / 180);
  const K = [[0, 1.8, .7, -1.4, 0, 1.0, -5.3, 46], [2.2, -1.4, 1.4, .6, 0, 1.2, -5.3, 46], [4.4, -3.2, 1.7, -1.0, 1.0, 1.2, -5.2, 46], [6.0, 3.4, 1.6, -.2, -.5, 1.2, -5.3, 44], [7.4, 0, 1.45, .6, 0, 1.25, -5.45, 40], [10.2, 0, 1.45, .6, 0, 1.25, -5.45, 40]];
  return (u) => {
    const t = CURT, s = Math.sin;
    const level = 1.3 + 1.0 * seg(t, .0, 6.5) + 2.8 * seg(t, 6.5, 9.3);
    // people: calm, writing forms; seated
    folk.forEach(({ f, i }) => {
      f.userData.update(t, 'stand'); const J = f.userData.J, wr = s(t * 3.1 + i) * .5 + .5, cough = 0;
      J.hips.position.y = .6;
      setJ(f, { rHp: [-1.5, 0, -.04], lHp: [-1.5, 0, .04], rKn: [1.5], lKn: [1.5], rAn: [0], lAn: [0], rSh: [-.95, .15, .1], lSh: [-.85, -.2, -.1], rEl: [-1.15 - .1 * wr], lEl: [-1.1], spine: [.22, 0, 0], neck: [.38, 0, 0], head: [.18, 0, 0], rWr: [-.4, 0, 0] });
      if (t > 8.6) setJ(f, { head: [.0, .0, 0], neck: [.05, 0, 0] });
    });
    // vents: glow pulses, jets rising continuously
    vents.forEach((v, i) => { v.gl.material.opacity = .35 + .25 * s(t * 5 + i) + .5 * seg(t, 7, 8.5) });
    jets.forEach((p, i) => { const v = vents[i % 3], cyc = 2.6 + (i % 4) * .4, age = ((t + i * .37) % cyc) / cyc; const on = 1; p.visible = on > 0; p.position.set(v.x + s(i * 3 + age * 5) * .5, .15 + age * (2.2 + level), v.z + Math.cos(i * 2 + age * 4) * .35); p.scale.setScalar(1.4 + age * 4.4); p.material.opacity = on * (1 - age) * smooth(age * 6) * .85 });
    // volume smoke: fills from the floor up
    vol.forEach(sp => { const d = sp.userData, a = smooth((level - d.y0) / 1.0); sp.visible = a > .01; sp.position.set(d.x + s(t * .4 + d.ph) * .6, d.y0 + .4 * s(t * .3 + d.ph * 2) + Math.max(0, level - d.y0) * .08, d.z + s(t * .35 + d.ph) * .5); sp.scale.setScalar(d.sz * (1 + .1 * s(t * .5 + d.ph))); sp.material.opacity = a * (.42 + .12 * seg(t, 6, 9)) });
    // alarm
    const al = smooth(seg(t, 5.8, 6.4)); const sw = t * 7; beacon.rotation.y = sw; const pul = al * (.5 + .5 * s(t * 7 * 2)); bl.intensity = al * 260; bl.position.set(0, 4.2, -8.7); bt.position.set(Math.sin(sw) * 8, 1.0, -8.7 + Math.cos(sw) * 8); bglow.material.opacity = pul * .9; BL.intensity = al * (3 + 10 * seg(t, 7.5, 8.6)) * (.6 + .4 * s(t * 14));
    exitS.material.opacity = .7 + .3 * s(t * 3);
    // payoff: smoke surge from the vents (still nobody moves)
    burst(t - 8.62);
    // camera: tracked path then dolly-zoom onto the calmest face
    if (t < 7.4) setCam(K, t, 0);
    else { const k = smooth(seg(t, 7.4, 9.3)), d = lerp(6.2, 2.1, k), fov = 2 * Math.atan(k0 / d) * 180 / Math.PI; CAM.fov = fov; CAM.position.set(KT.x + .15 * s(t * 1.3), KT.y + .22 + .0 * k, KT.z + d); CAM.lookAt(KT.x, KT.y, KT.z); CAM.updateProjectionMatrix(); if (t > 8.6) { CAM.position.x += .08 * Math.exp(-(t - 8.6) * 2) * s(t * 120) } }
    whiteout(t, t > 8.62 && t < 8.72 ? .35 : 0);
  };
};
})();
