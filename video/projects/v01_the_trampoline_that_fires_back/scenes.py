"""Video 336: bounce back. The intro (rocket-and-trampoline hook, then "come back is you"; 3D frames from
blender3d/intro.py), and from the beat drop an animated story in the style of the user's battery-explainer reference
(motion/v01.js). No names, no studies: it talks to "you"."""
import os, json
from PIL import Image
from vkit import make, bigwords
FORMAT = "9:16"
TITLE = ('THE ONE WHO NEEDS', "TO COME BACK IS YOU")
OUTPUT = "336_The_One_Who_Needs_To_Come_Back_Is_You_9x16.mp4"
MUSIC = "viral"
MOTION = "v01"   # everything from the drop on: motion/v01.js (build.sh renders its frames)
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
import wordtimes as _wt
from infokit import RED
from render import WHITE, font
_tm = json.load(open(os.path.join(DIR, "timings.json")))
_w = _wt.line_word_times(DIR, LINES, _tm["segments"], _tm["intro"]) or [None] * len(LINES)

# before the drop: full 3D frames in intro3d/ (rendered by blender3d/intro.py), captions on top, timed to the voice
_LAST = 275   # intro3d/00275.jpg is the last frame before the drop
_grad = Image.new("L", (1080, 1920), 0)
_grad.paste(Image.linear_gradient("L").resize((1080, 820)).point(lambda v: v * 150 // 255), (0, 1100))
_SHADE = Image.new("RGBA", (1080, 1920), (0, 0, 0, 255)); _SHADE.putalpha(_grad)


def _frame(T):
    return Image.open(os.path.join(DIR, "intro3d", "%05d.jpg" % min(_LAST, int(round(T * 30))))).convert("RGBA")


def _room(d, T, dur):     # the hook: the 3D room, slightly darkened at the bottom so the words read
    d._image.paste(Image.alpha_composite(_frame(T), _SHADE), (0, 0))


def _at(i):   # word times of line i in video seconds
    return [(w, s + _tm["segments"][i][0]) for w, s in _w[i]]


HOOK = _room
SCENES[0] = bigwords(_room, LINES[0], _at(0), y=1370, cap=160)
# "come back is you", on black: (word index it starts on, small line, big line, colour), in the lower third
_PHRASES = [(0, "but what really needs to", "", WHITE), (5, "but what really needs to", "COME BACK,", WHITE),
            (7, "", "IS...", WHITE), (8, "", "IS YOU.", RED), (9, "", "YEAH, YOU.", WHITE), (11, "", "DON'T SCROLL.", RED)]


def _dark(d, T, dur):
    d._image.paste(_frame(T), (0, 0))
    words = _at(1)
    cur = None
    for wi, small, big, c in _PHRASES:
        if T >= words[wi][1] - .05:
            cur = (small, big, c, T - words[wi][1] + .05)
    if not cur:
        return
    small, big, c, age = cur
    a = int(255 * min(1.0, age / .1))
    grow = 1 + .3 * max(0.0, 1 - age / .16) ** 2   # slams in
    if small:
        d.text((540, 1290), small, font=font(50), fill=c[:3] + (a,), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, a))
    if not big:
        return
    size = 150
    while d.textlength(big, font=font(size)) > 900:
        size -= 4
    d.text((540, 1405), big, font=font(int(size * grow)), fill=c[:3] + (a,), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0, a))


SCENES[1] = _dark
HOOK.raw = SCENES[0].raw = SCENES[1].raw = True


def _motion(d, T, dur):   # a full frame rendered by motion/render.js, picked by video time
    d._image.paste(Image.open(os.path.join(DIR, "motion", "frames", "%05d.jpg" % round(T * 30))).convert("RGBA"), (0, 0))


_motion.raw = True   # render.py passes video time and adds no fade, push-in or glow of its own
SCENES[2:] = [_motion] * (len(SCENES) - 2)
SPEC = [(l, sc, a) for (l, _s, a), sc in zip(SPEC, SCENES)]
