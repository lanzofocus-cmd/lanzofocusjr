from kit import build, follow_sub, hook

TITLE = ("WHEN YOU STOP NEEDING", "THE PERFECT ANSWER")
OUTPUT = "306_The_Day_You_Stop_Needing_The_Perfect_Answer_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Some decisions are difficult because you want certainty.", "lock", dict(lbl="CERTAINTY", acc="DIFFICULT CERTAINTY")),
    ("You want to know exactly what will happen.", "fog", dict(lbl="WHAT HAPPENS?", acc="EXACTLY")),
    ("You want to know whether the choice is correct.", "path", dict(kind="fork", labels=("RIGHT?", "WRONG?"), acc="CORRECT")),
    ("You want to eliminate every possible risk.", "shield", dict(front="ZERO RISK", back="YOU", acc="ELIMINATE RISK")),
    ("But some decisions don't have perfect answers.", "doc", dict(title="PERFECT ANSWER", empty=True, stamp="NOT FOUND", acc="PERFECT ANSWERS")),
    ("You can gather information. You can think carefully. You can ask for advice.", "list", dict(items=["GATHER INFO", "THINK CAREFULLY", "ASK FOR ADVICE"], mode="check", acc="INFORMATION CAREFULLY ADVICE")),
    ("And still, uncertainty remains.", "fog", dict(lbl="STILL UNCERTAIN", acc="UNCERTAINTY REMAINS")),
    ("At some point, continuing to search for certainty becomes another form of delay.", "hourglass", dict(acc="SEARCH CERTAINTY DELAY")),
    ("You don't need to know everything about the future to make a reasonable decision in the present.", "key", dict(lbl="GOOD ENOUGH TO DECIDE", drop=True, acc="EVERYTHING REASONABLE PRESENT")),
    ("Sometimes you need enough information to choose, and enough flexibility to adjust afterward.", "loop", dict(items=["CHOOSE", "LEARN", "ADJUST", "CHOOSE"], acc="ENOUGH CHOOSE FLEXIBILITY ADJUST")),
    ("Don't confuse careful thinking with endlessly postponing a decision.", "cta", dict(kind="save", lbl="DECIDE, THEN ADJUST", acc="CAREFUL ENDLESSLY POSTPONING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="INFORMATION GATHERED", start=40, end=100, lbl2="CERTAINTY", start2=40, end2=45, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
