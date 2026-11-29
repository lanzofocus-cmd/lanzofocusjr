from kit import build, follow_sub, hook

TITLE = ("YOU ARE STILL", "IN THE MIDDLE")
OUTPUT = "330_You_Are_Still_In_The_Middle_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("The most difficult part of a journey is sometimes the middle.", "timeline", dict(n=10, progress=0.5, tag="THE MIDDLE", acc="DIFFICULT MIDDLE")),
    ("The beginning had excitement.", "startline", dict(behind=False, acc="BEGINNING EXCITEMENT")),
    ("The destination has a clear image.", "crown", dict(lbl="THE DESTINATION", acc="DESTINATION CLEAR")),
    ("But the middle is where things become repetitive.", "loop", dict(items=["WORK", "WAIT", "WORK", "WAIT"], acc="MIDDLE REPETITIVE")),
    ("You know what you're working toward.", "map", dict(a_lbl="YOU", b_lbl="THE GOAL", acc="WORKING")),
    ("You haven't reached it yet.", "progress", dict(lbl="THE JOURNEY", value=0.5, acc="REACHED YET")),
    ("Progress exists, but it's difficult to measure.", "progress", dict(lbl="HARD TO MEASURE", value=0.5, invisible=True, acc="PROGRESS MEASURE")),
    ("And sometimes, you wonder whether all the effort is actually leading somewhere.", "question", dict(a_lbl="IS THIS", b_lbl="WORKING?", acc="EFFORT SOMEWHERE")),
    ("This is the part where patience matters.", "hourglass", dict(acc="PATIENCE MATTERS")),
    ("Not blind patience.", "list", dict(items=["BLIND PATIENCE"], mode="strike", acc="BLIND")),
    ("Not continuing something that clearly isn't working.", "list", dict(items=["BLIND PATIENCE", "IGNORING RED FLAGS"], mode="strike", acc="CONTINUING WORKING")),
    ("But the patience to understand that meaningful development often takes longer than your imagination expected.", "timeline", dict(n=12, progress=0.5, tag="LONGER THAN EXPECTED", acc="MEANINGFUL LONGER IMAGINATION")),
    ("You're not required to have the entire journey figured out.", "path", dict(kind="winding", fog=True, acc="ENTIRE FIGURED")),
    ("You're not required to know exactly when the result will arrive.", "fog", dict(lbl="WHEN?", acc="EXACTLY RESULT")),
    ("You simply need to keep learning, adjusting, and taking the next reasonable step.", "loop", dict(items=["LEARN", "ADJUST", "NEXT STEP", "LEARN"], acc="LEARNING ADJUSTING NEXT")),
    ("Because being in the middle doesn't mean you're lost.", "map", dict(a_lbl="START", b_lbl="GOAL", acc="MIDDLE LOST")),
    ("Sometimes it means you're exactly where the work is happening.", "bricks", dict(rows=4, lbl="THE WORK, HAPPENING", uneven=False, drop=True, acc="EXACTLY WORK HAPPENING")),
    ("If you're still working toward something, comment \"STILL BUILDING.\"", "cta", dict(kind="comment", lbl="COMMENT \"STILL BUILDING\"", acc="STILL BUILDING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="EXCITEMENT", start=95, end=20, lbl2="PROGRESS", start2=0, end2=50, icons=None, tag="THE MIDDLE", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
