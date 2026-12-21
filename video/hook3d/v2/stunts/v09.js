// v09 hook stunt (generated: shared prelude + body)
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

// THE DOOR HE NEVER OPENED: giant red door in a grid room, light leaking round the edges, a ticking giant pocket watch above it.
T.v09 = (P) => {
  room(); S.userData.bloom.strength = .28; S.userData.blurN = t => (t > 8.5 && t < 9.3) ? 4 : 1;
  const f = humanMan({ skin: 0xe2b08a, hair: 0x3a2a1e, cloth: 0x35506f, pants: 0x2a2f3a, shoe: 0xd9d4c8 }); f.rotation.y = Math.PI; S.add(f); humanize(f);
  const DZ = -9.5, FW = 4.4, FH = 7;
  const frameM = MT(0xe9dfc6, .5, .05);
  const fr = new THREE.Group(); fr.position.set(0, 0, DZ); S.add(fr);
  const bx = (w, h, d, m, x, y, z, p = fr) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; p.add(o); return o };
  bx(.35, FH + .35, .6, frameM, -FW / 2 - .17, (FH + .35) / 2, 0); bx(.35, FH + .35, .6, frameM, FW / 2 + .17, (FH + .35) / 2, 0); bx(FW + .9, .4, .6, frameM, 0, FH + .2, 0);
  const lightM = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, .95, .8), toneMapped: false }); const lp = new THREE.Mesh(new THREE.PlaneGeometry(FW + .2, FH), lightM); lp.position.set(0, FH / 2, -.2); fr.add(lp);
  const hinge = new THREE.Group(); hinge.position.set(-FW / 2 + .03, 0, .05); fr.add(hinge);
  const doorM = MT(0xb8402c, .45, .05), panM = MT(0x93301f, .5, .05);
  bx(FW - .08, FH - .06, .22, doorM, (FW - .08) / 2, (FH - .06) / 2 + .02, 0, hinge);
  for (const [px, py, pw, ph] of [[.95, 1.9, 1.5, 2.2], [3.05, 1.9, 1.5, 2.2], [.95, 5.0, 1.5, 2.2], [3.05, 5.0, 1.5, 2.2]]) bx(pw, ph, .08, panM, px, py, .13, hinge);
  const knobG = new THREE.Group(); knobG.position.set(FW - .45, 1.35, .15); hinge.add(knobG);
  const brass = MT(0xc9953a, .35, .55); const kb = new THREE.Mesh(new THREE.SphereGeometry(.16, 24, 18), brass); kb.position.z = .3; kb.castShadow = true; knobG.add(kb);
  const ks = new THREE.Mesh(new THREE.CylinderGeometry(.04, .04, .3, 10), brass); ks.rotation.x = Math.PI / 2; ks.position.z = .15; knobG.add(ks);
  const plate = new THREE.Mesh(new THREE.BoxGeometry(.22, .6, .04), brass); plate.position.z = .0; plate.castShadow = true; knobG.add(plate);
  const wg = new THREE.Group(); wg.position.set(0, 10.2, DZ + 1.2); S.add(wg);
  const wc = document.createElement('canvas'); wc.width = wc.height = 512; { const g = wc.getContext('2d'); g.fillStyle = '#f3ecda'; g.beginPath(); g.arc(256, 256, 250, 0, 7); g.fill(); g.fillStyle = '#222'; g.font = '800 52px serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; for (let i = 1; i <= 12; i++) { const a = i / 12 * 6.283 - 1.5708; g.fillText(['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'][i - 1], 256 + Math.cos(a) * 200, 256 + Math.sin(a) * 200) } }
  const face = new THREE.Mesh(new THREE.CircleGeometry(1.35, 48), new THREE.MeshStandardMaterial({ map: new THREE.CanvasTexture(wc), roughness: .4 })); face.position.z = .16; wg.add(face);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(1.4, .15, 16, 64), brass); rim.castShadow = true; wg.add(rim); const back = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, .3, 48), brass); back.rotation.x = Math.PI / 2; wg.add(back);
  const crown = new THREE.Mesh(new THREE.CylinderGeometry(.18, .18, .3, 16), brass); crown.position.y = 1.65; wg.add(crown); const ring = new THREE.Mesh(new THREE.TorusGeometry(.28, .06, 10, 24), brass); ring.position.y = 1.95; wg.add(ring);
  const hand = (len, w, col) => { const g = new THREE.Group(); const b = new THREE.Mesh(new THREE.BoxGeometry(w, len, .05), MT(col, .4)); b.position.y = len / 2 - .1; g.add(b); g.position.z = .22; wg.add(g); return g };
  const hH = hand(.8, .09, 0x111111), mH = hand(1.15, .06, 0x111111), sH = hand(1.2, .02, 0xdd2222);
  for (let i = 0; i < 14; i++) { const l = new THREE.Mesh(new THREE.TorusGeometry(.14, .035, 8, 16), MT(0x8a93a8, .3, .9)); l.position.set(0, 2.3 + i * .38, 0); l.rotation.y = i % 2 ? 0 : Math.PI / 2; wg.add(l) }
  const gears = []; for (const [gx, gy, gr, dir] of [[-4.6, 5.2, 1.5, 1], [-3.3, 7.3, .9, -1], [4.7, 4.4, 1.9, -1], [3.0, 6.6, 1.0, 1]]) {
    const g = new THREE.Group(); const body = new THREE.Mesh(new THREE.CylinderGeometry(gr, gr, .35, 36), brass); body.rotation.x = Math.PI / 2; body.castShadow = true; g.add(body);
    const gm = MT(0x9a7432, .5, .3); body.material = gm; const nT = Math.round(gr * 9); for (let i = 0; i < nT; i++) { const a = i / nT * 6.283; const t = new THREE.Mesh(new THREE.BoxGeometry(.28, gr * .26, .35), gm); t.position.set(Math.cos(a) * (gr + .08), Math.sin(a) * (gr + .08), 0); t.rotation.z = a - 1.5708; g.add(t) }
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(gr * .25, gr * .25, .4, 20), MT(0x1c2c55, .6)); hole.rotation.x = Math.PI / 2; g.add(hole);
    g.position.set(gx, gy, DZ + .6); g.userData.dir = dir; g.userData.sp = 1 / gr; S.add(g); gears.push(g) }
  const sc = document.createElement('canvas'); sc.width = 128; sc.height = 256; { const g = sc.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, 'rgba(255,240,200,.0)'); gr.addColorStop(1, 'rgba(255,240,200,1)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 256) }
  const spillM = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: .3 });
  const spill = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 5), spillM); spill.rotation.x = -Math.PI / 2; spill.position.set(0, .03, DZ + 2.6); S.add(spill);
  const dl = new THREE.PointLight(0xffe2a8, 4, 18); dl.position.set(0, 3, DZ + 1.2); S.add(dl);
  const halo = glow(0xfff0c8, 9, 0); halo.position.set(0, 3.5, DZ + .5); S.add(halo);
  const gap = glow(0xffe8b8, 1.6, .2); gap.position.set(.4, 1.3, DZ + .4); S.add(gap);
  const bang = bangFx(0, 0xffe0a0); const deb = debris(30, new THREE.BoxGeometry(.18, .18, .03), [0xfff0c8, 0xffd27a, 0xffffff], 1.2);
  const cam = camRig([[0, 1.4, .7, .0, .2, 1.8, -9, 58], [1.7, -2.4, 1.0, -4.5, .6, 1.6, -7, 56], [3.5, -4.2, 1.3, -6.6, 1.0, 1.5, -8.4, 46], [4.8, -3, 1.6, -5.6, 1.2, 1.5, -8.4, 46], [6.4, 3.6, 1.4, -5.2, 1.6, 1.4, -8.6, 44], [8.0, 3.2, 1.4, -6.3, 1.7, 1.35, -8.8, 38], [8.75, 3.0, 1.5, -5.4, 1.2, 1.7, -9, 44], [9.4, 2.2, 1.9, -2.4, .4, 2.6, -9.5, 54], [10.12, 1.2, 2.2, 0.6, 0, 3, -9.5, 60]]);
  return u => {
    const t = CURT;
    const sec = t * 1.5 + (t > 4.8 && t < 6.6 ? (t - 4.8) * 12 : 0); sH.rotation.z = -sec * 6.283 / 6; mH.rotation.z = -sec * .12; hH.rotation.z = -sec * .01 + 1;
    wg.rotation.z = .04 * Math.sin(t * 1.3); gears.forEach(g => g.rotation.z = g.userData.dir * t * g.userData.sp * (t > 4.8 && t < 6.6 ? 3 : 1));
    const wk = seg(t, .55, 3.6), z = lerp(-3.9, -8.15, io(wk)), x = lerp(.1, 1.25, io(wk)); let mx = x, mz = z, mode = 'stand'; let reach = 0, retreat = 0;
    if (t > 4.7) { retreat = io(seg(t, 4.7, 5.5)) - io(seg(t, 6.5, 7.2)) }
    mz = z + .75 * retreat; const e = t - 8.75;
    reach = io(seg(t, 3.5, 4.4)) * (1 - io(seg(t, 4.6, 5.2))) + io(seg(t, 7.0, 7.5)) * (e < 0 ? 1 : 0);
    if (e > 0) { mz = z + 1.3 * (1 - Math.exp(-e * 5)); mx = x - .3 * (1 - Math.exp(-e * 4)) }
    f.position.set(mx, 0, mz); f.rotation.y = Math.PI + (t > 4.8 && t < 6.5 ? .25 * Math.sin(t * 3) : 0);
    mode = (t > 4.9 && t < 6.5) ? 'shake' : (e > 0 ? 'brace' : 'stand'); f.userData.update(t, mode, {});
    const J = f.userData.J; const amp = Math.sin(Math.PI * Math.min(1, wk)) ** .3;
    if (t < 3.6) gait(f, t * 7.2, t < .55 ? 0 : amp); else if (retreat > 0 && retreat < 1 && t < 6.5) gait(f, -t * 6, .6); else if (t > 6.5 && t < 7.3) gait(f, t * 6, .6 * Math.sin(Math.PI * seg(t, 6.5, 7.2)));
    if (reach > 0 && mode === 'stand') { J.rSh.rotation.set(-1.45 * reach, -.35 * reach, .1); J.rEl.rotation.x = -.15 - .1 * reach; J.rWr.rotation.x = -.2 * reach; J.spine.rotation.x += .18 * reach; J.head.rotation.x = -.05 }
    const turn = io(seg(t, 7.4, 8.5)); knobG.rotation.z = -turn * .9; const open = e > 0 ? .35 + 1.6 * ease(seg(e, 0, .6)) : .35 * io(seg(t, 8.3, 8.75)); hinge.rotation.y = open;
    const lv = e > 0 ? .55 : turn * .5; lightM.color.setRGB(1.0 + lv * 3, .95 + lv * 3, .8 + lv * 3);
    const flick = .5 + .5 * Math.sin(t * 17) * Math.sin(t * 5.3); dl.position.z = e > 0 ? DZ + 1.5 : DZ - 1; dl.intensity = 2 + 10 * lv + (t > 4.8 && t < 6.6 ? 6 * flick : 0) + (e > 0 ? 80 : 0);
    spillM.opacity = .28 + .3 * (t > 4.8 && t < 6.6 ? flick : 0) + .6 * lv + (e > 0 ? .5 : 0); gap.material.opacity = .2 + .3 * lv; halo.material.opacity = Math.max(0, lv * .22 + (e > 0 ? .25 : 0)); halo.scale.setScalar(9 + Math.max(0, e) * 6);
    bang(e, new V3(0, 2.4, DZ + 1.2), .6); deb.at(e, { x: 0, y: 1.5, z: DZ + 1 }, 5, 5);
    cam(t); if (e > 0 && e < .6) shake(.14 * Math.exp(-e * 4), 90);
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (e > 0 && e < .12 ? .3 : 0);
  };
};

})();
