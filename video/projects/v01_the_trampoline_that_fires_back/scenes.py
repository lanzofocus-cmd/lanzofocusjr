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
# (text, speed x, pitch, loudness, pause after): bright and quick for "you used to", low and slow for "now"
ACT = {
    0: [("What happens when you fire a rocket at a trampoline?", 1.05, .035, 1.0, .28), ("It comes right back.", .97, 0, 1.15, 0)],
    1: [("But what really needs to come back,", .98, 0, 1.0, .2), ("is you.", .82, -.035, 1.2, .38), ("Yeah, you.", .95, .02, 1.05, .22), ("Don't scroll.", .9, -.02, 1.25, 0)],
    2: [("You used to wake up with plans.", 1.05, .035, 1.08, .26), ("Now you just get through the day.", .9, -.035, .85, 0)],
    3: [("You used to text first.", 1.05, .035, 1.08, .26), ("Now you leave people on read.", .9, -.035, .85, 0)],
    4: [("You used to say, watch me.", 1.02, .045, 1.15, .26), ("Now you say, maybe later.", .85, -.045, .78, 0)],
    5: [("One bad week became a bad month.", .96, -.01, .95, .25), ("And you started thinking,", .98, -.02, .9, .2), ("this is just who I am.", .84, -.045, .8, 0)],
    6: [("It's not.", .84, .01, 1.45, 0)],
    7: [("A trampoline goes down before it sends you up.", 1.0, 0, 1.0, .32), ("The deeper you sink,", .92, .005, 1.05, .16), ("the harder it throws you back.", 1.03, .05, 1.35, 0)],
    8: [("So don't wait for Monday.", 1.07, .03, 1.08, .22), ("Get up.", .94, .025, 1.35, .24), ("Reply to that message.", 1.03, .03, 1.12, .18), ("Open that book.", .95, .01, 1.18, 0)],
    9: [("That's your first bounce.", .84, -.01, 1.12, 0)],
}
RAW = " ".join(LN) + " Follow LanzoFocus for more."
DIR = os.path.dirname(os.path.abspath(__file__))
CFG = dict(dir=DIR, stunt="v01clean", params={}, slam="", lines=LN)
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, _ = make(RAW, CFG, INTRO)
DROP_LEAD = 0.75   # the drop plays alone this long before the voice comes back
PAUSES = {0: 0.25, 1: 1.1, 2: 0.3, 3: 0.3, 4: 0.3, 5: 0.35, 6: 0.3, 7: 0.3, 8: 0.25}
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
SCENES[2] = (lambda f: (lambda d, t, dur: f(d, max(0.0, t - (DROP_LEAD - 0.15)), dur)))(SCENES[2])
SPEC = [(l, sc, a) for (l, _s, a), sc in zip(SPEC, SCENES)]
