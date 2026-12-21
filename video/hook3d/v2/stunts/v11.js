// v11 hook stunt (generated: shared prelude + body)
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

// THE HEIST IN PLAIN SIGHT: a guard sips giant coffee with his back to a spot-lit diamond; a gorilla knuckle-walks past in plain sight, snatches the diamond and beats its chest.
T.v11 = (P) => {
  room(); S.userData.blurN = t => (t > 8.3 && t < 9.4) ? 4 : 1;
  const guard = humanMan({ skin: 0xd8a27c, hair: 0x2a1c14, cloth: 0x1f3158, pants: 0x1a2133, shoe: 0x222226, stubble: true }); humanize(guard); guard.position.set(-.9, 0, -3.0); S.add(guard); const GJ = guard.userData.J;
  { const cap = new THREE.Group(); const cm = MT(0x16243f, .6); const dome = new THREE.Mesh(new THREE.SphereGeometry(.125, 24, 16, 0, 6.283, 0, 1.6), cm); dome.scale.set(1, .85, 1.05); cap.add(dome); const brim = new THREE.Mesh(new THREE.CylinderGeometry(.11, .125, .015, 24, 1, false, -1.0, 2.0), cm); brim.position.set(0, -.005, .12); brim.scale.set(1, 1, 1); cap.add(brim); const badge = new THREE.Mesh(new THREE.CircleGeometry(.025, 12), MT(0xe6c04a, .3, .8)); badge.position.set(0, .05, .13); cap.add(badge); cap.position.set(0, .2, 0); cap.rotation.x = -.05; GJ.head.add(cap);
    const bb = new THREE.Mesh(new THREE.BoxGeometry(.05, .035, .01), MT(0xe6c04a, .3, .8)); bb.position.set(.07, .17, .08); GJ.chest.add(bb); }
  // giant coffee cup in his right hand
  const cup = new THREE.Group(); { const cb = new THREE.Mesh(new THREE.CylinderGeometry(.2, .15, .42, 24), MT(0xf2efe6, .5)); cb.castShadow = true; cup.add(cb); const sl = new THREE.Mesh(new THREE.CylinderGeometry(.205, .19, .14, 24), MT(0x8a5a32, .6)); sl.position.y = .02; cup.add(sl); const lid = new THREE.Mesh(new THREE.CylinderGeometry(.215, .205, .04, 24), MT(0x2a2a2e, .5)); lid.position.y = .23; cup.add(lid); cup.position.set(0, -.1, .08); GJ.rWr.add(cup) }
  const steam = []; for (let i = 0; i < 6; i++) { const s = glow(0xffffff, .4, .0); S.add(s); steam.push(s) }
  // pedestal + diamond
  const PX = 2.0, PZ = -6.0; const ped = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.1, 1.5), MT(0x7f8aa3, .35)); ped.position.set(PX, .55, PZ); ped.castShadow = ped.receiveShadow = true; S.add(ped);
  const cap2 = new THREE.Mesh(new THREE.BoxGeometry(1.75, .12, 1.75), MT(0x5f6a85, .3, .3)); cap2.position.set(PX, 1.16, PZ); cap2.castShadow = true; S.add(cap2);
  const dg = new THREE.LatheGeometry([[0, -.8], [.42, -.1], [.5, 0], [.46, .07], [.3, .26], [0, .26]].map(p => new THREE.Vector2(p[0], p[1])), 8); dg.computeVertexNormals();
  const dm = new THREE.MeshStandardMaterial({ color: 0xa8ecff, roughness: .04, metalness: .15, emissive: 0x35b0e0, emissiveIntensity: .3, flatShading: true }); const dia = new THREE.Mesh(dg, dm); dia.scale.setScalar(1.3); dia.castShadow = true; S.add(dia);
  const dglow = glow(0x9fe6ff, 3.2, .5); S.add(dglow); const spark = glow(0xffffff, 1.2, .9); S.add(spark);
  const spot = new THREE.SpotLight(0xfff0d8, 35, 20, .45, .5, 1.2); spot.position.set(PX - .5, 10, PZ + 2); spot.target.position.set(PX, 1.8, PZ); spot.castShadow = true; S.add(spot, spot.target);
  const cone = new THREE.Mesh(new THREE.CylinderGeometry(.9, 2.3, 8, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0xfff0d0, transparent: true, opacity: .025, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); cone.position.set(PX - .2, 6.1, PZ + .9); cone.rotation.set(.3, 0, .05); S.add(cone);
  // gorilla
  const fur = document.createElement('canvas'); fur.width = fur.height = 256; { const g = fur.getContext('2d'); g.fillStyle = '#26211f'; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 9000; i++) { g.fillStyle = Math.random() > .5 ? 'rgba(90,80,72,.18)' : 'rgba(0,0,0,.3)'; g.fillRect(Math.random() * 256, Math.random() * 256, 1, 4 + Math.random() * 6) } }
  const ft = new THREE.CanvasTexture(fur); ft.wrapS = ft.wrapT = THREE.RepeatWrapping; ft.colorSpace = THREE.SRGBColorSpace; const furM = new THREE.MeshStandardMaterial({ color: 0x9a9a9a, map: ft, bumpMap: ft, bumpScale: 1.2, roughness: .95, metalness: 0 }); const skinM = MT(0x3a312c, .7, 0); const grey = MT(0x5d544c, .85, 0);
  const gor = new THREE.Group(); S.add(gor); const body = new THREE.Group(); body.position.y = .72; gor.add(body);
  const sp = (r, mat, p, sc = [1, 1, 1], par = body) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 20), mat); m.position.set(...p); m.scale.set(...sc); m.castShadow = true; par.add(m); return m };
  sp(.5, furM, [0, .35, 0], [1.05, 1.15, .85]); sp(.42, grey, [0, .22, .17], [1.0, 1.0, .6]); sp(.5, furM, [0, .74, -.02], [1.35, .85, .95]);  // belly, chest, shoulder hump
  const neck = new THREE.Group(); neck.position.set(0, .98, .1); neck.scale.setScalar(1.25); body.add(neck);
  sp(.25, furM, [0, .12, .1], [1.0, 1.0, 1.1], neck); sp(.14, furM, [0, .3, .02], [1.0, 1.1, 1.3], neck);      // head + crest
  sp(.16, skinM, [0, .06, .28], [1.15, .9, .9], neck); sp(.045, MT(0x111111, .5), [-.045, .07, .4], [1, .6, .6], neck); sp(.045, MT(0x111111, .5), [.045, .07, .4], [1, .6, .6], neck);
  const brow = new THREE.Mesh(new THREE.BoxGeometry(.34, .05, .1), furM); brow.position.set(0, .2, .26); brow.castShadow = true; neck.add(brow);
  for (const sx of [-1, 1]) { sp(.032, MT(0xd9d2c4, .3), [sx * .075, .185, .28], [1, 1, .6], neck); sp(.016, MT(0x050505, .2), [sx * .075, .185, .305], [1, 1, .6], neck) }
  const jaw = sp(.12, skinM, [0, -.04, .22], [1.1, .8, .9], neck);
  const arms = {}; for (const sx of [-1, 1]) {
    const sh = new THREE.Group(); sh.position.set(sx * .62, .78, 0); body.add(sh); sp(.2, furM, [0, 0, 0], [1, 1, 1], sh);
    const ua = new THREE.Mesh(new THREE.CapsuleGeometry(.17, .5, 8, 16), furM); ua.position.y = -.33; ua.castShadow = true; sh.add(ua);
    const el = new THREE.Group(); el.position.y = -.66; sh.add(el); sp(.16, furM, [0, 0, 0], [1, 1, 1], el);
    const fa = new THREE.Mesh(new THREE.CapsuleGeometry(.15, .45, 8, 16), furM); fa.position.y = -.3; fa.castShadow = true; el.add(fa);
    const hd = new THREE.Group(); hd.position.y = -.62; el.add(hd); sp(.16, skinM, [0, -.04, .02], [1.05, 1.0, .9], hd);
    arms[sx] = { sh, el, hd } }
  const legs = {}; for (const sx of [-1, 1]) {
    const hp = new THREE.Group(); hp.position.set(sx * .27, -.05, -.02); body.add(hp); const th = new THREE.Mesh(new THREE.CapsuleGeometry(.2, .3, 8, 16), furM); th.position.y = -.25; th.castShadow = true; hp.add(th);
    const kn = new THREE.Group(); kn.position.y = -.48; hp.add(kn); const sn = new THREE.Mesh(new THREE.CapsuleGeometry(.15, .15, 8, 16), furM); sn.position.y = -.12; sn.castShadow = true; kn.add(sn);
    const ft2 = new THREE.Mesh(new THREE.BoxGeometry(.24, .1, .42), skinM); ft2.position.set(0, -.3, .1); ft2.castShadow = true; kn.add(ft2); legs[sx] = { hp, kn } }
  gor.scale.setScalar(1.25);
  const GX0 = -6.8, GX1 = PX, GZ = -6.9;
  const gtmp = new THREE.Vector3(), bang = bangFx(0, 0xcfefff);
  const gpose = (t) => {
    const w = io(seg(t, .9, 5.9)); let x = lerp(GX0, GX1 - .1, w), walking = t > .9 && t < 5.9 ? 1 : 0;
    const ph = t * 4.6, stand = io(seg(t, 5.9, 6.5)) , turn = io(seg(t, 5.5, 6.3)); const lean = lerp(.62, .05, stand);
    gor.position.set(x, 0, GZ); gor.rotation.y = lerp(Math.PI / 2, 0, turn); body.rotation.x = lean + .03 * Math.sin(ph * 2) * walking;
    body.position.y = lerp(.72, .95, stand) + .06 * Math.abs(Math.cos(ph)) * walking; body.position.z = -.0;
    const s = Math.sin(ph) * walking; legs[1].hp.rotation.x = -.6 * s * (1 - stand); legs[-1].hp.rotation.x = .6 * s * (1 - stand); legs[1].kn.rotation.x = Math.max(0, .8 * Math.sin(ph + 1.3)) * walking * (1 - stand) + .35 * (1 - stand); legs[-1].kn.rotation.x = Math.max(0, .8 * Math.sin(ph + 1.3 + Math.PI)) * walking * (1 - stand) + .35 * (1 - stand);
    legs[1].hp.rotation.x -= .1 * stand + .4 * (1 - stand); legs[-1].hp.rotation.x -= .1 * stand + .4 * (1 - stand);
    for (const sx of [-1, 1]) { const A = arms[sx], k = sx > 0 ? 1 : -1; A.sh.rotation.set((-.65 + lean) + .55 * Math.sin(ph + (sx > 0 ? 0 : Math.PI)) * walking - .6 * 0, 0, sx * .12); A.el.rotation.x = -.3; A.hd.rotation.x = .2 }
    neck.rotation.set(-lean * .85 - .1 * stand, .2 * Math.sin(t * 1.1), 0);
    // grab: right gorilla arm (sx=+1 on model +x) reaches diamond, lifts; left arm beats chest
    const reach = io(seg(t, 6.3, 7.0)) * (1 - io(seg(t, 7.3, 7.9)));
    const lift = io(seg(t, 7.3, 8.0));
    if (t > 6.2) { const R = arms[-1], L = arms[1]; // model -x is camera-left when facing the camera... use R for diamond
      R.sh.rotation.set(-1.3 * reach - 2.8 * lift - .2 * (1 - reach - lift > 0 ? 1 : 0) * 0 + (1 - Math.max(reach, lift)) * R.sh.rotation.x, 0, -.35 * reach - .2 * lift); R.el.rotation.x = -.5 * reach - .4 * lift;
      const beat = t > 7.6 ? Math.max(0, Math.sin((t - 7.6) * 17)) * (t < 8.7 ? 1 : 0) : 0; const up = io(seg(t, 7.2, 7.7));
      L.sh.rotation.set(lerp(L.sh.rotation.x, -.25, up), 0, lerp(L.sh.rotation.z, 1.2 - .25 * beat, up)); L.el.rotation.set(lerp(L.el.rotation.x, 0, up), 0, lerp(0, -2.35 + .35 * beat, up)); }
    if (t > 8.6) { neck.rotation.x -= .5 * io(seg(t, 8.5, 8.75)) }
  };
  const cam = camRig([[0, 3.4, 2.2, -.6, 2.0, 2.1, -6, 42], [1.8, 1.5, 1.6, 1.8, 0, 1.7, -4.5, 50], [3.5, 4.2, 1.7, .8, -.8, 1.7, -5, 48], [5.2, -3, 1.9, .5, 1.2, 1.8, -6, 48], [7.0, .6, 2.3, -1.0, 2.0, 2.2, -6.5, 44], [8.3, 2.2, 2.5, -1.6, 2.0, 2.6, -6.8, 40], [8.78, 2.2, 2.6, -2.0, 2.0, 2.9, -6.8, 36], [9.4, 1.8, 3.0, .6, 2.0, 2.9, -6.8, 46], [10.12, 1.6, 3.2, 2.6, 2.0, 2.9, -6.8, 56]]);
  const wr = new THREE.Vector3();
  return u => {
    const t = CURT, e = t - 8.78; gpose(t);
    // guard: sips, never looks round
    const sip = io(seg(t, 1.0, 1.6)) * (1 - io(seg(t, 2.3, 2.8))) + io(seg(t, 4.0, 4.5)) * (1 - io(seg(t, 5.3, 5.8))) + io(seg(t, 6.9, 7.3)) * (1 - io(seg(t, 8.2, 8.6)));
    guard.rotation.y = 0; guard.userData.update(t, 'stand', {}); GJ.rSh.rotation.set(-.35 - .75 * sip, -.1, .15); GJ.rEl.rotation.x = -1.5 - .35 * sip; GJ.rWr.rotation.x = -.3 * sip; GJ.head.rotation.x = -.12 * sip + .02; GJ.lSh.rotation.set(.05, 0, -.1); GJ.lEl.rotation.x = -.2;
    guard.position.y = 0; if (e > 0) { GJ.head.rotation.x = -.1; GJ.rSh.rotation.x = -.2 }
    steam.forEach((s, i) => { const k = ((t * .5 + i / 6) % 1); s.visible = true; GJ.rWr.updateWorldMatrix(true, false); s.position.setFromMatrixPosition(GJ.rWr.matrixWorld); s.position.y += .45 + k * .9; s.position.x += .04 * Math.sin(k * 9 + i); s.scale.setScalar(.25 + k * .5); s.material.opacity = .18 * (1 - k) });
    // diamond: rests on the pedestal, then in the gorilla's raised hand
    gor.updateMatrixWorld(true); const hand = arms[-1].hd; hand.getWorldPosition(wr);
    let dp = new THREE.Vector3(PX, 2.0 + .08 * Math.sin(t * 2), PZ); if (t > 7.0) { const k = io(seg(t, 7.0, 7.4)); dp = dp.lerp(new THREE.Vector3(wr.x, wr.y + .55, wr.z + .05), k) } dia.position.copy(dp); dia.rotation.y = t * 1.4; dglow.position.copy(dp); spark.position.copy(dp).add(new THREE.Vector3(.2, .3, .6));
    const flash = t > 8.2 ? io(seg(t, 8.2, 8.78)) : 0; dglow.material.opacity = .25 + .2 * Math.sin(t * 5) + flash; dglow.scale.setScalar(3.2 + flash * 4 + Math.max(0, e) * 16); spark.material.opacity = (.5 + .5 * Math.sin(t * 9)) * (1 - flash * .3); spark.scale.setScalar(1.0 + .5 * Math.sin(t * 9) + flash * 3);
    dm.emissiveIntensity = .3 + flash * 1.6; bang(e, dp, .5);
    cam(t); if (e > 0 && e < .6) shake(.12 * Math.exp(-e * 4), 90);
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (e > 0 && e < .1 ? .5 : 0);
  };
};

})();
