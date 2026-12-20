# LanzoFocus video projects

## The user's own edits (CapCut-style exports they upload): ALWAYS smooth them (user's standing rule)
Every edit the user sends (manga/quote edits with word-by-word text, @lanzofocus watermark; NOT the generated
`video/` pipeline videos) gets this treatment without asking, now and in future sessions:
1. `pip install onnxruntime numpy` if missing, then
   `python3 -I edits/smooth_edit.py <upload.mp4> <out>_smooth60.mp4` (run it in the background with a 2 h timeout).
   It makes a constant 60 fps with RIFE 4.9 AI in-between frames (handles mixed 24/30/60 fps exports, never blends
   across cuts), adds AI motion blur (180-degree shutter), deblocks + sharpens (cas), and encodes x264 crf 11
   (~20-25 Mbps). Adaptive blur (Dec 2026): on very fast motion (shakes, whips) 2 samples showed a DOUBLE image
   (seen on a "FOCUS" shake), so frames where >3% of pixels moved get up to 6 AI sub-frames (smooth streak; slower). The model downloads itself into `edits/models/` (gitignored). CPU only: ~45 min per 13-20 s clip;
   tell the user the estimate. Several clips: run them one after another in one background command.
2. Check the result before sending: contact sheets of consecutive frames at a few moments (text must stay crisp,
   no ghosting at cuts). Also scan the source for editor glitches (e.g. a half-drawn word) and tell the user; if
   they want it fixed, patch the frames (see `edits/fix_broken_word.py`, used for the broken "must" in Dec 2026).
3. Send the file with SendUserFile and remind them to turn on TikTok's "Upload HD".
- Don't go above 60 fps: TikTok plays at most 60 fps, so 120 fps is thrown away (the user asked once; explained).
- Faster options tested and rejected: OpenVINO bf16 (AMX) is ~1.3x faster on real frames but wrong pixels on text
  edges; splitting into processes gives no gain on 4 cores. Only a GPU would be much faster (Higgsfield GPU rental
  costs credits: ask first). AI upscaling (Real-ESRGAN) is impractical on CPU (hours).

## The user's pictures (quote images / manga panels they send): upgrade them too (user's rule, Dec 2026)
- `python3 -I edits/upscale_picture.py <out_dir> 2160 img1.jpg img2.jpg ...` -> 2160x2160 square JPGs, ~1-3 min each.
  Makes every picture 1:1 (square-ish: centre crop; plain white/black background: framed on the content with the
  background extended, nothing cut; photos: centre crop), Real-ESRGAN x4plus (ONNX, downloads into edits/models/),
  then puts the real paper/wall texture back (the AI alone looks painted), cleans flat backgrounds, keeps red/colour
  accents. Check each, then SEND THEM ONE BY ONE (user asked).
- Word-by-word versions for edits (user, Dec 2026): for every quote picture THEY send (not my generated ones), upscale
  it first, then `python3 -I edits/erase_words.py <upscaled.jpg> <out_dir> "Row one words|row two words"` (rows as
  printed). Writes 00_full.jpg, then 01_minus1 (last word gone), 02_minus2 ... down to no words. Removes from the LAST
  word backwards (bottom row, right to left). The highlight under each removed word goes too (user, Dec 2026), so the
  last version is a blank page with no text at all; red underlines stay; everything else pixel-identical. ~4 min each.
  Send the original first, then each version in order, picture by picture.
- New highlighted-page quotes like their "Start scared." photos: `python3 edits/make_paper_quote.py
  edits/papers/highlight_blank.png <out_dir> "Start alone." "Line one|line two"` (2160x2160, FreeSerif Bold
  = Times-style bold, letter-spaced and slightly thinned: the user REJECTED Schola/Century; this matched their photos). Text + highlights are drawn at 60% of their photos' size (TEXT_SCALE, user zooms in on them in edits). Word-by-word sets of these (user, Dec 2026): `LF_STEPS=1` writes a folder per quote (00_full, 01_minus1 ... last =
  blank page); the highlight under each removed word goes too, everything else stays pixel-identical. `LF_START=n`
  numbers quotes from n (parallel chunks, own page/seed each). 100 quotes made Dec 2026 (no repeats): listed in
  edits/quotes_made_dec2026.txt; never reuse them. Pass ALL FOUR blank pages comma-separated
  (`edits/papers/highlight_blank.png,...blank2,...blank3,...blank4`): their 4 photos with the text painted out
  (gitignored; remake with `python3 -I edits/make_blank_page.py <their photo> <out.png>`). The user called flat
  digital versions "basic": photo() makes each look like a phone photo of the page (kept perfectly STRAIGHT: user said tilted ones look slanted; uneven light,
  soft corners, noise) and the highlighter has a chisel tip + streaks. Keep that realism. Quotes already made (Dec 2026): Start alone/tired/ugly/today,
  Nobody is coming to save you, Discipline will take you where motivation can't, Work in silence..., Your future self
  is watching, Comfort is the enemy of growth, Do it for the person you are becoming; batch 2: Prove them wrong, Don’t stop
  until you’re proud, Small steps every day, Be so good they can’t ignore you, Your only competition..., Hard work beats
  talent..., The pain you feel today..., Fall seven times..., Doubt kills more dreams..., Make yourself a priority (use curly ’).

## Making new edits in the user's style: yellow highlighter on paper (their favourite hook)
- ON HOLD (user, Dec 2026): "just stay as my helper to make my edits smoother, higher quality". Main job = smoothing
  the user's uploads (section above). Don't offer new edits; only make one if they ask again.
- ALWAYS 1:1 (square 1080x1080) for these edits (user's rule, Dec 2026): crop pictures to fit. (The generated
  `video/` pipeline videos keep their own 9:16 rule.)
- `python3 edits/make_highlighter.py out.mp4 twofaced edits/papers/textured_mauve.jpg` (quotes in `CARDS`, one line =
  one bar). True 60 fps, ~5 min render. Rules from the user: mostly this style, especially as the hook (first card);
  bars start EMPTY and ONE word pops in on every beat (first word on the song's drop); text always CENTRED.
- Later cards can be photo cards (`photo=..., focus=0..1` crop centre): a motivational photo with white italic text
  (Inter SemiBold Italic, soft shadow), one word per beat. Photos: `edits/images.txt` (45 watermark-free Pinterest
  pins the user approved: chess pawn + king shadow, lone man walking, Sisyphus; files in `edits/images/`). Paper
  `textured_mauve` (#37) is the user's pick.
- Background = a real paper photo (download the ones in `edits/papers.txt` into `edits/papers/`). The user allows
  Pinterest images WITHOUT a watermark for edits: check at full size with boosted contrast for faint watermarks before
  using one (a "grey paper" pin had a hidden one). Pinterest hosts are allowed in this environment.
- Watermark in these edits: `@lanzofocus` (as on the user's own edits), faint, under the text.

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
- Every scene gets a slow camera push-in (`CAMERA_PUSH` in `render.py`) and `build.sh` mixes a soft whoosh at
  each scene change (`tools_sfx.py`). Renders take ~5 min each.
- Batch 3 (the 50-script "master instructions" set) lives in `projects/b3_*`, outputs numbered 41–90.

1. `python3 tts/speak.py projects/<name> af_heart 0.92` (voiceover + timings).
   (For an externally made voiceover instead: save it as `voiceover.mp3`, then
   `python3 make_timings.py projects/<name> 3.0` finds the line timings from its pauses.)
2. `python3 tools_preview.py projects/<name> /tmp/sheet.jpg` renders one frame per scene to check layout.
3. `./build.sh projects/<name>` writes `output/<OUTPUT>` (16:9, voice + ducked music), ~2 min each.
   Several at once: `ls -d projects/b1_* | xargs -P 3 -I{} ./build.sh {}` (4 CPUs).
