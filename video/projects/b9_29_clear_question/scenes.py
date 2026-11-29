from kit import build, follow_sub, hook

TITLE = ("THE POWER OF A", "CLEAR QUESTION")
OUTPUT = "309_The_Power_Of_A_Clear_Question_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes the reason a problem feels impossible is that the question is too vague.", "fog", dict(lbl="TOO VAGUE", acc="IMPOSSIBLE VAGUE")),
    ("You ask, \"How do I become better?\"", "quote", dict(text="HOW DO I BECOME BETTER?", acc="BETTER")),
    ("\"How do I fix my life?\"", "quote", dict(text="HOW DO I FIX MY LIFE?", acc="FIX")),
    ("\"How do I succeed?\"", "quote", dict(text="HOW DO I SUCCEED?", acc="SUCCEED")),
    ("Those questions are so large that your mind doesn't know where to begin.", "map", dict(a_lbl="YOU", b_lbl="???", acc="LARGE BEGIN")),
    ("But clearer questions create clearer actions.", "key", dict(lbl="CLARITY", drop=True, acc="CLEARER QUESTIONS ACTIONS")),
    ("What skill do I need to improve this week?", "list", dict(items=["WHICH SKILL THIS WEEK?"], mode="empty", acc="SKILL WEEK")),
    ("What is causing this specific problem?", "list", dict(items=["WHICH SKILL THIS WEEK?", "WHAT'S THE CAUSE?"], mode="empty", acc="CAUSING SPECIFIC")),
    ("What can I do in the next twenty minutes?", "list", dict(items=["WHICH SKILL THIS WEEK?", "WHAT'S THE CAUSE?", "NEXT 20 MINUTES?"], mode="empty", acc="TWENTY MINUTES")),
    ("What information am I missing?", "list", dict(items=["WHICH SKILL THIS WEEK?", "WHAT'S THE CAUSE?", "NEXT 20 MINUTES?", "WHAT'S MISSING?"], mode="empty", acc="MISSING")),
    ("What is the first step?", "stairs", dict(n=6, climb=1, acc="FIRST STEP")),
    ("The quality of your question can determine the quality of your next action.", "scale", dict(left="QUESTION", right="ACTION", tip=0, acc="QUALITY QUESTION ACTION")),
    ("You don't always need a better answer.", "list", dict(items=["A BETTER ANSWER"], mode="strike", acc="BETTER ANSWER")),
    ("Sometimes you need a better question.", "question", dict(a_lbl="A BETTER", b_lbl="QUESTION", acc="BETTER QUESTION")),
    ("Turn one vague problem in your life into a specific question.", "cta", dict(kind="comment", lbl="VAGUE → SPECIFIC", acc="VAGUE SPECIFIC")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="\"HOW DO I FIX MY LIFE?\"", start=90, end=10, lbl2="\"WHAT CAN I DO TODAY?\"", start2=10, end2=95, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
