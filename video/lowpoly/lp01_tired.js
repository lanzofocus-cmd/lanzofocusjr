// Story: YOU asks why they are always tired. Jesus answers with a question and a hand on the shoulder.
import * as THREE from 'three';
import { createCharacter, CHARACTERS } from './characters.js';
import { solveArm, ease, bump, armAngles, setArm, mixArm } from './acting.js';

export function build(scene, data) {
  const you = createCharacter({ ...CHARACTERS.YOU, batteryLevel: 1 }), jesus = createCharacter(CHARACTERS.JESUS);
  scene.add(you.root, jesus.root);
  you.root.position.set(-.40, 0, 0); you.root.rotation.y = .30;
  jesus.root.position.set(.36, 0, -.06); jesus.root.rotation.y = -.50;
  const [q, a] = data.lines, CUT1 = a.start - .50, CUT2 = a.end + .35, REACH = CUT2 + .15, LAND = REACH + 1.05;
  const env = (t) => { const f = Math.max(0, t * 30), i = Math.min(data.mouth.length - 1, f | 0), j = Math.min(i + 1, data.mouth.length - 1); return data.mouth[i] + (data.mouth[j] - data.mouth[i]) * (f - i); };
  const mouth = (l, t) => (t > l.start - .03 && t < l.end + .06 ? env(t) : 0);
  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  // YOU sits; the hands rest on the knees
  const youBody = (t, lift) => () => {
    const J = you.joints;
    J.hips.position.set(0, .468 + Math.sin(t * 1.55) * .001, -.03); J.hips.rotation.set(-.05, 0, 0);
    J.chest.rotation.x += .20 - .17 * lift; J.neck.rotation.x += .10 - .10 * lift;
    for (const [side, s] of [['L', 1], ['R', -1]]) you.plantFoot(side, s * .135, .105, .345 - (s > 0 ? .03 : 0), s * .2);
  };
  you.pose(0, youBody(0, 0)); you.root.updateMatrixWorld(true);
  const lap = {};
  for (const [side, s] of [['L', 1], ['R', -1]]) {
    const k = you.joints['knee' + side].getWorldPosition(V()), h = you.joints['leg' + side].getWorldPosition(V()), on = h.clone().lerp(k, .80).add(V(0, .115, 0)), tip = h.clone().lerp(k, 1.12).add(V(0, .085, 0));
    lap[side] = solveArm(you, side, on, tip, s);
  }
  // Jesus reaches to the near shoulder
  you.pose(LAND, () => { youBody(LAND, .8)(); }); you.root.updateMatrixWorld(true);
  jesus.pose(LAND, () => { jesus.joints.chest.rotation.x += .10; jesus.joints.chest.rotation.y += .10; }); jesus.root.updateMatrixWorld(true);
  const sh = you.joints.shoulderL, on = sh.localToWorld(V(.050, .098, .012)), tip = sh.localToWorld(V(-.085, .102, .030));
  const touch = solveArm(jesus, 'R', on, tip, -1);

  function update(t) {
    const lookUp = ease(q.words[1][1] - .1, q.words[1][1] + .7, t) * .75, settle = ease(LAND - .2, LAND + .9, t);
    const lift = Math.max(lookUp * .6, settle), sigh = bump(LAND + .5, LAND + 2.2, t);
    you.pose(t, () => {
      const J = you.joints; youBody(t, lift)();
      J.chest.rotation.x -= sigh * .035;
      J.head.rotation.x += .16 - .42 * lookUp - .10 * settle; J.head.rotation.y += .12 + .62 * lookUp; J.head.rotation.z += -.05 * lookUp;
      const m = mouth(q, t); J.head.rotation.x -= m * .035; you.talk(m);
      setArm(you, 'L', lap.L); setArm(you, 'R', lap.R);
    });
    you.smile(.75 * ease(LAND + .5, LAND + 1.3, t));
    you.bars[1].material.emissiveIntensity = ease(LAND + .45, LAND + 1.1, t) * (.95 + .05 * Math.sin(t * 2));
    if (you.lids) you.lids.forEach((l) => { l.scale.y = Math.max(l.scale.y - .16 * settle, .05); });
    jesus.pose(t, () => {
      const J = jesus.joints, sp = ease(a.start - .25, a.start + .35, t) * (1 - ease(a.end - .2, a.end + .4, t)), r = ease(REACH, LAND, t), nod = bump(q.end - .5, q.end + .35, t);
      const m = mouth(a, t);
      J.chest.rotation.x += .05 + .05 * r; J.chest.rotation.y += -.04 + .14 * r;
      J.head.rotation.x += .16 + nod * .10 - m * .03 + .04 * r; J.head.rotation.y += -.34 - .06 * r; J.head.rotation.z += .05 + .05 * sp;
      jesus.talk(m);
      // open hand while speaking, then the hand on the shoulder
      const L = armAngles(jesus, 'L'), open = [...L]; open[0] -= .30; open[2] += .10; open[3] -= 1.05 + .12 * Math.sin(t * 2.6); open[4] = -.15; open[1] += .5;
      setArm(jesus, 'L', mixArm(L, open, sp));
      const R = armAngles(jesus, 'R'), mid = [...touch]; mid[2] -= .10; mid[0] -= .10;
      const lifted = mixArm(R, mid, r); setArm(jesus, 'R', mixArm(lifted, touch, ease(LAND - .35, LAND, t)));
    });
  }
  const shots = [
    { from: 0, to: CUT1, fov: 24, p0: [-.10, 1.22, 7.2], p1: [-.06, 1.16, 6.4], l0: [-.02, .74, 0], l1: [-.02, .76, 0] },
    { from: CUT1, to: CUT2, fov: 24, p0: [-.72, 1.42, 3.0], p1: [-.68, 1.42, 2.65], l0: [.39, 1.36, 0], l1: [.39, 1.37, 0] },
    { from: CUT2, to: data.end, fov: 24, p0: [.30, 1.40, 6.1], p1: [.22, 1.34, 5.45], l0: [.03, .96, 0], l1: [.03, .98, 0] },
  ];
  return { update, shots, marks: { CUT1, CUT2, LAND } };
}
