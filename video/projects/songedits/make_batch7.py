import os, subprocess, glob
U = "/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
P = {}
P["e49"] = dict(ref="6061e912", out="E49_Set_Records", clip=(0.9, 17.6), lyr="""
*{1.97}SET* *{2.20}RECORDS* *{2.67}RATCHETS* *{2.87}HOL'* *{3.40}UP*
{3.87}I {4.07}know {4.23}what {4.40}you {4.57}came *{4.93}HERE* *{5.33}TO* *{5.57}SEE*
{6.57}if {6.77}you {6.93}a {7.13}freak, {7.67}then {7.83}you {8.07}comin' *{8.50}HOME* *{8.77}WITH* *{9.00}ME*
{10.50}and {10.63}I {10.80}know {11.00}what {11.23}you {11.53}came *{11.90}HERE* *{12.23}TO* *{12.40}DO*
{13.40}now {13.57}bust {13.77}it {13.93}open, {14.33}let {14.50}me {14.77}see {15.03}you {15.40}get {15.73}loose
*{15.90}IT'S* *{16.30}GOIN'* *{16.57}DOWN* *{16.93}FOR* *{17.27}REAL*""")
P["e50"] = dict(ref="af8b2fef", out="E50_Six_Feet_Tall", clip=(0.0, 12.0), pre=(11.4, 12.4), lyr="""
{=0.05}cause' {=0.34}I {=0.58}don't {=0.70}like {=0.98}to {=1.16}wait {=1.56}now
{=3.30}six-feet {=4.60}tall {=5.00}and {=5.20}super {=5.54}strong ¦ {=3.32}kind, {=3.90}and {=4.62}ain't {=5.02}afraid {=5.37}to {=5.56}cry
{=6.36}we'd {=7.14}always {=7.26}get {=7.68}along ¦ {=6.38}or {=6.90}treat {=7.16}his {=7.40}mama {=8.00}right
{=8.60}that's {=8.90}right, {=9.65}that's {=10.00}right ¦ {=8.62}that's {=8.92}right, {=9.67}that's {=10.02}what, {=10.75}I {=11.07}like""")
P["e51"] = dict(ref="c74b298e", out="E51_Zalip", clip=(2.6, 14.7), lyr="""
*{3.70}PROSTO* *{4.30}TY* *{4.53}ZALIP* *{5.50}OPA*
*{6.13}OPA* *{6.57}OP* *{6.83}OP* *{7.00}OP* *{7.17}OP*
*{7.37}OPA* *{7.80}TY* *{8.27}ZALIP* *{9.13}OPA*
*{9.80}OPA* *{10.27}OP* *{10.57}OP* *{10.73}OP* *{10.90}OP*
*{11.07}SLYSH* *{11.53}TY* *{11.93}ZALIP* *{13.00}OPA*
*{13.43}OPA* *{13.97}OP* *{14.20}OP* *{14.37}OP* *{14.47}OP*""")
P["e52"] = dict(ref="b1eb17fc", out="E52_He_Aint_Fly", clip=(5.0, 17.9), lyr="""
{6.07}he {6.37}ain't {6.70}fly {7.70}no
{8.40}he {8.67}don't {8.90}even {9.27}drive {10.00}no
{11.03}that's {11.27}why {11.57}you're *{11.73}CALLING* *{12.10}MY* *{12.47}PHONE*
{13.57}and {13.80}won't {14.10}leave {14.27}me {14.60}alone
{15.83}he {16.00}ain't {16.20}even {16.43}fly {17.37}though""")
P["e53"] = dict(ref="d1506895", out="E53_Donkey", clip=(0.5, 17.4), lyr="""
*{1.63}YOU* *{1.77}NEED* *{3.07}A* *{3.27}WOMAN*
{3.60}holding {4.03}you {4.23}down
{4.50}whenever {4.93}wherever *{5.50}HOWEVER* *{6.13}WHATEVER*
{6.57}I'll {6.83}be {7.07}right {7.30}by *{7.47}YOUR* *{7.67}SIDE*
{9.20}see {9.40}I {9.60}just {9.87}wanna *{10.17}LOVE* *{10.43}YOU*
{10.80}boy {11.03}if {11.17}you {11.40}don't {11.63}mind
*{12.20}JUST* *{12.53}KICKIN'* *{12.77}THIS* *{12.87}LITTLE* *{13.30}GAME* *{13.73}OF* *{14.03}MINE*
{14.47}and {14.87}he {15.10}said {15.73}donkey""")
P["e54"] = dict(ref="78ba57af", out="E54_Under_The_Moon", clip=(0.12, 29.7), pre=(11.2, 12.2), lyr="""
{0.23}give {0.57}me
{2.07}give {2.40}me {2.70}what {3.00}I {3.37}want
{3.87}who {4.30}am {4.57}I {4.83}supposed {5.53}to {5.77}please
{6.43}who {6.73}am {7.00}I {7.27}supposed {7.93}to {8.20}please
{9.40}who {10.07}am {10.60}I
{11.60}my {11.93}love {12.53}can't {12.83}take {13.47}it {13.77}no {14.30}more
{15.03}gotta {15.63}cast {16.20}it {16.53}on {17.03}you, {19.03}on {19.57}you
{21.43}gonna {21.70}fall {22.37}in {22.73}love {23.23}under {23.53}the {23.87}moon {24.63}baby
{25.90}then {26.40}I {26.67}call {27.30}you, {28.83}call {29.50}you""")
P["e55"] = dict(ref="9eb7a61a", out="E55_Big_Boy", clip=(2.9, 23.9), name="Big Boy - SZA", lyr="""
{3.97}it's {4.47}cuffin' {5.30}season
*{6.20}AND* *{6.60}ALL* *{6.97}GIRLS* *{7.63}BE* *{7.87}NEE* *{8.33}NEEDIN'*
{8.80}I {8.93}need {9.10}a {9.27}big {9.53}boy
*{10.10}I* *{10.27}A* *{10.60}BIG* *{10.87}BIGBOY*
{11.37}give {11.53}me {11.67}a {11.83}big {12.20}boy
*{14.57}IT'S* *{15.03}CU* *{15.53}CUFFIN'* *{15.73}SEA* *{16.23}SEASON*
{16.87}and {17.10}all {17.53}the {17.63}girls {18.13}be {18.43}needin'
*{19.37}NEED* *{19.47}A* *{19.77}BIG* *{20.13}BIGBOY*
{20.60}I {20.77}want {20.90}a {21.13}big {21.47}boy
*{21.97}GIVE* *{22.13}A* *{22.47}BIG* *{22.80}BIGBOY*""")
P["e56"] = dict(ref="acd95ba1", out="E56_Fashion", clip=(2.7, 22.0), name="Fashion - Britney Manson", lyr="""
*{3.83}STYLE* *{4.47}ICON* *{5.10}SIZE* *{5.70}ZERO*
{6.33}and {6.63}my {6.93}boots {7.20}from {7.37}the {7.57}valentino
*{8.83}I'M* *{9.07}A* *{9.40}SELF* *{9.70}MADE* *{9.93}RUN* *{10.23}RUNWAY* *{10.57}QUEEN*
{11.17}and {11.50}my {11.87}dad {12.03}is {12.20}Alexander {12.67}McQueen
*{13.67}MAKE* *{13.97}IT* *{14.30}TO* *{14.60}THE* *{14.87}HIGH*
{15.43}fashion, {16.07}fashion, {16.67}fashion
{17.33}a- {17.50}a- {17.70}a {17.93}fashion
*{18.53}MY* *{18.90}RE* *{19.10}RELI* *{19.37}RELIGION* *{19.80}MY* *{20.07}CON* *{20.30}CONFES* *{20.60}CONFESSION*
{20.93}fashion, {21.60}fashion""")
for name, d in P.items():
    os.makedirs(name, exist_ok=True)
    ref = glob.glob(f"{U}/{d['ref']}*")[0]
    if not os.path.exists(f"{name}/song.m4a"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-c:a", "aac", "-b:a", "256k", f"{name}/song.m4a"], check=True)
    n = int(name[1:])
    intro = 'INTRO = "sparkle"' if n % 2 else "SKULL = 0"
    pre = f"PREROLL = {d['pre']}\nPREROLL_INSTRUMENTAL = True\n" if "pre" in d else ""
    extra = f'SONG_NAME = "{d["name"]}"\n' if "name" in d else ""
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
print("ok", len(P))
