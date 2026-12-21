# Custom 3D hook stunts (one file per video)

Each video v02..v50 gets its own hook stunt, written as `stunts/vNN.js` (classic script, loaded after scenes2.js, so
all of scenes2.js's top-level names are in scope: THREE, T, S, R, CAM, CURT, M(), gridRoom(), humanMan(), lerp, ease, io, seg, cl,
rnd, glow(), ...). Register it with `T.vNN = (P) => { ...build scene...; return (u) => { ...per-frame update using CURT... } }`
and add the file name to `stunts/manifest.json` (a JSON array of file names; keep every entry, only append).

Reference implementation: `T.gridrocket` in scenes2.js (blue wire-grid room, human man, giant props, physics, 7 camera shots,
motion blur, white-out). Human: `humanMan({skin,hair,cloth,pants,shoe,stubble})` in human.js, faces +z, feet at y=0;
`m.userData.update(CURT, mode, {recoil})` with modes stand | aim | shake | brace | limp. Add new modes inside human.js only if needed
(append, never change existing ones).

Rules
- CURT is *stunt seconds* on a fixed 10.12 s timeline (the renderer rescales real time to it). Design for 0..10.12 s.
- First 1.5 s of the 10.12 is the cold open: make it a striking, unexplained visual. The explosion/impact/payoff should land
  around 8.5-9.2 s, then a white-out 9.55-10.08 (set `S.userData.whiteFlash` 0..1) that the next scene cuts out of.
- NO hard camera cuts without motion: move/sweep the camera continuously between shots (a hard cut to an empty room looked bad).
  Never leave the subject out of frame for more than ~0.3 s. Always put something in the first frame (no black).
- Vertical 9:16 frame (1080x1920). Subject in the middle 60%. Props big (giant versions of everyday objects), physical (gravity, bounce).
- Reuse the blue grid room (`gridRoom()`), key + rim lights and `S.userData.bloom` like gridrocket, unless the story needs another
  setting (still keep the same visual quality: shadows, reflections, particles).
- Write the SFX events to `stunts/vNN.events.json`: `[["thump",1.75],["whoosh",1.9],["boing",3.4],["press",5.4],["boom",9.0]]`
  (type in thump|whoosh|boing|press|boom, time in stunt seconds). tools_hookfx.py reads it.
- `S.userData.blurN = t => (cond ? 4 : 1)` enables 4x motion-blur sub-frames in fast moments (costly: only fast moments).

Testing (cheap, do NOT render full videos; the CPU is shared with other agents)
    cd /home/user/lanzofocusjr/video/hook3d && cat > /tmp/job_vNN.json <<J
    [{"template":"vNN","params":{},"frames":316,"total":10.12,"tscale":1,"only":[0,20,45,70,100,140,180,220,260,300],"out":"/tmp/test_vNN","w":432,"h":768}]
    J
    (python3 -m http.server 8123 --bind 127.0.0.1 --directory v2 >/dev/null 2>&1 &) ; sleep 2   # skip if already running
    NODE_PATH=$(npm root -g) node render2.js /tmp/job_vNN.json 2>&1 | grep -v "GL Driver"
Then look at the JPGs (montage them with PIL, view with the Read tool). Check the first frame, the shot transitions and the payoff.
Use a different http port per agent if 8123 is busy: edit nothing in render2.js; instead just reuse the running server on 8123.
