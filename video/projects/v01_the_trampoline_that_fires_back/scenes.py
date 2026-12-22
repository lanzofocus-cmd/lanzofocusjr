"""Video 336: bounce back. Rocket-and-trampoline cold hook, then the glowing stick figure story (style of the user's TikTok reference).
No names, no studies: it talks to "you"."""
import os, json
from vkit import make
FORMAT = "9:16"
TITLE = ('THE ONE WHO NEEDS', "TO COME BACK IS YOU")
OUTPUT = "336_The_One_Who_Needs_To_Come_Back_Is_You_9x16.mp4"
MUSIC = "viral"
INTRO = 0.3
SILENT_SECONDS = 0.8
DROP_LINE = 2   # the song's drop hits as the stick-figure story starts (like the reference)
LN = [
    "What happens when you fire a rocket at a trampoline? It comes right back.",
    "But what really needs to come back, is you. Yeah, you. Don't scroll.",
    "You used to wake up with plans. Now you just get through the day.",
    "You used to text first. Now you leave people on read.",
    "You used to say, watch me. Now you say, maybe later.",
    "One bad week became a bad month. And you started thinking, this is just who I am.",
    "It's not.",
    "A trampoline goes down before it sends you up. The deeper you sink, the harder it throws you back.",
    "So don't wait for Monday. Get up. Reply to that message. Open that book.",
    "That's your first bounce.",
]
RAW = " ".join(LN) + " Follow LanzoFocus for more."
DIR = os.path.dirname(os.path.abspath(__file__))
CFG = dict(dir=DIR, stunt="v01clean", params={}, slam="", lines=LN)
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, _ = make(RAW, CFG, INTRO)
PAUSES = {0: 0.25, 1: 0.75, 2: 0.3, 3: 0.3, 4: 0.3, 5: 0.35, 6: 0.3, 7: 0.3, 8: 0.25}
import stickkit as K, wordtimes as _wt
from infokit import RED, SOFT
from render import WHITE
G = K.GOLD
_tm = json.load(open(os.path.join(DIR, "timings.json")))
_w = _wt.line_word_times(DIR, LINES, _tm["segments"], _tm["intro"]) or [None] * len(LINES)
_S = [
    (K.sc_you, [(0, "", "", WHITE), (0, "but what really needs to", "COME BACK,", WHITE), (8, "", "IS YOU.", RED), (10, "", "YEAH, YOU.", WHITE), (12, "", "DON'T SCROLL.", RED)]),
    (K.sc_plans, [(0, "you used to wake up with", "PLANS.", WHITE), (8, "now you just", "GET THROUGH THE DAY.", RED)]),
    (K.sc_read, [(0, "you used to", "TEXT FIRST.", WHITE), (5, "now you leave people", "ON READ.", RED)]),
    (K.sc_say, [(0, "you used to say", "", WHITE), (4, "you used to say", '"WATCH ME."', G), (6, "now you say", "", RED), (9, "now you say", '"MAYBE LATER."', RED)]),
    (K.sc_sink, [(0, "one bad week", "", WHITE), (4, "became a", "BAD MONTH.", WHITE), (7, "and you started thinking", "", WHITE), (11, "", '"THIS IS JUST WHO I AM."', RED)]),
    (K.sc_not, [(0, "", "IT'S", WHITE), (1, "", "IT'S NOT.", G)]),
    (K.sc_tramp, [(0, "a trampoline", "GOES DOWN", WHITE), (4, "before it", "SENDS YOU UP.", G), (9, "", "THE DEEPER YOU SINK,", WHITE), (13, "", "THE HARDER IT THROWS YOU BACK.", G)]),
    (K.sc_monday, [(0, "so don't wait for", "", WHITE), (5, "", "GET UP.", WHITE), (7, "", "REPLY.", WHITE), (11, "", "OPEN THAT BOOK.", G)]),
    (K.sc_bounce, [(0, "that's your", "FIRST BOUNCE.", G)]),
]
for _i, (_f, _c) in enumerate(_S):
    SCENES[1 + _i] = K.scene(_f, LINES[1 + _i], _c, times=_w[1 + _i])
# the cut snaps back to the drop, 0.35 s earlier than usual: keep the word timing on the voice
SCENES[2] = (lambda f: (lambda d, t, dur: f(d, max(0.0, t - 0.35), dur)))(SCENES[2])
SPEC = [(l, sc, a) for (l, _s, a), sc in zip(SPEC, SCENES)]
