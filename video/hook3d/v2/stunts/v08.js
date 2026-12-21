// v08 stunt (generated from shared prelude + body)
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
T.v08 = (P) => {
  const key = room({ key: 2.4 }); S.userData.blurN = t => (t > 8.4 && t < 9.6) ? 4 : 1; S.userData.bloom = { strength: .4, radius: .6, threshold: .94 };
  const SZ = -3.0;
  // ---- giant sofa
  const sofa = new THREE.Group(); sofa.position.set(0, 0, SZ); S.add(sofa);
  const fab = MAT(0x2c6f8c, .9, 0), fab2 = MAT(0x357f9e, .9, 0), wood = MAT(0x5a3a22, .6, 0);
  const pill = (w, h, d, m, x, y, z) => { const g = new THREE.SphereGeometry(1, 32, 20); const me = new THREE.Mesh(g, m); me.scale.set(w / 2, h / 2, d / 2); me.position.set(x, y, z); me.castShadow = me.receiveShadow = true; sofa.add(me); return me };
  const base = new THREE.Mesh(new THREE.BoxGeometry(5.0, .34, 2.0), fab); base.position.set(0, .3, 0); base.castShadow = base.receiveShadow = true; sofa.add(base);
  for (const sx of [-2.3, 2.3]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(.08, .06, .16, 10), wood); l.position.set(sx, .08, .8); sofa.add(l); const l2 = l.clone(); l2.position.z = -.8; sofa.add(l2) }
  const cush = [-1.65, 0, 1.65].map(x => pill(1.7, .42, 1.6, fab2, x, .66, .1));
  const backs = [-1.65, 0, 1.65].map(x => { const m = pill(1.7, 1.2, .5, fab, x, 1.15, -.78); m.rotation.x = -.18; return m });
  pill(.6, 1.2, 2.1, fab, -2.65, .85, 0); pill(.6, 1.2, 2.1, fab, 2.65, .85, 0);
  pill(.5, .5, .2, MAT(0xe86a2a, .8, 0), -1.9, 1.0, -.2).rotation.set(0, .3, .3); pill(.5, .5, .2, MAT(0xf2c230, .8, 0), 1.9, 1.0, -.15).rotation.set(0, -.3, -.3);
  // ---- man in mountaineering kit, reclining
  const man = humanMan({ skin: 0xdba67e, hair: 0x2a1a10, cloth: 0xd84a2a, pants: 0x2a2f3a, shoe: 0x3a2a1a }); man.position.set(0, 0, SZ + .08); S.add(man); const J = man.userData.J;
  const hel = new THREE.Mesh(new THREE.SphereGeometry(.125, 28, 18, 0, 6.3, 0, 1.45), MAT(0xffd23a, .35, .1)); hel.position.set(0, .2, -.005); hel.scale.set(1, 1.05, 1.1); hel.castShadow = true; J.head.add(hel);
  const gog = new THREE.Mesh(new THREE.BoxGeometry(.23, .055, .05), MAT(0x0c0c12, .1, .9, { emissive: 0x2a5a8a, emissiveIntensity: .4 })); gog.position.set(0, .146, .098); J.head.add(gog);
  const scarf = new THREE.Mesh(new THREE.TorusGeometry(.085, .03, 10, 24), MAT(0xffffff, .9, 0)); scarf.rotation.x = Math.PI / 2; scarf.position.set(0, .0, 0); J.neck.add(scarf);
  const axe = new THREE.Group(); { const sh = new THREE.Mesh(new THREE.CylinderGeometry(.018, .018, .95, 10), MAT(0xc9d2e0, .25, .9)); sh.position.y = -.1; axe.add(sh); const hd = new THREE.Mesh(new THREE.BoxGeometry(.3, .04, .03), MAT(0xc9d2e0, .25, .9)); hd.position.y = .38; axe.add(hd); const pk = new THREE.Mesh(new THREE.ConeGeometry(.02, .1, 8), MAT(0xc9d2e0, .25, .9)); pk.position.set(.16, .4, 0); pk.rotation.z = -1.57; axe.add(pk); axe.traverse(o => o.castShadow = true); J.rWr.add(axe); axe.position.set(0, -.06, .02) }
  // ---- Everest behind the sofa
  const MZ = -13.5, MH = 12.5, MR = 6.2;
  const mg = new THREE.ConeGeometry(MR, MH, 96, 40); mg.translate(0, MH / 2, 0);
  { const p = mg.attributes.position, col = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const n = Math.sin(x * 1.3 + y * .7) * Math.cos(z * 1.1 + y * .4) * .35 + Math.sin(x * 3.1 + z * 2.7) * .12 + Math.sin(y * 2.3 + x * .9) * .2; const k = Math.max(0, 1 - y / MH); p.setX(i, x * (1 + n * .22 * (y < MH - .3 ? 1 : 0))); p.setZ(i, z * (1 + n * .22 * (y < MH - .3 ? 1 : 0))); p.setY(i, y + n * .25 * (y > .1 ? 1 : 0)); const snow = y / MH + n * .12 > .66; const c = snow ? [.72, .78, .9] : [.3 + n * .08, .27 + n * .06, .26 + n * .05]; col.set(c, i * 3) } mg.setAttribute('color', new THREE.BufferAttribute(col, 3)); mg.computeVertexNormals() }
  const mtn = new THREE.Mesh(mg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, flatShading: true, color: 0x9aa0b0 })); mtn.position.set(1.2, 0, MZ); mtn.castShadow = true; S.add(mtn);
  const peak2 = new THREE.Mesh(mg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, flatShading: true, color: 0x9aa0b0 })); peak2.position.set(-7.5, 0, MZ - 3); peak2.scale.set(.8, .6, .8); S.add(peak2);
  const peak3 = new THREE.Mesh(mg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, flatShading: true, color: 0x9aa0b0 })); peak3.position.set(9.5, 0, MZ - 2); peak3.scale.set(.7, .5, .7); S.add(peak3);
  const sun = new THREE.PointLight(0xfff0d0, 0, 40); sun.position.set(1.2, 13, MZ + 4); S.add(sun);
  // flags on the mountain (front slope)
  const flags = []; const NF = 40; const flagM = [0xe23a2f, 0xffd23a, 0x3a8ae2, 0x4ad28a, 0xffffff];
  for (let i = 0; i < NF; i++) {
    const h = 4.8 + (i * 0.618 % 1) * 6.4, th = ((i * 2.399) % 3.4) - 1.7 + .0; const r = MR * (1 - h / MH) * 1.0; const x = 1.2 + Math.sin(th) * r * .98, z = MZ + Math.cos(th) * r * .98 + .1, y = h;
    const g = new THREE.Group(); g.position.set(x, y, z); const pole = new THREE.Mesh(new THREE.CylinderGeometry(.04, .04, 1.9, 8), MAT(0xdddddd, .4, .5)); pole.position.y = .95; g.add(pole); const fl = new THREE.Mesh(new THREE.PlaneGeometry(1.0, .6), MAT(flagM[i % 5], .6, 0, { side: THREE.DoubleSide, emissive: flagM[i % 5], emissiveIntensity: .25 })); fl.position.set(.5, 1.6, 0); fl.castShadow = true; g.add(fl); g.scale.setScalar(.001); S.add(g); flags.push({ g, fl, at: .4 + 8.1 * Math.pow(i / (NF - 1), 1.7) });
  }
  // dream bubbles from his head to the summit
  const bub = []; for (let i = 0; i < 6; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.1 + i * .08, 20, 14), MAT(0xffffff, .5, 0, { emissive: 0xaacbff, emissiveIntensity: .3 })); S.add(m); bub.push(m) }
  const lab = label('SUMMITS: 0', '#ffd23a', 92); lab.scale.set(6, 1.5, 1); lab.position.set(2.2, 6.2, -6.5); S.add(lab);
  const burst = mkBurst(new V3(1.2, 12.7, MZ + 1), { cols: [0xffffff, 0xffe08a, 0xff6a5a], dcols: [0xe23a2f, 0xffd23a, 0x3a8ae2, 0x4ad28a, 0xffffff], n: 120, speed: 2.2, light: 30, floor: .3, geo: new THREE.PlaneGeometry(.35, .22) });
  const burst2 = mkBurst(new V3(0, 2.4, SZ + .8), { cols: [0xffe08a, 0xffffff], dcols: [0xe23a2f, 0xffd23a, 0x3a8ae2, 0xffffff], n: 70, speed: 1.2, light: 8, geo: new THREE.PlaneGeometry(.2, .12), floor: .1 });
  const K = [[0, .45, .85, SZ + 2.4, 0, 1.35, SZ, 36], [1.5, -1.2, 1.1, SZ + 3.4, .2, 1.8, SZ - 2, 40], [3.0, 1.6, 1.6, SZ + 5.5, 1.2, 6.0, MZ, 54], [4.6, 5.0, 2.4, SZ + 4.0, 0, 1.6, SZ, 48], [6.0, -4.2, 1.5, SZ + 2.6, 0, 1.5, SZ, 44], [7.4, .1, 1.5, SZ + 2.4, 0, 1.55, SZ, 34], [8.5, .3, 2.0, SZ + 6.0, 1.0, 5.5, MZ, 56], [9.3, .3, 3.8, SZ + 10, 1.2, 8.0, MZ, 58], [10.2, .2, 4.4, SZ + 11, 1.2, 9.0, MZ, 58]];
  return (u) => {
    const t = CURT, s = Math.sin;
    let cnt = 0, lastPop = -9; flags.forEach(f => { const q = t - f.at; if (q > 0) { cnt++; lastPop = Math.max(lastPop, f.at) } const k = Math.max(.001, smooth(seg(q, 0, .22))) * (1 + .5 * Math.max(0, 1 - q * 5) * Math.sin(q * 20)); f.g.scale.setScalar(q > 0 ? k : .001); f.fl.rotation.y = .2 * s(t * 7 + f.at * 3) });
    const pop = Math.max(0, 1 - (t - lastPop) * 6);
    lab.userData.set('SUMMITS: ' + cnt, 1); lab.visible = true; lab.material.opacity = 1; lab.scale.setScalar(1); lab.scale.set(6 * (1 + .06 * pop), 1.5 * (1 + .06 * pop), 1);
    sun.intensity = 600 * seg(t, 8.4, 8.8);
    // man
    man.userData.update(t, 'stand'); const win = t > 8.62, q8 = t - 8.62;
    J.hips.position.y = .72 + (win ? Math.abs(s(q8 * 9)) * .25 * Math.exp(-q8 * 1.2) : 0);
    const pump = pop * .6;
    setJ(man, { rHp: [-1.2, 0, -.1], lHp: [-1.2, 0, .1], rKn: [1.0], lKn: [1.0], rAn: [.0], lAn: [0], spine: [-.3, 0, 0], neck: [.1, 0, 0], head: [-.2 + .06 * s(t * 1.3), .08 * s(t * .7), 0], rSh: [-.5 - pump, 0, .75 + .1 * pump], rEl: [-.9 - .2 * pump], lSh: [-.7, 0, -.15], lEl: [-1.4], lWr: [-.2, 0, 0] });
    if (win) setJ(man, { rSh: [-.2, 0, 2.7], lSh: [-.2, 0, -2.7], rEl: [-.2], lEl: [-.2], spine: [-.15, 0, 0], head: [-.35, 0, 0], rHp: [-1.2, 0, -.1], lHp: [-1.2, 0, .1] });
    man.position.y = win ? Math.abs(s(q8 * 9)) * .25 * Math.exp(-q8 * 1.2) : 0;
    cush.forEach((c, i) => { c.scale.y = .21 - (win ? .05 * Math.exp(-q8 * 3) * Math.cos(q8 * 16) : 0) });
    // dream bubbles
    bub.forEach((b, i) => { const k = (i + 1) / 7, a = (i + t * .6) % 1; b.position.set(lerp(.2, 1.2, k) + .15 * s(t * 1.5 + i), lerp(2.4, 9.5, Math.pow(k, 1.2)), lerp(SZ, MZ + 3, k)); b.scale.setScalar(1 + .06 * s(t * 3 + i * 2)); b.visible = t < 8.6 });
    burst(t - 8.62); burst2(t - 8.62);
    setCam(K, t, t > 8.62 ? .08 * Math.exp(-(t - 8.62) * 2) : 0);
    whiteout(t, t > 8.62 && t < 8.72 ? .3 : 0);
  };
};
})();
