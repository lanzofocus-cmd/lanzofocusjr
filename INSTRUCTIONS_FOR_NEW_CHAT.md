# Lyric-edit instructions (everything you told me), for pasting into a new chat

## 0. What this is
You run two TikTok song-lyric accounts, **lanzowavvvv_** ("Lanzo") and **ASTRÉ**. You send reference videos (Roblox chat-bubble clips, kinetic-text clips,
Spotify screen recordings, lyric videos). For each one I make a kinetic-typography lyric video: **16:9, 1920x1080, 30 fps**.
(Your separate motivational account @lanzofocusjr has its own rules in CLAUDE.md; this file is only the song-lyric edits.)

## 1. Always TWO copies of every edit
- Copy 1 = **lanzowavvvv_ logo**, copy 2 = **ASTRÉ logo**. Identical except the watermark.
- Names: `E139_Song_Name_16x9.mp4` and `E139_Song_Name_ASTRE_16x9.mp4`. One preview sheet for both.
- Old lanzowav edits you send again: just swap the watermark to ASTRÉ, do not remake them.
- File size about 5-8 MB per video (never 100 MB+). Videos at least 17 s long (the end card stays longer if needed).

## 2. Delivery rules (latest)
- **Send NOTHING until the whole batch is finished, then send everything at once.**
- **Check every edit many times (you said "100 times") before sending**: no word delayed, none too early, no missing words, no misspellings, nothing lingering.
- **Only use an intro if there is time for it.** If the song starts singing right away (first word under ~1.2 s), use NO intro.
- Tell you about repeats (same audio sent twice); make it once. If you send different parts of one song that overlap, merge them into one longer edit.
- Spanish/French/other-language or unreadable songs: ask you for lyrics/spelling instead of guessing. If a song name is unknown, leave it off and ask.

## 3. Look and style
- Brand colours only: **Deep Burgundy #4B0D0D** and **Warm Cream #F5DCAB**. Background flips between them, text is the other colour.
- Fonts: phrases in **Fraunces (serif)**, big punch words in **Anton**. No plain fonts.
- **Big words are mandatory:** about one `*WORD*` per lyric line (the emotional/last word), full screen.
- Smooth motion: words glide up into place with motion blur while moving; text that sits still must be SHARP. A slow, clearly visible wave runs through all lyrics, gold glint, faint flicker, tiny beat flashes, small background pulse.
- NO glow, NO grain/static, NO rain, NO highlights/bars, NO word highlights, NO other shapes (snow only behind lyrics is allowed). The moving-text style (kinetic.py) was rejected.
- Words appear only while they are sung (never early). A lyric stays on screen until the next one starts; after a long gap (>3.2 s) it leaves 2.5 s after its last word.
- When the same exact lyric line repeats, change the background colour **once**, not twice.
- Swear words are **never skipped**: show them censored with an asterisk (b*tch, f*cking, a**).

## 4. Held notes and syllables
- **Syllable builds:** a long word shows only the part sung so far with "~", changing on the exact frame each syllable is sung (Am~ -> Ambu~ -> Ambulance; big words too: IN~ -> INSIDE).
- **Held notes get extra letters**, added one at a time, never removed (FLO -> FLOO -> FLOOO -> FLOOOOR; MIDNIGHT -> MIIIDNIIIIIIGHT). Stop the moment the singer stops. Only stretch the sounded vowel, keep EA/OU groups (LEEEAVE), ignore a silent final e (MAAAADE).
- Every held word is stretched (you said some had none), but not too much (you said some were too long and messed up the timing): single-syllable words max about 4 vowel letters; never run off screen.

## 5. Intros (only when there is time)
- Odd-numbered edits: **star** intro (sparkle wipe, it also SPINS while it grows). Even-numbered edits: **skull** intro (your reference skull, frame for frame, recoloured burgundy/cream, with the bite).
- The intro starts at 0:00 and ends **0.2 s before the first sung word** (never over it). About 1.5 s long (the 2.2 s one was too slow).
- If the song's first word comes at the very start: **no intro at all**.
- Skull can also be used mid-song after a lyric line when you ask.

## 6. Watermark and handle
- Bottom centre logo, tinted to the text colour (cream on burgundy, burgundy on cream). No TikTok logo, no star, no @handle in the logo spot.
- **Handle line** under the lyrics: `@lanzowavvvvv_` on the Lanzo copy, `@lyriclooppp_` on the ASTRÉ copy. About half the lyric size, at the very left of the lyric block, tight under the last line (no gap), fixed (does not move), only on long lyrics, only after the lyric has finished and until it changes.
- **Only 1-3 handles per video** (never 0, never more than 3).

## 7. End card
- "follow for more" + the logo + `Song name: Title - Artist` (look the name up; if unknown ask you). Every edit ends on it, after the last lyric, never over a sung word.
- **Remove the TikTok ending sound/outro card** from every audio (cut the clip about 0.3 s before the outro).

## 8. TIMING (your biggest rule)
- **Timing comes from the AUDIO only, not from the reference video** (reference captions give the words and order, never the times; they lag or lead the voice).
- Words must land exactly on the sung word: not delayed, not early, not stacked on top of each other.
- Method I use: Whisper words + CTC forced alignment of the lyrics against the isolated vocals + vocal onsets, then **verification on the vocal spectrogram** (red = my word start, cyan = forced alignment) for every doubtful word.
  For held words the aligner reports the END of the word and Whisper/autopin the START: decide on the spectrogram.
- Repeated song sections repeat at a fixed offset: measure it from strong onsets and lock round 2 to round 1 (E213: +8.55 s).
- `[t]` timestamp rows must be written `[m:ss.xx]` (e.g. `[0:01.60]`), otherwise they print as text.
- Re-check rendered frames at every changed word; check the audio offset; check the end (no TikTok sound).

## 9. Lyrics rules
- Use the exact words of the song; include ALL words (small words I/a/you/that are the ones that get missed). Include "ooh/aah" etc. when sung.
- Multiple parts of one song: different parts, never the same lines five times; overlapping parts are merged.
- Two voices at once: both lines stacked.

## 10. Other work you asked for (done)
- Two different animated 16:9 account backgrounds: Lanzo = burgundy nebula/planet "logo in space", ASTRÉ = indigo hyperspace (not the same identity).
- Free local voice for the motivational videos: Kokoro `af_heart`.

## 11. Open questions I still need from you
- Spanish/French/Portuguese/Tagalog clips: E161, E170, E203 (Tagalog), E213 spelling (Portuguese).
- Song names: E221, E222, E224, E225, E230, E232 and several of the newest clips.
- E224 lyrics (the captions do not match what is sung).
- E180 first line ("have" or "ain't"); E210 last two lines; confirm the handle spellings.

## 12. Status when this file was written
- Re-done and checked on the spectrogram (sent earlier, will be re-checked and re-sent in the final batch): E212, E213, E220, E221, E222, E223, E225, E226, E227, E230, E231, E232; E229 re-done, not yet sent.
- Still to finish: the backlog E176-E219 (28 edits) and 15 new clips (audio_2 ... audio_16). They are being timed one by one; everything will be sent at once when finished.
