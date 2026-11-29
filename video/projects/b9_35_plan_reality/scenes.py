from kit import build, follow_sub, hook

TITLE = ("WHEN YOUR PLAN", "MEETS REALITY")
OUTPUT = "315_The_Moment_Your_Plan_Meets_Reality_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Plans are created in imagination.", "brain", dict(says="THE PERFECT PLAN.", acc="PLANS IMAGINATION")),
    ("You can organize everything perfectly.", "list", dict(items=["STEP 1", "STEP 2", "STEP 3"], mode="check", acc="ORGANIZE PERFECTLY")),
    ("You can calculate the time. You can predict the obstacles. You can create a beautiful schedule.", "doc", dict(title="SCHEDULE", empty=False, stamp="BEAUTIFUL", acc="CALCULATE PREDICT SCHEDULE")),
    ("But eventually, the plan meets reality.", "door", dict(open_=True, lbl="REALITY", acc="REALITY")),
    ("Something takes longer.", "hourglass", dict(acc="LONGER")),
    ("Something unexpected happens.", "tangle", dict(lbl="UNEXPECTED", acc="UNEXPECTED")),
    ("You discover that the method doesn't work as well as you thought.", "chart", dict(kind="flat", lbl="THE METHOD", acc="METHOD")),
    ("And this is where planning becomes useful, or useless.", "scale", dict(left="USEFUL", right="USELESS", tip=0, acc="USEFUL USELESS")),
    ("A good plan isn't something you protect from reality.", "shield", dict(front="THE PLAN", back="REALITY", acc="PROTECT REALITY")),
    ("It's something you update when reality gives you information.", "doc", dict(title="PLAN V2", empty=False, stamp="UPDATED", drop=True, acc="UPDATE INFORMATION")),
    ("The purpose of planning is not to predict everything.", "list", dict(items=["PREDICT EVERYTHING"], mode="strike", acc="PREDICT")),
    ("It's to make your next decision easier.", "stairs", dict(n=6, climb=1, acc="NEXT EASIER")),
    ("If your plan breaks, don't immediately assume you failed.", "sticker", dict(tags=["FAILED"], strike=True, acc="BREAKS FAILED")),
    ("Ask what the situation taught you. Then adjust.", "loop", dict(items=["PLAN", "REALITY", "LEARN", "ADJUST"], acc="TAUGHT ADJUST")),
    ("Review one plan you've been following and make it more realistic.", "cta", dict(kind="save", lbl="MAKE IT REALISTIC", acc="REVIEW REALISTIC")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="THE PLAN", start=40, end=100, lbl2="REALITY", start2=40, end2=35, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
