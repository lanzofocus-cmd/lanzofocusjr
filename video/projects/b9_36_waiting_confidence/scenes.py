from kit import build, follow_sub, hook

TITLE = ("THE PROBLEM WITH", "WAITING FOR CONFIDENCE")
OUTPUT = "316_The_Problem_With_Waiting_For_Confidence_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Confidence is often treated like a requirement.", "lock", dict(lbl="CONFIDENCE REQUIRED?", acc="CONFIDENCE REQUIREMENT")),
    ("People believe they need to feel confident before trying something.", "startline", dict(behind=True, acc="CONFIDENT BEFORE")),
    ("But confidence is frequently the result of experience.", "scale", dict(left="EXPERIENCE", right="CONFIDENCE", tip=-1, acc="RESULT EXPERIENCE")),
    ("You become more confident because you've practiced.", "list", dict(items=["PRACTICED"], mode="check", acc="PRACTICED")),
    ("Because you've encountered difficult situations.", "list", dict(items=["PRACTICED", "FACED HARD THINGS"], mode="check", acc="DIFFICULT")),
    ("Because you know what to expect.", "list", dict(items=["PRACTICED", "FACED HARD THINGS", "KNOW WHAT'S COMING"], mode="check", acc="EXPECT")),
    ("Because you've made mistakes and learned how to recover.", "list", dict(items=["PRACTICED", "FACED HARD THINGS", "KNOW WHAT'S COMING", "RECOVERED"], mode="check", acc="MISTAKES RECOVER")),
    ("Waiting for confidence can create a loop.", "loop", dict(items=["NOT CONFIDENT", "DON'T TRY", "NO EXPERIENCE", "NOT CONFIDENT"], acc="WAITING LOOP")),
    ("You don't try because you aren't confident.", "loop", dict(items=["NOT CONFIDENT", "DON'T TRY", "NO EXPERIENCE", "NOT CONFIDENT"], acc="TRY CONFIDENT")),
    ("You aren't confident because you haven't tried.", "loop", dict(items=["NOT CONFIDENT", "DON'T TRY", "NO EXPERIENCE", "NOT CONFIDENT"], acc="CONFIDENT TRIED")),
    ("Breaking that loop doesn't require pretending you're fearless.", "loop", dict(items=["NOT CONFIDENT", "DON'T TRY", "NO EXPERIENCE", "NOT CONFIDENT"], broken=True, acc="BREAKING FEARLESS")),
    ("It requires beginning while you're still uncertain.", "door", dict(open_=True, lbl="BEGIN ANYWAY", acc="BEGINNING UNCERTAIN")),
    ("Confidence can grow afterward.", "plant", dict(height=0.6, roots=True, lbl="CONFIDENCE", acc="GROW AFTERWARD")),
    ("You don't always need confidence to take the first step.", "stairs", dict(n=6, climb=1, acc="CONFIDENCE FIRST STEP")),
    ("Sometimes you need the first step to create confidence.", "hud", dict(lbl="CONFIDENCE", start=5, end=70, icons=None, crowd=0, tag="AFTER STEP 1", drop=True, acc="FIRST STEP CREATE CONFIDENCE")),
    ("Do one small thing you've been avoiding because you don't feel confident yet.", "cta", dict(kind="save", lbl="ONE SMALL STEP", acc="SMALL AVOIDING CONFIDENT")),
    ("", "follow"),
]
_HOOK = ("loop", dict(items=["NOT CONFIDENT", "DON'T TRY", "NO EXPERIENCE", "NOT CONFIDENT"], lbl="THE LOOP"))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
