from kit import build, follow_sub, hook

TITLE = ("WHEN YOU STOP", "CHASING RECOGNITION")
OUTPUT = "312_The_Moment_You_Stop_Chasing_Recognition_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Recognition feels good.", "hud", dict(lbl="RECOGNITION", start=20, end=90, icons="thumb", acc="RECOGNITION")),
    ("Someone notices your effort. They appreciate your work. They acknowledge your improvement.", "list", dict(items=["NOTICED", "APPRECIATED", "ACKNOWLEDGED"], mode="check", acc="NOTICES APPRECIATE ACKNOWLEDGE")),
    ("But if recognition becomes your main reason for doing something, your motivation becomes dependent on someone else's attention.", "battery", dict(lbl="MOTIVATION", start=0.9, end=0.2, drains=4, acc="RECOGNITION MOTIVATION DEPENDENT")),
    ("What happens when nobody notices?", "chairs", dict(n=7, lbl="NOBODY", acc="NOBODY NOTICES")),
    ("What happens when the result isn't praised?", "bubbles", dict(texts=["..."], acc="PRAISED")),
    ("What happens when you do something important and the response is silence?", "big", dict(text="...", sub="SILENCE", acc="IMPORTANT SILENCE")),
    ("Your effort still happened.", "list", dict(items=["THE EFFORT"], mode="check", acc="EFFORT STILL")),
    ("Your skills still improved.", "list", dict(items=["THE EFFORT", "THE SKILLS"], mode="check", acc="SKILLS IMPROVED")),
    ("Your experience still matters.", "list", dict(items=["THE EFFORT", "THE SKILLS", "THE EXPERIENCE"], mode="check", acc="EXPERIENCE MATTERS")),
    ("Recognition can be a reward.", "crown", dict(lbl="REWARD", acc="REWARD")),
    ("But it shouldn't be the only evidence that your work has value.", "doc", dict(title="VALUE", empty=False, stamp="REAL WITHOUT LIKES", drop=True, acc="ONLY EVIDENCE VALUE")),
    ("Sometimes the most meaningful progress happens before anyone knows you're making it.", "progress", dict(lbl="UNSEEN PROGRESS", value=0.7, invisible=True, acc="MEANINGFUL BEFORE")),
    ("Keep building, even during the seasons when nobody is watching.", "cta", dict(kind="save", lbl="BUILD IN SILENCE", acc="BUILDING NOBODY WATCHING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WORK DONE", start=10, end=100, lbl2="RECOGNITION", start2=0, end2=2, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
