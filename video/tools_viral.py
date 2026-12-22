#!/usr/bin/env python3
"""The user's trending sound, offset so its beat drop (11.54 s into the file) lands exactly on the start of the story.
Same arguments as tools_track.py: _ timings.json drop_time_s out.wav beats.json
beats.json holds only the drop, so render.py cuts and flashes on it without pulsing elsewhere."""
import json, subprocess, sys

SONG, SONG_DROP = "assets/music_viral.m4a", 11.54
_, timings, K, out, beats_out = sys.argv[1:6]
K = float(K)
end = json.load(open(timings))["end"]
off = SONG_DROP - K
af = f"atrim=start={off:.3f},asetpts=PTS-STARTPTS" if off >= 0 else f"adelay={int(-off * 1000)}|{int(-off * 1000)}"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SONG, "-af", af + f",apad,atrim=0:{end + 1:.2f}", "-ar", "44100", "-ac", "2", out], check=True)
json.dump({"beats": [round(K, 3)], "drop": round(K, 3), "period": 1.0, "open_flash": False}, open(beats_out, "w"))
print(f"viral track: song starts at {off:.2f}s, drop at {K:.2f}s")
