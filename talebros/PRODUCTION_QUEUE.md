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
| 4 | tb16 | Antikythera mechanism (b2 #19) | queued |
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
