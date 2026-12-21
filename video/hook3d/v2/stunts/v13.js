// v13 hook stunt (generated: shared prelude + body)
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
  return (t, o) => {
    let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++; const t0 = K[i][0], t1 = K[i + 1][0], h = t1 - t0, s = cl((t - t0) / h), s2 = s * s, s3 = s2 * s;
    const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
    const v = cols.map((c, j) => h00 * c[i] + h10 * h * tans[j][i] + h01 * c[i + 1] + h11 * h * tans[j][i + 1]);
    if (o) { v[0] += o.x; v[1] += o.y; v[2] += o.z; v[3] += o.x; v[4] += o.y; v[5] += o.z } CAM.position.set(v[0], v[1], v[2]); CAM.lookAt(v[3], v[4], v[5]); CAM.fov = v[6]; CAM.updateProjectionMatrix();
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

// THE BATTERY ON HIS BACK: a man trudges across the grid room with a giant battery strapped to his back, its charge draining from 100% to 0%; at zero it pops and he collapses face-first into a giant donut.
T.v13 = (P) => {
  room(); S.userData.blurN = t => (t > 8.5 && t < 9.4) ? 4 : 1;
  const V = THREE.Vector3;
  const man = humanMan({ skin: 0xe8b894, hair: 0x7a4a24, cloth: 0xb53a30, pants: 0x2a3550, shoe: 0xeeeeee }); humanize(man); S.add(man); const J = man.userData.J;
  // battery on his back (chest local -z = behind him)
  const bat = new THREE.Group(); bat.position.set(0, .0, -.34); J.chest.add(bat);
  const casing = new THREE.Mesh(new THREE.BoxGeometry(.62, .78, .24), MT(0x262b36, .4, .3)); casing.castShadow = true; bat.add(casing);
  const capT = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, .1, 18), MT(0xd9d9de, .3, .9)); capT.position.y = .44; bat.add(capT);
  const bc = document.createElement('canvas'); bc.width = 256; bc.height = 320; const bg = bc.getContext('2d'); const btex = new THREE.CanvasTexture(bc); btex.colorSpace = THREE.SRGBColorSpace;
  const face = new THREE.Mesh(new THREE.PlaneGeometry(.56, .7), new THREE.MeshBasicMaterial({ map: btex, toneMapped: false })); face.position.z = -.125; face.rotation.y = Math.PI; bat.add(face);
  for (const sx of [-1, 1]) { const st = new THREE.Mesh(new THREE.BoxGeometry(.07, .06, .5), MT(0x1a1a1e, .8)); st.position.set(sx * .22, .35, .0); J.chest.add(st); const st2 = st.clone(); st2.position.set(sx * .12, 0, -.15); st2.scale.set(1, 1, .6); st2.rotation.x = 0; st2.scale.y = 12; bat.add(st2); st2.position.set(sx * .22, 0, .1) }
  const batGlow = glow(0x40ff70, 1.4, .5); bat.add(batGlow); batGlow.position.z = -.25;
  const drawBat = pc => { const col = pc > 50 ? '#35e070' : pc > 22 ? '#f5c230' : '#ff3a30'; bg.fillStyle = '#10141c'; bg.fillRect(0, 0, 256, 320);
    bg.fillStyle = '#1b2230'; bg.fillRect(14, 14, 228, 292); const nB = 5, lit = Math.ceil(pc / 100 * nB - .001); for (let i = 0; i < nB; i++) { bg.fillStyle = i < lit ? col : '#222a38'; bg.fillRect(34, 40 + (nB - 1 - i) * 36 - 0, 188, 28) }
    bg.font = '900 64px Arial'; bg.textAlign = 'center'; bg.fillStyle = col; bg.fillText(Math.round(pc) + '%', 128, 280); btex.needsUpdate = true; return col };
  // path: speed falls with charge
  const bAt = t => Math.max(0, 1 - Math.pow(cl(t / 8.78), 1.15));
  const zTab = []; { let z = -1.4; for (let i = 0; i <= 1100; i++) { const t = i / 100; zTab.push(z); const v = 1.9 * (.1 + .9 * Math.pow(bAt(t), .8)) * (t > 8.6 ? 0 : 1); z -= v / 100 } }
  const zAt = t => { const k = cl(t, 0, 10.99) * 100, i = Math.floor(k); return lerp(zTab[i], zTab[Math.min(i + 1, 1100)], k - i) };
  const DZ = -14.5;
  // giant donut
  const dn = new THREE.Group(); dn.position.set(0, .66, DZ); S.add(dn); { const dough = new THREE.Mesh(new THREE.TorusGeometry(1.6, .66, 28, 64), MT(0xdba46a, .7, 0)); dough.rotation.x = Math.PI / 2; dough.castShadow = dough.receiveShadow = true; dn.add(dough);
    const gl = new THREE.Mesh(new THREE.TorusGeometry(1.6, .69, 28, 64, 6.283), new THREE.MeshStandardMaterial({ color: 0xf06aa6, roughness: .18, metalness: .05 })); gl.rotation.x = Math.PI / 2; gl.scale.set(1, 1, .62); gl.position.y = .22; gl.castShadow = true; dn.add(gl);
    const sg = new THREE.CapsuleGeometry(.03, .14, 3, 6); for (let i = 0; i < 130; i++) { const u = rnd() * 6.283, v = rnd() * 2.4 + .35; const r = 1.6 + .66 * Math.cos(v); const sp = new THREE.Mesh(sg, MT([0xffffff, 0xffd23a, 0x4ac8ff, 0x7be04a, 0xff5a4a][i % 5], .5)); sp.position.set(Math.cos(u) * r, .22 + .66 * .62 * Math.sin(v) + .0, Math.sin(u) * r); sp.rotation.set(rnd() * 3, rnd() * 3, rnd() * 3); dn.add(sp) } }
  const bang = bangFx(0, 0xff9a40); const deb = debris(24, new THREE.BoxGeometry(.16, .16, .05), [0xffd23a, 0xff5a4a, 0x35e070, 0x888c99], 1.1);
  const smoke = []; for (let i = 0; i < 10; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: 0x555560, transparent: true, depthWrite: false, opacity: 0 })); S.add(s); smoke.push(s) }
  const cam = camRig([[0, .8, .9, 3.3, 0, 1.5, -.2, 46], [1.8, 3.2, 1.3, 1.8, 0, 1.3, -.2, 48], [3.6, -3.4, 1.5, -.2, 0, 1.3, -.2, 46], [5.4, -2.0, 1.1, -2.2, 0, 1.3, -.2, 44], [7.0, 2.6, 2.2, 2.8, 0, 1.4, -.3, 46], [8.2, 1.4, 1.5, 2.2, 0, 1.5, -.3, 38], [8.78, 1.9, 1.4, 2.4, 0, 1.2, -.6, 36], [9.4, 4, 2.8, 4.6, 0, .8, -1.8, 50], [10.12, 6.5, 3.8, 7.5, 0, .8, -2.5, 58]]);
  let lastPc = -1; const wp = new V();
  return u => {
    const t = CURT, e = t - 8.78, b = bAt(t), z = zAt(Math.min(t, 8.78)); const pc = Math.max(0, Math.round(b * 100)); if (pc !== lastPc) { const col = drawBat(pc); batGlow.material.color.set(col); lastPc = pc }
    const stumble = 1 - cl((b - .05) / .35); const ph = t * (6.4 - 3.4 * (1 - b));
    man.position.set(0 + .12 * stumble * Math.sin(t * 3.1), 0, z); man.rotation.set(0, Math.PI, 0); man.userData.update(t, 'stand', {});
    const amp = e > 0 ? 0 : (.35 + .65 * b); gait(man, ph, amp, true); J.spine.rotation.x += .1 + .55 * (1 - b); J.head.rotation.x = .1 + .45 * (1 - b) - .3 * Math.sin(ph) * stumble * .3; J.hips.rotation.z += .05 * stumble * Math.sin(ph * .5); J.rSh.rotation.z = .1 + .25 * (1 - b); J.lSh.rotation.z = -.1 - .25 * (1 - b); J.rEl.rotation.x = -.3 - .4 * (1 - b); J.lEl.rotation.x = -.3 - .4 * (1 - b);
    // blink + shake of the battery at low charge
    if (b < .22 && e < 0) { const bl = Math.sin(t * 22) > 0 ? 1 : .35; batGlow.material.opacity = .4 + .5 * bl; bat.position.x = .012 * Math.sin(t * 60) } else { batGlow.material.opacity = .45; bat.position.x = 0 }
    // collapse into the donut
    if (e > 0) { const k = 1 - Math.exp(-e * 3.2); man.rotation.x = -1.2 * k; man.position.z = z - .25 * k; man.position.y = .0; J.rSh.rotation.set(-1.0, 0, .3); J.lSh.rotation.set(-1.0, 0, -.3); J.head.rotation.x = -.3; J.spine.rotation.x = .1 }
    man.updateMatrixWorld(true); bat.getWorldPosition(wp);
    bang(e, wp, .8); deb.at(e, { x: wp.x, y: wp.y, z: wp.z }, 5, 6);
    smoke.forEach((s, i) => { const k = e > 0 ? (e * .6 + i * .07) : -1; s.visible = e > 0 && k < 1.4; if (!s.visible) return; s.position.set(wp.x + Math.sin(i * 2) * .2, wp.y + .3 + k * 1.2, wp.z + .3); s.scale.setScalar(.5 + k * 1.2); s.material.opacity = Math.max(0, .45 - k * .3) });
    cam(t, { x: 0, y: 0, z: z + (e > 0 ? -.3 : 0) });
    if (e > 0 && e < .6) shake(.15 * Math.exp(-e * 4), 90);
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (e > 0 && e < .1 ? .5 : 0);
  };
};

})();
