"""Extract the skull-intro alpha (cream-ness per pixel) from the E190 reference, ASTRE logo removed.
Writes assets/skull_intro.npz: masks uint8 (45, 540, 960)."""
import subprocess, sys, numpy as np
src = sys.argv[1] if len(sys.argv) > 1 else "../video/assets/lyric_intros/skull_intro_ref.mp4"
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "scale=960:540", "-f", "rawvideo",
                      "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 540, 960, 3).astype(np.float32)
b = fr[..., 2]
m = np.clip((b - 12) / 150, 0, 1)
m = np.clip((m - 0.10) / 0.85, 0, 1)            # drop the faint halo and the lighter background centre
y0, y1, x0, x1 = 470, 528, 385, 575             # ASTRE logo box (half-res)
top, bot = m[:, y0 - 1:y0, x0:x1], m[:, y1:y1 + 1, x0:x1]
k = np.linspace(0, 1, y1 - y0)[None, :, None]
m[:, y0:y1, x0:x1] = top * (1 - k) + bot * k    # vertical fill across the logo box
np.savez_compressed("assets/skull_intro.npz", masks=(m * 255).astype(np.uint8))
print(m.shape)
