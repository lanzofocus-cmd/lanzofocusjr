# EVERYTHING FROM MY ASTRÉ CHAT (to combine with my lanzowav chat)

## 0. MAIN RULE: TWO COPIES OF EVERY SONG
Every song I send gets made **twice**, as the same edit:
1. **lanzowav copy:** lanzowavvvvv_ watermark.
2. **ASTRÉ copy:** ASTRÉ logo watermark.

Everything else is identical in both copies: lyrics, timing, colours, fonts, motion, intro and audio.
Only the watermark changes: the bottom-centre logo and the big logo on the end card.
- Name them e.g. `E139_Song_Name_16x9.mp4` and `E139_Song_Name_ASTRE_16x9.mp4`.
- Send both, with one preview sheet.
- If I send old lanzowav edits, just swap the watermark to ASTRÉ. Don't remake the edit, to save tokens.

## 1. The ASTRÉ account
- It's my second TikTok account for song lyric edits. It's separate from my main @lanzofocusjr motivational videos.
- Name and logo: **ASTRÉ**. I uploaded the logo PNG. In the repo it's `lyrics/assets/astre_logo_src.png`,
  and the mask version is `lyrics/assets/astre_mask.png`.
- Watermark placement is the same as lanzowav: bottom centre, tinted to the text colour, no background,
  and no @handle, star or TikTok logo.
- The end card shows "follow for more", then the ASTRÉ logo, then "Song name: Title - Artist".

## 2. My style and rules (the same for both accounts)
**Format**
- 16:9, 1920x1080, 30 fps.
- Every video is at least 17 s.
- My network is slow: send small groups with a preview sheet first.
- Keep files small, about 5–8 MB. Never 100 MB+, because I can't download those.
- Several versions of one song use different popular parts.

**Colours**
- Only Deep Burgundy `#4B0D0D` and Warm Cream `#F5DCAB` (the Savage Love colours).
- The background flips between them, and the text is always the opposite colour.
- Flip at most every ~0.42 s.

**Fonts**
- Fraunces for the lyric lines, always.
- Anton for big full-screen single words. This is mandatory, about one per line.

**Motion**
- Words glide up with a motion-blur trail and soft focus.
- The line slides when it re-centres.
- Big words zoom in with a blur trail.
- Words start slightly before the sung sound, never late.
- No pop-in, and no rise, spin or giant moving text (I rejected those styles).

**Effects**
- A slow visible wave on ALL lyrics.
- A gold glint.
- A faint flicker.
- Near-invisible one-frame beat flashes and a small background pulse.
- Snow only, behind the lyrics.
- NO grain or static, NO rain, NO highlights or bars, and no glow.

**Intros**
- Star intro for odd edits, skull intro for even edits.
- The intro starts at 0:00 over the instrumental, lasts about 1.5 s and ends about 0.2 s before the first lyric.
  It never delays the lyrics.
- If the song has no instrumental before the first word, use a quiet instrumental part of the same song,
  with no vocals, ending on a beat.
- **Star:** it SPINS while it grows, not just small to big. Keep the spin slow and smooth.
- **Skull:** copy my skull reference video frame for frame: smooth, no pause, no fade, it finishes completely,
  recoloured, with the bite. The watermark area must not be blurred.
  (The clean frames are in `lyrics/assets/skull/`. They came from my reference clip with the TikTok logo removed.)

**Lyrics**
- Frame-perfect, checked many times.
- Include ALL words. Small words are the ones that get missed.
- Use real lyrics and real spelling, and censor swears (f*ck).
- ♪♪♪ only in real instrumental gaps, and only as long as the gap.
- Never show text early.
- Don't ask me for the full song.

**Other**
- Keep the old style unless I say otherwise.
- Re-check your work and tell me what you're unsure of.
- Don't make me re-send files, and tell me if something is a repeat.
- Look up the song name. If it can't be found, ask me.

## 3. "~" syllables and held notes (new rule)
1. **Syllables:** when a long word is sung one syllable at a time, show only the part sung so far, with "~":
   `Am~` → `Ambu~` → `Ambulance`. Change it on the exact frame each syllable is sung.
   Big Anton words do this too (`IN~` → `INSIDE`), and the partial word stays centred.
2. **Held notes:** while the end of a word is held, add one more of its last letter every 0.2–0.4 s (0.3 s works):
   `Ambulance` → `Ambulancee` → `Ambulanceee`. Stop the moment the singer stops holding it.
3. **Very long holds:** after about 3 extra letters, put "~" at the end (`Ambulanceee~`), or add a letter or two more.
   Never run off screen: size big words so the longest version still fits.
   Only stretch letters that can be held, like vowels: `madeee` works, `mindd` doesn't.
4. Everything stays frame-perfect and never early.

## 4. Earlier preferences from this chat (for context)
- I don't like blur on the text sitting still. It must look sharp.
- I don't like plain fonts.
- The star spin was too fast at one point, so keep it slow.
- I tried a navy/red version and a forest/cream version, then went back to burgundy/cream for good.
- Higgsfield can't post to TikTok automatically. Each post needs me to submit it, and I have 1.9 credits on the free plan.
  So I download the videos and post them myself.

## 5. Work so far (ASTRÉ)
| # | Song | Intro | Status |
|---|------|-------|--------|
| L01 | "they tell me that I'm special… lost in the facade" | star | Waiting on me: the song name, the words at ~16.7–17.7 s (caption showed "take c…"), and an instrumental part for the intro. Its project file is still in the old format. |
| L02 | Shut Up and Dance – WALK THE MOON | skull | Done. The skull is 1:1 from my clean reference. |
| L03 | "When evening falls… far away from the wreck we made" | star | Done, with the ~ syllables and held letters. Song name unknown, so ask me. Unsure: "swing" or "swim", and whether a "least" is missing. The intro uses the first 2 beats with the voice cancelled. |
| E137 Savage Love, E133 Me And My Girlfriend, E106 Emergency, E73 Loosen You, E72 Just The Way You Are | old lanzowav edits | – | Watermark swapped to ASTRÉ, done. |

## 6. Where the files are (repo `lanzofocus-cmd/lanzofocusjr`, branch `claude/gifted-bohr-vjg6au`)
- `lyrics/render_lyrics.py` is the renderer.
  - Run `python3 render_lyrics.py projects/<name> --preview t1,t2,...` for a preview sheet.
  - Run `python3 render_lyrics.py projects/<name> --jobs 4` for the full video, written to `lyrics/output/`.
  - To make the lanzowav copy, point `LOGO` at the lanzowav logo mask.
- `lyrics/projects/<name>/song.py` holds one song. Its settings:
  - `SOURCE`, `OUTPUT`, `SONG_CREDIT`, `AUDIO_START`/`AUDIO_END`, `BPM`/`BEAT0`.
  - `INTRO` ("star"/"skull") and `INTRO_LEN`.
  - Optionally `INTRO_AUDIO` and `INTRO_AUDIO_FX`.
  - `LINES = [(sung time, "text with ONE big WORD", [time of each word]), ..., (end, None)]`
  - A word's time can be `t`, or `(full-word time, hold end, [(time, "partial"), ...])` for the ~ syllables and held letters.
- `lyrics/tools/swap_watermark.py` swaps a lanzowav watermark for ASTRÉ in a finished video:
  `python3 tools/swap_watermark.py in.mp4 out.mp4`.
- `lyrics/STYLE.md` is the style rules, and `lyrics/TILDE_RULE.md` is the ~ rule.
