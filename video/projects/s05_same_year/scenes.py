"""Video 390: You Lived One Day, 365 Times. The whole film is drawn by motion/s05.js (calendar squares, no 3D intro).
Fact behind line 5: routine time is remembered as shorter (Avni-Babad & Ritov 2003); not named in the video."""
import os
from PIL import Image
FORMAT = "9:16"
TITLE = ("YOU LIVED ONE DAY", "365 TIMES")
OUTPUT = "390_You_Lived_One_Day_365_Times_9x16.mp4"
MUSIC = "twofaced"
MUSIC_VOL = 0.23   # the song is loud after its drop: keep the words clear
MOTION = "s05"
MOTION_FROM_START = True   # motion/render.js draws every frame, not only the part after the drop
INTRO = 0.0
SILENT_SECONDS = 0.8
DROP_LINE = 7
DROP_LEAD = 0.0
SILENCE = (3, 3)   # the music cuts out on "Nothing?"
LINES = [
    "You didn't live 365 days this year.",
    "You lived one day. 365 times.",
    "Don't believe me? What did you do on the second Tuesday of March?",
    "Nothing?",
    "But you were there. You woke up. You grabbed your phone. You said, \"I'll start tomorrow.\"",
    "And when your days all look the same, they blur into one. So you look back, and the whole year feels like it disappeared.",
    "Now think of one day you do remember. A trip. A first time. The day you were scared, and did it anyway.",
    "That day had the same 24 hours. But you still have it.",
    "So forget the whole new life in January. Start with one different day.",
    "Take the other road home. Call the person you miss. Walk into the class you keep putting off.",
    "Then do it again next week.",
    "Because a year from now, you'll look back at this one.",
    "So what will you remember about tomorrow?",
    "",
]
# (text, speed x, pitch, loudness, pause after)
ACT = {
    0: [("You didn't live three hundred and sixty-five days this year.", 1.04, .02, 1.1, 0)],
    1: [("You lived one day.", .88, -.03, 1.15, .28), ("Three hundred and sixty-five times.", .95, -.02, 1.1, 0)],
    2: [("Don't believe me?", 1.05, .04, 1.1, .22), ("What did you do on the second Tuesday of March?", 1.0, .01, 1.05, 0)],
    3: [("Nothing?", .85, .01, .85, 0)],
    4: [("But you were there.", .98, 0, 1.05, .25), ("You woke up.", 1.06, .01, 1.0, .12), ("You grabbed your phone.", 1.08, .01, 1.0, .12), ("You said,", 1.03, 0, 1.0, .1), ("I'll start tomorrow.", .9, -.035, .88, 0)],
    5: [("And when your days all look the same,", 1.0, 0, 1.0, .1), ("they blur into one.", .92, -.02, .95, .28), ("So you look back,", 1.0, 0, 1.0, .1), ("and the whole year feels like it disappeared.", .92, -.035, .88, 0)],
    6: [("Now think of one day you do remember.", .98, .015, 1.05, .3), ("A trip.", .95, .02, 1.05, .2), ("A first time.", .95, .02, 1.05, .22), ("The day you were scared,", .95, -.01, .95, .16), ("and did it anyway.", .95, .03, 1.25, 0)],
    7: [("That day had the same twenty-four hours.", .97, .01, 1.2, .25), ("But you still have it.", .87, .01, 1.3, 0)],
    8: [("So forget the whole new life in January.", 1.05, .03, 1.08, .22), ("Start with one different day.", .93, .01, 1.2, 0)],
    9: [("Take the other road home.", 1.04, .03, 1.08, .18), ("Call the person you miss.", 1.0, .02, 1.1, .18), ("Walk into the class you keep putting off.", 1.02, .025, 1.15, 0)],
    10: [("Then do it again next week.", .97, .02, 1.12, 0)],
    11: [("Because a year from now,", 1.0, 0, 1.0, .1), ("you'll look back at this one.", .95, -.01, 1.0, 0)],
    12: [("So what will you remember", .95, .01, 1.05, .08), ("about tomorrow?", .84, .02, 1.15, 0)],
}
PAUSES = {0: .22, 1: .4, 2: 1.0, 3: .7, 4: .4, 5: .45, 6: .7, 7: .5, 8: .35, 9: .3, 10: .35, 11: .3, 12: 1.1}
SPOKEN = LINES   # the voice text itself is in ACT, with the numbers written out
DIR = os.path.dirname(os.path.abspath(__file__))


def _motion(d, T, dur):
    d._image.paste(Image.open(os.path.join(DIR, "motion", "frames", "%05d.jpg" % round(T * 30))).convert("RGBA"), (0, 0))


_motion.raw = True   # render.py passes video time and adds no fade, push-in or glow of its own
HOOK = _motion
SCENES = [_motion] * len(LINES)
SPEC = [(l, s, None) for l, s in zip(LINES, SCENES)]
FOLLOW_SUB = ("FOR DAILY IDEAS THAT", "MAKE YOU THINK.")
