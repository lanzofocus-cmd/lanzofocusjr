import os, shutil
P = 60/112.98; D = 34.075
def pre_for(clip0, lead_beats=6):
    ph = ((clip0 - D) / P) % 1.0
    e = D - P + ph * P            # same beat phase as clip0, inside the build-up (before the dropout)
    if e > 33.40: e -= P           # keep the 33.5 s dropout out of mid-song pre-rolls
    return (round(e - lead_beats * P, 3), round(e, 3))
T = {
 "hook": [("57.20","made"),("57.62","myself"),("58.04","I"),("58.26","did"),("58.46","something"),("58.74","right"),"/",
          ("58.93","you"),("59.22","and"),("59.34","your"),("59.52","body"),("59.90","*PERFECT*"),("60.32","I"),("60.58","*LIKE*"),"/",
          ("61.01","say"),("61.25","I"),("61.47","won't"),("61.73","stay"),("61.93","*TONIGHT,*"),("62.31","but"),("62.49","I"),("62.69","*MIGHT*"),"/",
          ("63.00","I"),("63.40","ain't"),("63.75","never"),("63.83","felt"),("64.01","this"),("64.23","way"),("64.51","in"),("64.65","my-"),"/",
          ("65.10","I"),("65.55","ain't"),("65.87","never"),("65.95","felt"),("66.13","this"),("66.37","way"),("66.61","in"),("66.75","my"),("66.95","*LIFE*"),"/",
          ("67.15","('cause"),("67.45","I)"),("67.80","I"),("68.48","don't"),("69.16","*THINK,*"),("69.66","I"),("70.00","don't"),("70.76","*BLINK*"),"/",
          ("71.05","I"),("71.46","just"),("71.74","get"),("72.10","it"),("72.44","on,"),("72.98","babe,"),("73.40","*IMPULSIVE,*"),("74.04","I'm"),("74.44","*SORRY*"),"/",
          ("75.20","I"),("75.70","can't"),("76.06","blame"),("76.30","myself"),("77.00","for"),("77.44","me,"),("77.98","ain't"),("78.48","no"),("78.64","*SORRY*")],
 "drop2": [("102.80","you"),("103.35","down"),("103.63","for"),("103.93","*ANYTHING,*"),("104.93","babe,"),("105.01","that's"),("105.35","all"),("105.53","I"),("105.79","ever"),("106.09","*WANTED*"),"/",
          ("106.60","you"),("107.19","got"),("107.59","me"),("107.89","in"),("108.17","that"),("108.39","*MOMENT,*"),("108.81","no"),("109.43","*STOPPING*"),("109.89","me"),("110.25","*NOW*")],
 "chorus1": [("34.08","*I*"),("34.42","*DON'T*"),("35.46","*THINK,*"),("35.74","I"),("36.04","don't"),("36.80","*BLINK*"),"/",
          ("37.24","I"),("37.49","just"),("37.75","get"),("38.11","it"),("38.39","on,"),("38.93","babe,"),("39.59","*IMPULSIVE,*"),("40.07","I'm"),("40.55","*SORRY*"),"/",
          ("41.40","I"),("41.71","can't"),("42.05","blame"),("42.33","myself"),("42.97","for"),("43.47","*ME,*"),("43.97","ain't"),("44.49","no"),("44.65","*SORRY*")],
}
def beat_at(t):
    import math
    return round(D + math.ceil((t - 0.12 - D) / P) * P, 3)
def lyr(seq, t0, t1):
    out, line = [], []
    for it in seq:
        if it == "/":
            if line: out.append(" ".join(line)); line = []
            continue
        t, w = it
        if t0 <= float(t) < t1:
            line.append(f"*{{={t}}}{w.strip('*')}*" if w.startswith("*") else f"{{={t}}}{w}")
    if line: out.append(" ".join(line))
    return "\n".join(out)
V = {  # clip, preroll, intro, lead, font, lyric source, (from, to), flip spacing, drop (song time)
 "v1": ((57.0, 67.5), "auto", "star", 3.6, "sans", "hook", (57.0, 67.1), 0.42, beat_at(57.20)),
 "v2": ((102.18, 110.8), (30.22, 34.205), "skull", 1.3, "sans", "drop2", (102, 111), 0.42, 102.052),
 "v3": ((28.765, 45.55), None, "star", 4.0, "sans", "chorus1", (34, 46), 0.30, 34.075),
 "v4": ((62.8, 79.3), "auto", "skull", 1.3, "serif", "hook", (62.9, 79.0), 0.80, beat_at(63.00)),
 "v5": ((58.75, 71.4), "auto", "star", 3.6, "sans", "hook", (58.8, 71.0), 0.25, beat_at(58.93)),
}
for i, (k, (clip, pre, intro, lead, fnt, src, rng, mf, drop)) in enumerate(V.items(), 1):
    os.makedirs(k, exist_ok=True)
    shutil.copy("/tmp/claude-0/imp/song.m4a", f"{k}/song.m4a")
    if pre == "auto":
        pre = pre_for(clip[0])
    p = f"PREROLL = {pre}\n" if pre else ""
    it = f'INTRO = "sparkle"\nINTRO_LEAD = {lead}' if intro == "star" else f"SKULL = 0\nSKULL_DUR = {lead}"
    t_out0 = clip[0] - ((pre[1] - pre[0]) if pre else 0.0)   # song-time stamp that maps to output 0
    notes = f"[0:{t_out0:05.2f}] ~\n" if intro == "skull" else ""
    open(f"{k}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "{fnt}"
TITLE = "impulsive"
SONG = "song.m4a"
SONG_NAME = "impulsive - The Kid LAROI (Slowed + Reverbed)"
CLIP = {clip}
{p}DROP_SONG = {drop}
BPM = 112.98
BEAT_ANCHOR = 34.075
MIN_TOTAL = 17.5
MIN_FLIP = {mf}
SNAP_VOICE = False
SYLLABLES = True
STAR_WIPE = False
OUTPUT = "IMPULSIVE_v{i}_16x9.mp4"
{it}
LYRICS = \'\'\'
{notes}{lyr(T[src], *rng)}
\'\'\'
''')
print("ok")
