# LanzoFocus video projects

## Voiceover
- Use the **free local Kokoro voice `af_heart`** (female, American) for every video. No Higgsfield credits.
  - `python3 tts/speak.py projects/<name> af_heart 0.92` writes `voiceover.mp3` and exact `timings.json`.
  - First time in a fresh container: `pip install kokoro-onnx soundfile` and download the two model files
    listed at the top of `tts/speak.py` (from GitHub releases, ~350 MB, not committed).
- Older videos used Higgsfield's paid male voice "Marcus" (`text2speech_v2`, variant `elevenlabs`,
  voice_id `6f98d3dd-324f-4845-8c28-c1d1647a06cd`). Only use it if the user asks again.

## Sound
- Sound effects on the key moments only (stunt impacts, reveals, key numbers), via the project's `sfx.json`; no whoosh at
  every scene change. Music/score must match the topic (`MUSIC = "score"` = original synth score, `tools_score.py`).
- Open with a spoken hook almost immediately; keep wording simple and end on a question the viewer asks themselves.
- Videos about the trampoline say "trampoline", never "spring".

## Story style
- Intro (structure from the user's TikTok reference): rocket/trampoline 3D hook, then "come back is you" on black, up to the
  beat drop. When the user asks to change the animation, they mean the part after the intro: leave the intro as it is.
- The intro is rendered in Blender, free and local (`video/blender3d/intro.py`, a rigged human from Microsoft Rocketbox,
  MIT). Once per container `blender3d/fetch_assets.sh`; then `blender3d/render_intro.sh projects/<p>` (full 1080p,
  about 2 h on 4 CPUs) writes `projects/<p>/intro3d/` (not committed), which `scenes.py` shows under the captions. Render before
  `build.sh`. Preview a few frames with `intro.py --frames ... --scale 0.3`.
- From the drop: the animation style of the user's battery-explainer video, in `video/motion/` (`MOTION = "<story>"` in
  scenes.py; `build.sh` renders it): warm near-black, glowing line art, one red accent (gold for the comeback), counting
  numbers, gauges, chat screens, sliding camera, small captions, a "YOU" battery and a little glowing "you" character.
  All drawn: the user rejected ultra-realistic (AI-generated) photos.
- `motion/<story>.js` is written per video: one panel per phrase, every move tied to a word time (`cue(line, word)`).
  Preview frames: `NODE_PATH=$(npm root -g) node motion/render.js projects/<p> <story> 9.2,12.5` (after `motion/prep.py`).
- Talk to "you" ("You used to... Now you..."). No names, no studies, nothing nerdy. Male voice `am_michael` for this style.

## Music
- Drop style (user likes it big): riser, ~0.2 s near silence, boom + louder song, screen punch (`tools_viral.py`, `punch` in beats.json).
  Voice should be lively: direct it per phrase with `ACT` in scenes.py (speed, pitch, loudness, pause); voice
  `am_michael:0.55,am_fenrir:0.45`, speed 1.12, then run the project's `retime.py`.
- `MUSIC = "viral"` = the trending sound the user sent (`video/assets/music_viral.m4a`, no narrator on it), played from its start.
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

## Aspect ratio: ALWAYS 9:16 from now on (user's rule; older videos 1-333 are 16:9)
- 1080x1920, 30 fps, Shorts/Reels/TikTok. Set `FORMAT = "9:16"` in `scenes.py`; `build.sh` then exports `LF_VERTICAL=1`
  (render.py switches W,H, background glow, watermark -> top-left, vertical follow card). For previews/TTS run with
  `LF_VERTICAL=1` too. Compose every scene for vertical, never crop a horizontal scene.
- Safe areas: nothing important in the top ~200 px, the bottom ~380 px or the right ~130 px (lower half). Stage graphics
  in y 240-1100, captions at y ~1160-1540 (size 54-84, wrapped to ~920 px).
- Shorts target 50-60 s; the voice starts on frame 0 (`INTRO = 0.0` in scenes.py; the hook line is the hook), tight gaps
  (`PAUSES`), `SILENT_SECONDS` for the end card, TTS speed ~1.1. See `projects/s04_illusory_truth` (video 334).
- `kit.py` (scene kit) is NOT vertical-ready yet; kit batches must be ported (or written as bespoke films) before use.
- Output name: `<nn>_<Title>_9x16.mp4`.

## Style and format
- (16:9 notes below apply to the older videos.) 16:9, 1920x1080, 30 fps. Black background with a soft centre glow, glowing white line icons and figures,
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

## Scriptwriting rules (when LanzoFocus asks me to write the script, not when they supply it)
Updated by the user; supplied scripts are still used word for word.
- **Concept:** a real curiosity gap, surprising explanation, psychological phenomenon, counterintuitive truth, unusual
  story or evidence-based insight. One central idea per script. No generic motivation without a genuinely fresh angle.
- **Facts:** research every factual claim before writing (WebSearch via ToolSearch). Never invent studies, statistics,
  experiments or science. Keep established research separate from personal interpretation and motivational advice; don't
  force a motivational lesson onto scientific information.
- **Hook (first 1-3 s):** provocative statement, unusual question, surprising claim, contradiction or unexplained event.
  The opening visual need not show the lesson (impossible situation, mysterious event, unexpected object); reveal the
  link to the subject gradually. No generic introduction, don't explain the whole topic at once.
- **Narration:** simple, conversational, every sentence adds information, curiosity, story or payoff. Concrete examples,
  not vague motivation. No repetition, filler, fake-deep quotes or needless drama. Build to one clear realization.
- **Animation direction:** design visuals around the narration. Opening visually distinct from the explanation; every
  scene adds information or curiosity; use visual demonstrations for complicated ideas. Avoid repetitive running
  figures, generic staircases, random floating text. Give precise, followable directions.
- **Retention:** curiosity before explanation, new information throughout, pattern interrupts and reveals, cut anything
  that doesn't serve the story, never stretch to a duration.
- **Ending:** one strong takeaway that the explanation earned (not a repeat of the hook), then a natural CTA that also
  invites following LanzoFocus.
- **Before delivering, check:** compelling hook; first visual makes someone curious; opening connects naturally; every
  claim accurate and supported; explanation understandable; personal lesson justified, not exaggerated; visuals original
  and meaningful; pacing holds; memorable ending; nothing removable. Revise if any important check fails.

## Third style reference: the "stone skipping" video (user's example for the new curiosity-gap format)
Seen from frames and on-screen captions only (audio not analysed). 9:16, 720x1280, ~70 s.
- **Hook = unexplained physical scene, not the lesson:** a photoreal 3D man skips a stone across a sunset sea, slow
  motion, word-by-word captions ("When you skip a stone across sea... it sinks because...") that set up a puzzle
  ("But who slows you down? You do. Stay with me...").
- **Switch to the explanation:** hard cut to black, flat white stick figure on a cliff edge with a thin sea line; red as
  the single accent colour (key words, rings, gauge arcs, X marks). The metaphor is mapped literally: each thrown stone is
  a labelled habit (STUDY, GYM, FOOD) that skips, loses speed, sinks.
- **Visual explanations of the mechanism:** a speed gauge that drops with each bounce, a habit-strength curve that
  barely dips after one missed day with the study cited on screen, tick/cross marks for "one skip, the skip after the
  skip", comment bubbles and a phone for the social angle, small cards (SCROLL / SEMESTER, GAMES / WEEKEND).
- **Caption style:** big bold headline words (some red, some outlined), small lowercase connective captions, short
  lines revealed word by word, lots of pattern interrupts (spotlight, rings, camera lurches).
- **Ending:** a concrete, small action ("1 hour of studying. 1 workout. That's all it takes to pick up speed again"),
  then the opening metaphor resolved (a stone with speed bounces again).
- The sample has another account's watermark; we never copy it (ours is @lanzofocusjr). Format is vertical; ours
  stays 16:9 unless the user asks for 9:16.
- Any study or physics claim used in our own version must be looked up and cited accurately first.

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
- Every scene gets a slow camera push-in (`CAMERA_PUSH` in `render.py`). Renders take ~5 min each.
- Batch 3 (the 50-script "master instructions" set) lives in `projects/b3_*`, outputs numbered 41–90.

1. `python3 tts/speak.py projects/<name> af_heart 0.92` (voiceover + timings).
   (For an externally made voiceover instead: save it as `voiceover.mp3`, then
   `python3 make_timings.py projects/<name> 3.0` finds the line timings from its pauses.)
2. `python3 tools_preview.py projects/<name> /tmp/sheet.jpg` renders one frame per scene to check layout.
3. `./build.sh projects/<name>` writes `output/<OUTPUT>` (16:9, voice + ducked music), ~2 min each.
   Several at once: `ls -d projects/b1_* | xargs -P 3 -I{} ./build.sh {}` (4 CPUs).

## Shorts pipeline v2 (videos 336-385, the 50-script set)
- Voice: house "natural" voice `af_alloy:0.65,af_heart:0.35`, speed 1.3 (`LF_VERTICAL=1 python3 tts/speak.py projects/<p> ... natural`). Music: two faced.
- `video/vkit.py` is the data-driven 9:16 kit: each `projects/vNN_*/scenes.py` holds `RAW` narration + `CFG` (stunt template + params)
  and ends with `make(RAW, CFG, INTRO)`. Scripts are in `video/scripts/scripts_*.md` (◐ facts need checking before filming).
- Cold open (`INTRO=1.5`) + hook = real 3D rendered with three.js in headless Chromium (free): `video/hook3d/`
  (`make_hooks.py` -> `render2.js` + `v2/scenes2.js`; needs `python3 -m http.server 8123 --bind 127.0.0.1` in `hook3d/v2`;
  v2/assets (Xbot.glb + HDRs from three.js r160 examples), `jsm/` and `three.module.js` are gitignored and must be re-downloaded).
  Templates: projectile, crowd, repeat, tower, gauge, doors. Frames -> `projects/<p>/hook3d/` (ignored), pasted+graded in `vkit.make_hook`.
- Intro must look like a different channel (photographic backplate, no brand colours), then cut to the brand-style explanation cards.
- Queue: `/tmp/build_ready.sh` pattern (build each project once its hook3d/flash.json exists, xargs -P 3). Build ~3 min/video.

## Gemini (extra AI reviewer, "eyes and ears")
- `video/tools_gemini.py`: Google Gen AI SDK, default Gemini Developer API mode (`genai.Client(api_key=...)`, host
  generativelanguage.googleapis.com). Key = Google AI Studio key (`AIza...`, aistudio.google.com/apikey, free, no billing) only from
  env `GEMINI_API_KEY`; the SDK sends it as `x-goog-api-key` (never Bearer, never printed). Default model `gemini-2.5-flash`
  (override `GEMINI_MODEL`). `pip install google-genai`. Test: `python3 video/tests/test_gemini.py`.
  Review a clip (picture + sound): `python3 video/tools_gemini.py --video output/x.mp4 "..."`.
- `AQ.` keys are Vertex AI Express Mode and returned "requires billing" for the user's project, so they are not used.
- The key is an environment variable in the environment settings. The old "Gemini API key" network secret for this host injects a
  Bearer header; delete it once the AIza key works.

## Character style for the cutaway shorts: 2D characters in a 3D world (user's rules, apply to every shot)
Replaces the earlier "real 3D toon model" rules.
1. The world is fully 3D: rooms, machines, props, lights, shadows. Give 3D objects cartoon outlines so they match the characters.
2. Characters are flat 2D drawings that match the character sheet. Never model them in 3D. Flat colors, one soft shade, bold dark outline, 100% solid.
3. Each character stands on a card that always turns to face the camera (billboard), with feet locked to the floor or hips locked to the seat.
4. Fake head turns: slide the eyes, brows, mouth and hair a little across the round head toward where the character looks, moving more than the head outline does. Do the same as the camera moves around them.
5. Depth: desks, doors, rails and walls in front must cover the character. Characters scale with distance, cast a contact shadow on the set and take on a little of the room's light color.
6. Animate the drawing: blinks, expressions, bending stick arms and legs, squash and stretch, poses changing on the words.
7. Camera never sits still: push in, orbit, tilt, follow. Cut or whip on the key word. Blur the far background.
8. One short caption at a time, lower middle, white with black outline.
9. Show a 5-second test first, then a full draft, before any high-quality render.
10. Crew use real equipment (hands on controls, eyes on sights), and after each use show a first-person shot of what they see. Same world, no unrelated rooms, no empty posing. X-ray/glass on objects only; captions never over a face.
Still valid from the earlier rules: faces visible and never blocked; one clear action per line; hands on the controls, no floating; see-through (about 20%) only on the machine, never on people; move in close when the voice names a person or part.
- See-through look (approved): parts covering what is being explained fade to about 20%, inside parts stay solid and detailed, only the active part glows.
- English voice for new "Peel It Open" videos (user's choice, 25 Dec 2026): the user's own voice, copied locally and free with
  Chatterbox Turbo (`ChatterboxTurboTTS`, CPU, `norm_loudness=False`, reference = the user's English recording). Make 2-3 takes per
  line and check the words with a recogniser. Videos finished or approved before that keep their voice. Tagalog: the user's voice
  through VoxCPM2 (Chatterbox garbles Tagalog). Never commit or upload the recordings; use the voice only for the user's own videos.
- Every video gets an English and a Tagalog version. Tagalog voice: ElevenLabs "Ramon" (recorded by the user), 1.1x with natural pauses.

## Gravity and movement (user's rules, 24 Dec; apply to every video)
Keep the same quality, models, characters, camera style, voice, captions and approved shots. Improve motion only; never simplify a model.
1. WEIGHT: everything heavy starts slowly, stops with a lean or dip, and settles with a small bounce. Nothing moves at a constant robotic speed or stops instantly.
2. CONTACT: feet, seats, wheels and objects stay touching their surface. Nothing floats, slides or passes through anything.
3. MOTION THAT MATCHES: wheels, tracks, gears and propellers turn at the speed the thing actually travels. The ground, water, clouds or background moves past to match.
4. BUMPS AND FORCES: vehicles bounce with their suspension. Water rocks and pushes. Falling things speed up, hit, bounce and settle.
5. FOLLOW-THROUGH: a moment after the main body moves, loose things follow: hair, scarves, hats, cables, hanging straps, liquids.
6. PEOPLE: characters stay flat 2D facing the camera, but lean, brace, squash and stretch with every start, stop, bump and hit, and their faces react.
7. TRACES: show what movement leaves behind, such as dust, footprints, tire marks, splashes, bubbles, smoke and sparks.
8. IMPACTS: add recoil, flying pieces, a short camera shake and a matching sound, only on real hits.
9. LIVELINESS: something is always moving, but the key part being explained stays clear and easy to see.
Order: first a 5-second test of the shot with the most movement; after the user approves it, the full draft; then high quality.
