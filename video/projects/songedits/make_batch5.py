import os, subprocess, glob
U = "/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
P = {}
P["e25"] = dict(ref="7f126fb2", out="E25_Catch_You_If_You_Fall", clip=(0.2, 17.25), pre=(8.6, 9.7), lyr="""
{0.27}i {0.47}was {0.83}afraid {1.13}to {1.40}leave {1.73}you
{2.00}on {2.30}your {2.63}own
*{3.00}SAID* *{3.63}I'D* *{3.80}CATCH* *{4.23}YOU* *{4.47}IF* *{4.73}YOU* *{4.93}FALL*
{6.73}and {7.17}if {7.27}they {7.60}laugh {7.90}then {8.23}f*ck {8.37}'em *{8.57}ALL*
{10.47}and {10.93}then {11.20}i {11.43}got {11.77}you {11.90}off {12.07}your {12.27}knees
*{12.63}PUT* *{13.00}YOU* *{13.27}RIGHT* *{13.43}BACK* *{13.73}ON* *{13.90}YOUR* *{14.23}FEET*
{14.33}just {14.73}so {15.07}you {15.33}could {15.60}take {15.93}advantage {16.57}of {16.93}me""")
P["e26"] = dict(ref="60e72974", out="E26_Died_In_Your_Arms", clip=(1.43, 23.3), lyr="""
{2.53}oh, {2.80}i
{3.90}i {4.13}just {4.37}died {4.77}in {5.13}your *{5.43}ARMS* {6.03}to *{6.30}TONIGHT*
{8.17}it {8.37}must {8.67}have {8.93}been {9.27}something {9.77}you {10.17}said
{11.63}i {11.87}just {12.07}died {12.43}in {12.70}your *{12.97}ARMS* *{13.73}TONIGHT*
{18.10}oh, {18.37}i
{19.47}i {19.70}just {19.93}died {20.33}in {20.53}your *{20.83}ARMS* {21.50}to *{21.77}TONIGHT*""")
P["e27"] = dict(ref="6012d956", out="E27_Last_Christmas", clip=(3.2, 23.0), lyr="""
{4.33}last *{5.23}CHRISTMAS*
{6.43}i {6.73}gave {7.00}you {7.30}my *{7.60}HEART*
{8.50}but {8.77}the {9.10}very {9.60}next {10.13}day
{11.10}you {11.37}gave {11.67}it *{11.97}AWAY*
{12.27}you {12.53}gave {12.83}it *{13.13}AWAY*
{13.83}this {14.50}year
{15.67}to {15.97}save {16.33}me {16.60}from *{16.87}TEARS*
{18.23}i'll {18.57}give {18.80}it {19.00}to {19.20}someone *{20.30}SPECIAL*""")
P["e28"] = dict(ref="35a5de54", out="E28_Monster", clip=(0.8, 16.6), lyr="""
{1.93}i {2.17}wanna {2.57}be {2.87}your *{3.13}SLAVE*
{3.43}i {3.83}wanna {4.33}be {4.63}your *{4.93}MASTER*
{5.50}i {5.90}wanna {6.30}make {6.53}your *{6.77}HEARTBEAT*
{7.47}run {7.80}like *{8.10}ROLLERCOASTERS*
{9.27}i {9.53}wanna {9.77}be {10.13}your {10.43}good *{10.70}BOY*
{10.97}i {11.23}wanna {11.70}be {12.00}a *{12.20}GANGSTER*
{12.90}'cause {13.10}you {13.30}can {13.50}be {13.70}the *{13.93}BEAUTY*
{14.50}and {14.80}i {15.07}could {15.37}be {15.60}the *{15.83}MONSTER*""")
P["e29"] = dict(ref="4f2a8db0", out="E29_Marmeladnyj", clip=(0.2, 21.3), pre=(3.4, 4.4), lyr="""
{0.33}moj *{0.63}MARMELADNYJ*
{2.00}ya {2.43}ne *{2.73}PRAVA*
{4.47}poprobuj *{5.47}MUACH*
{6.87}poprobuj *{7.67}DZHAGA*
{9.00}poprobuj {9.87}uh {10.53}uh
{11.20}mne {11.50}eto {11.87}nado, {12.43}nado
{13.27}opyat {13.73}mne *{14.13}KAZHETSYA*
{14.90}chto {15.17}kruzhi {15.80}tsya *{16.57}GOLOVA*
{17.53}moj *{17.87}MARMELADNYJ*
{19.50}ya {19.80}ne *{20.10}PRAVA*""")
P["e30"] = dict(ref="5af7a9e6", out="E30_Love_Is_A_Tower", clip=(0.5, 18.2), pre=(16.6, 17.7), lyr="""
{0.73}and {0.97}love {1.47}is {1.63}a *{1.73}TOWER*
{2.50}where {2.73}all {2.93}of {3.10}us {3.33}can *{3.53}LIVE*
{4.20}you'll {4.43}change {5.10}your *{5.33}NAME*
{5.87}or {6.23}change {6.63}your *{6.90}MIND*
{7.63}and {7.97}leave {8.33}this
{8.73}f*cked {9.17}up {9.70}place *{10.07}BEHIND*
{11.03}but {11.27}i'll *{11.97}KNOW*
{12.70}i'll *{13.10}KNOW*""")
P["e31"] = dict(ref="726b0235", out="E31_Diary", clip=(0.05, 9.0), pre=(2.6, 3.7), lyr="""
{0.13}you {0.27}left {0.53}your *{0.83}DIARY*
{1.57}at {1.77}my *{2.00}HOUSE*
{4.03}and {4.27}i {4.43}read {4.87}those *{5.20}PAGES*
{6.27}do {6.43}you {6.60}really {6.83}love {7.20}me, *{7.70}BABY?*""")
P["e32"] = dict(ref="514b6eb5", out="E32_Bridges_Burn", clip=(0.0, 14.6), lyr="""
{0.93}you {1.10}taught {1.23}a {1.53}lesson
{1.93}to {2.23}me {2.47}that {2.70}i {2.87}had {3.07}to {3.30}learn
{4.37}and {4.63}i'm {4.83}so *{5.07}SORRY*
{5.43}'cause {5.67}you {5.90}let {6.10}our *{6.33}BRIDGES* *{6.73}BURN*
{7.73}i {8.00}said {8.27}i {8.43}love {8.70}you
{8.93}and {9.13}i {9.33}wish {9.57}i {9.73}never *{10.13}DID*
{11.23}i {11.47}swear {11.70}to *{11.87}GOD*
{12.10}i {12.33}swear {12.57}to *{12.73}GOD*
{12.97}you *{13.20}ST*P1D* *{13.50}B*TCH*""")
P["e33"] = dict(ref="54e0f5d6", out="E33_Que_Sera", clip=(3.2, 27.9), lyr="""
{4.37}ooh
{6.67}qué *{7.00}SERÁ*
{9.57}no {9.90}tiene *{10.17}TAMAYO*
{10.90}y {11.07}es *{11.27}NATURALEZA*
{12.50}anda {12.83}es {13.07}las *{13.37}BOCAS*
{13.87}y {14.07}en {14.27}las *{14.47}CABEZAS*
{16.27}ooh
{18.53}qué *{18.87}SERÁ*
{21.47}todos {21.83}los {22.10}ninitos {22.67}los *{22.90}INVESTIGARAN*
{24.47}y {24.63}ningun *{24.93}AVISO*
{25.60}los {25.83}podra *{26.10}EVITAR*""")
P["e34"] = dict(ref="e7a7491d", out="E34_Set_The_Pace", clip=(3.9, 27.6), lyr="""
{5.07}i'll {5.53}let {6.03}you {6.43}set {6.90}the *{7.43}PACE*
{10.20}'cause {10.57}i'm {11.07}not {11.53}thinking *{12.43}STRAIGHT*
{15.23}my {15.63}head's {16.17}spinning *{17.10}AROUND*
{18.03}i {18.50}can't {19.03}see {19.53}clear {20.47}no *{20.83}MORE*
{24.50}what {24.67}are {24.80}you {25.00}waiting *{25.60}FOR?*""")
P["e35"] = dict(ref="731c0f7f", out="E35_Monster_Under_My_Bed", clip=(0.2, 22.5), pre=(20.9, 22.0), lyr="""
{0.43}i'm {0.73}friends {1.23}with {1.50}the *{1.73}MONSTER*
{2.97}that's {3.30}under {3.70}my *{4.40}BED*
{5.40}get {5.67}along {5.87}with {6.30}the *{6.63}VOICES*
{7.90}inside {8.40}of {8.70}my *{9.23}HEAD*
{10.30}you're {10.60}tryin' {11.10}to {11.43}save *{12.03}ME*
{12.63}stop {13.03}holdin' {13.50}your *{14.17}BREATH*
{15.07}and {15.40}you {15.73}think {16.03}i'm *{16.30}CRAZY*
{17.43}yeah, {17.80}you {18.10}think {18.43}i'm *{18.80}CRAZY*
{19.87}well, {20.13}that's *{20.40}NOTHIN'*""")
P["e36"] = dict(ref="842c7ac5", out="E36_Below_Zero", clip=(0.0, 21.3), lyr="""
{0.90}so {1.13}come {2.00}on
{2.93}let's {3.63}go, {4.37}let's {4.63}go
*{4.87}BELOW* *{5.50}ZERO*
{6.03}and {6.30}hide {6.60}from {6.93}the *{7.17}SUN*
{7.73}i'll {8.00}love {8.33}you *{8.63}FOREVER*
{9.40}where {9.73}we'll {10.00}have {10.27}some *{10.60}FUN*
*{11.13}YES*
{11.47}let's {11.80}hit {12.03}the {12.27}north *{12.60}POLE*
{12.93}and {13.23}live *{13.50}HAPPILY*
{14.63}please {14.90}don't *{15.23}CRY*
{15.47}no {15.77}tears *{16.17}NOW*
{16.43}it's *{16.70}CHRISTMAS* *{17.17}BABY*
{18.03}my {18.37}snowman {19.43}and {20.00}me""")
P["e37"] = dict(ref="2ec9a3f5", out="E37_An_Eater", clip=(0.3, 15.1), pre=(8.6, 9.4), lyr="""
{0.47}an *{0.80}EATER*
{2.50}i {2.80}need *{3.23}HER*
{4.63}take {4.97}some {5.13}of {5.30}this
{5.53}it'll {5.73}calm {6.00}you *{6.23}DOWN*
{6.83}you {7.03}might {7.27}as {7.47}well
{7.67}come *{8.10}AROUND*
{9.50}just {9.80}come *{10.07}AROUND*
{11.50}just {11.80}come *{12.07}AROUND*
{12.80}take {13.03}some {13.20}of {13.43}this
{13.67}it'll {13.83}calm {14.03}you *{14.20}DOWN*""")
P["e38"] = dict(ref="469ca1a1", out="E38_Mr_Snow", clip=(0.05, 20.7), pre=(6.9, 8.0), lyr="""
{0.17}i {0.53}want {0.80}you {1.13}to {1.40}know
{1.90}that {2.23}i'm {2.50}never *{3.07}LEAVING*
{3.60}'cause {3.97}i'm *{4.23}MR.* *{4.53}SNOW*
{5.30}till *{5.60}D*ATH*
{5.93}we'll {6.20}be *{6.57}FREEZIN'*
*{6.90}YEAH*
{7.37}you {7.70}are {7.97}my *{8.27}HOME*
{8.80}my {9.13}home {9.37}for {9.67}all *{9.97}SEASONS*
{10.53}so {10.87}come {11.63}on
{11.90}on, {12.50}let's {13.30}go
{14.00}let's {14.33}go *{14.67}BELOW* *{15.10}ZERO*
{15.67}and {16.00}hide {16.30}from {16.57}the *{16.83}SUN*
{17.37}i'll {17.63}love {18.00}you *{18.30}FOREVER*
{19.17}oh {19.40}we'll {19.67}have {20.00}some *{20.33}FUN*""")
for name, d in P.items():
    os.makedirs(name, exist_ok=True)
    ref = glob.glob(f"{U}/{d['ref']}*")[0]
    if not os.path.exists(f"{name}/song.m4a"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-c:a", "aac", "-b:a", "256k", f"{name}/song.m4a"], check=True)
    n = int(name[1:])
    intro = 'INTRO = "sparkle"' if n % 2 else "SKULL = 0"
    pre = f"PREROLL = {d['pre']}\nPREROLL_INSTRUMENTAL = True\n" if "pre" in d else ""
    open(f"{name}/edit.py", "w").write(f'''STYLE = "burgundy"
FONT = "sans"
TITLE = "{d['out'].split('_', 1)[1].replace('_', ' ').lower()}"
SONG = "song.m4a"
CLIP = {d['clip']}
{pre}OUTPUT = "{d['out']}_16x9.mp4"
{intro}
LYRICS = \'\'\'{d['lyr']}
\'\'\'
''')
print("ok", len(P))
