// Story: why am I always so tired? Jesus tells YOU about Elijah (1 Kings 19:3-8), then Matthew 11:28, then tonight.
import * as THREE from 'three';
import { createCharacter, CHARACTERS } from './characters.js';
import { solveArm, ease, bump, armAngles, setArm, mixArm, walk, lie, closeEyes } from './acting.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z), SIDES = [['L', 1], ['R', -1]];
export function build(data, places) {
  const L = data.lines, P = (i, j = 0) => L[i].phrases[j], S = (i) => L[i].start, E = (i) => L[i].end, sets = {};
  const env = (t) => { const f = Math.max(0, t * 30), m = data.mouth, i = Math.min(m.length - 1, f | 0), j = Math.min(i + 1, m.length - 1); return m[i] + (m[j] - m[i]) * (f - i); };
  const mouth = (who, t) => (L.some((l) => l.who === who && t > l.start - .03 && t < l.end + .06) ? env(t) : 0);
  const during = (t, a, b, r = .35) => ease(a - r, a + r * .4, t) * (1 - ease(b - r * .3, b + r, t));
  // sitting on something: hip height, where the feet go
  const sit = (c, t, hip, feet, lift, spread = .135) => { const J = c.joints; J.hips.position.set(0, hip + Math.sin(t * 1.55) * .001, -.03); J.hips.rotation.set(-.05, 0, 0); J.chest.rotation.x += .20 - .17 * lift; J.neck.rotation.x += .10 - .10 * lift;
    for (const [side, s] of SIDES) c.plantFoot(side, s * spread, .105, feet - (s > 0 ? .03 : 0), s * .2); };
  const handsOnLap = (c, f0 = .80, up = .115) => { const lap = {}; c.root.updateMatrixWorld(true); for (const [side, s] of SIDES) { const k = c.joints['knee' + side].getWorldPosition(V()), h = c.joints['leg' + side].getWorldPosition(V()); lap[side] = solveArm(c, side, h.clone().lerp(k, f0).add(V(0, up, 0)), h.clone().lerp(k, f0 + .32).add(V(0, up - .03, 0)), s); } return lap; };

  /* ================= hillside ================= */
  {
    const scene = new THREE.Scene(), place = places.hillside(scene), you = createCharacter({ ...CHARACTERS.YOU, batteryLevel: 1 }), jesus = createCharacter(CHARACTERS.JESUS); scene.add(you.root, jesus.root);
    you.root.position.set(-.40, 0, 0); you.root.rotation.y = .30; jesus.root.position.set(.36, 0, -.06); jesus.root.rotation.y = -.50;
    you.pose(0, () => sit(you, 0, .468, .345, 0)); const lap = handsOnLap(you);
    // open hand in front of the belly, palm up
    jesus.pose(0); jesus.root.updateMatrixWorld(true); const JW = (x, y, z) => jesus.root.localToWorld(V(x, y, z));
    const offer = solveArm(jesus, 'L', JW(.215, 1.03, .33), JW(.135, 1.055, .36), 1, -1), offer2 = solveArm(jesus, 'L', JW(.27, 1.08, .34), JW(.20, 1.115, .375), 1, -1);
    const heart = solveArm(jesus, 'L', JW(.06, 1.17, .185), JW(-.03, 1.20, .175), 1, 0);
    const T0 = P(14, 1) - 1.25, LAND = P(14, 1) - .15;
    you.pose(LAND, () => sit(you, LAND, .468, .345, .8)); you.root.updateMatrixWorld(true);
    jesus.pose(LAND, () => { jesus.joints.chest.rotation.x += .10; jesus.joints.chest.rotation.y += .10; }); jesus.root.updateMatrixWorld(true);
    const sh = you.joints.shoulderL, touch = solveArm(jesus, 'R', sh.localToWorld(V(.050, .098, .012)), sh.localToWorld(V(-.085, .102, .030)), -1);
    sets.hill = { scene, update(t) {
      place.update(t);
      const looks = Math.max(ease(P(0, 1) - .1, P(0, 1) + .7, t) * .75 * (1 - ease(S(2) - .5, S(2) + .1, t)), .8 * ease(P(2, 1) + .7, S(3) + .2, t) * (1 - 0));
      const no = bump(P(2) - .1, P(2) + .5, t) - bump(P(2) + .35, P(2) + .95, t), wait = during(t, S(12), P(12, 1) + .4, .3), land = ease(LAND - .2, LAND + .9, t), lift = Math.max(looks * .6, land, wait * .7), m = mouth('YOU', t), joy = Math.max(.7 * ease(P(12, 1) + .3, E(12) + .3, t), 0);
      you.pose(t, () => { const J = you.joints; sit(you, t, .468, .345, lift);
        J.head.rotation.x += .16 - .42 * looks - .10 * land - m * .035; J.head.rotation.y += .12 + .62 * looks + no * .30; J.head.rotation.z += -.05 * looks + .10 * wait; you.talk(m);
        const fuss = during(t, P(2, 1), E(2)), RA = [...lap.R]; RA[0] -= .22 * fuss; RA[3] -= .35 * fuss; const w = during(t, P(12, 1), E(12)), LA = [...lap.L]; LA[0] -= .15 * w; LA[3] -= .45 * w;
        setArm(you, 'L', LA); setArm(you, 'R', RA); });
      you.smile(joy); you.brows.forEach((b, i) => { b.position.y = .199 + .014 * wait; });
      you.lids.forEach((l) => { l.scale.y = Math.max(l.scale.y - .16 * Math.max(land, wait), .05); });
      you.bars[1].material.emissiveIntensity = ease(LAND + .4, LAND + 1.1, t);
      const mj = mouth('JESUS', t), nod = bump(E(0) - .5, E(0) + .35, t) + bump(E(2) - .3, E(2) + .6, t) + bump(S(13) - .1, S(13) + .6, t), shake = bump(P(7) - .1, P(7) + .45, t) - bump(P(7) + .3, P(7) + .85, t), r = ease(T0, LAND, t);
      jesus.pose(t, () => { const J = jesus.joints, talk = during(t, S(1), E(1)) + during(t, S(3), E(3)) + during(t, S(13), P(13, 1)) , h = during(t, S(14), P(14, 1) - 1.0);
        J.chest.rotation.x += .05 + .05 * r; J.chest.rotation.y += -.04 + .14 * r;
        J.head.rotation.x += .16 + nod * .10 - mj * .03 + .04 * r; J.head.rotation.y += -.34 - .06 * r + shake * .16; J.head.rotation.z += .05 + .04 * talk; jesus.talk(mj);
        const LA = mixArm(armAngles(jesus, 'L'), mixArm(offer, offer2, .5 + .5 * Math.sin(t * 2.1)), Math.min(1, talk)); setArm(jesus, 'L', mixArm(LA, heart, h));
        const RA = armAngles(jesus, 'R'), mid = [...touch]; mid[2] -= .10; mid[0] -= .10; setArm(jesus, 'R', mixArm(mixArm(RA, mid, r), touch, ease(LAND - .35, LAND, t))); });
    } };
  }

  /* ================= desert ================= */
  const ELIJAH = { ...CHARACTERS.JESUS, hair: '#99918a', skin: '#a87350', robe: '#a0714b', shawl: '#6d3f36', shawlTrim: '#c79a5e', rope: '#5a3c2a', headGlow: 0, smile: 0, tiredness: .8, browTilt: .12, browSize: 1.15, height: 1.02 };
  const ANGEL = { ...CHARACTERS.JESUS, beard: false, hairStyle: 'bob', hair: '#c9995a', skin: '#c99066', eyes: '#3a2a20', robe: '#fff3d8', shawl: '#f0cf86', shawlTrim: '#fff6dc', rope: '#e0b050', headGlow: 1.2, browSize: .7, height: 1.0 };
  { // dusk: he runs in, then gives up under the tree
    const scene = new THREE.Scene(), place = places.desert(scene, 'dusk'), e = createCharacter(ELIJAH); scene.add(e.root);
    e.root.position.set(.10, 0, .02); e.pose(0, () => sit(e, 0, .175, .47, 0, .15)); const lap = handsOnLap(e, .92, .10);
    sets.dusk = { scene, update(t, shot) { place.update(t); const m = mouth('ELIJAH', t);
      if (shot.run) { const d = (t - shot.from) * shot.run; e.root.rotation.set(0, shot.yaw, 0); e.root.position.set(shot.start[0] + Math.sin(shot.yaw) * d, 0, shot.start[1] + Math.cos(shot.yaw) * d); e.root.position.y = place.height(e.root.position.x, e.root.position.z); e.pose(t, () => { walk(e, d, { stride: .74, lean: .26, arms: .6, drop: .05 }); e.joints.head.rotation.x -= .16; e.joints.head.rotation.y += (shot.back ? 1.15 : .5) * bump(shot.from + .3, shot.from + 1.4, t); }); }
      else { e.root.rotation.set(0, .18, 0); e.root.position.set(.10, 0, .02); const k = ease(S(5) - .9, S(5) + .2, t), g = ease(E(5) - .1, E(5) + .7, t);
        e.pose(t, () => { sit(e, t, .175, .47, .3 * k - .5 * g, .15); e.joints.head.rotation.x += .22 - .42 * k + .62 * g - m * .03; setArm(e, 'L', lap.L); setArm(e, 'R', lap.R); }); closeEyes(e, .95 * g); }
      e.talk(m); } };
  }
  { // night: sleep, the angel, bread and water, sleep again
    const scene = new THREE.Scene(), place = places.desert(scene, 'night'), e = createCharacter(ELIJAH), a = createCharacter(ANGEL), eats = createCharacter(ELIJAH); scene.add(e.root, a.root, eats.root);
    const bundle = new THREE.Mesh(new THREE.BoxGeometry(.24, .10, .34), new THREE.MeshStandardMaterial({ color: '#7a5138', roughness: 1, flatShading: true })); bundle.position.set(-.66, .045, -.58); bundle.castShadow = bundle.receiveShadow = true; scene.add(bundle);
    // the angel kneels behind him, one hand on his shoulder
    a.root.position.set(-.11, 0, -.62); a.root.rotation.y = -.45;
    const kneel = (t, lean) => { const J = a.joints; J.hips.position.set(0, .41, -.02); J.chest.rotation.x += lean; for (const [side, s] of SIDES) a.plantFoot(side, s * .10, .12, -.36, 0); J.ankleL.rotation.x += .9; J.ankleR.rotation.x += .9; };
    lie(e, .55, 0, .55, .82); e.joints.ropeEnds.visible = false; e.pose(0); e.root.updateMatrixWorld(true); const es = e.joints.shoulderL.getWorldPosition(V()), es2 = e.joints.shoulderR.getWorldPosition(V()), near = es.distanceTo(a.root.position) < es2.distanceTo(a.root.position) ? es : es2;
    a.pose(0, () => kneel(0, .60)); a.root.updateMatrixWorld(true); const reach = solveArm(a, 'R', near.clone().add(V(.05, .085, .0)), near.clone().add(V(.03, .085, .09)), -1);
    // sitting up to eat
    eats.root.position.set(.02, 0, .05); eats.root.rotation.y = .32; eats.pose(0, () => sit(eats, 0, .175, .47, .5, .15)); const lap = handsOnLap(eats, .92, .10); eats.root.updateMatrixWorld(true);
    const EW = (x, y, z) => eats.root.localToWorld(V(x, y, z)), hold = solveArm(eats, 'L', EW(.10, .52, .30), EW(.03, .53, .33), 1, -1), bite = solveArm(eats, 'L', EW(.07, .70, .225), EW(.005, .735, .235), 1, -1);
    const piece = new THREE.Mesh(place.loaf, place.crust); piece.scale.setScalar(.62); piece.castShadow = true; scene.add(piece);
    sets.night = { scene, update(t, shot) {
      const angel = ease(S(8) - .5, S(8) + .7, t) * (1 - ease(P(11, 1) - .8, P(11, 1) - .3, t)), sitUp = !!shot.eat; place.setMeal(t > S(8) - .6 ? 1 : 0); place.update(t);
      e.root.visible = !sitUp; eats.root.visible = sitUp; piece.visible = sitUp; a.root.visible = angel > .02 && !shot.noAngel; place.bread.visible = t < S(11) - .4;
      place.holy.position.set(-.1, 1.5, .25); place.holy.intensity = (shot.noAngel ? 0 : 1.25 * angel); a.setGlow(true);
      if (sitUp) { const k = Math.max(bump(S(11) - .1, S(11) + 1.0, t), 0), chew = during(t, S(11) + .5, S(11) + 1.6) * (.35 + .35 * Math.sin(t * 13));
        eats.pose(t, () => { sit(eats, t, .175, .47, .5, .15); eats.joints.head.rotation.x += .10 + .06 * k; setArm(eats, 'R', lap.R); setArm(eats, 'L', mixArm(hold, bite, k)); }); eats.talk(Math.max(0, chew)); eats.root.updateMatrixWorld(true);
        piece.position.copy(eats.joints.wristL.localToWorld(V(-.052, -.075, .01))); piece.rotation.set(-.3 - .5 * k, .4, 0); }
      const wake = ease(S(9) + .3, S(9) + 1.1, t) * (1 - ease(P(11, 1) - 1, P(11, 1) - .5, t));
      e.pose(t, () => { const b = Math.sin(t * 1.3); e.joints.chest.scale.z = 1 + b * .03; e.joints.head.rotation.set(-.02 - .10 * wake, -.28 * (1 - wake) + .1, .06); }); closeEyes(e, 1 - .75 * wake);
      const m = mouth('ANGEL', t); a.pose(t, () => { kneel(t, .60 + .02 * Math.sin(t)); a.joints.head.rotation.x += .06 - m * .03; a.joints.head.rotation.y += -.15; setArm(a, 'R', reach); a.joints.shoulderL.rotation.x -= .45; a.joints.shoulderL.rotation.z += .06; a.joints.elbowL.rotation.x -= .35; }); a.talk(m); } };
  }
  { // dawn: strong enough to keep going
    const scene = new THREE.Scene(), place = places.desert(scene, 'dawn'), e = createCharacter({ ...ELIJAH, tiredness: 0, browTilt: .02, smile: .8 }); scene.add(e.root);
    sets.dawn = { scene, update(t, shot) { place.update(t); const d = (t - shot.from) * 1.05; e.root.rotation.y = shot.yaw; e.root.position.set(shot.start[0] + Math.sin(shot.yaw) * d, 0, shot.start[1] + Math.cos(shot.yaw) * d); e.pose(t, () => { walk(e, d, { stride: .66, lean: .03, arms: .42 }); e.joints.head.rotation.x -= .10; }); } };
  }

  /* ================= the verse ================= */
  { const scene = new THREE.Scene(), place = places.bible(scene, L[15].words, 'Matthew 11:28', 'World English Bible'); sets.book = { scene, update: (t) => place.update(t) }; }

  /* ================= bedroom ================= */
  {
    const scene = new THREE.Scene(), place = places.bedroom(scene), you = createCharacter({ ...CHARACTERS.YOU, batteryLevel: 2, tiredness: .7 }), z = createCharacter({ ...CHARACTERS.YOU, batteryLevel: 2, tiredness: .5, smile: .6 }), jesus = createCharacter(CHARACTERS.JESUS); scene.add(you.root, z.root, jesus.root); place.makeBlanket();
    you.root.position.set(-.86, 0, .14); you.root.rotation.y = .10;
    const phone = new THREE.Group(), glass = new THREE.MeshStandardMaterial({ color: '#0c1020', emissive: '#a9d2ff', emissiveIntensity: 1, roughness: 1 }); phone.add(new THREE.Mesh(new THREE.BoxGeometry(.078, .012, .155), new THREE.MeshStandardMaterial({ color: '#23263a', roughness: 1 }))); const scr = new THREE.Mesh(new THREE.BoxGeometry(.068, .004, .142), glass); scr.position.y = .007; phone.add(scr); scene.add(phone); phone.children[0].castShadow = true;
    const blue = new THREE.PointLight('#9cc8ff', 0, 1.6, 1.5); scene.add(blue);
    const SEAT = (t, lift) => sit(you, t, .535, .33, lift);
    you.pose(0, () => SEAT(0, .3)); const lap = handsOnLap(you), W = (x, y, zz) => you.root.localToWorld(V(x, y, zz)); you.root.updateMatrixWorld(true);
    const hold = solveArm(you, 'R', W(-.10, .83, .29), W(-.05, .86, .35), -1, -1), table = V(-1.40, .592, .12);
    const prayL = solveArm(you, 'L', W(.020, .86, .235), W(.012, .935, .255), 1, 0), prayR = solveArm(you, 'R', W(-.020, .86, .235), W(-.012, .935, .255), -1, 0);
    const put = solveArm(you, 'R', table.clone().add(V(0, .032, 0)), table.clone().add(V(-.06, .03, .05)), -1, 1), over = [...put]; over[0] -= .15; over[2] -= .06;
    const DOWN = P(17, 1) - .15, G0 = P(17) + .35, PRAY = P(17, 1) + .35; const palmPos = V(0, 0, 0);
    lie(z, .80, place.top - .02, -.42); z.joints.legL.visible = z.joints.legR.visible = false;   // under the blanket
    jesus.root.position.set(.24, 0, -1.18); jesus.root.rotation.y = -.42; const near = new THREE.PointLight('#ffd9a0', 0, 3, 1.4); near.position.set(-.10, 1.75, -.25); scene.add(near);
    sets.room = { scene, update(t, shot) {
      const asleep = !!shot.sleep, off = ease(P(17, 2) + 1.2, P(17, 2) + 1.5, t), wake = shot.sleep ? off : 0; place.update(t, 1 - wake); place.blanket.visible = z.root.visible = asleep; you.root.visible = !asleep; jesus.root.visible = !!shot.jesus; near.intensity = shot.jesus ? 1.7 : 0;
      const go = ease(G0, DOWN - .12, t), dn = ease(DOWN - .30, DOWN, t), back = ease(DOWN + .12, PRAY + .55, t), pr = ease(DOWN + .15, PRAY + .6, t), m = mouth('YOU', t);
      if (!asleep) { you.pose(t, () => { const J = you.joints; SEAT(t, .3); J.head.rotation.x += .22 - .10 * go * (1 - back) + .20 * pr; J.head.rotation.y += -.45 * go * (1 - back); J.chest.rotation.y += -.14 * go * (1 - back); J.chest.rotation.z += .05 * go * (1 - back);
          setArm(you, 'L', mixArm(lap.L, prayL, pr)); setArm(you, 'R', back > 0 ? mixArm(put, prayR, pr) : mixArm(mixArm(hold, over, go), put, dn)); }); you.talk(m); closeEyes(you, .98 * ease(PRAY + .3, PRAY + .8, t));
        you.root.updateMatrixWorld(true); }
      if (asleep || t >= DOWN) { phone.position.copy(table).add(V(0, -.015, 0)); phone.rotation.set(Math.PI, .3, 0); glass.emissiveIntensity = 0; blue.intensity = 0; }
      else { you.joints.wristR.localToWorld(palmPos.set(.034 * (1 - 2 * go), -.085, .0)); phone.position.copy(palmPos).lerp(table.clone().add(V(0, -.015, 0)), dn); phone.rotation.set(.55 + (Math.PI - .55) * go, .3 * go, 0); glass.emissiveIntensity = 1 - ease(G0 + .3, DOWN, t); blue.intensity = .55 * (1 - go); blue.position.copy(phone.position).add(V(.02, .12, .06)); }
      z.pose(t, () => { const b = Math.sin(t * 1.25); z.joints.chest.scale.z = 1 + b * .03; z.joints.head.rotation.set(.10, .16, .04); z.joints.chest.rotation.x = 0; z.joints.neck.rotation.x = .04; z.joints.ankleL.rotation.x += .9; z.joints.ankleR.rotation.x += .9; }); closeEyes(z, ease(P(17, 2) + .1, P(17, 2) + .9, t));
      z.bars[2].material.emissiveIntensity = ease(E(18) + .2, E(18) + 1.2, t); place.blanket.scale.y = 1 + .006 * Math.sin(t * 1.25);
      const mj = mouth('JESUS', t) * (shot.jesus ? 1 : 0); jesus.pose(t, () => { jesus.joints.head.rotation.x += .30 - mj * .03; jesus.joints.head.rotation.y += -.12; jesus.joints.chest.rotation.x += .07; }); jesus.talk(mj); } };
  }

  /* ================= cuts ================= */
  const cam = (p0, p1, l0, l1, x = {}) => ({ fov: 24, p0, p1, l0, l1, ...x });
  const wide = (x) => cam([-.10, 1.40, 8.0], [-.06, 1.34, 7.2], [-.02, 1.05, 0], [-.02, 1.02, 0], x), jc = (x) => cam([-.72, 1.42, 3.0], [-.68, 1.42, 2.7], [.36, 1.36, 0], [.36, 1.37, 0], x), yc = (x) => cam([.62, 1.22, 3.1], [.55, 1.22, 2.75], [-.36, .92, 0], [-.36, .94, 0], x);
  const cuts = [
    [0, 'hill', wide()], [S(1) - .45, 'hill', jc()], [S(2) - .5, 'hill', yc()], [S(3) - .5, 'hill', cam([-.35, 1.40, 3.9], [-.45, 1.40, 3.5], [.30, 1.26, 0], [.32, 1.28, 0])],
    [S(4) - .35, 'dusk', cam([-.5, 1.5, 9.5], [-.3, 1.3, 9.0], [.25, 1.15, 0], [.1, 1.15, 0], { run: 1.35, yaw: -1.0, start: [1.75, -2.6] })],
    [P(4, 1) - .2, 'dusk', cam([-.95, 1.0, 5.0], [-1.2, .95, 5.4], [.45, .98, 0], [-.30, .98, 0], { run: 1.6, yaw: -.62, start: [1.35, -1.5] })],
    [P(4, 2) - .12, 'dusk', cam([.1, 1.7, 6.6], [.05, 1.6, 6.0], [.15, 1.0, 0], [-.05, .95, -1], { run: 2.1, yaw: Math.PI + .2, start: [.75, 1.1], back: 1 })],
    [E(4) + .25, 'dusk', cam([.9, .95, 5.6], [.75, .85, 4.9], [-.02, .62, 0], [.0, .55, 0])], [S(5) - .35, 'dusk', cam([.62, .80, 3.4], [.56, .76, 3.0], [.10, .56, 0], [.10, .55, 0])],
    [S(6) - .55, 'hill', yc()], [S(7) - .45, 'hill', jc()], [P(7, 1) - .35, 'night', cam([.4, 1.7, 7.6], [.3, 1.5, 6.7], [-.05, 1.0, 0], [-.05, .88, 0], { noAngel: true })],
    [S(8) - .55, 'night', cam([.55, 1.25, 5.8], [.45, 1.15, 5.2], [-.10, .72, 0], [-.10, .68, 0])], [S(9) - .25, 'night', cam([.30, 1.05, 3.6], [.26, 1.0, 3.3], [-.22, .74, 0], [-.22, .72, 0])],
    [S(10) - .4, 'night', cam([-.75, 1.35, 2.7], [-.62, 1.20, 2.35], [-.44, .02, .60], [-.36, .02, .62])], [S(11) - .45, 'night', cam([.55, .90, 4.1], [.48, .86, 3.7], [-.02, .50, 0], [-.02, .50, 0], { eat: true, noAngel: true })],
    [P(11, 1) - .3, 'night', cam([.2, 1.5, 6.4], [.1, 1.9, 7.4], [-.05, .85, 0], [-.05, 1.15, 0], { noAngel: true })],
    [S(12) - .5, 'hill', yc()], [S(13) - .4, 'hill', jc()], [P(13, 1) - .3, 'dawn', cam([-.2, 1.1, 7.6], [-.3, 1.2, 8.2], [.1, 1.15, 0], [-.05, 1.2, 0], { yaw: -.35, start: [1.0, -2.6] })],
    [S(14) - .5, 'hill', jc()], [P(14, 1) - 1.3, 'hill', cam([.30, 1.40, 6.4], [.22, 1.34, 5.6], [.03, .96, 0], [.03, .98, 0])],
    [S(15) - 1.05, 'book', cam([.15, 3.15, 2.5], [.36, 2.75, 1.95], [.20, 0, .10], [.385, 0, .14], { fadeIn: .3, fov: 26 })],
    [S(16) - .75, 'hill', yc({ fadeIn: .3 })], [S(17) - .5, 'room', cam([-.35, 1.35, 5.0], [-.55, 1.25, 4.3], [-.95, .80, 0], [-.98, .78, 0], { fadeIn: .3 })], [P(17, 1) - .05, 'room', cam([-.42, 1.18, 3.5], [-.50, 1.16, 3.0], [-.86, .88, 0], [-.86, .90, 0])],
    [P(17, 2) - .25, 'room', cam([-.30, 1.75, 4.3], [-.38, 1.65, 3.9], [-.62, .50, -.4], [-.62, .50, -.4], { sleep: true })], [S(18) - .75, 'room', cam([-.10, 2.0, 8.0], [-.18, 1.85, 7.2], [-.22, 1.08, -.4], [-.24, 1.08, -.4], { sleep: true, jesus: true })],
  ];
  const shots = cuts.map(([from, set, c], i) => ({ ...c, set, from, to: i + 1 < cuts.length ? cuts[i + 1][0] : data.end }));
  const titles = [{ from: 0, to: S(1) - .45, y: 280, size: 76, lines: ['WHY AM I ALWAYS', 'SO TIRED?'], gold: [1] }, { from: E(18) + 1.5, to: data.end + 1, fade: .6, y: 270, size: 72, lines: ['What do you need', 'to put down tonight?'], gold: [1] }];
  return { sets, shots, titles, marks: { cuts: shots.map((s) => +s.from.toFixed(2)) } };
}
