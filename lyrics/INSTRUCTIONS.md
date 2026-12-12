# Song-lyric edits (wavory_ / sonancee_) - standing instructions

Two TikTok song-lyric accounts, wavory_ and sonancee_. The user sends reference videos; each becomes a
kinetic-typography lyric video, 16:9, 1920x1080, 60 fps. (The @lanzofocusjr motivational account has its own rules
in ../CLAUDE.md; this file is only the song-lyric edits.)

Renderer: `python3 render_lyric.py projects/<song>/spec.py sonance|wavory output/<file>.mp4`
(`--preview t1,t2,...` writes a contact sheet instead). Timings and screens live in `projects/<song>/spec.py`.

## 1. Always TWO copies of every edit
- Sonance copy: Sonance logo (`assets/sonance_logo.png`), @sonancee_ handle, black/beige.
  Wavory copy: Wavory logo (`assets/wavory_logo.png`), @wavory_ handle, purple/yellow.
  Identical apart from logo, handle and colours. NOT the ASTRE or lanzowavvvv_ logos any more.
- Names: `E139_Song_Name_16x9.mp4` (Sonance) and `E139_Song_Name_Wavory_16x9.mp4`. One preview sheet for both.
- Old lanzowav edits sent again: just swap the watermark (unless the user asks for a full remake).
- About 5-8 MB per video (never 100 MB+). At least 17 s long (end card stays longer if needed).

## 2. Delivery
- ONE BY ONE, full effort, best timing possible.
- Check every edit many times before sending: no word delayed, none early, none missing, no misspellings,
  nothing lingering.
- Intro only if there is time: first sung word under ~1.2 s -> NO intro.
- Report repeats (same audio twice) and make it once; overlapping parts of one song get merged.
- Non-English or unreadable songs: ask for lyrics/spelling. Unknown song name: leave it off and ask.

## 3. Look and style
- Colours: Sonance BLACK #111117 + WARM BEIGE #F4EDE4; Wavory DEEP PURPLE #5A189A + BRIGHT YELLOW #FFD60A.
  Background flips between the two, text is the other colour.
- Fonts: phrases in Fraunces (heavy, soft), big punch words in Anton. No plain fonts.
- Big words mandatory: about one WORD per lyric line (the emotional/last word), full screen.
- Motion (match the ASTRE / lanzowav references the user sent):
  - every word glides up into place with SMOOTH motion blur (soft gaussian blur + vertical streak that fades
    out as it lands); text that sits still is SHARP;
  - a slow, clearly visible WAVE runs through all lyrics, letter by letter (each letter on a travelling sine
    baseline), big words included;
  - gold glint sweeping across new words, faint flicker, tiny beat flashes, small background pulse.
- NO glow, NO grain/static, NO rain, NO highlight bars, NO other shapes (snow only behind lyrics is allowed).
  The old moving-text style (kinetic.py) was rejected.
- Words appear only while sung (never early). A lyric stays until the next starts; after a gap > 3.2 s it leaves
  2.5 s after its last word.
- BEAT DROP: from the drop on, the colours swap (light <-> dark) on EVERY kick instead of per screen.
  After the spec is built run `python3 tools/kicks.py projects/<name> [--drop S]` (kicks = sharp rises of the
  30-130 Hz band of no_vocals.wav; check them on a plot and pass --drop where the beat really drops). It writes
  DROP/KICKS into spec.py (re-run it after every auto_spec run). Songs with no kick drum get none.
- Same exact lyric line repeating: change the background colour once, not twice.
- Swear words are never skipped: censor with an asterisk (b*tch, f*cking, a**).

## 4. Held notes and syllables
- Held words BUILD as they are sung, one step at a time, on the exact frame each part is sung, never removing
  letters. User's example:
  `Smi -> Smii -> Smiii -> Smiiile -> Smiiilee -> Smiiileee`
  i.e. show the word up to the sung vowel, add vowel letters while it is held, complete the word when the
  ending is sung, and if the note keeps going, stretch the final letter. Same for big words
  (SMI -> SMII -> SMIII -> SMIIILE -> SMIIILEE -> SMIIILEEE; BA -> BAA -> BAAA -> BAAACK; HEA -> HEAA -> HEAART).
- Multi-syllable words build syllable by syllable the same way (Am -> Ambu -> Ambulance; IN -> INSIDE).
- Every held word is stretched, but not too much: single-syllable words about 3-4 extra letters max; never run off
  screen. Stop the moment the singer stops. Keep EA/OU groups (LEEEAVE).

## 5. Intros (only when there is time)
- Odd-numbered edits: star intro (sparkle that grows and spins). Even: skull intro (reference skull, with the bite).
  References and frame-by-frame notes: ../video/assets/lyric_intros/.
- Starts at 0:00, ends 0.2 s before the first sung word, about 1.5 s long. Skull can also be used mid-song on request.
- If the singing starts early, the user still wants an intro when it fits: make it FAST (e.g. star in 0.57 s,
  WYW edit) so it ends 0.2 s before the first word and no lyric is delayed. The star fills the screen with the first
  lyric's background (same shading) a couple of frames before the cut, so the cut is seamless.

## 6. Watermark and handle
- Bottom-centre logo, tinted to the text colour. No TikTok logo, no extra star, no @handle in the logo spot.
- Handle line under the lyrics (@wavory_ / @sonancee_): about half the lyric size, at the very left of the lyric
  block, tight under the last line, fixed, only on long lyrics, only after the lyric has finished, until it changes.
- 1-3 handles per video (never 0, never more than 3).

## 7. End card
- "follow for more" + the logo + "Title - Artist" (look it up; if unknown ask). After the last lyric, never over a
  sung word. Remove the TikTok ending sound/outro card (cut ~0.3 s before it).

## 8. Timing (biggest rule)
- Timing comes from the AUDIO only, never from the reference captions.
- Method: demucs vocals -> Whisper words + wav2vec2 CTC forced alignment of the lyrics on the isolated vocals +
  vocal onsets -> verify every doubtful word on the vocal spectrogram. Held words: aligner reports the end,
  Whisper/onsets the start; decide on the spectrogram.
- Place every word at the START of its sound (backtracked vocal onset = beginning of the consonant/energy rise),
  NOT at the loudness peak: peaks are 0.03-0.08 s late, which reads as delayed lyrics. Never move a word later than
  its sound start. Audit script compares each word with the aligner and onsets and flags late ones.
- A word must be readable on its first frame: it starts at 75% opacity with only light blur, glides ~0.15 s
  (quartic ease), sharp when settled. Sub-pixel placement everywhere (no 1-px stepping); phrases and big words
  glide smoothly to their new centre when a word or letter is added.
- Repeated sections repeat at a fixed offset: measure it from strong onsets and lock later rounds to round 1.
- `[m:ss.xx]` format for timestamp rows. Re-check rendered frames at every changed word, the audio offset and the end.

## 9. Lyrics
- ALWAYS look the song's lyrics up online (web search) and recheck every word's spelling against them before
  rendering; lyrics the user sends win (their spelling too, e.g. apologise). Mishears like line/lie must not pass.
- Exact words, ALL words (I/a/you/that get missed), include ooh/aah when sung.
- Different parts of one song are different parts; overlapping parts merged. Two voices at once: both lines stacked.

## Skull intro (even edits)
- `INTRO = dict(kind="skull", end=<first word - 0.2>)`. Frames come from `assets/skull_intro_mask.mp4` (the E190 reference with
  the ASTRE logo removed; rebuild with `tools/make_skull_mask.py`). The skull is drawn in screen 0's background colour on
  the text colour, time-resampled to end at `end`, then hard-cuts to the first lyric screen.
