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

## Song lyric edits (song-edit account, NOT motivational): `songedit.py`, projects `e<nn>_<slug>/`
- The user sends a song + its lyrics. The song is the soundtrack (no voiceover); every lyric word lands on its sung
  word/beat, like the references (primoxcxx-style edits). `python3 songedit.py projects/e01_slug` -> `output/<OUTPUT>`.
- `edit.py`: STYLE, FONT, SONG (file in the project dir), CLIP=(start,end), OUTPUT, LYRICS (one line per sung line).
  Markup: `/` new card, `*WORD*` full-screen punch word, line starting `!` = every word a punch word, `~` = instrumental
  notes card. Optional `[m:ss.xx]` LRC timestamp per line (song time) anchors it. Otherwise words are aligned to the
  vocal onsets (syllable DP) and snapped to the beat grid; background also flips every FLIP_BEATS (2) beats.
  Whisper word timing is used automatically if `tts/whisper/` holds the faster-whisper `small.en` model (needs
  huggingface.co, allowed in the environment; the download itself must be approved by the user).
- Writes `cards.json` (every card and word time) so timings can be checked/edited.
- Effects (song edits, `EFFECTS = False` to turn off): NO grain/static (user dislikes it), a clear but slow wave
  travelling along the text (like the reference), gold gradient + white glint sweeping
  across the text, per-frame exposure flicker, one-frame flashes on beats (every 4th beat a one-frame colour swap),
  background flips on every word, near-instant word pops. Format 16:9 1920x1080.

- Intros (`intros.py`, `INTRO = "sparkle" | "scribble"`): ONLY these two (the user disliked the others).
  `scribble` = the skull from the user's reference video itself (`video/assets/intro_skull_src.mp4`, 41 frames,
  TikTok watermark cropped off), recoloured black->burgundy, white->cream; the user wanted it 1:1, not re-drawn.
  `sparkle` = 4-point sparkle wipe. The intro runs until the first lyric (extra time = dark lead-in before the skull);
  `PREROLL = (a, b)` plays song[a:b] (an instrumental bit) before the clip to give it room. No beat flashes in intros.
- **Default skull use (user's choice): mid-song, not as an opener.** `SKULL = n` in edit.py: after lyric line n (the
  first real break in the singing, or right after the first line) the skull rises over the last words, its mouth opens, the words get pulled in and
  vanish, and it cuts straight (no fade to dark) to the next lyric. Frames 3..37 are used (through the end of the dive, the full bite), at
  1.4x speed minimum; it is sped up to fit short gaps (SKULL_GAP = 0.2 s after the last word) (`SKULL = "break"` guesses the gap; naming the line is reliable).
  Don't set INTRO when using it; one skull per edit, no sparkle version unless asked.
- Skull playback: frames 3..37 (complete animation) are stretched/squeezed to fill the window exactly (never holds/pauses), neighbouring
  frames are blended for smooth motion, and every frame is levelled to full brightness (no flicker, no fade-out).
  It finishes SKULL_END_HOLD (0.15 s) before the window ends, so the swallow fully lands before the next lyric.
- `SKULL = 0` = skull intro from frame 0, biting straight into the first lyric (trim the song's quiet start with CLIP).
- `{t}` before a word pins it to song time t (e.g. `{2.33}i {2.70}don't`); use it when the user's reference edit gives
  exact timings (read them from the reference: detect card changes frame-to-frame, then read the text off frames).
- Phrases re-centre as each word arrives (like the references).
- `PREROLL_INSTRUMENTAL = True` takes the vocals out of the pre-roll (centre cancel + bass) so a skull intro can play
  over "instrumental" before the first chosen lyric. `NOTES = False` stops auto "notes" cards (use for songs with long
  held notes). `RATE` = seconds per syllable for timestamped lines (0.27 default; ~0.5 for slow songs).
- Word timing: `vocal_env` (REPET-SIM: subtract the repeating backing track) gives vocals-only onsets for clips < 75 s.
  For exact timing, look at its onset peaks per line and pin words with `{t}`: sung words sit on an 8th-note grid and
  lines with the same melody share the same rhythm (done for Rocketeer, e03).
- **Timing QA before sending (user asked: never repeat timing mistakes):** isolate the vocals (REPET-SIM mask + inverse
  STFT) and pitch-track them (voiced = steady f0): sung phrases are the voiced stretches, gaps are the silences between.
  Place "♪♪♪" (`[m:ss] ~`) only in real gaps and only as long as the gap. songedit.py refuses to run if pins don't
  match their words or a pinned word isn't shown at its time. Always print the final card times (`DRY=1`) and compare
  them with the vocal track before rendering; then check frames of the render around every changed line.
- **Intros on every song edit, alternating: odd edits = star (`INTRO = "sparkle"`), even = skull (`SKULL = 0`)**, with
  ~1.1 s of the song's own intro before the first sung word (CLIP start), or a vocal-removed PREROLL if it starts singing.
- **Text only while it's sung:** words/cards never appear before their time (no lead in song mode). Gaps: songedit
  checks the isolated vocals (`singing()`, threshold 0.5 calibrated on Rocketeer) and puts "♪♪♪" from where the voice
  stops to the next sung word whenever a gap is mostly unsung; held notes keep their word up.
- Reference lyric edits from other creators: `python3 tools_refevents.py ref.mp4 /tmp/rN END [SENS]` prints every word
  change and writes a labelled frame sheet; read the lyric off it and pin words with `{t}` (SENS 0.15-0.2 for faint text).
  Batch E04-E12 was made this way.
- **Every song edit ends on the "follow for more" + lanzowavvvv_ logo card (CTA)**: after the last lyric (never over a
  sung word); if the clip has no room, ~2.4 s is added, with the clip's last bars (vocals removed) fading out under it.
- **Lyric QA before sending (user: check many times):** (1) dense 1/15 s frame strips of the reference
  (`/tmp` strip script: frames every 0.067 s over each line) to read every word and its first frame; (2) automated
  check that every LYRICS word appears in cards.json and no card starts before its first word; (3) side-by-side
  ref-vs-ours frames every 0.33 s. Small words (I, that, but, a, you, my, where) are the ones that get missed.
- Spotify screen recordings: lines already sung are white, upcoming black; the view scrolls once per line, so scroll
  events (row-profile shift between frames) give the line start times in lyric order.
- **No word highlights / highlight bars** (user disliked them): don't use `_word_` or `#` lines.
- Extra styling: `#` at the start of a line = phrases on a full-width highlight bar; `_word_` = highlighted word (box in
  the text colour, word cut out); punch words glow. NO rain (user disliked it, removed).

- Moving-text style (`MOTION = True`, `kinetic.py`, `@rise|@line|@two|@spin|@giant|@zoom`) exists but the **user
  rejected it: keep the old style** for all edits.
- **Voice snap (default, `SNAP_VOICE = True`):** times read from reference edits lag the voice (~0.1 s, up to 0.35 s;
  the user noticed "text is delayed"). songedit moves every pinned word to the vocal onset where it is actually sung
  (REPET-SIM vocals, onset up to 0.35 s earlier / 0.06 s later, in order). `{=t}` = exact, never snapped (use for a
  word that lands on a later syllable of a held word, e.g. PA -> {=15.66}PAPER).
- **Sync QA before sending:** (1) spectrogram of the isolated vocals with every word marker drawn on it - each marker
  must sit at the start of its syllable's harmonics; (2) cross-correlate the output audio with the song to confirm
  the expected offset (song time - CLIP start + PREROLL length); (3) the lyric completeness check.

## Kinetic-typography look (`typo.py`, shared by song edits and the `t1_*` test edits)
- **Font (user's choice, always): FONT = "serif" (Fraunces, soft heavy serif)** for every song edit's phrases
  (the user loved it in Stress Relief v3). Punch words stay Anton unless the user says otherwise.
- **SMOOTH (default ON for all song edits; user approved it, `SMOOTH = False` = old pop):** words glide up ~0.3 em into place with ease-out-expo over 0.2 s, a
  vertical motion-blur trail + soft focus that clears as they settle, the line glides to its new centre instead of
  jumping, punch words land with zoom-blur ghosts; card exits 0.07 s (shorter on very fast cards: exit <= 20% and landing <= 45% of the card). Still starts exactly on the sung frame.
- **Always the brand colours Deep Burgundy `#4B0D0D` and Warm Cream `#F5DCAB`**: background flips between them,
  text is the other colour. STYLE "burgundy" (FONT "sans" Archivo | "serif" Fraunces, punch words Anton) or "mono"
  (white page, black grotesk, left-aligned).
- **Only watermark: the user's `lanzowavvvv_` signature logo** (`video/assets/logo_lanzowavvvv.png`, transparent),
  bottom centre, tinted to the text colour (cream on burgundy, burgundy on cream, black on white). No @handle, no star.
- build.sh picks typo.py automatically when scenes.py sets STYLE. Fonts live in `video/assets/fonts/` (OFL).
- Whisper (faster-whisper small.en in video/tts/whisper, not committed) works on sung vocals only with per-line windows + that line's lyrics as initial_prompt (whole-song or prompt-less runs hallucinate); decode audio to a numpy array first (PyAV version clash). Used for E22's second half, where the reference text lagged 0.3-0.9 s.
- Snap only when the reference lags: run `python3 video/tools_whispercheck.py proj` (per-line Whisper vs our times). If the reference already matches Whisper (E23), set SNAP_VOICE = False - snapping then makes words 0.1-0.2 s early.
- singing() can mistake synth drops for vocals: if the reference shows no text in a gap (instrumental drop/outro), add `[m:ss] ~` there explicitly (E24 Poker Face drop 16.2-20.6 s).
- End card shows `Song name: <SONG_NAME>` when set in edit.py (latin letters only; transliterate Cyrillic). Look names up; if unknown, ask the user.
- Phrase-only references (text fades in per line): give LYRICS as `[s.ss] line` and run `python3 video/tools_autopin.py proj` - Whisper fills each word's time (E39-E44).
- Two lines sung at once (split-screen references, lead + backing voice): put ` ¦ ` between them in one LYRICS line; both build as stacked lines with their own (exact) pins (E50).
- `MIN_TOTAL = 17.5` in edit.py = minimum video length; the end card stays up longer if needed (user wants short versions 17 s or longer).
- **Drop-synced edits (IMPULSIVE, 5 versions):** `DROP_SONG = t` (song time of the drop) locks the beat grid onto the drop
  and fires the drop flash + hard pulses there; `INTRO_LEAD = s` makes the star intro last s seconds and end exactly on
  the first lyric (= the drop); `SKULL_DUR = s` does the same for the skull; a `[m:ss] ~` row at the clip start shows
  "♪♪♪" over the build-up before the intro. Start the audio a whole number of beats before the drop. The sparkle now
  covers the frame exactly at the end of its intro (r = 10 + 2300·ease).
- **Syllable builds (default for new song edits: `SYLLABLES = True`):** words with 2+ syllables build up while sung
  (am -> ambu -> ambulance, im -> impul -> impulsive), split by vowel groups (digraphs th/sh/ch kept together), spread
  over the word's time until the next word (max 0.9 s). Works for small phrase words and big punch words.
- **Multiple versions of one song = different parts** (hook, chorus, second drop...), never the same lines 5 times.
  Measure the tempo across the whole song (two drops must be a whole number of bars apart); set `BPM` + `BEAT_ANCHOR`
  (one known beat, song time) for an exact grid. Mid-song parts: PREROLL from the build-up instrumental ending on the
  same beat phase as the clip start (music stays on the grid). Set `STAR_WIPE = False` (old opening wipe) in skull edits.
  IMPULSIVE = The Kid LAROI "impulsive" (slowed), 112.98 BPM, drops 34.075 / 102.052 s, hook 57-67.5 s.
- Karaoke-style references (upcoming words shown grey, then lit): the grey appearance is 0.1-0.4 s EARLY - time
  words from the voice (Whisper / onsets), not from when they appear (E60).
- `video/tools_fixpins.py proj wcheck.txt eNN`: applies tools_whispercheck offsets to the pins (from cards.json, so
  after voice snap), line median for unmatched words, keeps order. Afterwards scan for words <0.1 s apart (clamp
  artifacts) and fix them by hand (batch E58-E66).
- Syllable builds show a word whole if the next word follows within 0.16 s (no half word next to the next one).
- **Intro length (user: the 2.2 s one was too slow): always ~1.5 s.** `PREROLL = (b-1.5, b)` with b on a beat of the clip's grid
  (beat phase from `beat_grid`, b = phase + k*period) and the window with the least vocals (REPET `VOICE['e']` low),
  `PREROLL_INSTRUMENTAL = True`. If a song's own instrumental break exists, use that; make the intro slightly faster/slower
  only if the break is shorter/longer. Clips that start on the first word have no earlier music: the lead-in is taken from a
  quiet stretch inside the clip (vocals removed). The user cannot send full songs (slow network): never ask for them.
- **Big words are mandatory (user asked "where are the ones with very big words?"):** every edit uses `*WORD*` punch words
  (Anton, full screen), about one per line: the emotional/last word (RIGHT, FIGHT, NIGHT, LOVE, SLEEP, BREATHE ...), not just
  small phrase text. Reference clips that show only small text still get punch words.
- Always re-run the timing QA on every edit (whispercheck + final_check + spectrogram markers + audio offset), especially when
  Whisper's per-line words spill into the next line (E67: "I'm tryna" was 0.4 s early): trust reference appearance (-0.1 s) +
  spectrogram onsets over a single Whisper pass. Web searches for lyrics rarely identify songs; spelling comes from the
  reference + Whisper.
- **Batch 9 workflow (E68-E83, tools in `video/projects/songedits/batch9_tools/`):** (1) `tools_refevents` sheets + dense strips
  (`dstrip.py`) to read every line; (2) `mk.py` builds `edit.py` from `[s.ss] line` rows (punch words as `*WORD*`) and
  `tools_autopin.py` fills word times with Whisper (works on references where full-clip Whisper fails: slowed/reverb songs);
  (3) pins -> exact `{=t}` (format `*{=t}WORD*`, normalise autopin's `{t}*WORD*`); (4) pre-roll: `findpre.py` picks the 1.5 s window
  with the least vocals whose END is `clip0 + k*beat` (so the join keeps the beat phase of the clip start), inside a natural gap
  when there is one; if the clip has a natural instrumental lead-in >= 1.5 s, set CLIP start = first word - 1.5 and no PREROLL;
  (5) QA: whispercheck, spectrogram on flagged lines, `final_check`, then `tighten.py` (moves pins 0.15-0.30 s after a vocal
  onset to onset+0.10; words >0.30 s are flagged, check by hand) BEFORE the render; `off.py` checks the audio offset
  (periodic dance loops can fool it). Reference captions can lag the voice (E79 ~0.25 s) or lead it (karaoke, E78 'breathe'
  was 1.2 s late in the caption); prefer Whisper/onsets, use the caption only when Whisper cannot hear the word.
- Videos that are a face-cam/dance with no lyric text (E71 "no hands..") or stylised word-flash AMVs with unreadable words
  (E69) cannot be done without lyrics: ask the user for the lyrics instead of guessing.
- **Background animations (experiment X1, `video/bgfx.py`, `BGFX = [(song_t0, song_t1, "kind", {opts})]` in edit.py, song time):**
  soft glowing line-art shapes behind the words in the text colour (alpha ~0.36, scale 1.5, glow, small beat pulse), each with its
  own timeline over its window: snow (whole clip), eye (blinks/looks, "catch my eye"), ripples ("recognize me?"), clock
  ("it's been a year"), stars ("Happy Christmas"), gift (wrapped then sent away), envelope + hearts ("a note saying I love you"),
  heartbreak (cracks and splits, "fool"), hearts (rising). Not drawn during the intro/skull or the follow card. Pick motifs that
  illustrate each line; add new motifs to bgfx.py (`m_<kind>(pen, tt, u, kick, opts)`). User asked to experiment; ask before making it default.
- **The intro must END BEFORE the first lyric is sung (user said so twice):** songedit.py now ends the star intro `INTRO_GAP = 0.2` s
  before the first word (default; `INTRO_DUR = first word - 0.2`, so the intro gets faster if the first word comes early) and the skull
  (`SKULL = 0`) swallows 0.17 s before it. Check frames at first_word-0.25/-0.1/0/+0.1: the intro is gone by -0.1 and the word is
  already coming in at 0. Word times for quiet/slow clips: read them from the vocal spectrogram (word starts); Whisper/snapping run
  0.1-0.3 s late.
- **The intro always starts at 0:00 (user said so)** and runs until INTRO_GAP before the first word. Do not use INTRO_LEAD to shorten it
  (that delays the start on a burgundy hold); if the first word is early the intro is simply faster.
- First words on slow/quiet clips: check the zoomed vocal spectrogram (`batch10_tools/zspec.py`, 740 px/s, pins drawn) - the first word
  must start at the first harmonic stripe. In X1 "once" was 0.06 s and "bitten" 0.12 s late by hand-placing; the 0.2 s glide-in also makes
  a word look ~0.05 s late, so put a pin ON or slightly before the visible onset, never after.
- **Batch 11 (E100-E115, `batch11_tools/`):** `tighten.py` now moves a pin that sits >0.10 s after the nearest earlier vocal onset to onset + 0.03 s
  (was +0.10, which still felt late with the glide-in). Roblox chat-bubble references: the caption lines are the lyrics; Whisper on the
  whole clip + `tools_autopin` gives usable times. Kinetic-word references (E114, E101): read words and their first frame from the
  refevents sheet, pin them with `{t}` and let voice snap move them to the onsets. Ambiguous words (E101 lyrics, E104 "lately", E110 oohs,
  E112 last word) are flagged to the user, not guessed.
- **Batch 12 (E116-E158, `batch11_tools/`):** the user re-sent the same files several times - compare audio streams first (`ffmpeg -map 0:a:0 -c copy -f md5`)
  and skip exact repeats; also compare against old songs (`dup.py`). `realign.py` re-times a project's pins from the full-clip Whisper words when the
  per-line `tools_autopin` windows match 0 words (E143, E156, E157). When Whisper garbles a Roblox/captions clip, copy the caption text from the sheet
  (user: "copy it or check Google the lyrics"). Don't build clips whose vocals are processed/unheard (E136, E153) - ask the user for timing/lyrics.

## ADDITIONS FROM THE USER'S ASTRÉ CHAT HANDOFF (added, nothing above was replaced)
- **TWO COPIES OF EVERY SONG (main rule from the ASTRÉ chat):** every song edit is made twice, identical except the watermark:
  (1) **lanzowav copy** = lanzowavvvv_ logo, (2) **ASTRÉ copy** = ASTRÉ logo. Name them `E139_Song_Name_16x9.mp4` and
  `E139_Song_Name_ASTRE_16x9.mp4`; send both with ONE preview sheet. For OLD lanzowav edits the user sends, just swap the watermark
  to ASTRÉ - do not remake the edit (saves tokens). In edit.py: `WATERMARK = "astre"` (typo.py then uses `video/assets/astre/astre_mask.png`,
  cropped to the artwork, tinted to the text colour, bottom centre ~300 px wide, end-card logo ~600 px wide). The user's original files for
  this live on branch `claude/gifted-bohr-vjg6au` under `lyrics/` (renderer `lyrics/render_lyrics.py`, `lyrics/tools/swap_watermark.py`,
  clean skull frames `lyrics/assets/skull/`, `STYLE.md`, `TILDE_RULE.md`).
- **ASTRÉ account:** the user's second TikTok account for song lyric edits (the first is lanzowavvvv_; the motivational @lanzofocusjr account is separate).
  Same placement as lanzowav: bottom centre, tinted to the text colour, no background, no @handle/star/TikTok logo. End card: "follow for more", the
  ASTRÉ logo, "Song name: Title - Artist".
- **File size: keep every video about 5-8 MB (never 100 MB+; the user cannot download big files).** The encoder is now crf 23 with maxrate 2.8 Mbps
  (a 25 s edit is ~8 MB). Long clips (40 s+) will be bigger: cut them or lower the bitrate further.
- **NO glow** (user rule): the soft glow behind big words is off by default (`GLOW = True` in edit.py brings it back). Text that is sitting still
  must look SHARP (blur only while a word is moving); no plain fonts.
- **Slow visible wave on ALL lyrics** (phrases and big words), gold glint, faint flicker, near-invisible beat flashes, small background pulse, snow only
  behind the lyrics (no other shapes), no grain/static, no rain, no highlights/bars.
- **Star intro SPINS while it grows** (not only small -> big); keep the spin slow and smooth. **Skull:** copy the user's reference skull frame for frame
  (smooth, no pause, no fade, finishes completely, recoloured, with the bite); the watermark area must not be blurred.
- **"~" syllables (TILDE rule):** a long word sung syllable by syllable shows only the part sung so far, with "~", changing on the exact frame each
  syllable is sung: `Am~` -> `Ambu~` -> `Ambulance`. Big Anton words too (`IN~` -> `INSIDE`); the partial word stays centred and big words are
  sized for the FULL word so the size never jumps. (typo.py: `syl_text` adds the "~"; ideally pin each syllable's real time.)
- **Held notes add letters:** while the end of a word is held, add one more of its last vowel every 0.3 s (`Ambulance` -> `Ambulancee` -> `Ambulanceee`),
  stop the moment the singer stops; after ~3 extra letters add "~" (`Ambulanceee~`); never run off screen (big words are sized for the longest version);
  only stretch vowels (`madeee` yes, `mindd` no -> `miiind`). In edit.py: `HOLDS = [(word_song_time, hold_start, hold_end), ...]` (song time; hold_start optional).
- Look up the song name (ask if it can't be found); don't ask for the full song; tell the user about repeats; re-check and say what you are unsure of.
- Higgsfield cannot post to TikTok by itself (each post needs the user's Submit, free plan ~1.9 credits): the user downloads and posts videos himself.
- **NO INTRO when the song already starts with singing (user, later rule; it overrides "intro on every edit" only for these songs):** if the first sung word
  is at the very start of the clip (no instrumental before it), do NOT add a star/skull intro and do NOT use a pre-roll: start straight on the lyrics
  (edit.py without INTRO/SKULL/PREROLL, `STAR_WIPE = False`). Songs with an instrumental before the first word keep the intro. First test: E159 (Dancing,
  `/tmp/.../b13`), sent in both lanzowav and ASTRE copies.
- The bitrate now adapts to the length (about 7.5 MB per video: maxrate ~ 7.5e6*8/duration - 130 kbps, between 1.1 and 2.8 Mbps).

## Batch 13/14 additions (this chat)
- **Handle line (user rule, every song edit, both copies):** every 3rd/4th lyric a small `@account` line sits BELOW the lyrics at about half the lyric
  size (fades in/out with its card), so the bottom logo can't simply be cropped off: lanzowav copy `@lanzowavvvvv_` (Lanzo), ASTRE copy
  `@lyriclooppp_` (Astre). typo.py (`HANDLE`, `handle_cards`; override with `HANDLE = "..."` in edit.py). Spelling as the user typed it - confirm if unsure.
- **Timing from the AUDIO only (user: "don't follow the timing of the video I sent"):** reference captions give the words and the order, never the times.
  Pipeline in /tmp/claude-0/b14 (copy into video/projects/songedits/batch14_tools if needed): `mk.py` (spec.json -> edit.py), `tools_autopin.py`, normalise to `{=t}`,
  `wh.py` (whole-clip Whisper -> wh.json), `fin.py` (Whisper word start -> strongest vocal onset in [W-0.16, W+0.05]; unmatched words spread between anchors),
  `fixcol.py` (words stacked <0.10 s apart are spread; pins 0.25-0.6 s off a Whisper match are moved), `snapref.py` (when Whisper garbles: rough reference times -> onsets in [t-0.3, t+0.06]),
  `audit.py` (flags stacked words, pins far from any onset, Whisper disagreements), `both2.sh` (renders lanzowav + ASTRE copy, runs `fixholds.py`).
- **Held notes grow letter by letter (`HOLDS = [(pin_time, hold_start, hold_end)]`, times must equal the word's pin; `fixholds.py` snaps them):** one letter / 0.07 s, never removes letters;
  single-syllable: FLO > FLOO > ... > FLOOOOOORR (rest of the word + doubled last letter only at the end); multi-syllable: MI, MII, MIII, MIIIDNI ... MIIIDNIIIIIIGHT; stretches the sounded vowel
  (silent final e ignored: MAAAADE), keeps EA/OU groups (LEEEAVE). Add holds where the spectrogram shows a long steady note.
- Same audio sent twice under different references (E168 = E175) and exact repeats (E160 = E102): make it once and tell the user.
- Spanish/French and unreadable captions (E161, E170): ask the user for the lyrics/spelling instead of guessing. Unknown song names: leave SONG_NAME unset and ask.
- **TikTok end sound (user: "remove the tiktok ending sound yourself in all audios"):** the reference videos end with TikTok's outro card + jingle, which is inside the extracted
  `song.m4a`. Never let CLIP run into it: find the card with `video/tools_outro.py <upload id>` (first frame with the red/cyan end-card bar, ~0.1 s late) and set
  `CLIP = (start, min(end, outro - 0.3))`. Applies to every edit, both copies (E162-E190 were re-rendered with it).
- **Handle position (user: "no space between the lyric and the @username"):** it is placed from the last line's real glyph metrics (bottom of the descenders + 3 px), left edge of the lyric block, long lyrics only.
- **Whisper anchors:** `fin.py`/`fixcol.py` now search 30 words ahead (|Whisper - pin| < 0.8/0.6 s): a hallucinated first word ("he got the velcro") no longer kills the match for the whole clip (E185/E190 matched 0-4 words before).
- **Words changed too early (user, E204+):** default `WORD_LEAD = -0.08` in typo.py now shows every word 0.08 s AFTER its pin (pins sit on/just before the vocal onset, which read as early). **Motion blur** (user: "where's the motion blur"): `MOTION_T = 0.26` - alpha still lands in 0.12 s, but the glide, vertical trail and blur (words) / zoom ghosts (big words) run 0.26 s with stronger values.
- **Swear words are NOT skipped (user: "theyre missing some words like the swear words, censor them like b*tch"):** every sung word is shown; write the censor asterisk as `§` in edit.py
  (`b§tch`, `f§ck`, `f§cking`) because `*` is punch markup; typo.py turns `§` into `*` at render time. Check the whole-clip Whisper words (wh.json) for swears the reference left out (E204 "b*tch", E183 "f*ck", E185 "f*cking").
- **Overlapping parts of one song (user rule): merge them.** If the user sends different parts of the same song and they overlap (or follow each other), stitch the audio into ONE longer
  edit (join at a shared word/onset with a ~60 ms crossfade, shift the later part's pins by the join offset, keep both parts' lyrics once). If it is exactly the same audio, make only one.
  Find the alignment with `/tmp/claude-0/stitch_find.py A B` (waveform cross-correlation; >0.8 = same master) or by shared Whisper words when the masters differ. Examples: Shake It Off E188 (+0.78 s of E214), Happier E175 + E162.
- **Forced alignment (user: "timing is still trash: some delayed, some too fast"):** word starts now come from CTC forced alignment of the lyrics against the isolated vocals
  (`/tmp/claude-0/align.py`, wav2vec2-base-960h from Hugging Face in a venv `/tmp/claude-0/aln` with torch, `HF_HOME=/tmp/claude-0/hf`; needs the user's OK to install/download). `applyfa.py` refines each aligned start to the
  strongest vocal onset in [s-0.22, s+0.03] (keeps the old Whisper pin when the two differ by > 0.6 s), sets `WORD_LEAD = 0.0`, and adds HOLDS to every word followed by a gap >= 0.55 s that is still sung.
  Whisper alone often starts a line's first word too early (segment start) - that was the "too fast". Crop the audio to the clip window before aligning long songs (E211).
- **Fewer stretched letters (user: "some extra letters are too much, it messes up the timings"):** every held word still stretches (user also: "some have no extra letters"), punch words from a 0.4 s gap, others from 0.55 s;
  caps: single-syllable words max 4 vowel letters (FLOOOOR), multi-syllable +2 per vowel group.
- **Same exact lyric repeated = ONE colour change (user):** background flips per word (min 0.42 s) except that a lyric line identical to the previous one flips once, at its start (typo.py `_lines`/`flip_t`).
- **Handle count (user: "only 1-3 watermarks on long lyrics, never 0 or more than 3"):** typo.py picks up to 3 long lyric cards that stay on screen >= 0.45 s after their last word, spread across the video; if none qualifies it takes the one phrase card that stays longest (never 0).
- **Lyrics don't linger forever:** after a gap > 3.2 s with no next lyric the card leaves 2.5 s after its last word.
- **QA before every send (user: "recheck everything like 10 times"):** `/tmp/claude-0/qa.py [--fix] proj...` compares every pin with forced alignment (fa.json), Whisper (wh.json) and the vocal onsets and flags words none of them support;
  align.py crops to [first pin - 0.6 s, last pin + 2.5 s] (a transcript shorter than the audio squeezes words into earlier singing - E211/E166/E182 failed that way); regenerate wh.json after stitching/trimming a song.
  Then check the rendered file: audio offset, cards.json vs pins, sample frames around pins, handle count 1-3, no TikTok sound at the end.

## Delivery + QA rules (user, latest batches E212-E253)
- **Send NOTHING until the whole batch is finished, then send everything at once** (both copies of every edit + one preview sheet).
- **Before sending, check every edit many times**: no word delayed, none early, no missing/misspelled words, nothing lingering. Verify every word against the vocal spectrogram
  (`/tmp/claude-0/zs.py proj t0 t1 out.png` draws pins (red) and forced-alignment starts (cyan) on the isolated vocals), the pin table (`rev.py`: pin | FA | Whisper),
  and rendered frames around the changed words. Held/long words: FA reports the END of the word, autopin/Whisper the START - decide by the spectrogram.
- **Intro only when there is time**: if the first sung word is < ~1.2 s into the clip (no room for the intro), use NO intro (`STAR_WIPE = False`, no INTRO/SKULL).
- `[t]` timestamp rows must be `[m:ss.xx]` (e.g. `[0:01.60]`); `[1.60]` is printed as text.
- Repeated sections of a song repeat at a fixed offset: measure it from the strong vocal onsets and lock the second round to the first (E213: +8.55 s).
- Re-generate HOLDS from the final pins with `mkholds.py` (the old per-pin holds go stale when pins move).

## SONANCE + WAVORY lyric edits (separate rulebook, saved from the user's handoff)
- Full rules: `INSTRUCTIONS_SONANCE_WAVORY.md` (copy of the user's handoff). The renderer, assets and tools live on branch
  `claude/jolly-bohr-91yvq3` under `lyrics/` (`INSTRUCTIONS.md`, `render_lyric.py`, `assets/sonance_logo.png`, `assets/wavory_logo.png`,
  `tools/auto_spec.py kicks.py outro_cut.py whisper_diff.py make_skull_mask.py`). Read that branch's `lyrics/INSTRUCTIONS.md` first
  (`git show origin/claude/jolly-bohr-91yvq3:lyrics/INSTRUCTIONS.md`).
- Every edit is made for 4 accounts: sonancee_ (black #111117 + beige #F4EDE4), wavory_ (purple #5A189A + yellow #FFD60A),
  lanzowavvvv_ and ASTRE (logo/handle/colours: ask the user if they are not in that branch). Names `Song_Name_16x9.mp4` (Sonance),
  `_Wavory_`, `_Lanzowav_`, `_Astre_`. 60 fps, 5-8 MB, >= 17 s. Send ONE BY ONE after checking each. The user's lyrics always win (spelling too).
- Timing: audio only: demucs vocals + Whisper + wav2vec2 forced alignment + onsets, word at the START of its sound.
- Beat drop: from the drop, colours swap on EVERY kick (`tools/kicks.py`). Held notes build letter by letter (max 3-4 extra).
- Do not paste full song lyrics into chat messages (the API blocked such output); keep lyrics inside files only.
- **Self-picked songs are dropped (user):** E251-E257 (the TikTok trending-library picks, e.g. "Millionaire") are not to be scheduled, remade or sent. Only make edits from songs the user sends.
- **Posting schedule (user):** 3 videos per account per day (12 a day), no AM/PM, numbered from Day 1; no song twice on the same day (`POSTING_SCHEDULE.md`).
