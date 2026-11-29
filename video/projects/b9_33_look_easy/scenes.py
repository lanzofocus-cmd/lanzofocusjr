from kit import build, follow_sub, hook

TITLE = ("THINGS THAT LOOK EASY", "FROM THE OUTSIDE")
OUTPUT = "313_The_Things_That_Look_Easy_From_The_Outside_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("When you see someone doing something well, it's easy to underestimate what it took.", "stage", dict(lbl="LOOKS EASY", acc="WELL UNDERESTIMATE")),
    ("The performance looks effortless. The result looks simple. The skill appears natural.", "list", dict(items=["EFFORTLESS", "SIMPLE", "NATURAL"], mode="tag", tag="LOOKS", acc="EFFORTLESS SIMPLE NATURAL")),
    ("But you're seeing the finished version.", "frame", dict(who="THE FINISHED VERSION", acc="FINISHED")),
    ("You aren't seeing the practice.", "iceberg", dict(top="THE PERFORMANCE", bottom="THE PRACTICE", acc="PRACTICE")),
    ("The failed attempts. The boring repetition. The small adjustments.", "list", dict(items=["FAILED ATTEMPTS", "BORING REPETITION", "SMALL ADJUSTMENTS"], mode="check", acc="FAILED BORING ADJUSTMENTS")),
    ("The hours spent learning something that eventually became automatic.", "hourglass", dict(acc="HOURS AUTOMATIC")),
    ("This is why comparing your beginning to someone else's polished result is misleading.", "timeline", dict(compare=True, acc="BEGINNING POLISHED MISLEADING")),
    ("You are judging the visible outcome against your invisible process.", "scale", dict(left="THEIR OUTCOME", right="YOUR PROCESS", tip=0, drop=True, acc="VISIBLE INVISIBLE")),
    ("Instead of asking why their skill looks so effortless, ask what they practiced until it became effortless.", "loop", dict(items=["PRACTICE", "FAIL", "ADJUST", "PRACTICE"], lbl="UNTIL EFFORTLESS", acc="PRACTICED EFFORTLESS")),
    ("The answer might reveal what you need to work on next.", "key", dict(lbl="YOUR NEXT STEP", acc="REVEAL NEXT")),
    ("Choose one skill and focus on the fundamentals people don't see.", "cta", dict(kind="save", lbl="MASTER THE FUNDAMENTALS", acc="SKILL FUNDAMENTALS")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WHAT YOU SEE", start=5, end=5, lbl2="HOURS BEHIND IT", start2=5, end2=99, icons="thumb", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
