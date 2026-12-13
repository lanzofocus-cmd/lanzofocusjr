# Chrome music visualizer (9:16 music account)

Reusable template: black/silver chrome emblem, liquid spectrum outline, warp particles,
foreground light blobs, chrome countdown, branded end card. 1080x1920, 30 fps (set `fps` in config; 60 doubles render time).

## Make a new video
1. `mkdir projects/<name>` and put the song in it (e.g. `song.m4a`, any format ffmpeg reads).
2. Copy `projects/demo/config.json` and change: `title`, `artist`, `music`, `musicStart` (seconds into
   the song), `duration`, and optionally `logo` (`"auto"` = placeholder, or a PNG/SVG path relative to
   the project, transparent background, white or light artwork), `logo2` (`false` = no swap).
3. `python3 analyze.py projects/<name>`: spectrum, kicks and drop (prints the drop time).
4. `node render.js projects/<name> --stills 2,8,20`: check a few frames in `output/stills/`.
5. `node render.js projects/<name>`: full MP4 in `output/` (~12 min for a 40 s video).
   `--range 5 13` renders a short test clip.

## Rules
- Audio always starts from silence and ends in silence: `fadeIn` (default 0.8 s) and `fadeOut`
  (default 1.0 s) are applied by `render.js`. Pick `musicStart` in a calm part before the drop.
- Audio is brought up to `loudness` (default -9 LUFS, typical TikTok phonk level) with a limiter, so it is loud
  without clipping. `node render.js projects/<name> --audio` redoes only the audio of an existing render (seconds).
- Timer counts up (elapsed time, like the references); `"timer": "down"` for a countdown to the end card.

## Config reference
| key | meaning |
|---|---|
| `maxSizeMB` | also write a `_<N>mb.mp4` HEVC copy of about N MB after rendering (25 for this account; ~8 min extra). `--compress N` does it for an existing render |
| `part`, `songName`, `hashtags`, `captionArtist` | TikTok caption written to `output/<name>_caption.txt` after each render (`--caption` to redo). Increase `part` by 1 for every new video |
| `brand`, `handle` | shown on the end card; `brand` initials also make the placeholder logo |
| `endCard` | seconds of end card at the end of `duration` (default 3.5) |
| `tint` | final colour grade multiplier, `[0.92,0.93,0.95]` = neutral silver |
| `accent` | accent colour, default gold `[1.0,0.74,0.34]` (inner outline strokes, logo shine, 1/3 of streaks, rays, end-card brand); `null` = pure silver |
| `fill` | glowing band inside the outline (0..1, default 0.3) |
| `squareness` | 0 = round resting shape, ~1 = squarish |
| `ringGain`, `shake`, `logoScale`, `logoSwap` | outline size, camera shake, logo size in disc, swap period (s) |

## Preview on a phone
`template/index.html?project=../projects/<name>` plays the song and renders live at half resolution.
