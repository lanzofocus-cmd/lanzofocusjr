"""mk.py eNN : build /tmp/claude-0/b11/p/eNN from SPEC (below), run autopin, convert pins to exact pins, pick a 1.5 s pre-roll."""
import os, sys, re, glob, subprocess, json
import numpy as np
sys.path.insert(0, "/home/user/lanzofocusjr/video")
U = "/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
B = "/tmp/claude-0/b11/p"
SPEC = json.load(open("/tmp/claude-0/b11/spec.json"))

def build(n):
    d = SPEC[n]; proj = f"{B}/{n}"; os.makedirs(proj, exist_ok=True)
    ref = glob.glob(f"{U}/{d['ref']}*")[0]
    if not os.path.exists(f"{proj}/song.m4a"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-c:a", "aac", "-b:a", "256k", f"{proj}/song.m4a"], check=True)
    num = int(n[1:])
    intro = 'INTRO = "sparkle"' if num % 2 else 'SKULL = 0\nSTAR_WIPE = False'
    extra = f'SONG_NAME = "{d["name"]}"\n' if d.get("name") else ""
    nz = "NOTES = False\n" if d.get("nonotes") else ""
    open(f"{proj}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "serif"
TITLE = "{d['title']}"
SONG = "song.m4a"
{extra}CLIP = {tuple(d['clip'])}
OUTPUT = "{d['out']}_16x9.mp4"
MIN_TOTAL = 17.5
SYLLABLES = True
SNAP_VOICE = False
{nz}{intro}
LYRICS = \'\'\'
{chr(10).join(d['lines'])}
\'\'\'
''')
    return proj

if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(build(n))
