import os, subprocess, glob, shutil
U = "/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
B = "/tmp/claude-0/batch8/p"
P = {}
P["e58"] = dict(ref="8fddaa5a", out="E58_Talk_To_Me", clip=(0.7, 19.0), lyr="""
{1.80}talk {2.80}to {3.10}me
{3.30}tell {4.30}me
{6.50}what's {6.80}on {7.00}your *{7.30}MIND?*
{8.80}if {9.00}you {9.30}want {9.60}it *{10.20}GIRL*
{11.00}come {11.20}and {11.40}get {11.70}it
{12.30}all {12.80}this {13.30}is *{13.80}HERE*
{14.90}for {15.30}you""")
P["e60"] = dict(ref="3c8b9245", out="E60_Talking_Body", clip=(2.15, 22.0), pre=(0.0, 2.15), lyr="""
{2.20}gotta {2.40}capitalize {2.90}every {3.10}mornin'
{4.20}after {4.50}this {4.70}then {4.90}I'm {5.00}takin' {5.20}over
{6.20}talking *{6.60}BODY*
{7.80}yeah
{=8.60}if {=8.70}I {=8.80}take {=9.00}this {=9.30}percocet ¦ {=8.50}(you {=8.70}got {=9.00}a {=9.30}perfect {=9.80}one)
{=10.30}I {=10.40}might {=10.60}go {=10.90}all {=11.40}in, {=11.90}I {=12.00}might ¦ {=10.30}(so {=10.50}put {=10.70}it {=10.90}on {=11.30}me)
{=12.90}I'm {=12.95}in {=13.10}love {=13.40}with {=13.70}your {=13.90}body ¦ {=12.80}(swear {=13.00}it {=13.20}won't {=13.70}take {=13.90}you {=14.20}long)
{=14.90}have {=15.00}your {=15.20}teeth {=15.50}and {=15.70}skin {=16.30}showin' ¦ {=14.90}(if {=15.00}you {=15.30}love {=15.50}me {=15.80}right)
{=17.30}the {=17.40}critics {=17.60}don't {=17.90}know {=18.20}about {=18.50}me ¦ {=17.30}(we {=17.50}f*ck {=17.70}for {=18.00}life)
{=19.10}'cause {=19.15}I {=19.30}won't {=19.50}let {=19.80}them {=20.00}in ¦ {=19.10}(on {=19.50}and {=19.80}on {=20.30}and {=20.60}on)""")
P["e61"] = dict(ref="ded02471", out="E61_Ride_It", clip=(1.5, 31.6), name="Ride It - Jay Sean", lyr="""
{2.60}oh {3.10}yeah, {3.50}yeah, {3.90}yeah
{4.30}baby, {4.80}you {5.50}can
*{6.60}RIDE* {6.90}it, {7.10}oh {7.60}yeah
{9.40}bring {9.70}it {10.00}over {10.50}to {10.70}my *{11.10}PLACE*
{11.90}and {12.20}you {12.60}be {12.80}like
{13.30}baby, {13.90}who *{14.50}CARES?*
{15.30}but {15.60}I {16.00}know {16.20}you *{16.80}CARE*
{18.60}bring {18.80}it {19.10}over {19.60}to {19.80}my *{20.20}PLACE*
{21.10}you {21.40}don't {21.70}know
{21.90}what {22.20}you {22.50}did, {23.50}did {24.10}to {24.60}me
{25.60}your {25.90}body *{26.50}LANGUAGE*
{28.10}speaks {28.80}to {29.10}me""")
P["e62"] = dict(ref="92c4a716", out="E62_Impulsive", clip=(0.1, 21.7), name="impulsive - The Kid LAROI", lyr="""
{1.20}staying {1.50}up {1.60}for {2.00}like {2.20}thirty *{2.60}NIGHTS*
{3.40}halfway {3.80}crazy, {4.30}I'm {4.60}blaming *{5.00}LIFE*
{5.80}that's {6.00}on {6.20}me, {6.40}I {6.60}can't {7.00}take *{7.20}ADVICE*
{8.10}made {8.30}myself, {8.90}I {9.00}did {9.20}something {9.70}right
{9.80}you {10.00}and {10.20}your {10.50}body *{10.80}PERFECT,* {11.40}I {11.80}like
{12.10}say {12.20}I {12.30}won't {12.70}stay {13.00}the *{13.20}NIGHT,* {13.50}but {13.70}I *{13.90}MIGHT*
{14.60}I {14.80}ain't {14.90}never {15.10}felt {15.40}this {15.60}way {15.70}in {16.00}my-
{17.00}I {17.10}ain't {17.30}never {17.50}felt {17.80}this {18.00}way {18.20}in {18.40}my *{18.80}LIFE*
{19.20}'cause {19.60}I, {19.90}I {20.50}don't *{21.00}THINK*""")
P["e64"] = dict(ref="8561dc9e", out="E64_Composure", clip=(0.0, 21.1), pre=(0.0, 0.85), lyr="""
{0.90}I {1.00}probably {1.30}won't {1.50}admit {1.70}it
*{2.00}BUT* *{2.30}I* *{2.50}AM*
{2.80}acquitted, {3.50}addicted
*{4.10}I* *{4.30}PRAY* *{4.40}YOU'LL* *{4.60}NEVER* *{4.90}CHANGE*
{5.60}I {6.10}know {6.40}that {6.60}she {6.80}will {7.00}never {7.20}feel {7.50}the {7.70}same
*{8.40}NO!* *{9.00}OH,* *{9.90}OH!*
*{10.10}AND* *{10.30}SHE* *{10.60}HAS* *{11.10}COMPOSURE*
{12.80}already {13.90}controlled {14.80}ya
*{15.70}I'M* *{16.00}RUNNING* *{16.60}IN* *{16.90}CIRCLES*
{18.00}come {18.30}on, {18.70}just {19.10}come {19.70}closer""")
P["e65"] = dict(ref="08d06255", out="E65_Saint_Sinner", clip=(0.0, 18.6), pre=(15.0, 16.2), lyr="""
{0.30}I'm {0.40}the *{0.60}LYRIC*
{1.00}baby {1.30}you {1.50}could {1.70}be {1.80}the *{2.00}NOTE*
{2.60}record {3.10}that
*{3.40}SAINT,* {3.70}I'm {3.90}a *{4.10}SINNER*
*{4.90}PRIZE,* {5.20}I'm {5.30}a *{5.50}WINNER*
{5.90}and {6.00}it's *{6.20}YOU*
{6.70}what {6.90}did {7.10}I *{7.30}DO* {7.80}to *{8.10}DESERVE* *{8.70}THAT?*
{9.20}paper, {9.50}baby {9.90}I'll {10.10}be {10.20}the *{10.40}PEN*
{11.10}say {11.30}that {11.50}I'm {11.70}the *{11.80}ONE*
{12.50}'cause {12.70}you {12.90}are {13.00}a *{13.20}TEN*
{13.90}real {14.10}and {14.30}not *{14.40}PRETEND*
*{16.30}YEAH* *{16.90}YEAH* *{17.40}YEAH*""")
for name, d in P.items():
    os.makedirs(f"{B}/{name}", exist_ok=True)
    ref = glob.glob(f"{U}/{d['ref']}*")[0]
    if not os.path.exists(f"{B}/{name}/song.m4a"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-c:a", "aac", "-b:a", "256k", f"{B}/{name}/song.m4a"], check=True)
    n = int(name[1:])
    intro = 'INTRO = "sparkle"' if n % 2 else 'SKULL = 0\nSTAR_WIPE = False'
    pre = f"PREROLL = {d['pre']}\nPREROLL_INSTRUMENTAL = True\n" if "pre" in d else ""
    extra = f'SONG_NAME = "{d["name"]}"\n' if "name" in d else ""
    open(f"{B}/{name}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "serif"
TITLE = "{d['out'].split('_', 1)[1].replace('_', ' ').lower()}"
SONG = "song.m4a"
{extra}CLIP = {d['clip']}
{pre}OUTPUT = "{d['out']}_16x9.mp4"
MIN_TOTAL = 17.5
SYLLABLES = True
{intro}
LYRICS = \'\'\'{d['lyr']}
\'\'\'
''')
print("ok")
