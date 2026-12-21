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
T.v49 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.7 && t < 9.5) || (t > 1.6 && t < 2.6)) ? 4 : 1;
  const MXp = 0, MZp = -2.5, g = 9.8;
  const man = humanMan({ skin: 0x9a6a4a, hair: 0x1a120d, cloth: 0x7d8699, pants: 0x303a52, shoe: 0xeeeeee, stubble: true }); man.position.set(MXp, 0, MZp); man.rotation.y = -.15; S.add(man); const J = man.userData.J;
  // bottle
  const BP0 = new V3(3.5, 2.0, -5.2), BP = BP0.clone(); const bpAt = t => new V3(BP0.x, 2.0 - .93 * sm(.8, 1.9, t), BP0.z); const bottle = new THREE.Group(); bottle.position.copy(BP); S.add(bottle);
  const glass = mat(0xc87a1c, .1, .1, { transparent: true, opacity: .62, emissive: 0x4a2000, emissiveIntensity: .25 });
  add(bottle, new THREE.CylinderGeometry(1.05, 1.05, 3.0, 48), glass, [0, 0, 0]); add(bottle, new THREE.CylinderGeometry(.55, 1.05, .6, 48), glass, [0, 1.8, 0]); add(bottle, new THREE.CylinderGeometry(.55, .55, .5, 32), glass, [0, 2.35, 0]);
  add(bottle, new THREE.CylinderGeometry(.7, .7, .1, 32), mat(0xfafafa, .35), [0, 2.65, 0]); const cap = add(bottle, new THREE.CylinderGeometry(.62, .66, .1, 32), mat(0xffffff, .3), [0, 2.55, 0]);
  const lc = document.createElement('canvas'); lc.width = 1024; lc.height = 640; { const x = lc.getContext('2d'); x.fillStyle = '#f7f4ee'; x.fillRect(0, 0, 1024, 640); x.fillStyle = '#d8352f'; x.fillRect(0, 0, 1024, 90); x.fillRect(0, 550, 1024, 90); x.fillStyle = '#fff'; x.font = 'bold 56px Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('Rx  ·  DAILY RELIEF', 512, 46); x.fillStyle = '#1a1a22'; x.font = 'bold 190px Arial'; x.fillText('SUGAR', 512, 250); x.font = 'bold 150px Arial'; x.fillText('PILL', 512, 410); x.font = 'bold 42px Arial'; x.fillStyle = '#d8352f'; x.fillText('(PLACEBO · NO ACTIVE INGREDIENT)', 512, 595) }
  const lt = new THREE.CanvasTexture(lc); lt.colorSpace = THREE.SRGBColorSpace; lt.anisotropy = 4; const label = add(bottle, new THREE.CylinderGeometry(1.08, 1.08, 1.8, 48, 1, true, -Math.PI * .5 - .75, 1.5), new THREE.MeshStandardMaterial({ map: lt, roughness: .6, side: THREE.DoubleSide }), [0, -.1, 0]); label.rotation.y = 0; label.rotation.y = Math.PI;
  // pills
  const pillG = new THREE.CapsuleGeometry(.12, .3, 8, 16); const pillM = mat(0xe6e6ee, .45, 0);
  const pills = []; for (let i = 0; i < 16; i++) { const m = add(S, pillG, i === 15 ? mat(0xfff4c8, .3, 0, { emissive: 0xffcc66, emissiveIntensity: .5 }) : pillM); pills.push({ m, te: 1.5 + i * .17, id: i }) }
  const hero = pills[15]; hero.te = 4.1;
  const hash = (i, s) => { const x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x) };
  const ang = t => 1.75 * sm(.8, 1.9, t) + .04 * Math.sin(t * 3) * sm(.8, 1.9, t);
  const mouthAt = (t) => { const a = ang(t); const up = new V3(-Math.sin(a), Math.cos(a), 0); return { p: bpAt(t).addScaledVector(up, 2.7), d: up } };
  // man's pose (analytic in t)
  const pose = (t) => { const clutch = 1 - sm(4.2, 4.9, t), hand = sm(4.3, 5.2, t) * (1 - sm(5.9, 6.3, t)), toMouth = sm(5.9, 6.4, t) * (1 - sm(6.5, 7.0, t)), relax = sm(6.8, 8.2, t); const w = Math.sin(t * 17) * .03 * clutch;
    J.lSh.rotation.set(pk(-.9, -.1, relax) * 1 + w, 0, pk(-.05, .12, relax)); J.lEl.rotation.set(pk(-1.7, -.3, relax), 0, 0);
    let rx = pk(-.9, -.1, relax), re = pk(-1.7, -.3, relax); if (hand > 0) { rx = pk(rx, -1.2, hand); re = pk(re, -.8, hand) } if (toMouth > 0) { rx = pk(rx, -2.0, toMouth); re = pk(re, -2.3, toMouth) } if (t >= 6.5 && t < 7.0) { }
    J.rSh.rotation.set(rx + w, 0, pk(.0, .3, hand) * .6); J.rEl.rotation.set(re, 0, 0); J.rWr.rotation.set(pk(0, -.5, hand), 0, 0);
    const swallow = sm(6.2, 6.5, t) * (1 - sm(6.6, 7.0, t)); J.head.rotation.set(pk(.35, .0, relax) - .55 * swallow, Math.sin(t * 2.5) * .08 * (1 - relax) + (t > 5.5 ? 0 : 0), 0); J.neck.rotation.x = .1 * (1 - relax);
    J.spine.rotation.x = .5 * (1 - relax) * (clutch * .5 + .5) + .0; J.rKn.rotation.x = .06 + .3 * (1 - relax); J.lKn.rotation.x = .06 + .3 * (1 - relax); J.rHp.rotation.x = -.25 * (1 - relax); J.lHp.rotation.x = -.25 * (1 - relax); man.position.y = 0; };
  man.userData.update(5.6, 'stand', {}); pose(5.6); man.updateMatrixWorld(true); const HERO_END = new V3(); J.rWr.getWorldPosition(HERO_END); HERO_END.add(new V3(0, .02, .0));
  const heroPath = (t) => { const T0 = 4.1, T1 = 5.7; const m0 = mouthAt(T0).p; if (t < T0) return m0; const k = Math.min(t - T0, T1 - T0); const T = T1 - T0; const v = new V3(HERO_END.x - m0.x, HERO_END.y - m0.y + .5 * g * T * T, HERO_END.z - m0.z).multiplyScalar(1 / T); return m0.clone().addScaledVector(v, k).addScaledVector(new V3(0, -g, 0), .5 * k * k) };
  const simPill = (pl, t) => { const e0 = mouthAt(pl.te); const p = e0.p.clone(); const v = e0.d.clone().multiplyScalar(2.2 + hash(pl.id, 1) * 1.5); v.z += 1.2 + hash(pl.id, 2) * 2.4; v.x += (hash(pl.id, 3) - .5) * 1.4; let tt = pl.te, rz = hash(pl.id, 4) * 6, spin = 6 + hash(pl.id, 5) * 8, ground = false; const dt = 1 / 120;
    while (tt < t) { tt += dt; v.y -= g * dt; p.addScaledVector(v, dt); rz += spin * dt; if (p.y < .12) { p.y = .12; v.y = Math.abs(v.y) * .45; v.x *= .8; v.z *= .8; spin *= .6; if (v.y < .7) { v.y = 0; ground = true } } if (ground) { v.x *= .98; v.z *= .98; if (hash(pl.id, 9) > -1) spin *= .97 } } return [p, rz, ground] };
  // stomach glow
  const orb = glow(0xff2a10, 1.2, .9); S.add(orb); const orb2 = glow(0xff7a30, .7, 1); S.add(orb2); const pl = new THREE.PointLight(0xff3a1a, 6, 6); S.add(pl);
  const aura = glow(0xffd36a, 4, 0); S.add(aura); const ring = add(S, new THREE.RingGeometry(.9, 1, 60), new THREE.MeshBasicMaterial({ color: 0xffe9a0, transparent: true, opacity: 0, side: THREE.DoubleSide }), [0, .1, MZp], [-Math.PI / 2, 0, 0]); ring.castShadow = false;
  const sp = sparks(70, 0xffe39a, .35);
  const cam = rig([[-2, [-.2, 1.3, 1.4], [1.1, 2.0, -4.2], 60], [0, [-.2, 1.3, 1.4], [1.1, 2.0, -4.2], 60], [1.8, [4.6, 2.2, -1.2], [2.6, 1.8, -5], 58], [3.2, [-.8, 1.5, 1.3], [0, 1.3, -2.6], 50], [4.6, [-2.2, 2.0, -.6], [0, 1.5, -2.8], 52], [5.8, [.9, 1.7, -.4], [-.1, 1.6, -2.6], 44], [6.8, [1.0, 2.1, .8], [0, 1.7, -2.6], 46], [7.8, [-.5, 1.9, 1.9], [0, 1.6, -2.6], 50], [8.9, [0, 1.7, 2.7], [0, 1.6, -2.6], 56], [10.2, [0, 1.8, 1.9], [0, 1.6, -2.6], 58], [12, [0, 1.8, 1.9], [0, 1.6, -2.6], 58]]);
  return (u) => {
    const t = CURT; whiteout(t); const e = t - 8.85;
    bottle.rotation.z = ang(t); bottle.position.copy(bpAt(t)); man.userData.update(t, 'stand', {}); pose(t); man.updateMatrixWorld(true);
    pills.forEach(pl2 => { const m = pl2.m; if (pl2 === hero) { m.visible = t >= 4.1; if (t < 5.7) { m.position.copy(heroPath(t)); m.rotation.set(t * 5, 0, t * 7) } else if (t < 6.35) { J.rWr.getWorldPosition(m.position); m.position.y += .02; m.rotation.set(0, 0, Math.PI / 2) } else m.visible = false; return }
      m.visible = t >= pl2.te; if (!m.visible) return; const [p, rz, gr] = simPill(pl2, t); m.position.copy(p); m.rotation.set(gr ? 0 : rz * .7, gr ? rz : 0, gr ? Math.PI / 2 : rz) });
    // stomach glow
    const st = new V3(0, .0, .16); J.hips.localToWorld(st); st.y += .12; const calm = sm(6.4, 8.0, t); const pulse = 1 + .35 * Math.sin(t * (14 - 9 * calm)) * (1 - calm * .8);
    const col = mix(0xff2a10, 0x40e0a0, sm(6.3, 7.4, t)); const col2 = mix(col, 0xffd36a, sm(7.8, 8.8, t)); orb.material.color.copy(col2); orb.position.copy(st); orb2.position.copy(st);
    orb.scale.setScalar((.8 * (1 - .55 * calm) + .5 * Math.max(0, e) * 8) * pulse); orb.material.opacity = .65; orb2.scale.setScalar(.35 * pulse * (1 - .5 * calm)); orb2.material.color.copy(mix(0xffa040, 0xe8fff0, calm)); pl.position.copy(st).add(new V3(0, 0, .6)); pl.color.copy(col2); pl.intensity = 2.5 * pulse * (1 - .5 * calm) + (e > 0 ? 40 * Math.exp(-e * 3) : 0);
    aura.position.copy(st); aura.material.opacity = e > 0 && e < 1 ? 1 - e : 0; aura.visible = aura.material.opacity > 0; aura.scale.setScalar(3 + e * 14);
    ring.material.opacity = e > 0 && e < .8 ? (1 - e / .8) * .9 : 0; ring.scale.setScalar(.3 + Math.max(0, e) * 14);
    sp.forEach((s, i) => { s.visible = e > 0 && e < 1.4; if (!s.visible) return; const a = i * 2.4, v = 1.5 + (i % 8) * .6; s.position.set(st.x + Math.cos(a) * v * e, st.y + Math.sin(a * 1.9) * v * e * .9 + .5 * e, st.z + Math.sin(a) * v * e * .7); s.material.opacity = 1 - e / 1.4 });
    cam(t);
  };
};
})();
