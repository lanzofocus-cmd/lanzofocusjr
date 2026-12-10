# TaleBros true-story production queue (user: "just do all of them")

Rules: `STYLE_REQUIREMENTS.md` (hybrid 2D bros in fully 3D worlds, "two faced" low, drop on the reveal, NO source credits),
scripts in `scripts/true_stories_batch1.md` / `batch2.md`. One video at a time; quality gates before sending: crop scan of the
frame JSON (cards inside frame), contact-sheet review, caption overlap check, audio level, ONE advisor call before sending.
Template: `video/projects/tb14_mary_celeste/` (ship.py world, story.py, scene.py, film.py; fog via per-material ray-length mix,
no volumes). Send each finished video to the user, commit only that episode's folder, push to the dev branch.
Render: `scene.py --pct 50 --samples 14` as a run_in_background job (resumable, skips finished frames).

| order | ep | story | status |
|---|---|---|---|
| 1 | tb13 | Baker Street tunnel robbery (b1 #01) | sent |
| 2 | tb14 | Mary Celeste (b2 #11) | sent |
| 3 | tb15 | Tunguska (b2 #13) | sent |
| 4 | tb16 | Antikythera mechanism (b2 #19) | sent v1 (rejected) → long redo v2 → improved v3 (sent) |
| 5 | tb17 | Great Emu War (b2 #17) | queued |
| 6 | tb18 | Flannan Isles lighthouse (b2 #23) | queued |
| 7 | tb19 | Roanoke (b2 #12) | queued |
| 8 | tb20 | Halifax explosion (b2 #14) | queued |
| 9 | tb21 | Dancing plague 1518 (b2 #15) | queued |
| 10 | tb22 | Carrington event (b2 #16) | queued |
| 11 | tb23 | London beer flood (b2 #18) | queued |
| 12 | tb24 | Great Stink (b2 #20) | queued |
| 13 | tb25 | 1904 Olympic marathon (b2 #21) | queued |
| 14 | tb26 | Dyatlov Pass (b2 #22) | queued |
| 15 | tb27 | D.B. Cooper (b2 #24) | queued |
| 16 | tb28 | Amelia Earhart (b2 #25) | queued |
| 17 | tb29 | Alcatraz escape (b1 #02) | queued |
| 18 | tb30 | Gardner Museum heist (b1 #03) | queued |
| 19 | tb31 | Mona Lisa stolen (b1 #04) | queued |
| 20 | tb32 | Great Train Robbery (b1 #05) | queued |
| 21 | tb33 | Brinks robbery (b1 #06) | queued |
| 22 | tb34 | Lake Nyos (b1 #07) | queued |
| 23 | tb35 | Molasses flood (b1 #08) | queued |
| 24 | tb36 | Dillinger wooden gun (b1 #09) | queued |
| 25 | tb37 | Northfield raid (b1 #10) | queued |


## Style rule (user): energy level per story
- High-energy cut (livelier narrator `am_fenrir` ~1.06-1.10 with delivery punctuation + ffmpeg compression/presence EQ, beat-synced zoom pulses,
  shake + chromatic split + speed lines on blasts, push-in building through the silence then a kick on the drop, punchier grade, riser +
  heavier booms, louder music) is used for EVERYTHING EXCEPT the robbery/heist stories, which keep the calm documentary narrator (`am_onyx`).
- Calm (robbery/heist/crime): Baker Street (tb13, done), Great Train Robbery, Brinks, Dillinger, Northfield, Gardner heist, Mona Lisa theft, Alcatraz escape.
- Template for the energy code: `video/projects/tb15_tunguska/film.py` (`energy()`, `speed_lines()`, grade + chromatic split in `composite()`, riser in `mix()`)
  and `voices.py` (voice, speeds, ffmpeg chain).

## Length rule (user, after tb16 v1: "make it longer, there is no time limit, everything is trash")
- NO time limit. Target 60-80 s: narrator lines word for word, plus short voiced bro reactions (Rex/Theo/Jax, in character,
  no facts/teaching) between them, never over the narrator. Aim for 20+ shots: a face close-up for each bro line
  (speaker-label caption pill at the bottom, lip sync), wide/establishing shots for the narration, a camera move every 3-4 s.
- Template: `video/projects/tb16_antikythera/` (`voices.py` LINES, `story.py` timeline computed from `vo/durations.json`
  + `SHOTS` + `ACT` table, `scene.py` generic CU cameras, `film.py` bro captions + beat-aligned `music_track`).
- Render budget: ~4.4 s/frame at `--pct 40 --samples 10`; a 70 s cut = ~2000 frames ≈ 2.5 h, so launch in background
  (max 2 h per job; the render resumes). Keep the same quality for a whole shot (don't change settings mid-shot).
- tb13-15 can get the same long treatment if the user asks.

## tb16 v3 template notes (camera + acting + render lessons)
- Per-line close-up camera: `CU_VAR` in story.py (`single` default, `low` = low angle, `two` = two-shot only when the pair is adjacent and the
  camera stays close; a bro with another bro between them makes the two-shot too wide, so use single/low). Lab/coast need their own offsets.
- Acting: gestures must be time-based (sin of t per bro), never voice-envelope based, because the film draws the vector bros only through the
  holes the 3D render cut from the same sprite; only the mouth (inside the head) may differ. Changing a pose means re-rendering the frames.
- Render lessons: run only ONE scene.py at a time; the dial/texture glitch (black discs) appeared in some runs of frames after a long render.
  After every long render, re-render every ~8th frame into a temp OUTDIR and compare black-pixel counts per frame (not just pixel diffs),
  then re-render any differing runs. Always rerun `volumedetect` with -hide_banner.
