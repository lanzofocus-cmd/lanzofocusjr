// v03 stunt (generated from shared prelude + body)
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
T.v03 = (P) => {
  const key = room({}); S.userData.blurN = t => ((t > 8.4 && t < 9.6)) ? 4 : 1;
  const MZ = -2.2;
  // soil mound + hole
  const soilM = MAT(0x4a2f1c, .95, 0), soilD = MAT(0x2a190e, 1, 0);
  const mg = new THREE.SphereGeometry(1.4, 48, 24); { const p = mg.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); p.setY(i, y > 0 ? y * .3 * (1 + .07 * Math.sin(x * 5) * Math.cos(z * 4)) : 0) } mg.computeVertexNormals() }
  const mound = new THREE.Mesh(mg, soilM); mound.position.set(0, 0, MZ); mound.castShadow = mound.receiveShadow = true; S.add(mound);
  const hole = new THREE.Mesh(new THREE.CircleGeometry(.42, 32), soilD); hole.rotation.x = -Math.PI / 2; hole.position.set(0, .51, MZ); S.add(hole);
  for (let i = 0; i < 26; i++) { const a = i * 2.4, r = 1.0 + (i % 5) * .13; const c = new THREE.Mesh(new THREE.DodecahedronGeometry(.07 + (i % 4) * .03), soilM); c.position.set(Math.cos(a) * r, .3 + .02 * (i % 3), MZ + Math.sin(a) * r * .9); c.scale.y = .6; S.add(c) }
  // giant seed
  const seedG = new THREE.SphereGeometry(.3, 40, 28); { const p = seedG.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const k = 1 + .22 * (y / .3); p.setXYZ(i, x * (1 - .55 * Math.max(0, y / .3) ** 2), y * 1.35, z * .85) } seedG.computeVertexNormals() }
  const seed = new THREE.Group(); const sb = new THREE.Mesh(seedG, MAT(0x7a4a24, .45, .05)); sb.castShadow = true; seed.add(sb);
  const ridge = new THREE.Mesh(new THREE.TorusGeometry(.285, .012, 6, 40, Math.PI), MAT(0x8a6030, .6, 0)); ridge.scale.set(.85, 1.35, .6); ridge.rotation.y = Math.PI / 2; seed.add(ridge); S.add(seed);
  // man + shovel
  const man = humanMan({ skin: 0xc58c63, hair: 0x2a1a10, cloth: 0x3d7a4a, pants: 0x4a3a2a, shoe: 0x5a3a20 }); man.position.set(-2.0, 0, MZ + .35); man.rotation.y = 1.25; S.add(man);
  const J = man.userData.J;
  const shovel = new THREE.Group(); const handle = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, 1.5, 10), MAT(0x8a5a2a, .6, 0)); handle.position.y = -.25; shovel.add(handle);
  const grip = new THREE.Mesh(new THREE.TorusGeometry(.07, .025, 8, 16), MAT(0x333333, .5, .4)); grip.position.y = .52; shovel.add(grip);
  const blade = new THREE.Mesh(new THREE.BoxGeometry(.3, .42, .035), MAT(0xb8c0cc, .25, .9)); blade.position.set(0, -1.15, 0); blade.castShadow = true; shovel.add(blade);
  J.rWr.add(shovel); shovel.position.set(0, -.07, .03); shovel.rotation.set(.0, 0, 0);
  // label
  const lab = label('DAY 1', '#ffffff', 80); lab.scale.set(4.2, 1.05, 1); lab.visible = true; S.add(lab);
  // clods
  const CL = []; for (let i = 0; i < 12; i++) { const g = []; for (let k = 0; k < 14; k++) { const m = new THREE.Mesh(new THREE.DodecahedronGeometry(.035 + (k % 4) * .02), soilM); m.castShadow = true; S.add(m); g.push(m) } CL.push(g) }
  // cycles: dig -> seed pops out -> man looks (DAY n) -> seed thrown back
  const cyc = [[.8, 2.0], [2.9, 1.65], [4.55, 1.4], [5.95, 1.25], [7.2, 1.15]]; const nCyc = cyc.length;
  const LAND = new V3(.85, .36, MZ + 1.15), HOLE = new V3(0, .52, MZ);
  const GR = 9.8; const bal = (p0, p1, T, tau) => { const v0 = p1.clone().sub(p0).addScaledVector(new V3(0, -GR, 0), -.5 * T * T).multiplyScalar(1 / T); return p0.clone().addScaledVector(v0, tau).addScaledVector(new V3(0, -GR, 0), .5 * tau * tau) };
  const evts = []; cyc.forEach(([t0, d], i) => { evts.push([t0 + .22 * d, new V3(0, .55, MZ), 1], [t0 + .78 * d, new V3(0, .55, MZ), .7]) });
  // beanstalk
  const stalkG = new THREE.CylinderGeometry(.1, .32, 12, 20, 40); stalkG.translate(0, 6, 0); { const p = stalkG.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setX(i, p.getX(i) + Math.sin(y * .5) * .35 * (y / 12)); p.setZ(i, p.getZ(i) + Math.cos(y * .6) * .2 * (y / 12)) } stalkG.computeVertexNormals() }
  const stalk = new THREE.Mesh(stalkG, MAT(0x3fae3a, .45, 0)); stalk.castShadow = true; stalk.position.set(0, .3, MZ); stalk.scale.set(1, .001, 1); S.add(stalk);
  const leaves = []; for (let i = 0; i < 9; i++) { const y = 1.6 + i * 1.15, a = i * 2.2; const lg = new THREE.SphereGeometry(.5, 20, 12); lg.scale(1.8, .08, .8); lg.translate(.9, 0, 0); const lf = new THREE.Mesh(lg, MAT(i % 2 ? 0x56c04a : 0x3aa83a, .5, 0)); lf.castShadow = true; const gp = new THREE.Group(); gp.add(lf); gp.userData = { y, a }; gp.position.set(Math.sin(y * .5) * .35 * (y / 12), .3 + y, MZ + Math.cos(y * .6) * .2 * (y / 12)); gp.rotation.y = a; lf.rotation.z = .35; gp.scale.setScalar(.001); S.add(gp); leaves.push(gp) }
  const burst = mkBurst(new V3(0, .6, MZ), { cols: [0xffe0a0, 0xb88a4a, 0xffffff], dcols: [0x4a2f1c, 0x6a4a2a, 0x3a8a3a], n: 110, speed: 1.4, light: 14, geo: new THREE.DodecahedronGeometry(.1), floor: .1 });
  const K = [[0, .5, .8, MZ + 1.6, 0, .55, MZ, 42], [1.2, 1.1, 1.0, MZ + 2.4, -.5, .8, MZ, 44], [2.6, 3.2, 1.5, MZ + 3.6, -.9, 1.0, MZ, 46], [4.4, 2.2, 1.3, MZ + 2.8, -1.0, 1.0, MZ, 44], [6.0, 0, 1.1, MZ + 3.2, -1.0, 1.0, MZ, 42], [7.6, 1.0, 1.2, MZ + 3.4, -.8, 1.0, MZ, 42], [8.5, 2.2, 1.4, MZ + 5.6, -.5, 1.6, MZ, 52], [9.2, 1.4, 2.6, MZ + 7.5, 0, 4.2, MZ, 56], [10.2, .8, 3.0, MZ + 8.0, 0, 6.0, MZ, 58]];
  return (u) => {
    const t = CURT, s = Math.sin;
    // seed pose over cycles
    let sp = HOLE.clone(), spin = 0, tilt = 0, look = 0, dig = 0, ci = -1, day = 1;
    for (let i = 0; i < nCyc; i++) {
      const [t0, d] = cyc[i]; if (t < t0) break; const q = (t - t0) / d; if (q > 1 && i < nCyc - 1) { continue }
      ci = i; day = i + 1;
      const a1 = .22, a2 = .5, a3 = .78, a4 = .93;
      if (q < a1) { dig = q / a1 } else if (q < a2) { const T = (a2 - a1) * d, tau = (q - a1) * d; sp = bal(HOLE, LAND, T, tau); spin = (q - a1) / (a2 - a1) * 6; dig = 1 - (q - a1) / (a2 - a1) }
      else if (q < a3) { sp = LAND.clone(); look = smooth((q - a2) / .1) * (1 - smooth((q - a3 + .08) / .08)); sp.y += Math.abs(s((q - a2) * 40)) * .1 * Math.exp(-(q - a2) * 30) }
      else if (q < a4) { const T = (a4 - a3) * d, tau = (q - a3) * d; sp = bal(LAND, HOLE, T, tau); spin = -(q - a3) / (a4 - a3) * 5; dig = (q - a3) / (a4 - a3) * .7 }
      else { sp = HOLE.clone(); dig = .7 * (1 - (q - a4) / (1 - a4)) }
      if (q > 1) { sp = HOLE.clone(); dig = 0 }
    }
    const gT = smooth(seg(t, 8.45, 9.2));
    seed.position.copy(sp); seed.rotation.set(spin, spin * .6, 0); seed.visible = t < 8.6;
    // man animation
    const e = ci < 0 ? 0 : ci / 4; man.userData.update(t, 'stand');
    const sw = dig, lk = look;
    setJ(man, { rSh: [-.5 - 1.0 * sw + .2 * lk, .2, .35 - .1 * sw], lSh: [-.4 - 1.0 * sw + .2 * lk, -.5, -.5 + .1 * sw], rEl: [-.9 + .5 * sw], lEl: [-.9 + .5 * sw], spine: [.15 + .45 * sw + .25 * lk, .0, 0], neck: [.1 + .3 * lk, .0, 0], head: [.05 + .35 * lk, .6 * s(t * 9) * lk, 0], rHp: [-.15 - .3 * sw, 0, -.04], lHp: [-.15 - .3 * sw, 0, .04], rKn: [.25 + .35 * sw], lKn: [.25 + .35 * sw] });
    man.position.y = 0; man.position.x = -2.0 + .3 * sw;
    // blasted back
    if (t > 8.5) { const q = t - 8.5; let y = 0, vy = 4.5, x = -2.0, vx = -6.5, ee = 0, ang = 0; const dt = 1 / 240; while (ee < q) { vy -= 9.8 * dt; y += vy * dt; x += vx * dt; if (y < 0) { y = 0; vy = Math.abs(vy) * .3; vx *= .75 } ee += dt } man.position.set(x, y, MZ + .35); man.rotation.z = Math.min(q, 1.0) * 1.2; man.rotation.y = 1.25 + q * .7; setJ(man, { rSh: [-.3, 0, 2.2], lSh: [-.3, 0, -2.2], rHp: [-.5], lHp: [.3], rKn: [.8], lKn: [.4], head: [-.2, 0, 0], spine: [-.2, 0, 0] }) }
    // shovel visible only until blast
    shovel.visible = t < 8.5 + .01;
    // soil clods per event
    CL.forEach((g, j) => { const ev = evts[j]; g.forEach((m, k) => { if (!ev) { m.visible = false; return } const age = t - ev[0]; m.visible = age > 0 && age < 1.2; if (!m.visible) return; const a = k * 2.4 + j, v = (1.2 + (k % 5) * .55) * ev[2]; m.position.set(Math.cos(a) * v * age * .7 + ev[1].x, Math.max(.12, ev[1].y + (2.4 + k % 4 * .8) * ev[2] * age - 4.9 * age * age), ev[1].z + Math.sin(a) * v * age * .7); m.rotation.set(age * 6 + k, age * 4, k) }) });
    // label
    lab.visible = look > .05 && t < 8.4; lab.userData.set('DAY ' + day, 1); lab.position.set(man.position.x + .6, 3.2, MZ + .3); lab.material.opacity = Math.min(1, look * 1.4);
    // eruption
    if (t > 8.2 && t < 8.5) { const w = (t - 8.2) / .3; mound.position.y = .08 * s(w * 40) * w; seed.position.y += 0 }
    mound.scale.set(1 + .6 * seg(t, 8.5, 8.7), 1 + 1.5 * seg(t, 8.4, 8.5) * (1 - seg(t, 8.5, 8.8)), 1 + .6 * seg(t, 8.5, 8.7));
    stalk.scale.set(1 + .4 * (1 - gT), Math.max(.001, gT), 1 + .4 * (1 - gT)); leaves.forEach(g => { g.scale.setScalar(Math.max(.001, smooth(seg(gT, g.userData.y / 12, g.userData.y / 12 + .2)))) });
    burst(t - 8.55);
    setCam(K, t, t > 8.5 ? .1 * Math.exp(-(t - 8.5) * 2.5) : 0);
    whiteout(t, t > 8.55 && t < 8.65 ? .3 : 0);
  };
};
})();
