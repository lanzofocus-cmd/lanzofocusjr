import os, shutil
DROP = 34.08
W = {"I1":34.08,"don't1":34.42,"think":35.46,"I2":35.74,"don't2":36.04,"blink":36.80,"I3":37.24,"just":37.49,"get":37.75,"it":38.11,"on":38.39,
     "babe":38.93,"impulsive":39.59,"I'm":40.07,"sorry1":40.55,"I4":41.40,"can't":41.71,"blame":42.05,"myself":42.33,"for":42.97,"me":43.47,
     "ain't":43.97,"no":44.49,"sorry2":44.65}
def w(key, text, big=False):
    t = "{=%.2f}" % W[key]
    return f"*{t}{text.upper()}*" if big else f"{t}{text}"
def lines(style):
    B = lambda *ks: set(ks)
    big = {"punch": B("I1","don't1","think","blink","impulsive","sorry1","me","sorry2"),
           "std": B("think","blink","impulsive","sorry1","sorry2"),
           "all": set(W), "one": B("impulsive"), "none": set()}[style]
    L1 = [("I1","I"),("don't1","don't"),("think","think,"),("I2","I"),("don't2","don't"),("blink","blink")]
    L2 = [("I3","I"),("just","just"),("get","get"),("it","it"),("on","on,"),("babe","babe,"),("impulsive","impulsive,"),("I'm","I'm"),("sorry1","sorry")]
    L3 = [("I4","I"),("can't","can't"),("blame","blame"),("myself","myself"),("for","for"),("me","me,"),("ain't","ain't"),("no","no"),("sorry2","sorry")]
    return "\n".join(" ".join(w(k, t, k in big) for k, t in L) for L in (L1, L2, L3))
V = {  # name: (audio start, intro, intro length, font, emphasis, colour-flip spacing)
 "v1": (28.79, "star", 4.0, "sans", "punch", 0.42),
 "v2": (29.45, "skull", 1.3, "sans", "std", 0.42),
 "v3": (26.14, "star", 5.3, "sans", "all", 0.30),
 "v4": (31.43, "skull", 1.3, "serif", "one", 0.80),
 "v5": (30.11, "star", 3.97, "sans", "none", 0.25),
}
for i, (k, (st, intro, lead, fnt, emph, mf)) in enumerate(V.items(), 1):
    os.makedirs(k, exist_ok=True)
    shutil.copy("/tmp/claude-0/imp/song.m4a", f"{k}/song.m4a")
    it = f'INTRO = "sparkle"\nINTRO_LEAD = {lead}' if intro == "star" else f"SKULL = 0\nSKULL_DUR = {lead}"
    open(f"{k}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "{fnt}"
TITLE = "impulsive"
SONG = "song.m4a"
SONG_NAME = "IMPULSIVE (Slowed + Reverbed)"
CLIP = ({st}, 45.55)
DROP_SONG = {DROP}
MIN_TOTAL = 17.5
MIN_FLIP = {mf}
SNAP_VOICE = False
OUTPUT = "IMPULSIVE_v{i}_16x9.mp4"
{it}
LYRICS = \'\'\'
[0:{st:05.2f}] ~
{lines(emph)}
\'\'\'
''')
print("ok")
