// v12 hook stunt (generated: shared prelude + body)
(() => {
const V3 = THREE.Vector3;
const MT = (c, r = .5, m = .05, e = 0, ec = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, emissive: ec || 0, emissiveIntensity: e });
function room(o = {}) {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -11; sc.right = 11; sc.top = 11; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2); S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 260, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
  return { key, rim };
}
function txt(text, w = 512, h = 256, o = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  if (o.bg) { g.fillStyle = o.bg; g.fillRect(0, 0, w, h) }
  g.font = `${o.weight || 900} ${o.size || 160}px ${o.font || 'Arial'}, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = o.color || '#fff';
  if (o.stroke) { g.lineWidth = o.sw || 8; g.strokeStyle = o.stroke; g.strokeText(text, w / 2, h / 2 + (o.dy || 0)) }
  g.fillText(text, w / 2, h / 2 + (o.dy || 0)); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
// keyframed camera: rows [t, px,py,pz, lx,ly,lz, fov], smooth Catmull-Rom (no stops at keys)
function camRig(K) {
  const n = K.length, col = i => K.map(r => r[i]);
  const ch = c => c.map((v, i) => { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); return (c[b] - c[a]) / ((K[b][0] - K[a][0]) || 1) });
  const cols = [], tans = []; for (let i = 1; i < 8; i++) { cols.push(col(i)); tans.push(ch(col(i))) }
  return t => {
    let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++; const t0 = K[i][0], t1 = K[i + 1][0], h = t1 - t0, s = cl((t - t0) / h), s2 = s * s, s3 = s2 * s;
    const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
    const v = cols.map((c, j) => h00 * c[i] + h10 * h * tans[j][i] + h01 * c[i + 1] + h11 * h * tans[j][i + 1]);
    CAM.position.set(v[0], v[1], v[2]); CAM.lookAt(v[3], v[4], v[5]); CAM.fov = v[6]; CAM.updateProjectionMatrix();
  };
}
function shake(a, f = 120) { CAM.position.x += a * Math.sin(CURT * f); CAM.position.y += a * .8 * Math.sin(CURT * f * 1.3 + 1); CAM.updateProjectionMatrix() }
// debris pool: n pieces; at(e, origin, speed) places them ballistically from t=e after burst (floor bounce)
function debris(n, geo, cols, size = 1) {
  const g = new THREE.Group(); S.add(g); const ms = [], ph = [];
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(geo, MT(cols[i % cols.length], .4, .1, .25, cols[i % cols.length])); m.castShadow = true; m.scale.setScalar(size * (.5 + rnd())); g.add(m); ms.push(m); ph.push([rnd() * 6.28, .4 + rnd(), rnd() * 6.28, rnd()]) }
  return { g, at(e, o, spd = 6, up = 6, gy = 9.8, floor = .1) {
    ms.forEach((m, i) => { m.visible = e > 0; if (e <= 0) return; const p = ph[i], a = p[0], s = spd * p[1];
      let y = o.y + up * p[3] * e - .5 * gy * e * e; let vy = up * p[3] - gy * e; if (y < floor) { const tb = (up * p[3] + Math.sqrt(Math.max(0, up * p[3] * up * p[3] + 2 * gy * (o.y - floor)))) / gy; const e2 = e - tb; const v0 = (up * p[3] - gy * tb) * -.4; y = floor + Math.max(0, v0 * e2 - .5 * gy * e2 * e2) }
      m.position.set(o.x + Math.cos(a) * s * e * .8, y, o.z + Math.sin(a) * s * e * .8); m.rotation.set(e * 5 * p[1] + p[2], e * 3 * p[0], p[2]) }) } };
}
function bangFx(o, color = 0xffc070) { // sprite fireball: show(e,pos,scale)
  const sp = []; for (let i = 0; i < 10; i++) { const s = glow(i < 5 ? color : 0xffffff, 1, 0); S.add(s); sp.push(s) }
  const L = new THREE.PointLight(color, 0, 30); S.add(L);
  return (e, p, sc = 1) => { L.position.copy(p); L.intensity = e > 0 ? 120 * Math.exp(-e * 4) * sc : 0; sp.forEach((s, i) => { s.visible = e > 0; if (e <= 0) return; const k = i % 5, r = (.6 + e * 7) * (.6 + k * .18) * sc; const a = k * 1.9 + i;
    s.position.set(p.x + Math.cos(a) * r * .25, p.y + Math.sin(a * 1.7) * r * .2, p.z + Math.sin(a) * r * .25); s.scale.setScalar(r * 2); s.material.opacity = Math.max(0, .9 - e * 1.8) }) };
}
// simple gait on a humanMan after userData.update(): ph = phase rad, amp 0..1
function gait(f, ph, amp = 1, arms = true) {
  const J = f.userData.J, s = Math.sin(ph), c = Math.cos(ph);
  J.rHp.rotation.x = -.55 * s * amp; J.lHp.rotation.x = .55 * s * amp; J.rKn.rotation.x = .08 + Math.max(0, .9 * Math.sin(ph + 1.2)) * amp; J.lKn.rotation.x = .08 + Math.max(0, .9 * Math.sin(ph + 1.2 + Math.PI)) * amp;
  J.rAn.rotation.x = -.05; J.lAn.rotation.x = -.05;
  if (arms) { J.rSh.rotation.x = .08 + .55 * s * amp; J.lSh.rotation.x = .08 - .55 * s * amp; J.rEl.rotation.x = -.5 - .3 * amp; J.lEl.rotation.x = -.5 - .3 * amp }
  J.hips.position.y = .98 - .03 * amp + Math.abs(c) * .035 * amp; J.spine.rotation.x = .08 * amp; J.hips.rotation.y = .1 * s * amp; J.spine.rotation.y = -.12 * s * amp;
}
function humanize(f) { f.traverse(o => { if (o.isMesh) { o.material.envMapIntensity = .35; if (o.material.roughness < .5) o.material.roughness = .6 } }) }

// THE PLANES WITH HOLES: a giant bullet-riddled bomber limps in and belly-slides to a stop; a man slams an armor plate on the holed wing; the untouched engine bursts into flame.
T.v12 = (P) => {
  room(); S.userData.blurN = t => ((t > 1.2 && t < 2.8) || (t > 8.4 && t < 9.4)) ? 4 : 1;
  const V = THREE.Vector3;
  const plane = new THREE.Group(); S.add(plane); const OLIVE = MT(0x6d7d4b, .5, .25), DARK = MT(0x2c3322, .6, .2), METAL = MT(0xaab0ba, .3, .8);
  const add = (m, p = plane) => { m.castShadow = true; m.receiveShadow = true; p.add(m); return m };
  const fus = add(new THREE.Mesh(new THREE.CapsuleGeometry(.62, 5.2, 12, 28), OLIVE)); fus.rotation.x = Math.PI / 2; fus.scale.set(1, 1, 1.0);   // nose +z
  const belly = add(new THREE.Mesh(new THREE.CapsuleGeometry(.63, 5.0, 10, 24), MT(0xa7b0a0, .6, .2))); belly.rotation.x = Math.PI / 2; belly.scale.set(1, 1, .8); belly.position.y = -.17; belly.visible = false;
  const canopy = add(new THREE.Mesh(new THREE.SphereGeometry(.5, 24, 16, 0, 6.283, 0, 1.4), new THREE.MeshStandardMaterial({ color: 0x9fd0ee, roughness: .05, metalness: .6 }))); canopy.position.set(0, .45, 1.15); canopy.scale.set(.95, .8, 1.7);
  const wingShape = (span, c0, c1, sweep) => { const s = new THREE.Shape(); s.moveTo(0, c0 / 2); s.lineTo(span, c1 / 2 - sweep); s.lineTo(span, -c1 / 2 - sweep); s.lineTo(0, -c0 / 2); s.closePath(); return s };
  const mkWing = (shape, th, mat) => { const g = new THREE.ExtrudeGeometry(shape, { depth: th, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 2 }); g.rotateX(Math.PI / 2); return add(new THREE.Mesh(g, mat)) };
  const WY = -.08; const wl = mkWing(wingShape(4.7, 2.0, 1.1, .5), .22, OLIVE); wl.position.set(0, WY + .1, -.2); const wr = mkWing(wingShape(4.7, 2.0, 1.1, .5), .22, OLIVE); wr.scale.x = -1; wr.position.set(0, WY + .1, -.2);
  const ts = mkWing(wingShape(1.9, 1.0, .5, .25), .1, OLIVE); ts.position.set(0, .12, -2.5); const ts2 = mkWing(wingShape(1.9, 1.0, .5, .25), .1, OLIVE); ts2.scale.x = -1; ts2.position.set(0, .12, -2.5);
  const fin = add(new THREE.Mesh(new THREE.BoxGeometry(.1, 1.2, .9), OLIVE)); fin.position.set(0, .85, -2.75); fin.rotation.x = -.25;
  // roundels
  const star = (x, y, z, ry) => { const m = new THREE.Mesh(new THREE.CircleGeometry(.3, 24), new THREE.MeshStandardMaterial({ color: 0xf0f0f0, roughness: .6 })); m.position.set(x, y, z); m.rotation.y = ry; plane.add(m); const r = new THREE.Mesh(new THREE.CircleGeometry(.17, 24), new THREE.MeshStandardMaterial({ color: 0x24407a, roughness: .6 })); r.position.set(x * 1.002, y, z + .004); r.rotation.y = ry; plane.add(r) };
  star(.605, .15, -1.0, Math.PI / 2); star(-.605, .15, -1.0, -Math.PI / 2);
  // engines
  const props = [], ENG = [];
  for (const sx of [-1, 1]) { const nac = add(new THREE.Mesh(new THREE.CylinderGeometry(.42, .38, 1.9, 24), DARK)); nac.rotation.x = Math.PI / 2; nac.position.set(sx * 2.1, WY + .12, .55);
    const cowl = add(new THREE.Mesh(new THREE.TorusGeometry(.4, .09, 12, 28), METAL)); cowl.position.set(sx * 2.1, WY + .12, 1.5);
    const spin = new THREE.Group(); spin.position.set(sx * 2.1, WY + .12, 1.62); plane.add(spin); props.push(spin); for (let i = 0; i < 3; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(.18, 1.7, .04), DARK); b.rotation.z = i * 2.094; b.castShadow = true; spin.add(b) } const hub = new THREE.Mesh(new THREE.SphereGeometry(.16, 14, 12), METAL); spin.add(hub); ENG.push(sx) }
  // bullet holes (denser at wing tips and tail; none on the engines)
  const holeRng = (() => { let s = 77; return () => (s = (s * 16807) % 2147483647) / 2147483647 })(); const holes = [];
  const rimM = new THREE.MeshBasicMaterial({ color: 0xffb060, toneMapped: false }); const blackM = new THREE.MeshBasicMaterial({ color: 0x050506 });
  const mkHole = (x, y, z, nx, ny, nz, r) => { const g = new THREE.Group(); const rim = new THREE.Mesh(new THREE.CircleGeometry(r * 1.35, 14), rimM); const b = new THREE.Mesh(new THREE.CircleGeometry(r, 14), blackM); b.position.z = .004; g.add(rim, b); g.position.set(x, y, z); g.lookAt(x + nx, y + ny, z + nz); g.userData.rim = rim; plane.add(g); holes.push(g) };
  for (let i = 0; i < 46; i++) { const side = holeRng() > .5 ? 1 : -1, k = holeRng(); const r = .06 + holeRng() * .13;
    if (k < .55) { const x = side * (1.3 + holeRng() * 3.2); if (Math.abs(Math.abs(x) - 2.1) < .65) continue; const ch = lerp(1.9, 1.0, Math.abs(x) / 4.7), sw = .5 * Math.abs(x) / 4.7; const z = -.2 - sw + (holeRng() - .5) * ch * .8; mkHole(x, WY + .1 + .17, z, 0, 1, 0, r) }
    else if (k < .8) { const z = -2.4 + holeRng() * 3.4; const ang = holeRng() * 1.6 - .2; const sx2 = side; mkHole(sx2 * .625 * Math.cos(ang), .62 * Math.sin(ang) + .02, z, sx2 * Math.cos(ang), Math.sin(ang), 0, r * .9) }
    else { const x = side * (.4 + holeRng() * 1.2), z = -2.5 + (holeRng() - .5) * .5; mkHole(x, .12 + .1, z, 0, 1, 0, r * .8) } }
  const WINGTOP = .94;   // world y of the wing upper surface when the plane sits on the floor (group y = .62)
  // smoke + sparks + dust
  const smoke = []; for (let i = 0; i < 26; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: 0x4a4a4e, transparent: true, depthWrite: false, opacity: 0 })); S.add(s); smoke.push(s) }
  const sparks = []; for (let i = 0; i < 24; i++) { const s = glow(0xffc060, .5, 0); S.add(s); sparks.push([s, holeRng() * 6.28, .5 + holeRng() * 3, holeRng()]) }
  // plane flight
  const TD = 2.4, STOP = 4.0, Z0 = -17, ZTD = -6.2, ZEND = -2.6;
  const planeAt = t => { let z, y, pitch = 0, roll = 0; if (t < TD) { const k = t / TD; z = lerp(Z0, ZTD, k); y = .62 + 2.6 * Math.pow(1 - k, 2.2); pitch = -.12 * (1 - k) + .08 * k; roll = .12 * Math.sin(t * 2.6) * (1 - k * .6) }
    else { const s = Math.min(t - TD, 1.6); z = ZTD + 4.5 * s - 1.4 * s * s * (1 + 0); const zend = ZTD + 4.5 * 1.6 - 1.4 * 2.56; z = Math.min(z, zend); y = .62 + .08 * Math.exp(-s * 4) * Math.abs(Math.sin(s * 11)) ; pitch = .08 * Math.exp(-s * 3) * Math.cos(s * 10); roll = .02 * Math.sin(s * 5) * Math.exp(-s) }
    return { z, y, pitch, roll } };
  const FINALZ = planeAt(9).z;
  // man with armor plate
  const man = humanMan({ skin: 0xc8966f, hair: 0x30251c, cloth: 0x7a5232, pants: 0x4b4d3c, shoe: 0x3a2e24 }); humanize(man); S.add(man); const MJ = man.userData.J;
  const armor = new THREE.Group(); { const pm = new THREE.Mesh(new THREE.BoxGeometry(2.0, .14, 1.5), new THREE.MeshStandardMaterial({ color: 0x9aa3b2, roughness: .3, metalness: .85 })); pm.castShadow = true; armor.add(pm);
    const tt = new THREE.Mesh(new THREE.PlaneGeometry(1.9, .7), new THREE.MeshBasicMaterial({ map: txt('ARMOR', 512, 200, { size: 150, color: '#d8352f', bg: 'rgba(0,0,0,0)', stroke: '#fff', sw: 6 }), transparent: true })); tt.rotation.x = -Math.PI / 2; tt.position.y = .08; armor.add(tt);
    for (const [bx, bz] of [[-.85, -.6], [.85, -.6], [-.85, .6], [.85, .6]]) { const bt = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, .05, 8), METAL); bt.position.set(bx, .09, bz); armor.add(bt) } }
  S.add(armor);
  const bang = bangFx(0, 0xff8a30); const fire = []; for (let i = 0; i < 10; i++) { const s = glow(i % 2 ? 0xff7a1a : 0xffd060, 1, 0); S.add(s); fire.push(s) }
  const debrisE = debris(26, new THREE.BoxGeometry(.2, .05, .14), [0x9aa3b2, 0x2c3322, 0xff8a30], 1.3);
  const cam = camRig([[0, 9.5, 1.5, -10.5, 0, 2.5, -14, 50], [1.8, 9.0, 1.8, -6.5, 0, 1.0, -5, 52], [3.4, 8.4, 2.0, -1.5, 0, 1.0, -3.5, 50], [4.4, 2.8, 1.9, 5.2, 0, 1.2, -2.6, 50], [5.8, -.2, 2.2, 3.4, -2.4, 1.2, -1.8, 48], [7.2, -1.0, 2.7, .8, -3.7, 1.1, -2.6, 42], [8.0, 1.5, 2.0, 1.8, 1.4, 1.2, -2.6, 42], [8.78, 4.1, 1.5, 1.2, 2.1, 1.0, -2.2, 36], [9.4, 5.6, 2.5, 3.4, 2.1, 1.2, -2.2, 46], [10.12, 7.0, 3.3, 6.0, 2.1, 1.2, -2.2, 56]]);
  const tmp = new V();
  return u => {
    const t = CURT, e = t - 8.78, pa = planeAt(t); plane.position.set(0, pa.y, pa.z); plane.rotation.set(pa.pitch, 0, pa.roll);
    props.forEach((p, i) => { const slow = t < TD ? 1 : Math.max(0, 1 - (t - TD) / 1.5); const stopL = i === 1 && e > 0 ? 0 : 1; p.rotation.z = (t * 40 * slow + 3) * (i ? 1 : -1) * stopL + (e > 0 && i === 1 ? e * 3 : 0) });
    // holes pulse
    holes.forEach((h, i) => { const k = .55 + .45 * Math.sin(t * 5 + i); h.userData.rim.material = rimM; });
    // smoke from left engine
    smoke.forEach((s, i) => { const tt = t - i * .11; if (tt < .2 || t > 6.6) { s.visible = false; return } s.visible = true; const q = planeAt(Math.min(tt, 5)); const age = t - tt; s.position.set(-2.1 + .2 * Math.sin(i), q.y + .35 + age * .45, q.z + .3 - age * .1); s.scale.setScalar(.5 + age * .8); s.material.opacity = Math.max(0, .5 - age * .17) });
    // belly sparks during the slide
    sparks.forEach(([s, ph, sp, o], i) => { const tt = t - TD - o * .05; const on = t > TD && t < STOP + .1; s.visible = on; if (!on) return; const ph2 = (t * sp + o) % 1; s.position.set((o - .5) * 1.6, .1 + ph2 * .7 * Math.abs(Math.sin(ph)), pa.z - 1 + (o - .5) * 4 + ph2 * -1.2); s.material.opacity = (1 - ph2) * .9; s.scale.setScalar(.25 + .35 * (1 - ph2)) });
    // man: walks in 4.3 -> 6.4, lifts + slams plate 6.7 -> 7.35, steps back after
    const MX = -3.7, MZ = FINALZ + 1.55; const wk = seg(t, 4.2, 6.3), mx = lerp(-6.5, MX, io(wk)), mz = lerp(MZ + 2.5, MZ, io(wk));
    man.position.set(mx, 0, mz); man.rotation.y = lerp(Math.PI * .75, Math.PI, io(wk)); const slam = seg(t, 6.7, 7.35), lift = io(seg(t, 6.2, 6.8));
    man.userData.update(t, 'stand', {}); const J = man.userData.J; if (t < 6.4 && t > 4.2) gait(man, t * 5.2, .65 * Math.sin(Math.PI * Math.min(1, wk)) ** .4, false);
    const armUp = lift * (1 - ease(slam)) ; J.rSh.rotation.set(-1.15 - 1.1 * armUp, 0, .25); J.lSh.rotation.set(-1.15 - 1.1 * armUp, 0, -.25); J.rEl.rotation.x = -.5; J.lEl.rotation.x = -.5; J.spine.rotation.x += -.15 * armUp + .1 * ease(slam) * (t < 7.5 ? 1 : 0);
    if (e > 0) { J.rSh.rotation.set(-.4, 0, .5); J.lSh.rotation.set(-.4, 0, -.5); J.head.rotation.x = -.1; man.position.z += .6 * (1 - Math.exp(-e * 3)) }
    // plate: carried at chest, raised overhead, slammed flat onto the left wing (world top y ~.96)
    const wingTopW = .62 + WY + .1 + .17 + .02; const held = new V(mx + .05, 1.15, mz - .8), over = new V(mx + .05, 2.5, mz - .7), hit = new V(-3.7, wingTopW + .08, FINALZ - .2 - .12);
    let ap = held.clone(); if (t < 6.8) { ap.lerp(over, lift) } else { ap = over.clone().lerp(hit, ease(slam)) } if (t < 4.2) { ap.set(-6.5, 1.15, mz - .8) }
    armor.position.copy(ap); armor.rotation.set(lerp(-.9, 0, Math.max(lift, ease(slam))) * (t < 6.8 ? 1 : 1), .0, 0); if (t < 6.8) armor.rotation.x = lerp(-1.2, -.3, lift); else armor.rotation.x = lerp(-.3, 0, ease(slam)); if (t > 7.0) { armor.position.y = hit.y + .02 * Math.exp(-(t - 7.35) * 12) * Math.abs(Math.sin((t - 7.35) * 40)) * (t > 7.35 ? 1 : 0) }
    // engine bursts into flame at 8.78
    const EP = new V(2.1, 1.0, FINALZ + 1.2); bang(e, EP, 1.0); fire.forEach((s, i) => { s.visible = e > 0; if (e <= 0) return; const r = .6 + e * 4.5 * (.6 + (i % 5) * .15); s.position.set(EP.x + Math.cos(i * 1.7) * r * .25, EP.y + e * 2.5 + Math.sin(i * 2.3) * r * .2, EP.z + Math.sin(i * 1.7) * r * .25); s.scale.setScalar(r * 1.6); s.material.opacity = Math.max(0, .9 - e * 1.2) });
    debrisE.at(e, { x: EP.x, y: EP.y, z: EP.z }, 6, 7);
    // camera with plane tracking early
    cam(t); const w = t < 3.7 ? 1 : 1 - io(seg(t, 3.7, 4.6)); if (w > 0) { CAM.getWorldDirection(tmp); const lk = CAM.position.clone().addScaledVector(tmp, 14); lk.lerp(new V(0, pa.y + .6, pa.z), w); CAM.lookAt(lk) }
    if (t > TD && t < TD + .4) shake(.08 * Math.exp(-(t - TD) * 6), 80); if (t > 7.35 && t < 7.8) shake(.09 * Math.exp(-(t - 7.35) * 7), 90); if (e > 0 && e < .6) shake(.14 * Math.exp(-e * 4), 90);
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (e > 0 && e < .1 ? .5 : 0);
  };
};

})();
