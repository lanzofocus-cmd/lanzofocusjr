from kit import build, follow_sub, hook

TITLE = ("THE PROBLEM WITH", "ALWAYS WANTING MORE")
OUTPUT = "325_The_Problem_With_Always_Wanting_More_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Wanting more can motivate you.", "gauge", dict(lbl="MOTIVATION", start=0.3, end=0.9, acc="WANTING MOTIVATE")),
    ("You can improve your skills. Build something. Explore new opportunities.", "list", dict(items=["IMPROVE SKILLS", "BUILD SOMETHING", "EXPLORE"], mode="check", acc="SKILLS BUILD EXPLORE")),
    ("But when every achievement immediately becomes insufficient, nothing feels complete.", "puzzle", dict(missing=True, lbl="NEVER COMPLETE", acc="INSUFFICIENT COMPLETE")),
    ("You reach a goal. Then you create another.", "stairs", dict(n=9, climb=6, highlight=8, acc="GOAL ANOTHER")),
    ("You improve. Then you compare yourself to someone better.", "timeline", dict(compare=True, acc="IMPROVE COMPARE BETTER")),
    ("You buy something. Then you want something else.", "price", dict(text="NEXT ONE", sub="ALWAYS ONE MORE", acc="BUY ELSE")),
    ("Ambition can become an endless chase if you never pause to recognize what you've achieved.", "loop", dict(items=["WANT", "GET", "BORED", "WANT"], acc="ENDLESS CHASE PAUSE")),
    ("The answer isn't to stop growing.", "list", dict(items=["STOP GROWING"], mode="strike", acc="GROWING")),
    ("It's to stop treating your current life as worthless until the next goal arrives.", "hud", dict(lbl="VALUE OF NOW", start=5, end=100, icons="heart", crowd=0, drop=True, acc="CURRENT WORTHLESS NEXT")),
    ("Growth and appreciation can exist together.", "list", dict(items=["GROWTH", "APPRECIATION"], mode="check", acc="GROWTH APPRECIATION")),
    ("You can continue moving forward without constantly dismissing where you already are.", "map", dict(a_lbl="WHERE YOU ARE", b_lbl="WHERE YOU'RE GOING", acc="FORWARD DISMISSING ALREADY")),
    ("Before setting your next goal, acknowledge one thing you've already accomplished.", "cta", dict(kind="comment", lbl="ONE THING YOU DID", acc="ACKNOWLEDGE ACCOMPLISHED")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WANTING MORE", start=30, end=100, lbl2="ENJOYING WHAT YOU HAVE", start2=50, end2=4, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
