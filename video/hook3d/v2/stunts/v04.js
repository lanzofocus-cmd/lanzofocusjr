// v04 stunt (generated from shared prelude + body)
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
T.v04 = (P) => {
  const key = room({}); S.userData.blurN = t => (t > 8.0 && t < 9.7) ? 4 : 1;
  const CX = .6, CZ = -2.6;
  // sand island
  const sandC = document.createElement('canvas'); sandC.width = sandC.height = 256; { const g = sandC.getContext('2d'); g.fillStyle = '#c9a86a'; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 6000; i++) { g.fillStyle = Math.random() > .5 ? 'rgba(255,240,200,.35)' : 'rgba(120,90,40,.25)'; g.fillRect(Math.random() * 256, Math.random() * 256, 1.5, 1.5) } }
  const sandT = new THREE.CanvasTexture(sandC); sandT.wrapS = sandT.wrapT = THREE.RepeatWrapping; sandT.repeat.set(5, 4); sandT.colorSpace = THREE.SRGBColorSpace;
  const sand = new THREE.Mesh(new THREE.BoxGeometry(11, .3, 8), MAT(0xffffff, .95, 0, { map: sandT })); sand.position.set(0, .15, -2.6); sand.receiveShadow = true; sand.castShadow = true; S.add(sand);
  const sM = MAT(0xc0a060, .95, 0, { map: sandT }), sM2 = MAT(0xb89858, .95, 0, { map: sandT });
  // castle pieces: [x,z,r,h,buildAt,kind]
  const pieces = [];
  const add = (mesh, x, z, buildAt, dur, base = 0) => { mesh.castShadow = mesh.receiveShadow = true; const g = new THREE.Group(); g.position.set(x, .3 + base, z); g.add(mesh); S.add(g); pieces.push({ g, mesh, x, z, buildAt, dur, base, y0: .3 + base }); return g };
  const keep = new THREE.Mesh(new THREE.CylinderGeometry(.95, 1.05, 1.9, 36), sM); keep.position.y = .95; add(keep, CX, CZ, -1, .01);
  const keepTop = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.0, .25, 36), sM2); keepTop.position.y = 2.0; add(keepTop, CX, CZ, -1, .01);
  for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; const m = new THREE.Mesh(new THREE.BoxGeometry(.3, .3, .3), sM); m.position.set(Math.cos(a) * .95, 2.25, Math.sin(a) * .95); add(m, CX, CZ, 5.9 + i * .06, .3) }
  const keepCone = new THREE.Mesh(new THREE.ConeGeometry(.7, 1.1, 28), MAT(0xc9453a, .7, 0)); keepCone.position.y = 2.7; add(keepCone, CX, CZ, 6.3, .5);
  const tw = [[-1.9, -1.6], [3.1, -1.6], [-1.9, -3.8], [3.1, -3.8]];
  tw.forEach(([x, z], i) => {
    const t0 = .3 + i * 1.2;
    const tm = new THREE.Mesh(new THREE.CylinderGeometry(.42, .5, 1.5, 24), sM); tm.position.y = .75; add(tm, x, z, t0, .9);
    const cm = new THREE.Mesh(new THREE.ConeGeometry(.55, .8, 20), MAT(i % 2 ? 0x3a6fc9 : 0xc9453a, .7, 0)); cm.position.y = .4; add(cm, x, z, t0 + .8, .4, 1.5);
  });
  const walls = [[CX + .6, -1.6, 5, .3, 0], [CX + .6, -3.8, 5, .3, 0], [-1.9, -2.7, .3, 2.2, 0], [3.1, -2.7, .3, 2.2, 0]];
  walls.forEach(([x, z, w, d], i) => { const wm = new THREE.Mesh(new THREE.BoxGeometry(i < 2 ? 5.0 : .35, .8, i < 2 ? .35 : 2.2), sM2); wm.position.y = .4; add(wm, i < 2 ? CX + .6 : x, z, 2.4 + i * .9, .7) });
  const flag = new THREE.Group(); { const pole = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, 1.3, 8), MAT(0xdddddd, .4, .6)); pole.position.y = .65; flag.add(pole); const fl = new THREE.Mesh(new THREE.PlaneGeometry(.7, .42, 8, 1), MAT(0xffd23a, .6, 0, { side: THREE.DoubleSide })); fl.position.set(.35, 1.1, 0); flag.add(fl); flag.userData.fl = fl; flag.position.set(CX, 3.8, CZ); S.add(flag) }
  // bucket + spade
  const bucket = new THREE.Mesh(new THREE.CylinderGeometry(.5, .38, .7, 28, 1, true), MAT(0xe23a2f, .4, 0, { side: THREE.DoubleSide })); bucket.position.set(-3.0, .65, -.9); bucket.rotation.z = .5; bucket.castShadow = true; S.add(bucket);
  const spade = new THREE.Group(); { const h = new THREE.Mesh(new THREE.CylinderGeometry(.04, .04, 1.4, 10), MAT(0xffd23a, .5, 0)); h.position.y = .7; spade.add(h); const b = new THREE.Mesh(new THREE.BoxGeometry(.4, .45, .05), MAT(0xffd23a, .5, 0)); b.position.y = -.1; spade.add(b); spade.position.set(3.9, .75, -.6); spade.rotation.z = -.25; spade.traverse(o => o.castShadow = true); S.add(spade) }
  // big clock
  const clock = new THREE.Group(); clock.position.set(-4.2, 3.6, -7.8); S.add(clock);
  const fc = document.createElement('canvas'); fc.width = fc.height = 512; { const g = fc.getContext('2d'); g.fillStyle = '#f6f6f2'; g.beginPath(); g.arc(256, 256, 250, 0, 7); g.fill(); g.fillStyle = '#16202e'; g.font = '800 54px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; for (let i = 1; i <= 12; i++) { const a = i / 12 * 6.2832; g.fillText(i, 256 + Math.sin(a) * 200, 256 - Math.cos(a) * 200) } for (let i = 0; i < 60; i++) { const a = i / 60 * 6.2832; g.fillRect(256 + Math.sin(a) * 236 - 2, 256 - Math.cos(a) * 236 - 2, 4, 4) } }
  const face = new THREE.Mesh(new THREE.CircleGeometry(2.4, 64), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(fc) })); clock.add(face);
  const rimC = new THREE.Mesh(new THREE.TorusGeometry(2.45, .16, 16, 64), MAT(0x2a3350, .3, .6)); rimC.castShadow = true; clock.add(rimC);
  const hmin = new THREE.Mesh(new THREE.BoxGeometry(.12, 2.0, .06), MAT(0x111111, .4, .2)); hmin.geometry.translate(0, 1.0, 0); hmin.position.z = .08; clock.add(hmin);
  const hhr = new THREE.Mesh(new THREE.BoxGeometry(.2, 1.3, .06), MAT(0x111111, .4, .2)); hhr.geometry.translate(0, .65, 0); hhr.position.z = .1; clock.add(hhr);
  const leg = new THREE.Mesh(new THREE.CylinderGeometry(.12, .12, 3.6, 10), MAT(0x2a3350, .4, .5)); leg.position.set(0, -3.6 + 1.8 - .0, -.2); clock.add(leg);
  // man
  const man = humanMan({ skin: 0xe2b48e, hair: 0xb8782a, cloth: 0xff7a3a, pants: 0x2a6fa8, shoe: 0xeeeeee, stubble: false }); man.position.set(-1.2, 0, CZ + 2.3); man.scale.setScalar(1.25); S.add(man);
  const MP = new V3(-1.2, 0, CZ + 2.3);
  // wave
  const sh = new THREE.Shape(); sh.moveTo(-7, 0); sh.quadraticCurveTo(-3.2, .5, -.6, 3.0); sh.quadraticCurveTo(0, 3.7, 1.0, 3.2); sh.quadraticCurveTo(.4, 2.7, .25, 2.1); sh.quadraticCurveTo(-.1, 1.0, .6, 0); sh.lineTo(-7, 0);
  const wg = new THREE.ExtrudeGeometry(sh, { depth: 16, bevelEnabled: false, curveSegments: 24 }); wg.rotateY(-Math.PI / 2); wg.translate(8, 0, 0);
  const wave = new THREE.Mesh(wg, new THREE.MeshStandardMaterial({ color: 0x3cbcf4, roughness: .12, metalness: .1, transparent: true, opacity: .93, emissive: 0x1a6ab0, emissiveIntensity: .7 })); wave.castShadow = false; S.add(wave);
  const foam = mkPuffs(26, 0xffffff); const water = new THREE.Mesh(new THREE.PlaneGeometry(24, 40), new THREE.MeshStandardMaterial({ color: 0x2aa6e0, roughness: .1, transparent: true, opacity: .75, emissive: 0x0a4a8a, emissiveIntensity: .4 })); water.rotation.x = -Math.PI / 2; S.add(water);
  const wz = t => t < 6.5 ? -19 + t / 6.5 * 5.5 : t < 8.8 ? lerp(-13.5, -2.1, Math.pow((t - 6.5) / 2.3, 1.7)) : -2.1 + (t - 8.8) * 9;
  const wzs = []; for (let t = 0; t < 10.2; t += .01) wzs.push([t, wz(t)]);
  const hitT = z => { for (const [t, w] of wzs) if (w + .5 > z) return t; return 99 };
  pieces.forEach((p, i) => { p.th = hitT(p.z + (p.x > 1 ? 0 : 0)); const r = (i * 7919 % 100) / 100; p.v = new V3((r - .5) * 3, 3 + r * 3, 6 + r * 4); p.sp = new V3(r * 6, r * 4 - 2, r * 5) });
  const burst = mkBurst(new V3(CX, 1.6, CZ + 1.2), { cols: [0xffffff, 0x9fe0ff, 0x4ab8f0], dcols: [0xe2c88a, 0xffffff, 0xb89858], n: 100, speed: 1.5, light: 10, floor: .35 });
  const K = [[0, 1.5, 1.2, 5.8, -.3, 1.2, -2.2, 48], [1.3, 3.0, 1.6, 6.4, -.2, 1.4, -2.5, 50], [3.0, 4.2, 3.0, 5.5, -1.5, 2.4, -6, 54], [4.8, -3.0, 1.4, 5.0, .6, 1.4, CZ, 52], [6.4, 3.4, 2.4, 6.4, 0, 1.6, -3, 50], [7.7, 0, 1.4, 6.4, 0, 2.4, -8, 54], [8.5, .2, 1.6, 6.6, 0, 2.0, -6, 56], [9.1, .8, 2.2, 6.0, 0, 1.8, -1, 58], [10.2, 1.2, 3.0, 6.0, 0, 1.4, 2, 60]];
  return (u) => {
    const t = CURT, s = Math.sin;
    // clock hands spin faster and faster (time flies)
    const sp = t < 9 ? Math.pow(t / 9, 1.3) * 9 * 9 : 81; hmin.rotation.z = -sp * 1.5; hhr.rotation.z = -sp * .125 - .6;
    // castle build + destruction
    pieces.forEach(p => {
      const bgrow = smooth(seg(t, p.buildAt, p.buildAt + p.dur)); const gone = t - p.th;
      if (gone < 0) { p.g.visible = bgrow > .001; p.g.scale.set(1, Math.max(.001, bgrow), 1); p.g.position.set(p.x, p.y0, p.z); p.g.rotation.set(0, 0, 0) }
      else { p.g.visible = true; p.g.scale.set(1, 1, 1); const q = gone; let y = p.y0 + p.v.y * q - 4.9 * q * q; let rest = false; if (y < .32) { y = .32 + Math.abs(s(q * 5)) * .1 * Math.exp(-q) } p.g.position.set(p.x + p.v.x * q * .8, y, p.z + p.v.z * q); p.g.rotation.set(p.sp.x * q, p.sp.y * q, p.sp.z * q) }
    });
    flag.visible = t > 6.3 && t < 8.9; flag.position.y = 3.5; flag.userData.fl.rotation.y = .25 * s(t * 9); flag.position.z = CZ;
    // man: kneels and builds, then stands and stares at the clock, then sees the wave
    man.userData.update(t, 'stand');
    const build = 1 - smooth(seg(t, 6.0, 6.6)), pat = s(t * 9) * .5 + .5, stand = smooth(seg(t, 6.0, 6.8));
    const hips = man.userData.J.hips;
    setJ(man, { rSh: [-1.1 - .35 * pat * build, .2, .1], lSh: [-1.0 - .3 * (1 - pat) * build, -.2, -.1], rEl: [-.5 - .3 * pat], lEl: [-.5 - .3 * (1 - pat)], spine: [.35 * build + .0, 0, 0], neck: [.15 * build, 0, 0], head: [.1, 0, 0], rHp: [-.2 * build - .1, 0, -.05], lHp: [-.2 * build - .1, 0, .05], rKn: [1.7 * build + .1], lKn: [1.7 * build + .1], rAn: [0], lAn: [0] });
    hips.position.y = .5 + .48 * (1 - build);
    if (t > 6.8 && t < 8.3) setJ(man, { rSh: [-.5, .1, .8], lSh: [-.2, 0, -.2], rEl: [-1.8], lEl: [-.3], head: [-.1, -.5 * smooth(seg(t, 6.8, 7.4)) + .2 * s(t * 3), 0], spine: [.05, 0, 0], neck: [0, 0, 0], rHp: [-.05, 0, -.04], lHp: [-.05, 0, .04], rKn: [.1], lKn: [.1] });
    if (t >= 8.3) { const q = t - 8.3; setJ(man, { rSh: [-.3, 0, 2.2], lSh: [-.3, 0, -2.2], rEl: [-.2], lEl: [-.2], head: [-.2, .3, 0], spine: [-.1, 0, 0], rHp: [-.2], lHp: [-.1], rKn: [.1], lKn: [.1] }) }
    const mh = hitT(MP.z); const ge = t - mh;
    man.position.set(MP.x, 0, MP.z); man.rotation.y = 2.45 + (t > 7.3 ? .7 * smooth(seg(t, 7.3, 8.2)) : 0); man.rotation.z = 0;
    if (ge > 0) { const q = ge; let y = 0, vy = 4.2, z = 0, vz = 9, x = 0, vx = 2.2, ee = 0; const dt = 1 / 240; while (ee < q) { vy -= 9.8 * dt; y += vy * dt; z += vz * dt; x += vx * dt; if (y < 0) { y = 0; vy = Math.abs(vy) * .3; vz *= .8 } ee += dt } man.position.set(MP.x + x, y, MP.z + z); man.rotation.z = Math.min(q, 1.1) * 1.4; man.rotation.x = Math.min(q, 1.2) * -2.0 }
    // water
    const edge = t < 8.4 ? -9.2 + t * .2 : Math.max(wz(t) - .5, -7.6); water.position.set(0, .05 + .04 * s(t * 2), edge - 20);
    water.material.opacity = .7;
    wave.position.set(0, 0, wz(t)); wave.scale.set(1, 1.5, 1); wave.visible = true;
    foam.forEach((f, i) => { const a = i / foam.length, x = (a - .5) * 15, ph = t * 4 + i; f.visible = true; f.position.set(x + .3 * s(ph), 4.6 + .5 * s(ph * .7) , wz(t) + .35 + .2 * s(ph * 1.3)); f.scale.setScalar(.9 + .3 * s(ph)); f.material.opacity = .55 });
    burst(t - mh);
    const shk = (ge > 0 && ge < .8) ? .14 * Math.exp(-ge * 3) : 0;
    setCam(K, t, shk);
    whiteout(t, ge > 0 && ge < .1 ? .25 : 0);
  };
};
})();
