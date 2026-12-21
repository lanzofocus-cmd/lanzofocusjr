(() => {
// Procedural human (smooth meshes on a joint hierarchy). Faces +z, feet at y=0, ~1.80 m.
const M = (c, r = .6, m = 0, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
function fabricTex(base, seed = 1) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  let s = seed; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 9000; i++) { g.fillStyle = r() > .5 ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.07)'; g.fillRect(r() * 256, r() * 256, 1 + r() * 2, 3 + r() * 5) }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
// tapered limb pointing down (-y), top at y=0. smooth rounded ends.
function limb(r0, r1, len, seg = 20) {
  const pts = []; const n = 7;
  for (let i = 0; i <= n; i++) { const a = i / n * Math.PI / 2; pts.push(new THREE.Vector2(Math.sin(a) * r0 * .98, -(1 - Math.cos(a)) * r0 * .98 * .0 + Math.cos(a) * r0 * .0)) }
  const prof = []; const cap = (r, y0, dir) => { for (let i = 0; i <= n; i++) { const a = i / n * Math.PI / 2; prof.push(new THREE.Vector2(Math.sin(a) * r, y0 + dir * (1 - Math.cos(a)) * r * -1 * -1)) } };
  prof.length = 0;
  for (let i = 0; i <= n; i++) { const a = i / n * Math.PI / 2; prof.push(new THREE.Vector2(Math.sin(a) * r1, -len - r1 * (Math.cos(a) - 1) * -1 * 0 - (r1 - r1 * Math.cos(a)) * -1 * 0)) }
  // explicit: bottom cap from (0,-len-r1) to (r1,-len), then straight taper to (r0,0), then top cap to (0, r0)
  prof.length = 0;
  for (let i = 0; i <= n; i++) { const a = i / n * Math.PI / 2; prof.push(new THREE.Vector2(Math.sin(a) * r1, -len - Math.cos(a) * r1)) }
  prof.push(new THREE.Vector2(r0, 0));
  for (let i = 1; i <= n; i++) { const a = i / n * Math.PI / 2; prof.push(new THREE.Vector2(Math.cos(a) * r0, Math.sin(a) * r0)) }
  const g = new THREE.LatheGeometry(prof, seg); g.computeVertexNormals(); return g;
}
function lathe(profile, seg = 28) { const g = new THREE.LatheGeometry(profile.map(p => new THREE.Vector2(p[0], p[1])), seg); g.computeVertexNormals(); return g }
function mesh(geo, mat, p = [0, 0, 0], s = [1, 1, 1], r = [0, 0, 0]) { const m = new THREE.Mesh(geo, mat); m.position.set(...p); m.scale.set(...s); m.rotation.set(...r); m.castShadow = true; m.receiveShadow = true; return m }
const G = (x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); return g };

window.humanMan = humanMan;
function humanMan(o = {}) {
  const skinC = o.skin ?? 0xc58c63, hairC = o.hair ?? 0x1a120d, cloth = o.cloth ?? 0x6b7079, pantC = o.pants ?? 0x1c2233;
  const skin = M(skinC, .52, 0, { emissive: new THREE.Color(skinC).multiplyScalar(.05) });
  const lip = M(new THREE.Color(skinC).lerp(new THREE.Color(0x8a3a3a), .45), .45);
  const hairM = M(hairC, .85, 0), clothM = M(0xffffff, .95); clothM.map = fabricTex('#' + new THREE.Color(cloth).getHexString(), 3); clothM.bumpMap = clothM.map; clothM.bumpScale = .2;
  const pantM = M(0xffffff, .85); pantM.map = fabricTex('#' + new THREE.Color(pantC).getHexString(), 7); pantM.bumpMap = pantM.map; pantM.bumpScale = .8;
  const shoeM = M(o.shoe ?? 0x2b2f38, .5), soleM = M(0x8c8a84, .7), laceM = M(0xdadada, .6);
  const root = new THREE.Group(); const J = {}; root.userData.J = J;
  const hips = G(0, .98, 0); root.add(hips); J.hips = hips;
  // pelvis + jeans top
  hips.add(mesh(lathe([[0, -.13], [.11, -.12], [.135, -.04], [.125, .06], [.115, .09], [0, .1]]), pantM, [0, -.02, -.005], [1.15, 1, .66]));
  const spine = G(0, .1, 0); hips.add(spine); J.spine = spine;
  const chest = G(0, .16, 0); spine.add(chest); J.chest = chest;
  // torso (hoodie body): waist -> chest -> shoulders
  const tp = [[0, -.34], [.135, -.33], [.145, -.24], [.138, -.1], [.15, .04], [.172, .15], [.185, .22], [.15, .29], [.08, .33], [0, .34]];
  chest.add(mesh(lathe(tp, 36), clothM, [0, 0, 0], [1.12, 1, .74]));
  // hoodie hem + hood ring + drawstrings
  chest.add(mesh(new THREE.TorusGeometry(.139, .02, 10, 40), clothM, [0, -.335, 0], [1.12, .6, .74], [Math.PI / 2, 0, 0]));
  chest.add(mesh(new THREE.TorusGeometry(.092, .044, 14, 36), clothM, [0, .31, -.012], [1, 1, .85], [Math.PI / 2 - .25, 0, 0]));
  for (const sx of [-1, 1]) chest.add(mesh(new THREE.CylinderGeometry(.006, .006, .12, 6), M(0xe8e8e8, .6), [sx * .03, .17, .108], [1, 1, 1], [.1, 0, 0]));
    // neck + head
  const neck = G(0, .31, 0); chest.add(neck); J.neck = neck;
  neck.add(mesh(new THREE.CylinderGeometry(.05, .058, .12, 18), skin, [0, .04, 0]));
  const head = G(0, .1, .0); head.scale.setScalar(1.12); neck.add(head); J.head = head;
  const hg = new THREE.SphereGeometry(.105, 48, 36); { const p = hg.attributes.position; for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); if (y < 0) { const k = Math.min(1, -y / .105); x *= 1 - .3 * k * k; z *= 1 - .08 * k; if (y < -.07) { z += .012 * (-y - .07) / .035 } } if (z < 0) { z *= .98 } y *= 1.12; p.setXYZ(i, x, y, z) } hg.computeVertexNormals() }
  head.add(mesh(hg, skin, [0, .12, 0]));
  const FZ = .1;
  for (const sx of [-1, 1]) {
    head.add(mesh(new THREE.SphereGeometry(.03, 16, 12), skin, [sx * .1, .12, -.005], [.4, 1, .75]));                      // ears
    const eye = new THREE.Group(); eye.position.set(sx * .037, .145, FZ - .006); head.add(eye);
    eye.add(mesh(new THREE.SphereGeometry(.0165, 20, 14), M(0xf3f1ee, .25), [0, 0, 0], [1.15, .8, .5]));
    eye.add(mesh(new THREE.SphereGeometry(.0085, 16, 12), M(0x4a2f1c, .3), [0, 0, .006], [1, 1, .5]));
    eye.add(mesh(new THREE.SphereGeometry(.0045, 12, 8), M(0x050505, .2), [0, 0, .0085], [1, 1, .4]));
    const lid = mesh(new THREE.SphereGeometry(.0185, 18, 10, 0, Math.PI * 2, 0, Math.PI * .5), skin, [0, .006, .001], [1.18, .6, .62], [.1, 0, 0]); eye.add(lid); eye.userData.lid = lid; (J.eyes = J.eyes || []).push(eye);
    const br = mesh(new THREE.CapsuleGeometry(.006, .04, 4, 8), hairM, [sx * .04, .18, FZ - .005], [1, 1, .5], [0, 0, Math.PI / 2 + sx * .1]); head.add(br);
    head.add(mesh(new THREE.SphereGeometry(.014, 10, 8), skin, [sx * .02, .082, FZ + .001], [1, .7, .7]));                      // nostril wings
  }
  head.add(mesh(new THREE.CapsuleGeometry(.009, .035, 4, 8), skin, [0, .12, FZ + .008], [1, 1, 1], [.18, 0, 0]));             // nose bridge
  head.add(mesh(new THREE.SphereGeometry(.014, 14, 10), skin, [0, .087, FZ + .02], [1, .85, 1]));                              // nose tip
  head.add(mesh(new THREE.SphereGeometry(.0175, 14, 10), lip, [0, .06, FZ - .008], [1.9, .38, .6]));                           // lips
  head.add(mesh(new THREE.SphereGeometry(.0165, 14, 10), lip, [0, .0475, FZ - .006], [1.7, .4, .6]));
  head.add(mesh(new THREE.SphereGeometry(.026, 14, 10), skin, [0, .015, FZ - .01], [1.1, .8, .8]));                             // chin
  // stubble shell on lower face
  const sg = new THREE.SphereGeometry(.1075, 40, 24, 0, Math.PI * 2, Math.PI * .5, Math.PI * .5); { const p = sg.attributes.position; for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const k = Math.min(1, -y / .105); x *= 1 - .3 * k * k; z *= 1 - .08 * k; p.setXYZ(i, x, y * 1.12, z) } sg.computeVertexNormals() }
  if (o.stubble !== false) head.add(mesh(sg, M(0x0b0806, 1, 0, { transparent: true, opacity: .22 }), [0, .12, 0]));
  // hair: cap + fringe + sides
  const cap = mesh(new THREE.SphereGeometry(.112, 40, 28, 0, Math.PI * 2, 0, Math.PI * .42), hairM, [0, .135, -.012], [1.0, 1.12, 1.06]); head.add(cap);
  head.add(mesh(new THREE.SphereGeometry(.05, 16, 12), hairM, [0, .232, .015], [1.5, .55, 1.25]));                              // volume on top
  for (const sx of [-1, 1]) { head.add(mesh(new THREE.SphereGeometry(.03, 12, 10), hairM, [sx * .098, .15, .0], [.5, 1.0, .9])); head.add(mesh(new THREE.SphereGeometry(.036, 12, 10), hairM, [sx * .055, .215, FZ - .03], [1.0, .45, .6], [.3, 0, sx * .3])) }
  head.add(mesh(new THREE.SphereGeometry(.045, 14, 10), hairM, [0, .205, FZ - .02], [1.8, .38, .5], [.25, 0, .12]));            // swept fringe
  head.add(mesh(new THREE.SphereGeometry(.06, 14, 10), hairM, [0, .1, -.07], [1.5, 1.0, .8]));                               // nape
  // arms
  for (const sx of [-1, 1]) {
    const sh = G(sx * .2, .25, 0); chest.add(sh); J[sx < 0 ? 'rSh' : 'lSh'] = sh;       // sx=-1 -> character's right (faces +z so right is -x)
    sh.add(mesh(new THREE.SphereGeometry(.062, 20, 16), clothM));
    sh.add(mesh(limb(.056, .047, .29), clothM));
    const el = G(0, -.29, 0); sh.add(el); J[sx < 0 ? 'rEl' : 'lEl'] = el; el.add(mesh(new THREE.SphereGeometry(.049, 16, 12), clothM));
    el.add(mesh(limb(.047, .036, .12), clothM));                                           // sleeve (pushed up)
    el.add(mesh(limb(.037, .029, .16), skin, [0, -.12, 0]));                              // bare forearm
    const wr = G(0, -.285, 0); el.add(wr); J[sx < 0 ? 'rWr' : 'lWr'] = wr;
    wr.add(mesh(new THREE.SphereGeometry(.03, 14, 10), skin, [0, -.0, 0], [1, .7, 1]));
    wr.add(mesh(new THREE.BoxGeometry(.075, .085, .035), skin, [0, -.055, 0]));            // palm
    wr.add(mesh(new THREE.CapsuleGeometry(.0165, .06, 4, 8), skin, [0, -.125, .012], [1.9, 1, .9]));   // fingers
    wr.add(mesh(new THREE.CapsuleGeometry(.014, .05, 4, 8), skin, [sx * -.042, -.06, .02], [1, 1, 1], [.3, 0, sx * .35]));  // thumb
  }
  // legs
  for (const sx of [-1, 1]) {
    const hp = G(sx * .09, -.03, 0); hips.add(hp); J[sx < 0 ? 'rHp' : 'lHp'] = hp;
    hp.add(mesh(limb(.1, .072, .43), pantM));
    const kn = G(0, -.43, 0); hp.add(kn); J[sx < 0 ? 'rKn' : 'lKn'] = kn; kn.add(mesh(new THREE.SphereGeometry(.072, 16, 12), pantM));
    kn.add(mesh(limb(.07, .048, .4), pantM));
    kn.add(mesh(new THREE.CylinderGeometry(.052, .056, .035, 18), pantM, [0, -.405, 0]));   // cuff
    const an = G(0, -.43, 0); kn.add(an); J[sx < 0 ? 'rAn' : 'lAn'] = an;
    an.add(mesh(new THREE.CapsuleGeometry(.05, .17, 8, 14), shoeM, [0, -.03, .07], [1, 1, 1], [Math.PI / 2, 0, 0]));     // shoe body
    an.add(mesh(new THREE.BoxGeometry(.1, .026, .27), soleM, [0, -.075, .075]));
    an.add(mesh(new THREE.SphereGeometry(.03, 10, 8), laceM, [0, .0, .06], [1.4, .5, 1.3]));
  }
  root.traverse(m => { if (m.isMesh) m.frustumCulled = false });
  // ---- animation ----
  root.userData.update = (t, mode = 'stand', k = {}) => {
    const s = Math.sin, br = s(t * 1.9) * .5 + .5;
    chest.scale.set(1 + .006 * br, 1 + .01 * br, 1 + .008 * br); spine.rotation.x = .02 * s(t * .9); hips.position.y = .98 + .002 * s(t * 1.9);
    hips.rotation.z = .015 * s(t * .7); hips.rotation.y = 0;
    // blink
    const bp = (t % 3.4); const bl = bp < .14 ? Math.sin(bp / .14 * Math.PI) : 0; for (const e of J.eyes) e.userData.lid.scale.y = 1 + 0; for (const e of J.eyes) { e.scale.y = 1 - .88 * bl }
    const R = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
    // defaults: relaxed stance
    R(J.rSh, .06, 0, .1); R(J.lSh, .06, 0, -.1); R(J.rEl, -.25); R(J.lEl, -.25); R(J.rWr, 0, 0, 0); R(J.lWr, 0, 0, 0);
    R(J.rHp, .0, 0, -.03); R(J.lHp, .0, 0, .03); R(J.rKn, .06); R(J.lKn, .06); R(J.rAn, -.05); R(J.lAn, -.05); R(J.neck, 0, 0, 0); R(J.head, .02 * s(t * .8), 0, 0);
    if (mode === 'aim') {          // shoulder-fired launcher: both arms forward, head turned slightly into the sight
      R(J.rSh, -.5, 0, -.05); R(J.rEl, -1.3); R(J.rWr, -.2, 0, 0); R(J.lSh, -1.2, 0, -.5); R(J.lEl, -.45); R(J.lWr, -.15, 0, 0);
      R(J.spine, -.03, .12, 0); R(J.head, .0, -.14, .05); R(J.rKn, .12); R(J.lKn, .1); R(J.rHp, -.06, 0, -.05); R(J.lHp, .04, 0, .05); spine.rotation.y = .1;
      if (k.recoil) { const q = k.recoil; spine.rotation.x = -.03 + .16 * q; R(J.head, -.1 * q, -.14, .05); J.rSh.rotation.x += .12 * q; J.lSh.rotation.x += .1 * q; hips.position.z = -.06 * q }
    } else if (mode === 'shake') { // disbelieving head shake, hands drifting up
      const w = s(t * 5.2) * Math.exp(-((t % 100) * 0)); R(J.head, .0, .35 * s(t * 5.5), .04 * s(t * 5.5)); R(J.rSh, -2.5, .2, .5); R(J.lSh, -2.5, -.2, -.5); R(J.rEl, -2.1); R(J.lEl, -2.1); R(J.rWr, 0, 0, .3); R(J.lWr, 0, 0, -.3); J.chest.rotation.x = -.08;
    } else if (mode === 'brace') { R(J.rSh, -.4, 0, .5); R(J.lSh, -.4, 0, -.5); R(J.rEl, -.9); R(J.lEl, -.9); R(J.rKn, .5); R(J.lKn, .5); R(J.rHp, -.45); R(J.lHp, -.45); R(J.spine, .35, 0, 0); R(J.head, -.2, 0, 0) }
    else if (mode === 'limp') { R(J.rSh, .3, 0, .4); R(J.lSh, .3, 0, -.4); R(J.rEl, -.2); R(J.lEl, -.2); R(J.head, .15, 0, .1); R(J.rHp, -.15, 0, -.1); R(J.lHp, -.1, 0, .1) }
  };
  return root;
}

})();
