from kit import build, follow_sub, hook

TITLE = ("A BAD DAY VS", "A BAD DIRECTION")
OUTPUT = "308_The_Difference_Between_A_Bad_Day_And_A_Bad_Direction_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("A bad day can make everything feel wrong.", "chart", dict(kind="down", lbl="TODAY", acc="BAD EVERYTHING")),
    ("You make a mistake. Something doesn't work. You feel tired. You lose motivation.", "list", dict(items=["A MISTAKE", "IT DIDN'T WORK", "TIRED", "NO MOTIVATION"], mode="strike", acc="MISTAKE TIRED MOTIVATION")),
    ("And suddenly, you're questioning everything.", "question", dict(a_lbl="IS ANY OF", b_lbl="THIS WORTH IT?", acc="QUESTIONING")),
    ("But a bad day isn't automatically evidence that you're moving in the wrong direction.", "doc", dict(title="BAD DAY", empty=False, stamp="NOT PROOF", acc="EVIDENCE WRONG DIRECTION")),
    ("Sometimes it simply means today was difficult.", "big", dict(text="TODAY", sub="WAS HARD. THAT'S ALL.", acc="TODAY DIFFICULT")),
    ("The important thing is to look at patterns rather than isolated moments.", "dots", dict(connect=True, acc="PATTERNS ISOLATED")),
    ("Are you consistently learning?", "list", dict(items=["LEARNING?"], mode="empty", acc="LEARNING")),
    ("Are you improving over time?", "chart", dict(kind="up", lbl="OVER TIME", acc="IMPROVING")),
    ("Does the direction still matter to you?", "compass", dict(lbl="STILL MATTERS?", acc="DIRECTION MATTER")),
    ("Or are you repeatedly ignoring signs that something needs to change?", "loop", dict(items=["SIGN", "IGNORE", "SIGN", "IGNORE"], acc="IGNORING SIGNS")),
    ("One bad day shouldn't destroy a good direction.", "chart", dict(kind="wave", lbl="ONE DIP, STILL UP", drop=True, acc="ONE DESTROY GOOD DIRECTION")),
    ("But repeated problems deserve attention.", "list", dict(items=["REPEATED PROBLEMS"], mode="tag", tag="LOOK CLOSER", acc="REPEATED ATTENTION")),
    ("Learn to distinguish between temporary difficulty and a pattern that needs a different approach.", "scale", dict(left="TEMPORARY", right="PATTERN", tip=0, acc="TEMPORARY PATTERN APPROACH")),
    ("Don't make a permanent decision based only on one difficult day.", "cta", dict(kind="save", lbl="ONE DAY ISN'T THE PATH", acc="PERMANENT ONE DAY")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="TODAY", start=70, end=8, lbl2="THE LAST 6 MONTHS", start2=20, end2=78, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
