# LanzoFocus video projects

## Voiceover
- Use the **free local Kokoro voice `af_heart`** (female, American) for every video. No Higgsfield credits.
  - `python3 tts/speak.py projects/<name> af_heart 0.92` writes `voiceover.mp3` and exact `timings.json`.
  - First time in a fresh container: `pip install kokoro-onnx soundfile` and download the two model files
    listed at the top of `tts/speak.py` (from GitHub releases, ~350 MB, not committed).
- Older videos used Higgsfield's paid male voice "Marcus" (`text2speech_v2`, variant `elevenlabs`,
  voice_id `6f98d3dd-324f-4845-8c28-c1d1647a06cd`). Only use it if the user asks again.

## Music
- Two tracks: "VYZEE – Slowed" (`video/assets/music.m4a`) and "two faced" by purc (`video/assets/music_twofaced.m4a`,
  the clean song the user sent; never use the earlier copy that had narration on it).
  Alternate them every video (odd = twofaced, even = vyzee) unless the user says otherwise: `MUSIC = "..."` in scenes.py.
- Music is cut to the beat (`tools_track.py`, called by build.sh): the video opens on the song's drop (hook), the
  song's own build-up plays before the key line, and the drop hits exactly on the line marked `drop=True` in SPEC
  (pick the video's strongest realization). Scene cuts snap to beats, frames pulse on every beat, and the drop
  gets a flash + harder pulses. Song data (drop time, BPM, loop length) lives in `SONGS` in tools_track.py:
  two faced drop 27.67 s @ 73.7 BPM; VYZEE first beat 4.41 s @ 102.6 BPM (no build-up, so it uses a one-beat dropout).
- Story-driven single films (e.g. `projects/s01_miss_your_life`, video 331) use hand-written scenes instead of the kit:
  SPEC = [(line, scene_fn, accent words)], `DROP_LINE = i` (drop lands on that line), `SILENCE = (i, j)` (music cuts to
  silence + soft heartbeat for lines i..j), `PAUSES = {i: seconds}` (longer pause after line i, read by tts/speak.py).
- If the user sends a new audio file, find its drop and BPM (onset/energy analysis), add it to `SONGS`, and use it.

## Style and format
- 16:9, 1920x1080, 30 fps. Black background with a soft centre glow, glowing white line icons and figures,
  bold uppercase captions revealed word by word, `@lanzofocusjr` watermark at bottom right. No TikTok logo.
- Background music sits under the voice, ducked, fading in and out.

## Hook (first 3 s)
- Never open on a text-only title card. New videos set
  `HOOK = hook(TITLE, "<motif>", dict(...))`: a moving visual from frame 0 (counters, crowd, figure) with the title
  slammed in word by word as a glowing boxed headline, over the song's drop.
- Second style reference (user's TikTok, clipzy.editss style): HUD stat panels with counting percentages
  ("PUBLIC APPROVAL 93%"), grey crowds with a glowing white hero, energy batteries, a wall of light between the
  crowd and "YOUR FUTURE". Kit motifs: `hud` (lbl/start/end, lbl2/start2/end2, icons thumb|thumbdown|heart|q,
  tag, cross, count), `battery`, `beam` (lbl, tags). Use them in hooks and in body scenes.
- Sample: `projects/demo_new_hook` (video 151 re-cut with the new hook + two faced).

## Pipeline (`video/`)
Each video lives in `video/projects/<name>/` with `scenes.py`, `voiceover.mp3` and `timings.json`.
Batch videos are named `projects/b<batch>_<nn>_<slug>/` and output `<nn>_<Title>_16x9.mp4`.

New videos use the scene kit (`kit.py`): `scenes.py` sets TITLE (two lines), OUTPUT and
`SPEC = [(spoken line, motif, dict(options, acc="WORDS TO HIGHLIGHT")), ..., (follow line, "follow")]`,
then `LINES, SCENES = build(SPEC)` and `FOLLOW_SUB = follow_sub(SPEC[-1][0])`. See `projects/b1_*` for examples.
Pick a motif that illustrates each line and vary them; motifs are the `m_*` functions in `kit.py`
(price, receipt, chart, coins, scale, door, brain, gauge, lock, doc, path, stairs, timeline, phone, iceberg,
network, tangle, plant, book, chairs, frame, shed, arrows, startline, bricks, map, dots, fog, mirror, cage,
shield, bubbles, quote, sticker, crowd, alone, list, progress, puzzle, compass, key, crown, sunrise,
hourglass, question, pulse, big). Add a new motif to `kit.py` when none fits.
Hand-written scenes (older videos) also work: SCENES is any list of `f(d, t, dur)` functions.
- Use the user's exact voiceover. If a script ends with a CTA instead of a "Follow LanzoFocus…" line, end the
  SPEC with `("", "follow")`: a silent follow card (default subtitle) after the spoken CTA.
- CTA lines use the `cta` motif: `dict(kind="comment" | "save" | "share", lbl="SHORT PROMPT")`.
- Every scene gets a slow camera push-in (`CAMERA_PUSH` in `render.py`) and `build.sh` mixes a soft whoosh at
  each scene change (`tools_sfx.py`). Renders take ~5 min each.
- Batch 3 (the 50-script "master instructions" set) lives in `projects/b3_*`, outputs numbered 41–90.

1. `python3 tts/speak.py projects/<name> af_heart 0.92` (voiceover + timings).
   (For an externally made voiceover instead: save it as `voiceover.mp3`, then
   `python3 make_timings.py projects/<name> 3.0` finds the line timings from its pauses.)
2. `python3 tools_preview.py projects/<name> /tmp/sheet.jpg` renders one frame per scene to check layout.
3. `./build.sh projects/<name>` writes `output/<OUTPUT>` (16:9, voice + ducked music), ~2 min each.
   Several at once: `ls -d projects/b1_* | xargs -P 3 -I{} ./build.sh {}` (4 CPUs).

## TaleBros channel
- Separate cartoon channel with three recurring characters (Rex, Theo, Jax). The full character bible is in
  `talebros/CHARACTER_BIBLE.md`: read it before writing or producing any TaleBros story, and keep every
  character's identity markers (Rex: red headband + goggles; Theo: round glasses; Jax: backward yellow cap +
  headphones) and personality consistent across videos.
- `talebros/trio_reference.png` is the official look of the three; match it (and use it as the reference image
  for any image/video generation). All three appear in every story; add filler characters only when needed.
- TaleBros videos are 9:16 cartoon shorts drawn in code with `video/talebros.py` (pycairo: Rex/Theo/Jax with
  poses + expressions, bills, speech bubbles, captions, ribbons). Example: `video/projects/tb01_vending_machine/`
  (`voices.py` records lines with Kokoro: narrator af_heart, Rex am_michael, Theo bm_george, Jax am_puck;
  `film.py` renders + mixes in ~1 min; `film.py --sheet 1.0,5.0,... out.jpg` for a contact sheet).
  Shared plumbing (voices + lip sync, keyed camera, captions, bubbles, end card, render/--sheet, sfx synth)
  is in `video/tbfilm.py`; `projects/tb03_last_slice/film.py` is the cleanest template for a new episode.
  Music: ALWAYS "two faced", kept low in the background under the voices (like #5), drop on the twist.
  Full strict style/format rules: `talebros/STYLE_REQUIREMENTS.md` (read with the bible before every episode).
  Needs `pip install pycairo` and the fonts in `video/assets/fonts/` copied to `~/.fonts` (then `fc-cache -f`).
- **Visual style (strict, from the user): HYBRID 2D characters in 3D worlds.** Rex, Theo and Jax stay simple flat
  2D cartoons (the `talebros.py` look: outlines, simple faces, 2D posing/expressions) and are never turned into 3D
  or realistic characters; the environments are always fully 3D (rooms, buildings, props, lighting, shadows, AO,
  cinematic camera moves), never flat 2D backgrounds. Template: `video/projects/tb04b_intro_hybrid/`:
  `chars2d.py` animates the 2D bros (`state(who, t)` = floor position + pose); `scene.py` builds the 3D set in
  Blender (`pip install bpy`, Cycles CPU, no EEVEE here) and stands each bro on a camera-facing card whose
  shader is a holdout for camera rays but the sprite for shadow/reflection rays, so the flat bros cast real
  shadows, reflect in the floor and get covered by props in front of them; it writes RGBA frames + card corners
  (`--pct 50 --samples 20` ≈ 9 s/frame, ~1 h for 12 s). `film.py` draws the crisp vector bros through the holes,
  then captions, freeze-frame, name tags, logo and the mix. (`tb04_intro3d/` + `bros3d.py` = old all-3D attempt,
  rejected by the user: do not use 3D characters.)

## Script builder (cutaway shorts)
- Every cutaway-short script must end with the character style rules, and renders must follow them: `cutaway-short-pro/CHARACTER_STYLE.md` in the private `lanzofocus-cmd/niche-vault` repo (add it to the session if missing). Short version: flat 2D characters that always face the camera, inside a fully 3D world. Send a test or draft before any high-quality render.
