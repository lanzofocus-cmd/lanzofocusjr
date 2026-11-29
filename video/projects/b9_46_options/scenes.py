from kit import build, follow_sub, hook

TITLE = ("THE MOMENT YOU REALIZE", "YOU HAVE OPTIONS")
OUTPUT = "326_The_Moment_You_Realize_You_Have_Options_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("When you're stressed, a situation can feel like a single path.", "path", dict(kind="straight", acc="STRESSED SINGLE PATH")),
    ("You believe there is only one possible solution. One decision. One outcome.", "list", dict(items=["ONE SOLUTION", "ONE DECISION", "ONE OUTCOME"], mode="tag", tag="ONLY?", acc="ONLY ONE")),
    ("But sometimes, the feeling of being trapped comes from not examining your options.", "cage", dict(words=["NO OTHER WAY"], acc="TRAPPED EXAMINING OPTIONS")),
    ("Could you ask someone for help?", "list", dict(items=["ASK FOR HELP?"], mode="empty", acc="HELP")),
    ("Could you change your approach?", "list", dict(items=["ASK FOR HELP?", "NEW APPROACH?"], mode="empty", acc="APPROACH")),
    ("Could you take a smaller step?", "list", dict(items=["ASK FOR HELP?", "NEW APPROACH?", "SMALLER STEP?"], mode="empty", acc="SMALLER")),
    ("Could you postpone a nonessential decision?", "list", dict(items=["ASK FOR HELP?", "NEW APPROACH?", "SMALLER STEP?", "POSTPONE?"], mode="empty", acc="POSTPONE")),
    ("Could you accept a different outcome?", "list", dict(items=["ASK FOR HELP?", "NEW APPROACH?", "SMALLER STEP?", "POSTPONE?", "ACCEPT ANOTHER?"], mode="empty", acc="ACCEPT DIFFERENT")),
    ("Not every problem has unlimited solutions.", "list", dict(items=["UNLIMITED SOLUTIONS"], mode="strike", acc="UNLIMITED")),
    ("Some circumstances are genuinely difficult.", "gauge", dict(lbl="DIFFICULTY", start=0.3, end=0.75, acc="GENUINELY DIFFICULT")),
    ("But looking for alternatives can reveal possibilities that weren't obvious while you were focused on the first option.", "network", dict(nodes=["OPTION A", "OPTION B", "OPTION C", "OPTION D"], tangled=False, drop=True, acc="ALTERNATIVES POSSIBILITIES OBVIOUS")),
    ("You don't always need to find the perfect path.", "list", dict(items=["THE PERFECT PATH"], mode="strike", acc="PERFECT PATH")),
    ("You need to discover whether another path exists.", "path", dict(kind="fork", labels=("PATH 1", "PATH 2"), acc="ANOTHER EXISTS")),
    ("When a problem feels impossible, write down three possible approaches before choosing one.", "cta", dict(kind="save", lbl="WRITE DOWN 3 OPTIONS", acc="IMPOSSIBLE THREE APPROACHES")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="OPTIONS YOU SEE", start=30, end=1, lbl2="OPTIONS THAT EXIST", start2=30, end2=90, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
