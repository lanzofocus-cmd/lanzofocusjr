from kit import build, follow_sub, hook

TITLE = ("THE VALUE OF A", "SECOND ATTEMPT")
OUTPUT = "301_The_Value_Of_A_Second_Attempt_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("The first attempt reveals what you imagined.", "frame", dict(who="WHAT YOU IMAGINED", acc="FIRST IMAGINED")),
    ("The second attempt reveals what you learned.", "frame", dict(who="ATTEMPT 1", new="ATTEMPT 2", drop=True, acc="SECOND LEARNED")),
    ("The first time you try something, you're often discovering the basic structure.", "puzzle", dict(missing=True, lbl="THE STRUCTURE", acc="DISCOVERING STRUCTURE")),
    ("You don't know where the difficulties are.", "fog", dict(lbl="DIFFICULTIES?", acc="DIFFICULTIES")),
    ("You don't know which mistakes are likely.", "question", dict(a_lbl="WHICH", b_lbl="MISTAKES?", acc="MISTAKES")),
    ("You don't know what actually works for you.", "compass", dict(lbl="WHAT WORKS?", settle=False, acc="WORKS")),
    ("But after the first attempt, you have information.", "doc", dict(title="ATTEMPT 1", empty=False, stamp="DATA", acc="INFORMATION")),
    ("You can adjust.", "list", dict(items=["ADJUST"], mode="check", acc="ADJUST")),
    ("You can remove unnecessary steps.", "list", dict(items=["ADJUST", "CUT WASTED STEPS"], mode="check", acc="UNNECESSARY")),
    ("You can improve the parts that failed.", "list", dict(items=["ADJUST", "CUT WASTED STEPS", "FIX WHAT FAILED"], mode="check", acc="IMPROVE FAILED")),
    ("And this is why restarting isn't always a sign of weakness.", "sticker", dict(tags=["WEAK"], strike=True, acc="RESTARTING WEAKNESS")),
    ("Sometimes it means you're approaching the same challenge with better understanding.", "stairs", dict(n=6, climb=2, acc="SAME BETTER UNDERSTANDING")),
    ("The goal isn't to make your first attempt perfect.", "list", dict(items=["PERFECT FIRST TRY"], mode="strike", acc="FIRST PERFECT")),
    ("The goal is to make your next attempt better informed.", "hud", dict(lbl="ATTEMPT #2 INFORMED BY #1", start=0, end=85, icons=None, crowd=0, acc="NEXT INFORMED")),
    ("If your first attempt failed, what did it teach you that you can use next time?", "cta", dict(kind="comment", lbl="WHAT IT TAUGHT YOU", acc="FAILED TEACH NEXT")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="ATTEMPT #1", start=0, end=35, lbl2="ATTEMPT #2", start2=0, end2=80, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
