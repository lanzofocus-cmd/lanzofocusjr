import os, subprocess, glob
U = "/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
P = {}
P["e14"] = dict(ref="1a5d8c18", out="E14_Dancing_In_The_Ghetto", intro="star", clip=(0.45, 10.48), lyr="""
{1.57}yo {1.90}solo {2.47}sé {2.67}que {2.87}montaron
*{3.47}DAN* *{3.63}DANCIN* *{3.90}AT* *{4.07}DI* *{4.33}GHET* *{4.77}GHETTO*
*{5.47}IN* *{5.67}INNA* *{5.97}DI* *{6.17}GHET* *{6.73}GHETTO*
{7.17}party {7.60}in {7.90}di {8.07}ghetto
*{9.23}IN* *{9.50}INNA* *{9.73}DI* *{10.00}GHET*""")
P["e15"] = dict(ref="7213eb01", out="E15_Family", intro="skull", clip=(0.45, 18.5), pre=(5.8, 6.9), lyr="""
{0.53}what {0.80}you {1.00}need?
*{2.67}SHE* *{2.97}GIVE* *{3.23}TEN* *{3.53}FOLDS*
{3.83}come {4.07}here, {4.37}papa {4.90}plant {5.23}your {5.33}seed
*{7.10}SHE* *{7.43}CAN* *{7.77}GROW* *{8.05}IT* *{8.33}FROM* *{8.53}HER* *{8.83}WOMB*
*{9.27}A* *{9.50}FA* *{9.70}FAMI* *{9.97}FAMILY*
{11.53}provide {12.07}lovin' {12.77}overlooked
*{13.57}AND* *{14.03}UNA* *{14.43}UNAPPRE* *{15.27}UNAPPRECIATE* *{15.77}UNAPPRECIATED*
{16.27}you {16.63}see?""")
P["e16"] = dict(ref="d412f413", out="E16_On_The_Floor", intro="star", clip=(0.43, 23.15), lyr="""
{1.53}don't {2.00}stop {2.33}keep {2.77}it {3.00}moving
*{3.43}PUT* *{3.53}YOUR* *{3.93}DRINKS* *{4.33}UP*
*{4.83}WOAH!*
{5.20}pick {5.57}your {5.70}body {6.17}up {6.43}and
*{6.77}IT* *{7.10}ON* *{7.30}THE* *{7.67}FLOOR*
{8.83}let {9.20}the {9.33}rhythm {9.90}change
*{10.13}YOUR* *{10.37}WORLD* *{10.73}ON* *{11.07}THE* *{11.27}FLOOR*
{12.47}you {12.70}know {13.00}we're {13.17}running
*{13.53}SIT* *{13.77}TO* *{14.03}TONIGHT* *{14.40}ON* *{14.73}THE* *{15.00}FLOOR*
{15.67}brazil, {16.50}morocco, {17.70}london {18.20}to {18.53}ibiza
*{19.63}STRAIGHT* *{20.03}TO* *{20.37}LA* *{20.73}NEW* *{20.90}NEWYORK*
{21.47}vegas {21.87}to {22.20}africa""")
P["e17"] = dict(ref="3ba5ba1e", out="E17_Dancing_On_My_Own", intro="skull", clip=(0.45, 20.43), pre=(7.0, 8.1), lyr="""
{0.53}cause {1.00}everytime {1.27}i {1.40}read {1.70}your {1.93}message
*{3.03}I* *{3.20}WISH* *{3.50}WASNT* *{3.90}ONE* *{4.10}YOUR* *{4.57}EX* *{4.83}EXES*
{5.63}now {5.83}i'm {6.13}the {6.37}fool
*{8.53}SINCE* *{8.93}YOUVE* *{9.27}BEEN* *{9.50}GONE*
{10.53}been {10.63}dancing {11.33}on {11.73}my {12.07}own
*{12.83}THERES* *{13.27}BOYS* *{13.57}UP* *{13.87}IN* *{14.20}MY* *{14.53}ZONE*
{15.47}but {15.80}they {16.03}can't {16.43}turn {16.90}me {17.17}on
*{18.57}CAUSE* *{19.10}BABY* *{19.50}YOUR*""")
P["e18"] = dict(ref="9b2186b3", out="E18_Dearest_Friend", intro="star", clip=(0.1, 15.73), lyr="""
{1.20}i {1.50}wanna {1.77}ruin {2.27}our {2.73}friendship
*{4.70}WE* *{5.10}SHOULD* *{5.27}BE* *{5.50}LOVERS* *{5.90}INS* *{6.37}INSTEAD*
{8.60}i {8.89}don't {9.02}know {9.30}how {9.43}to {9.83}say {10.30}this
*{12.20}CUZ* *{12.40}YOURE* *{12.73}REALLY* *{13.07}MY* *{13.50}DEAR* *{13.90}DEAREST* *{14.47}FRIEND*""")
P["e19"] = dict(ref="a0b8995d", out="E19_Dracula", intro="skull", clip=(0.12, 17.85), pre=(2.6, 3.7), lyr="""
{0.20}in {0.27}the {0.40}end
{0.83}i {1.00}hope {1.33}it's {1.63}you {1.90}and {2.13}me
{4.13}in {4.47}the {4.83}darkness
{5.40}i {5.77}would {6.27}never {6.77}leave {7.13}you
{8.70}saw {8.90}this {9.20}moment {9.70}coming {10.07}from {10.57}afar
{11.93}now {12.13}here {12.40}we {12.77}are
{14.47}run {14.70}from {15.33}the {15.83}sunlight {16.33}dracula""")
P["e20"] = dict(ref="dad51f84", out="E20_Lie_Lie_Lie", intro="star", clip=(0.12, 10.98), pre=(2.55, 3.3), lyr="""
{0.20}cause {0.33}i {0.57}don't {0.83}wanna {1.07}live {1.33}a
{1.90}lie, {2.13}lie, {2.50}lie
{3.33}should {3.57}tell {3.70}my {4.07}boyfriend
{4.53}what {4.90}i {5.27}been {5.77}doin'
{7.07}been {7.20}thinkin' {7.47}of {7.83}you
{8.90}every {9.03}time {9.27}i {9.63}screw {9.90}him""")
P["e21"] = dict(ref="d4543829", out="E21_Mad_Love", intro="skull", clip=(0.2, 21.25), pre=(1.25, 2.4), lyr="""
{0.27}now {0.40}we're {0.50}through {0.63}with {0.77}all {0.87}the {1.03}talk?
*{2.47}I* *{2.67}AINT* *{2.83}PLAYING* *{3.10}ANY* *{3.33}ANYMORE*
{4.53}you {4.70}heard {4.87}me {4.97}when {5.13}i {5.23}said {5.40}before
*{6.24}YOU* *{6.37}BETTER* *{6.67}IT* *{6.93}DO* *{7.23}DOWN* *{7.43}DO* *{7.60}DOWN*
{8.30}made {8.43}me {8.60}say
*{9.10}YOU* *{9.30}KNOW* *{9.47}WHAT* *{9.67}I* *{9.90}LIKE*
{11.03}come {11.33}put {11.43}your {11.60}body
*{11.87}ON* *{12.17}MINE*
{13.50}keep {13.63}it {13.83}up {13.97}all {14.40}night *{14.63}NIGHT*
{15.47}don't {15.67}let {15.80}me {15.87}down
*{16.30}DO* *{16.63}DOWN*
{17.37}all {17.67}night {17.90}give {18.00}me {18.10}mad {18.50}love
*{19.57}ALL* *{19.90}NIGHT* *{20.10}GIVE* *{20.30}MAD* *{20.70}LOVE*""")
for name, d in P.items():
    os.makedirs(name, exist_ok=True)
    ref = glob.glob(f"{U}/{d['ref']}*.mp4")[0]
    if not os.path.exists(f"{name}/song.m4a"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-c:a", "aac", "-b:a", "256k", f"{name}/song.m4a"], check=True)
    intro = 'INTRO = "sparkle"' if d["intro"] == "star" else "SKULL = 0"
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
