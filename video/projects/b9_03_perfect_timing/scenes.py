from kit import build, follow_sub, hook

TITLE = ("THE PROBLEM WITH", "PERFECT TIMING")
OUTPUT = "283_The_Problem_With_Perfect_Timing_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("People often imagine that the perfect opportunity will arrive at the perfect moment.", "door", dict(open_=True, lbl="THE PERFECT MOMENT?", acc="PERFECT OPPORTUNITY MOMENT")),
    ("You'll have enough confidence. Enough experience. Enough money. Enough time.", "list", dict(items=["CONFIDENCE", "EXPERIENCE", "MONEY", "TIME"], mode="empty", acc="ENOUGH")),
    ("But life rarely organizes itself that way.", "tangle", dict(lbl="REAL LIFE", acc="RARELY ORGANIZES")),
    ("The opportunity arrives while you're still learning. While you're still uncertain. While other responsibilities are competing for your attention.", "ring", dict(tags=["STILL LEARNING", "UNCERTAIN", "BUSY", "THE CHANCE"], acc="LEARNING UNCERTAIN COMPETING")),
    ("And if you wait until every condition is perfect, you might spend your entire life preparing for a moment that never comes.", "hourglass", dict(acc="EVERY PERFECT NEVER")),
    ("This doesn't mean rushing into everything.", "list", dict(items=["RUSH INTO EVERYTHING"], mode="strike", acc="RUSHING")),
    ("It means understanding the difference between being genuinely unprepared and being uncomfortable with uncertainty.", "scale", dict(left="UNPREPARED", right="UNCOMFORTABLE", tip=0, acc="UNPREPARED UNCOMFORTABLE UNCERTAINTY")),
    ("Preparation can improve your chances.", "hud", dict(lbl="YOUR CHANCES", start=30, end=70, icons=None, crowd=0, acc="PREPARATION CHANCES")),
    ("But perfection can become a hiding place.", "shield", dict(front="\"NOT READY YET\"", back="YOU", drop=True, acc="PERFECTION HIDING")),
    ("Sometimes the only way to become ready for the next level is to experience the level you're currently afraid to enter.", "stairs", dict(n=6, climb=2, acc="READY NEXT LEVEL AFRAID")),
    ("What's something you've been waiting for the \"perfect time\" to begin?", "cta", dict(kind="comment", lbl="WAITING FOR THE PERFECT TIME", acc="PERFECT BEGIN")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="CONDITIONS MET", start=10, end=92, icons="q", tag="STILL WAITING...", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
