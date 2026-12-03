import os, shutil
L = {
"A": "*{2.07}I* {2.27}wanna *{2.67}HOLD* *{2.94}'EM* {3.21}like *{3.47}THEY* {3.68}do {3.94}in *{4.14}TEX* *{4.41}TEXAS* *{4.61}PLEASE*",
"B": "*{5.48}FOLD* *{5.82}'EM* *{6.02}LET* *{6.29}'EM* *{6.49}HIT* *{6.69}ME* *{6.89}RAISE* *{7.23}IT* *{7.43}BA* *{7.63}BABY* *{7.83}STAY* *{8.07}WITH* *{8.27}ME*",
"C": "{8.80}o {9.01}okay",
"D": "{9.27}love {9.47}lovegame *{9.68}IN* *{9.94}INTU* *{10.08}INTUI* *{10.28}INTUITION* *{10.55}PLAY* {10.88}the *{11.02}CARDS* {11.35}with *{11.55}SPADES* {11.82}to *{12.02}START*",
"E": "{12.96}after *{13.36}HE'S* {13.63}been *{13.90}HOOKED* *{14.16}I'LL* *{14.36}PLAY* *{14.56}THE* *{14.70}ONE* *{14.97}THAT'S* *{15.30}ON* *{15.51}HIS* *{15.71}HEART*",
"N1": "[0:16.20] ~",
"F": "{20.60}i'll {20.80}get {21.00}him *{21.27}HOT* {21.87}show {22.14}him {22.34}what {22.54}i *{22.80}GOT*",
"G": "{23.54}o {23.74}okay",
"N2": "[0:24.00] ~",
}
V = {  # name: (clip, preroll, intro, lines)
 "pf6": ((0.95, 17.5), None, "skull", "A B C D E N1"),
 "pf7": ((5.3, 23.1), (24.4, 25.5), "star", "B C D E N1 F"),
 "pf8": ((8.62, 26.6), (16.4, 17.45), "skull", "C D E N1 F G N2"),
 "pf9": ((4.95, 20.4), (24.4, 25.5), "star", "B C D E N1"),
 "pf10": ((0.95, 24.4), None, "skull", "A B C D E N1 F G"),
}
for i, (k, (clip, pre, intro, lines)) in enumerate(V.items(), 6):
    os.makedirs(k, exist_ok=True)
    shutil.copy("/tmp/claude-0/batch4/e24/song.m4a", f"{k}/song.m4a")
    p = f"PREROLL = {pre}\n" if pre else ""
    it = 'INTRO = "sparkle"' if intro == "star" else "SKULL = 0"
    lyr = "\n".join(L[x] for x in lines.split())
    open(f"{k}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "sans"
TITLE = "poker face"
SONG = "song.m4a"
SONG_NAME = "Poker Face - Lady Gaga (remix)"
MIN_TOTAL = 17.5
CLIP = {clip}
{p}OUTPUT = "E24_Poker_Face_v{i}_16x9.mp4"
{it}
LYRICS = \'\'\'
{lyr}
\'\'\'
''')
print("ok")
