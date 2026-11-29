from kit import build, follow_sub, hook

TITLE = ("THE PROBLEM WITH", "KEEPING SCORE")
OUTPUT = "322_The_Problem_With_Keeping_Score_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Some relationships become competitions.", "scale", dict(left="ME", right="YOU", tip=0, acc="COMPETITIONS")),
    ("Who helped more?", "receipt", dict(items=[("HELPED MORE", "?")], acc="HELPED")),
    ("Who apologized first?", "receipt", dict(items=[("HELPED MORE", "?"), ("APOLOGIZED FIRST", "?")], acc="APOLOGIZED")),
    ("Who put in more effort?", "receipt", dict(items=[("HELPED MORE", "?"), ("APOLOGIZED FIRST", "?"), ("MORE EFFORT", "?")], acc="EFFORT")),
    ("Who made the bigger sacrifice?", "receipt", dict(items=[("HELPED MORE", "?"), ("APOLOGIZED FIRST", "?"), ("MORE EFFORT", "?"), ("BIGGER SACRIFICE", "?")], total="SCORE", acc="SACRIFICE")),
    ("Sometimes keeping track is necessary when a relationship is consistently unfair.", "list", dict(items=["CONSISTENTLY UNFAIR"], mode="tag", tag="TRACK IT", acc="NECESSARY UNFAIR")),
    ("But constantly calculating every interaction can make even healthy relationships feel like transactions.", "price", dict(text="EVERY FAVOR: $", sub="A TRANSACTION?", acc="CALCULATING TRANSACTIONS")),
    ("Not every kind gesture needs repayment.", "list", dict(items=["REPAYMENT"], mode="strike", acc="GESTURE REPAYMENT")),
    ("Not every disagreement needs a winner.", "list", dict(items=["REPAYMENT", "A WINNER"], mode="strike", acc="DISAGREEMENT WINNER")),
    ("Not every conversation needs someone to prove they're right.", "list", dict(items=["REPAYMENT", "A WINNER", "PROOF I'M RIGHT"], mode="strike", acc="CONVERSATION RIGHT")),
    ("Relationships work best when people can communicate honestly without treating every moment as a score.", "network", dict(nodes=["HONESTY", "CARE", "TRUST"], tangled=False, drop=True, acc="HONESTLY SCORE")),
    ("Fairness matters. But so does generosity.", "scale", dict(left="FAIRNESS", right="GENEROSITY", tip=0, acc="FAIRNESS GENEROSITY")),
    ("Think about whether you're trying to solve a problem, or win a score.", "cta", dict(kind="save", lbl="SOLVE IT, DON'T SCORE IT", acc="SOLVE WIN SCORE")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="MY SCORE", start=10, end=60, lbl2="YOUR SCORE", start2=10, end2=55, icons="q", tag="WHO'S WINNING?", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
