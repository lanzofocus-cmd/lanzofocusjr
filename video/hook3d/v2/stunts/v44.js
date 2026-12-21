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
T.v44 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.6 && t < 9.4)) ? 4 : 1;
  const man = humanMan({ skin: 0x8d5a3b, hair: 0x120c08, cloth: 0x2f6f7a, pants: 0x3a3a44, shoe: 0xe8e2d4, stubble: true }); man.position.set(0, 0, -2.0); man.scale.setScalar(1.12); S.add(man);
  const PX = [-1.7, 1.7], PZ = -4.2;
  const potMat = mat(0xc4663a, .75), soilMat = mat(0x3a2418, 1);
  const pots = PX.map(x => { const g = new THREE.Group(); g.position.set(x, 0, PZ); S.add(g);
    add(g, lathe([[.0, 0], [.55, 0], [.62, .05], [.86, 1.0], [.98, 1.08], [1.0, 1.18], [1.0, 1.32], [.88, 1.32], [.84, 1.2], [0, 1.2]]), potMat); add(g, new THREE.CircleGeometry(.84, 40), soilMat, [0, 1.22, 0], [-Math.PI / 2, 0, 0]); return g });
  // plants
  function plant(g, n = 7) {
    const root = new THREE.Group(); root.position.y = 1.22; g.add(root); const segs = [], leaves = []; let par = root;
    const stemM = mat(0x4f9a3a, .55);
    for (let i = 0; i < n; i++) { const sg = new THREE.Group(); sg.position.y = i ? .5 : 0; par.add(sg); const r0 = .09 * (1 - i / n * .6) + .02; add(sg, new THREE.CylinderGeometry(r0 * .85, r0, .52, 12), stemM, [0, .25, 0]);
      segs.push(sg); par = sg; if (i > 0 && i < n) for (const side of [-1, 1]) { if ((i + (side > 0 ? 0 : 1)) % 2) continue; const lm = mat(0x3fae44, .5); const lf = add(sg, new THREE.SphereGeometry(.5, 20, 12), lm, [side * .26, .3, 0], [0, 0, 0], [.9, .09, .55]); lf.userData = { side, i, base: lm }; leaves.push(lf) } }
    const topG = new THREE.Group(); topG.position.y = .5; par.add(topG); return { root, segs, leaves, topG, stemM };
  }
  const L = plant(pots[0]), Rt = plant(pots[1]);
  // flower on the right plant
  const petals = []; const fl = new THREE.Group(); Rt.topG.add(fl); const petM = mat(0xffd23a, .4, 0, { emissive: 0xff9a00, emissiveIntensity: .35 });
  for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; const p = add(fl, new THREE.SphereGeometry(.4, 16, 10), petM, [Math.cos(a) * .55, 0, Math.sin(a) * .55], [0, -a, 0], [.9, .14, .3]); petals.push(p) } add(fl, new THREE.SphereGeometry(.28, 20, 14), mat(0x7a3a10, .6), [0, .05, 0], [0, 0, 0], [1, .6, 1]); fl.scale.setScalar(0);
  // watering can (left)
  const can = new THREE.Group(); S.add(can); const canM = mat(0xd9453a, .35, .3); add(can, new THREE.CylinderGeometry(.7, .7, .9, 32), canM, [0, 0, 0]); add(can, new THREE.CylinderGeometry(.15, .26, 1.5, 20), canM, [.9, .35, 0], [0, 0, -.95]);
  add(can, new THREE.TorusGeometry(.5, .07, 10, 28, Math.PI), canM, [-.55, .2, 0], [0, 0, Math.PI / 2 + .2]); add(can, new THREE.CylinderGeometry(.3, .3, .1, 20), mat(0x888, .3, .8), [1.55, .85, 0], [0, 0, -.95 + Math.PI / 2 * 0]);
  const SPOUT = new V3(-1.7, 4.4, PZ); can.position.set(SPOUT.x - 1.55 + 0.35, 4.4 - .65, PZ);
  const streamM = mat(0x58b8ff, .1, 0, { transparent: true, opacity: .8, emissive: 0x1a6ad0, emissiveIntensity: .4 });
  const stream = add(S, new THREE.CylinderGeometry(.11, .15, 1, 14), streamM); stream.castShadow = false;
  const waterIn = add(pots[0], new THREE.CylinderGeometry(.84, .84, 1, 40), mat(0x3a9aff, .05, .1, { transparent: true, opacity: .8 }), [0, 1.1, 0]); waterIn.castShadow = false;
  const flood = add(S, new THREE.CylinderGeometry(1, 1, 1, 64), mat(0x4aa6ff, .08, .2, { transparent: true, opacity: .55, depthWrite: false }), [PX[0], .05, PZ]); flood.castShadow = false;
  const spl = []; for (let i = 0; i < 70; i++) { const m = add(S, new THREE.SphereGeometry(.07, 8, 6), mat(0x8fd0ff, .1, 0, { transparent: true, opacity: .85 })); m.castShadow = false; spl.push(m) }
  // dropper (right)
  const dp = new THREE.Group(); dp.position.set(PX[1], 0, PZ); S.add(dp);
  add(dp, new THREE.CylinderGeometry(.16, .06, 1.8, 20), mat(0xcfe8ff, .05, .1, { transparent: true, opacity: .35 }), [0, 5.0, 0]); add(dp, new THREE.CylinderGeometry(.02, .06, .4, 14), mat(0xcfe8ff, .05, .1, { transparent: true, opacity: .5 }), [0, 4.0, 0]);
  add(dp, new THREE.SphereGeometry(.42, 24, 18), mat(0x222a33, .5), [0, 6.2, 0], [0, 0, 0], [1, 1.2, 1]); add(dp, new THREE.CylinderGeometry(.2, .2, .3, 20), mat(0x222a33, .5), [0, 5.9, 0]);
  const dropM = mat(0x58b8ff, .05, 0, { transparent: true, opacity: .85, emissive: 0x1a6ad0, emissiveIntensity: .5 }); const drop = add(S, new THREE.SphereGeometry(.1, 14, 12), dropM); drop.castShadow = false;
  const ring = add(S, new THREE.RingGeometry(.9, 1, 40), new THREE.MeshBasicMaterial({ color: 0xbfe6ff, transparent: true, opacity: 0, side: THREE.DoubleSide }), [PX[1], 1.26, PZ], [-Math.PI / 2, 0, 0]); ring.castShadow = false;
  const DROPS = [1.0, 2.4, 3.8, 5.2, 6.6, 8.0], FALL = .78, NZ = 3.8;
  const burst = sparks(60, 0xffe08a, .4);
  const sprout = t => { let g = .0; DROPS.forEach(d => { g += .1 * sm(d + FALL - .05, d + FALL + .6, t) }); return g };
  const cam = rig([[-2, [-.3, 2.3, 1.4], [-1.7, 2.9, -4.2], 56], [0, [-.3, 2.3, 1.4], [-1.7, 2.9, -4.2], 56], [1.6, [-.9, 3.0, 2.4], [-1.7, 2.4, -4.2], 56], [3.2, [1.3, 2.1, .6], [.2, 1.5, -3.4], 54], [4.6, [2.9, 2.6, .3], [1.7, 3.0, -4.2], 52], [6.2, [1.6, 3.6, 2.4], [1.7, 3.4, -4.2], 54], [7.4, [0, 3.2, 6.4], [0, 2.4, -4], 64], [8.9, [.3, 3.2, 5.0], [.9, 3.6, -4], 60], [10.2, [.5, 3.4, 4.2], [1.2, 4.2, -4], 60], [12, [.5, 3.4, 4.2], [1.2, 4.2, -4], 60]]);
  return (u) => {
    const t = CURT; whiteout(t);
    // can tilt + stream
    const tilt = sm(.0, .5, t) * .0; can.rotation.z = .2 * Math.sin(t * 1.3) * 0 + (t < .5 ? .5 * (1 - t / .5) : 0); can.position.y = 3.75 + .06 * Math.sin(t * 2.2);
    const potTop = 1.3 + Math.min(.25, sm(2.0, 6.0, t) * .25), SPy = SPOUT.y;
    const sh = SPy - potTop; stream.scale.set(1, sh, 1); stream.position.set(SPOUT.x + 0.0, potTop + sh / 2, PZ); stream.visible = t > .05 && t < 9.1; stream.scale.x = stream.scale.z = 1 + .12 * Math.sin(t * 30);
    const lvl = 1.25 + sm(.3, 5.0, t) * .22; waterIn.scale.y = lvl - 1.0; waterIn.position.y = 1.0 + (lvl - 1.0) / 2;
    const fr = 1.0 + sm(1.6, 9.0, t) * 4.6; flood.scale.set(fr, .08 + sm(2, 9, t) * .22, fr); flood.visible = t > 1.4; flood.position.y = .04 + flood.scale.y / 2;
    spl.forEach((m, i) => { const per = .9, ph = ((t * 1.3 + i * per / spl.length * 1.3) % per) / per, a = i * 2.39996; const r = .35 + (i % 7) * .09; const vy = 2.8 + (i % 5) * .6; const tt = ph * .75;
      m.position.set(PX[0] + Math.cos(a) * r * (tt * 2.2 + .15), potTop + vy * tt - 9.8 * .5 * tt * tt, PZ + Math.sin(a) * r * (tt * 2.2 + .15)); m.visible = t > .85 && t < 9.1 && m.position.y > potTop - .05 });
    // left plant wilts
    const w = sm(1.5, 6.8, t); const lg = .75 * (1 - .15 * w);
    L.root.scale.set(1, lg, 1); L.segs.forEach((s, i) => { s.rotation.z = (i > 1 ? (.1 + .035 * i) * w : 0) + .03 * Math.sin(t * 1.4 + i) * (1 - w); s.rotation.x = 0 });
    L.leaves.forEach(l => { const s = l.userData.side; l.rotation.z = s * (.5 + w * 1.0) * -1 * -1 * (s > 0 ? -1 : 1) * -1; l.rotation.z = s * (.45 + w * 1.05) * -1; l.userData.base.color.copy(mix(0x3fae44, 0x6a4a1c, w * 1.15)) }); L.stemM.color.copy(mix(0x4f9a3a, 0x6b5a28, w));
    // right plant grows
    const gR = .45 + sprout(t); Rt.root.scale.set(1.15, gR * 1.35, 1.15); Rt.segs.forEach((s, i) => { s.rotation.z = .035 * Math.sin(t * 1.1 + i * .7) * (i + 1) * .5; });
    Rt.leaves.forEach(l => { l.rotation.z = l.userData.side * -(.35 + .12 * Math.sin(t * 1.5 + l.userData.i)) });
    const bl = sm(8.55, 9.2, t); fl.scale.setScalar(bl * 2.6); fl.rotation.y = t * .6; fl.position.y = .1; petM.emissiveIntensity = .35 + bl * 1.4;
    // dropper drop
    let dv = false, ringO = 0, ringS = 1; DROPS.forEach(d => { const e = t - d;
      if (e > -.7 && e < 0) { dv = true; const k = (e + .7) / .7; drop.scale.setScalar(.15 + k * 1.0); drop.position.set(PX[1], NZ - .05 - k * .0, PZ) }
      else if (e >= 0 && e < FALL) { dv = true; drop.scale.set(.9, 1.3, .9); drop.position.set(PX[1], NZ - .1 - .5 * 9.8 * e * e * 1.0 * (3.0 / (.5 * 9.8 * FALL * FALL)), PZ) }
      else if (e >= FALL && e < FALL + .7) { const k = (e - FALL) / .7; ringO = Math.max(ringO, (1 - k) * .9); ringS = Math.max(ringS, .12 + k * 1.1) } });
    drop.visible = dv; ring.material.opacity = ringO; ring.scale.setScalar(ringS);
    // burst sparks at payoff
    burst.forEach((s, i) => { const e = t - 8.8; s.visible = e > 0 && e < 1.2; if (!s.visible) return; const a = i * 2.4, el = .3 + (i % 5) * .35, sp = 1.8 + (i % 7) * .5; s.position.set(PX[1] + Math.cos(a) * sp * e, 6.2 * (Math.min(gR, 1.0) * .52) + el * e * 2 - 2 * e * e, PZ + Math.sin(a) * sp * e); s.material.opacity = Math.max(0, 1 - e / 1.2); s.scale.setScalar(.4 + (i % 4) * .15) });
    // man: watches, disbelief; brace at the bloom
    man.userData.update(t, t < 8.8 ? 'shake' : 'brace', {}); man.rotation.y = .5 * Math.sin(t * .8) + (t > 8.8 ? 0 : 0);
    cam(t);
  };
};
})();
