# Paste this into the other chat: song-lyric edit rules (Sonance + Wavory + Lanzowav + Astre)

I run TikTok song-lyric accounts. From now on, every edit is made for ALL my lyric accounts:
**sonancee_, wavory_, lanzowavvvv_ and ASTRE**. That's 4 copies of every edit, identical except for the logo, @handle
and colour pair. (Before, I had dropped the Lanzowav and Astre logos. That's undone: all four accounts are back.)
The full rulebook and renderer live in my repo `lanzofocus-cmd/lanzofocusjr`, folder `lyrics/`
(`lyrics/INSTRUCTIONS.md`, `lyrics/render_lyric.py`, `lyrics/tools/`). Read `lyrics/INSTRUCTIONS.md` first.
These rules are separate from the @lanzofocusjr motivational videos (`CLAUDE.md`).

## 1. Copies, names, size
- One copy per account. Each copy has its own logo (bottom centre), @handle and two colours.
  - Sonance: logo `lyrics/assets/sonance_logo.png`, @sonancee_, BLACK #111117 + WARM BEIGE #F4EDE4.
  - Wavory: logo `lyrics/assets/wavory_logo.png`, @wavory_, DEEP PURPLE #5A189A + BRIGHT YELLOW #FFD60A.
  - Lanzowav: @lanzowavvvv_. I'll send the logo and colours if they aren't in the repo yet. Ask me.
  - Astre: ASTRE logo. I'll send the logo, handle and colours if they aren't in the repo yet. Ask me.
  - The renderer takes the brand as an argument (`sonance|wavory`). Add `lanzowav` and `astre` the same way.
- Names: `Song_Name_16x9.mp4` (Sonance), `Song_Name_Wavory_16x9.mp4`, `Song_Name_Lanzowav_16x9.mp4`,
  `Song_Name_Astre_16x9.mp4`.
- 16:9, 1920x1080, 60 fps. About 5-8 MB each (never 100 MB+). At least 17 s long; the end card can stay longer.
- Old edits sent again: just swap the watermark, unless I ask for a full remake.

## 2. Delivery
- Send edits ONE BY ONE, full effort, best timing possible. Check every edit thoroughly before sending:
  - no word late or early
  - no missing words
  - no misspellings
  - nothing lingering on screen
- Repeats (same audio uploaded twice): tell me and make it once. Two clips from the same song that overlap get merged.
- Unknown song: ask me for the name and artist. Non-English or unclear words: ask me for the lyrics and spelling.
- Lyrics: if the reference captions only show a word or two at a time, ask me to paste the lyrics.
  The lyrics I send always win, including my spelling (e.g. "apologise"). Mishears like line/lie must never get through.
- Exact words, ALL words (I / a / you / that get missed easily), including ooh/aah when sung.
- Swear words are never skipped: censor with an asterisk (b*tch, f*cking, a**).
- Two voices at once: stack both lines.

## 3. Look and style
- The background flips between the account's two colours; the text is the other colour.
- Fonts: phrases in **Fraunces** (heavy, soft); big punch words in **Anton**. No plain fonts.
- Big words are mandatory: about one big full-screen WORD per lyric line (the emotional or last word).
- Motion (matching the ASTRE / lanzowav references I sent):
  - each word glides up into place with smooth motion blur (soft blur + a vertical streak that fades as it lands); still text is sharp
  - a slow, visible WAVE runs through all lyrics letter by letter, big words included
  - a gold glint sweeps across new words
  - faint flicker, tiny beat flashes, a small background pulse
- NO glow, NO grain/static, NO rain, NO highlight bars, NO other shapes. The old kinetic.py moving-text style was rejected.
- Words appear only while sung, never early. A lyric stays until the next one starts; after a gap of more than 3.2 s,
  it leaves 2.5 s after its last word.
- When the exact same lyric line repeats, change the background colour once, not twice.
- **Beat drop:** from the drop on, the colours swap (light/dark) on EVERY kick instead of per screen.
  Run `python3 tools/kicks.py projects/<song> [--drop S]` after building the spec (and again after every auto_spec run),
  check the kicks on a plot, and pass `--drop` where the beat really drops. Songs with no kick drum get no flips.

## 4. Held notes and syllables
- Held words BUILD as they are sung, one step at a time, on the exact frame each part is sung, never removing letters:
  - `Smi -> Smii -> Smiii -> Smiiile -> Smiiilee -> Smiiileee`
  - big words build the same way: SMI -> SMII -> ... ; BA -> BAA -> BAAA -> BAAACK
- Multi-syllable words build syllable by syllable (Am -> Ambu -> Ambulance; IN -> INSIDE).
- Stretch every held word, but not too much: about 3-4 extra letters at most on one-syllable words, never off screen.
  Stop the moment the singer stops. Keep EA/OU groups together (LEEEAVE).

## 5. Intros (only if there's time)
- Odd-numbered edits: **star intro** (a sparkle that grows and spins). Even-numbered: **skull intro** (my reference skull, with the bite).
- Starts at 0:00, ends 0.2 s before the first sung word, about 1.5 s long. If the singing starts early, make it FAST so no lyric is delayed.
  If the first word is under ~0.5 s, there's no intro.
- The skull must look HIGH QUALITY and sharp: smooth, high-frame-rate frames (`assets/skull_intro_mask.mp4`,
  240 fps optical-flow frames from `tools/make_skull_mask.py`), and an encode that gives the intro extra bitrate (two-pass x264 with zones).
- The star fills the screen with the first lyric's background a couple of frames before the cut, so the cut is seamless.

## 6. Watermark and handle
- Logo at the bottom centre, tinted to the text colour. No TikTok logo, no extra star, no @handle in the logo spot.
- Handle line (@sonancee_ / @wavory_ / @lanzowavvvv_ / astre handle):
  - HALF the lyric size, at the very left of the lyric block, tight under the last line
  - only on long lyrics, and only after the lyric has finished
  - 1-3 per video (never 0, never more than 3)

## 7. End card
- "follow for more" + the logo + "Title - Artist". It comes after the last lyric, never over a sung word.
- Remove TikTok's outro jingle and end card from the audio: `python3 tools/outro_cut.py projects/<song>` (writes AUDIO_CUT;
  re-run after every auto_spec run).

## 8. Timing (biggest rule)
- Timing comes from the AUDIO only, never from the reference captions.
- Method:
  - separate the vocals with demucs
  - get word times from Whisper plus wav2vec2 forced alignment on the isolated vocals, plus vocal onsets
  - check every doubtful word on the vocal spectrogram
- Place each word at the START of its sound, never at the loudness peak (peaks read as late lyrics).
- Each word must be readable on its first frame. It glides ~0.15 s and is sharp when settled.
- Repeated sections repeat at a fixed offset; lock later rounds to round 1.
- Re-check rendered frames at every changed word, the audio offset and the ending.

## 9. Pipeline per song (from `lyrics/`)
1. Reference video -> `projects/<song>/` with `audio.wav`, `vocals.wav`, `no_vocals.wav` (demucs), `captions.txt`.
2. `text.txt` = the lyrics (the ones I sent).
3. `python3 tools/auto_spec.py projects/<song> --text-file projects/<song>/text.txt --max-words 10 --intro star|skull --title 'Title - Artist'`
4. `python3 tools/whisper_diff.py projects/<song>`: fix missing or misspelled words, then rebuild with `--reuse`.
5. `python3 tools/kicks.py projects/<song>` and `python3 tools/outro_cut.py projects/<song>`.
6. `python3 render_lyric.py projects/<song>/spec.py <brand> --preview t1,t2,...` to check the layout.
7. Render each brand: `python3 render_lyric.py projects/<song>/spec.py <brand> output/<file>.mp4`.
8. Check the frames, the size (5-8 MB) and that the audio ends cleanly, then send one by one. Commit and push.

## 10. Other
- Never post to TikTok without my OK on each post.
- Develop on the session's branch only; no pull requests unless I ask.
