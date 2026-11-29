from kit import build, follow_sub, hook

TITLE = ("PROGRESS", "ISN'T LINEAR")
OUTPUT = "310_The_Moment_You_Realize_Progress_Isnt_Linear_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Progress is rarely a straight line.", "chart", dict(kind="wave", lbl="REAL PROGRESS", acc="PROGRESS STRAIGHT")),
    ("You improve. Then you struggle.", "chart", dict(kind="wave", lbl="UP, THEN DOWN", acc="IMPROVE STRUGGLE")),
    ("You understand something. Then you encounter a harder version.", "stairs", dict(n=6, climb=3, acc="UNDERSTAND HARDER")),
    ("You make progress for weeks and suddenly feel like you've gone backward.", "timeline", dict(n=10, progress=0.5, tag="FEELS BACKWARD", acc="WEEKS BACKWARD")),
    ("But development often happens unevenly.", "bricks", dict(rows=4, lbl="UNEVEN", uneven=True, acc="DEVELOPMENT UNEVENLY")),
    ("Some improvements are visible immediately.", "progress", dict(lbl="VISIBLE", value=0.4, acc="VISIBLE IMMEDIATELY")),
    ("Others take time to become noticeable.", "progress", dict(lbl="HIDDEN GROWTH", value=0.6, invisible=True, acc="TIME NOTICEABLE")),
    ("And sometimes a difficult period is where you're discovering what your previous approach couldn't handle.", "iceberg", dict(top="THE STRUGGLE", bottom="THE NEW LESSON", acc="DIFFICULT DISCOVERING")),
    ("This doesn't mean every setback is secretly good.", "list", dict(items=["EVERY SETBACK IS GOOD"], mode="strike", acc="SETBACK SECRETLY")),
    ("Some setbacks require changes. Some require rest. Some require help.", "list", dict(items=["CHANGES", "REST", "HELP"], mode="check", acc="CHANGES REST HELP")),
    ("But they don't automatically erase everything you've learned.", "book", dict(chapter="STILL LEARNED", acc="ERASE LEARNED")),
    ("Progress isn't measured by never struggling again.", "list", dict(items=["NEVER STRUGGLE AGAIN"], mode="strike", acc="MEASURED NEVER")),
    ("It's measured by what happens across the larger journey.", "chart", dict(kind="up", lbl="THE WHOLE JOURNEY", drop=True, acc="LARGER JOURNEY")),
    ("If you're in a difficult phase, remember to evaluate the whole journey, not just today.", "cta", dict(kind="save", lbl="ZOOM OUT", acc="DIFFICULT WHOLE TODAY")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="THIS WEEK", start=60, end=20, lbl2="THIS YEAR", start2=10, end2=82, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
