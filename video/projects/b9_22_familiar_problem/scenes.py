from kit import build, follow_sub, hook

TITLE = ("THE COMFORT OF A", "FAMILIAR PROBLEM")
OUTPUT = "302_The_Comfort_Of_A_Familiar_Problem_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes people remain stuck because the problem is familiar.", "cage", dict(words=["FAMILIAR"], acc="STUCK FAMILIAR")),
    ("They know what to expect.", "list", dict(items=["KNOW WHAT TO EXPECT"], mode="check", acc="EXPECT")),
    ("They know how to complain about it.", "list", dict(items=["KNOW WHAT TO EXPECT", "KNOW HOW TO COMPLAIN"], mode="check", acc="COMPLAIN")),
    ("They know how to explain it.", "list", dict(items=["KNOW WHAT TO EXPECT", "KNOW HOW TO COMPLAIN", "KNOW HOW TO EXPLAIN"], mode="check", acc="EXPLAIN")),
    ("And although they dislike the situation, changing it would introduce uncertainty.", "fog", dict(lbl="UNCERTAINTY", acc="DISLIKE UNCERTAINTY")),
    ("The new situation might be difficult.", "gauge", dict(lbl="DIFFICULTY", start=0.2, end=0.7, acc="DIFFICULT")),
    ("It might require different skills.", "list", dict(items=["NEW SKILLS"], mode="empty", acc="SKILLS")),
    ("It might expose them to failure they haven't experienced before.", "chart", dict(kind="down", lbl="NEW FAILURE", acc="FAILURE")),
    ("So they return to the familiar problem.", "loop", dict(items=["COMPLAIN", "CONSIDER", "RETREAT", "COMPLAIN"], acc="RETURN FAMILIAR")),
    ("This doesn't mean every situation can be changed immediately.", "list", dict(items=["CHANGE IT ALL NOW"], mode="strike", acc="CHANGED IMMEDIATELY")),
    ("But it does mean that familiarity isn't always a good reason to stay.", "scale", dict(left="FAMILIAR", right="GOOD REASON", tip=1, acc="FAMILIARITY STAY")),
    ("A known problem can feel safer than an unknown opportunity.", "scale", dict(left="KNOWN PROBLEM", right="UNKNOWN CHANCE", tip=-1, acc="KNOWN SAFER UNKNOWN")),
    ("The question is whether the safety you're choosing is actually helping you.", "shield", dict(front="SAFETY?", back="YOU", drop=True, acc="SAFETY ACTUALLY HELPING")),
    ("Think about whether you're staying somewhere because it's right, or because it's familiar.", "cta", dict(kind="save", lbl="RIGHT, OR JUST FAMILIAR?", acc="STAYING RIGHT FAMILIAR")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="COMPLAINTS", start=10, end=95, lbl2="CHANGES MADE", start2=0, end2=0, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
