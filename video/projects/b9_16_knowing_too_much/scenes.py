from kit import build, follow_sub, hook

TITLE = ("THE PROBLEM WITH", "KNOWING TOO MUCH")
OUTPUT = "296_The_Problem_With_Knowing_Too_Much_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Information can make you smarter.", "book", dict(chapter="INFORMATION", acc="SMARTER")),
    ("But too much information without action can create a strange illusion of progress.", "progress", dict(lbl="FEELS LIKE PROGRESS", value=0.8, invisible=True, acc="WITHOUT ACTION ILLUSION")),
    ("You watch tutorials.", "phone", dict(lbl="TUTORIAL #61", acc="TUTORIALS")),
    ("You research strategies.", "doc", dict(title="STRATEGIES", empty=False, acc="RESEARCH")),
    ("You compare methods.", "scale", dict(left="METHOD A", right="METHOD B", tip=0, acc="COMPARE")),
    ("You learn about every possible mistake.", "list", dict(items=["MISTAKE #1", "MISTAKE #2", "MISTAKE #3"], mode="strike", acc="EVERY MISTAKE")),
    ("And eventually, you know an enormous amount about doing something you've barely attempted.", "hud", dict(lbl="KNOWLEDGE", start=30, end=98, lbl2="ATTEMPTS", start2=0, end2=3, icons=None, crowd=0, acc="ENORMOUS BARELY ATTEMPTED")),
    ("The problem isn't learning.", "list", dict(items=["LEARNING"], mode="check", acc="LEARNING")),
    ("The problem is using learning as a replacement for experience.", "scale", dict(left="LEARNING", right="EXPERIENCE", tip=-1, acc="REPLACEMENT EXPERIENCE")),
    ("Some questions can only be answered by trying.", "door", dict(open_=True, lbl="TRY IT", acc="ONLY TRYING")),
    ("You can't learn every possible lesson before beginning.", "startline", dict(behind=True, acc="EVERY BEGINNING")),
    ("You can't research your way around every mistake.", "path", dict(kind="winding", acc="RESEARCH AROUND")),
    ("Eventually, you have to enter the situation and discover what happens.", "water", dict(inside=True, ripples=True, acc="ENTER DISCOVER")),
    ("Knowledge is useful.", "key", dict(lbl="KNOWLEDGE", acc="KNOWLEDGE USEFUL")),
    ("But experience turns knowledge into understanding.", "shed", dict(old="KNOWLEDGE", new="UNDERSTANDING", drop=True, acc="EXPERIENCE UNDERSTANDING")),
    ("Stop researching for a moment and practice the skill you've been studying.", "cta", dict(kind="save", lbl="PRACTICE, DON'T JUST STUDY", acc="STOP PRACTICE STUDYING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="TUTORIALS WATCHED", start=5, end=100, lbl2="TIMES PRACTICED", start2=0, end2=1, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
