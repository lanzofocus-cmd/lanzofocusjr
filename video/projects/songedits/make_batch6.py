import os, subprocess, glob
U = "/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
P = {}
P["e39"] = dict(ref="7f8daa8b", out="E39_Merry_Christmas_Please", clip=(0.4, 32.0), pre=(26.5, 27.6), auto=True, lyr="""
[0.60] I would rather burn forever
[3.77] but you should know
[5.60] that I die slow
[8.27] crying through the halls
[10.33] of your haunted home
[12.07] and the toughest part is
[14.50] that we both know
[16.03] what happened to you
[18.13] why you're out on your own
[21.07] Merry Christmas please don't call
[25.37] Merry Christmas I'm not yours at all
[29.77] Merry Christmas please""")
P["e40"] = dict(ref="8fc65ee5", out="E40_No1_Party_Anthem", clip=(0.0, 18.0), name="No. 1 Party Anthem - Arctic Monkeys", auto=True, lyr="""
[1.00] before the moment's gone
[3.73] No. 1 party anthem
[9.10] yeah, yeah
[12.33] the look of love
[14.97] the rush of blood
[16.93] the "she's with me\"""")
P["e41"] = dict(ref="acb8bbb6", out="E41_Lover_Fighter", clip=(0.3, 24.8), pre=(16.0, 17.1), auto=True, lyr="""
[0.80] you could be the lover
[2.53] I'll be the fighter, babe
[3.77] if I'm the blunt (uh)
[4.80] you could be the lighter, babe
[6.27] fire it up
[7.30] writer, baby, you could be the quote, yeah (uh)
[9.50] if I'm the lyric, baby, you could be the note
[11.83] record that
[12.77] saint, I'm a sinner
[13.80] prize, I'm a winner
[15.33] and it's you, what did I do to deserve that?
[18.70] paper, baby, I'll be the pen
[20.47] say that I'm the one 'cause you are a ten
[22.97] real and not pretend""")
P["e42"] = dict(ref="39723811", out="E42_Guilty_As_Sin", clip=(0.0, 23.4), pre=(4.0, 5.1), name="Guilty as Sin? - Taylor Swift", auto=True, lyr="""
[0.07] oh, what a way to die
[4.00] ohhh
[5.97] I keep recalling things
[8.40] we never did
[10.63] messy top lip kiss
[13.30] how I long for our trysts
[16.40] without ever touching his skin
[19.85] how can I be
[22.00] guilty as sin?""")
P["e43"] = dict(ref="a5edaadd", out="E43_All_Too_Well", clip=(2.2, 19.8), name="All Too Well - Taylor Swift", auto=True, lyr="""
[3.33] maybe we got lost in translation
[6.33] maybe I asked for too much
[8.50] but maybe this thing was a masterpiece
[11.57] till you tore it all up
[13.67] running scared
[14.90] I was there
[16.27] I remember it
[17.77] all too well""")
P["e44"] = dict(ref="a29c90e0", out="E44_Holiday", clip=(0.0, 24.2), auto=True, lyr="""
[1.00] yeah I miss you
[5.20] you know
[6.25] it's true
[9.40] so what
[10.45] if I
[11.15] call
[14.30] and you
[15.00] pick up
[15.35] the phone
[18.85] and I
[19.20] use this
[20.25] holiday to
[22.70] make my
[23.75] way to""")
P["e45"] = dict(ref="29120418", out="E45_Siguidiguida", clip=(0.05, 25.4), pre=(13.0, 14.0), nosnap=True, lyr="""
*{0.13}QUE* *{0.23}LA* *{0.53}GENTE* *{0.70}SI* *{0.80}SIGUE* *{1.13}EL* *{1.23}ES* *{1.33}ESTI* *{1.43}ESTILO*
*{1.53}QUE* *{1.63}SI* *{1.73}SIGUE* *{1.83}BRIN* *{1.93}BRINDAN* *{2.03}BRINDANDO*
*{2.17}A* *{2.33}ACABAN* *{2.43}ACABANDO* *{2.53}CHOCA* *{2.63}CHOCANDO* *{2.93}RIEN* *{3.03}RIENGO*
*{3.13}GO* *{3.27}GOZAN* *{3.43}BAI* *{3.53}BAILAN* *{3.63}BAILANDO* *{3.73}EL* *{3.90}SONI* *{4.00}SONIDO*
*{4.23}MUÉVE* *{4.33}A* *{4.50}GEN* *{4.67}EN* *{4.77}LA* *{4.87}PIS* *{5.03}SI* *{5.13}ES* *{5.30}LA* *{5.40}GRAN* *{5.50}GRANDE* *{5.63}GRANDEZA*
*{5.73}LA* *{5.90}NO* *{6.07}A* *{6.23}LO* *{6.37}TEN* *{6.47}TENGO* *{6.70}MEN* *{6.87}NO* *{7.00}QUIE* *{7.10}QUIERO*
*{7.20}QUE* *{7.30}SI* *{7.40}SIGAN* *{7.50}LOS* *{7.70}FALSOS* *{7.80}CAN* *{7.93}CANTAN*
*{8.13}QUE* *{8.23}NO* *{8.33}SE* *{8.43}ME* *{8.53}MERE* *{8.63}MERECEN* *{8.73}RES* *{8.83}RESPE* *{8.97}RESPETO*
*{9.07}YO* *{9.17}QUIERO* *{9.43}PUEDAN* *{9.73}SEGUIR* *{9.97}ESCU* *{10.20}ESCUCHANDO* *{10.40}FUERZA*
*{10.70}SIGO* *{11.03}MOVIEN* *{11.20}OFRE* *{11.50}OFRECIENDO* *{11.67}TENGO* *{11.93}ESTILO*
*{12.23}QUE* *{12.40}SIGUE* *{12.57}BRINDANDO* *{12.70}EL* *{12.83}SI*
*{12.97}SIGUI* *{13.27}SIGUIDIGUIDA* *{13.60}SIGUI* *{13.73}SIGUIDIGUI* *{13.87}SIGUIDIGUIDA* *{14.27}SI* *{14.43}SIGUIDIGUI* *{14.53}SIGUIDIGUIDA*
*{14.90}SIGUI* *{15.03}SIGUIDIGUI* *{15.13}SIGUIDIGUIDA* *{15.53}SIGUI* *{15.63}SIGUI* *{15.80}DON* *{15.97}SIGUI* *{16.10}SIGUI* *{16.27}DON*
*{16.43}SIGUI* *{16.57}SIGUI* *{16.73}DON* *{16.87}DON* *{17.07}SIGUIDI* *{17.20}SIGUI* *{17.33}SIGUI* *{17.50}SIGUI* *{17.60}DON* *{17.73}DON*
*{18.03}SIGUI* *{18.20}SIGUIDIGUI* *{18.37}SIGUIDIGUIDA* *{18.60}SIGUI* *{18.80}SIGUIDIGUI* *{18.97}SIGUIDIGUIDA* *{19.30}SIGUI* *{19.50}SIGUIDIGUIDA*
*{19.87}SIGUI* *{20.07}SIGUIDIGUI* *{20.23}SIGUIDIGUIDA* *{20.47}DON* *{20.67}SIGUI* *{20.83}DON* *{21.03}DON* *{21.20}SIGUI*
*{21.37}DON* *{21.53}DON* *{21.70}DON* *{21.83}DON* *{21.97}DON* *{22.13}SIGUIDI* *{22.27}SI* *{22.40}SIGUIDI* *{22.50}SIGUIDI* *{22.70}DON*
*{23.00}SIGUI* *{23.20}SIGUIDIGUIDA* *{23.60}SIGUI* *{23.77}SIGUIDIGUIDA* *{24.27}DA* *{24.43}YAN* *{24.83}YANKEE!*""")
P["e46"] = dict(ref="594af570", out="E46_Love_Me_Harder", clip=(0.0, 36.6), name="Love Me Harder - Ariana Grande & The Weeknd", lyr="""
{1.13}what {1.20}are {1.27}you *{1.47}WAITING* *{2.03}FOR?*
{13.83}i'll {14.17}let {14.63}you {15.13}set {15.63}the *{16.13}PACE*
{18.93}'cause {19.27}i'm {19.73}not {20.23}thinking *{21.03}STRAIGHT*
{24.03}my {24.33}head's {24.77}spinning *{26.13}AROUND*
{26.73}i {27.13}can't {27.63}see {28.17}clear {29.13}no *{29.63}MORE*
{32.90}what {33.23}are {33.47}you *{33.67}WAITING* *{34.27}FOR?*""")
P["e47"] = dict(ref="42abde08", out="E47_Mirror", clip=(0.05, 12.1), pre=(10.0, 10.9), lyr="""
*{0.17}TAKE* *{0.33}A* *{0.50}LOOK* *{0.77}THAT* *{1.17}MIRROR*
{1.90}now {2.07}tell {2.33}me {2.67}who's {2.90}the {3.10}fairest
*{3.57}IS* *{3.77}IT* *{4.13}YOU?*
{4.67}is {4.80}it {5.10}you?
*{5.60}IS* *{5.83}IT* *{6.10}ME*
{6.53}is {6.83}it {7.10}me?
*{7.43}SAY* *{7.73}IT'S* *{8.00}US*
{8.60}is {8.87}it's {9.10}us?
*{9.40}AND* *{9.60}I'LL* *{9.87}AGREE* *{11.07}BABY*""")
P["e48"] = dict(ref="12a08a3e", out="E48_Enough_Is_Enough", clip=(0.05, 19.4), pre=(18.2, 19.3), lyr="""
{0.30}I'm {0.57}gonna {0.87}drown {1.27}you *{1.77}OUT* *{2.07}BEFORE* *{2.50}I* *{2.77}LOSE* *{3.17}MY* *{3.53}MIND*
{4.77}I {5.17}can't {5.60}find *{6.10}YOUR* *{6.60}SIL* *{7.03}SILVER* *{7.57}LI* *{8.00}LINING*
{8.50}I {8.97}don't {9.43}mean {9.93}to {10.43}judge
*{11.73}BUT* *{12.30}WHEN* *{12.80}YOU* *{13.27}READ* *{13.77}YOUR*
{14.23}speech, {14.73}it's {15.17}tiring
*{16.13}ENOUGH* *{17.10}IS* *{17.57}ENOUGH*""")
for name, d in P.items():
    os.makedirs(name, exist_ok=True)
    ref = glob.glob(f"{U}/{d['ref']}*")[0]
    if not os.path.exists(f"{name}/song.m4a"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-c:a", "aac", "-b:a", "256k", f"{name}/song.m4a"], check=True)
    n = int(name[1:])
    intro = 'INTRO = "sparkle"' if n % 2 else "SKULL = 0"
    pre = f"PREROLL = {d['pre']}\nPREROLL_INSTRUMENTAL = True\n" if "pre" in d else ""
    extra = (f'SONG_NAME = "{d["name"]}"\n' if "name" in d else "") + ("SNAP_VOICE = False\n" if d.get("nosnap") else "")
    open(f"{name}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "sans"
TITLE = "{d['out'].split('_', 1)[1].replace('_', ' ').lower()}"
SONG = "song.m4a"
{extra}CLIP = {d['clip']}
{pre}OUTPUT = "{d['out']}_16x9.mp4"
{intro}
LYRICS = \'\'\'{d['lyr']}
\'\'\'
''')
    if d.get("auto"):
        open(f"{name}/AUTO", "w").write("1")
print("ok", len(P))
