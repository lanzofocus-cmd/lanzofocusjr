from kit import build, follow_sub, hook

TITLE = ("WHEN YOU STOP MAKING", "EVERYTHING PERSONAL")
OUTPUT = "323_The_Moment_You_Stop_Making_Everything_Personal_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Someone doesn't respond. Someone disagrees. Someone seems distant. Someone makes a decision you don't like.", "list", dict(items=["NO REPLY", "DISAGREES", "DISTANT", "DECIDED WITHOUT YOU"], mode="tag", tag="?", acc="RESPOND DISAGREES DISTANT DECISION")),
    ("And immediately, your mind begins creating explanations.", "brain", dict(says="IT MUST BE ME.", acc="IMMEDIATELY EXPLANATIONS")),
    ("Maybe they're angry. Maybe they dislike you. Maybe you did something wrong.", "sticker", dict(tags=["ANGRY?", "DISLIKES ME?", "MY FAULT?"], acc="ANGRY DISLIKE WRONG")),
    ("But not every action is about you.", "list", dict(items=["IT'S ABOUT ME"], mode="strike", drop=True, acc="ACTION YOU")),
    ("People have their own responsibilities. Their own problems. Their own moods. Their own perspectives.", "ring", dict(tags=["THEIR JOB", "THEIR PROBLEMS", "THEIR MOOD", "THEIR VIEW"], acc="RESPONSIBILITIES PROBLEMS MOODS PERSPECTIVES")),
    ("This doesn't mean ignoring genuine disrespect.", "shield", dict(front="BOUNDARIES", back="YOU", acc="GENUINE DISRESPECT")),
    ("It means avoiding the assumption that every unexplained behavior has something to do with your worth.", "hud", dict(lbl="YOUR WORTH", start=100, end=100, icons=None, crowd=0, tag="NOT ON THE LINE", acc="ASSUMPTION UNEXPLAINED WORTH")),
    ("Sometimes the healthiest interpretation is simply:", "pulse", dict(acc="HEALTHIEST")),
    ("You don't know yet.", "question", dict(a_lbl="YOU DON'T", b_lbl="KNOW YET", acc="KNOW YET")),
    ("And you don't need to invent an answer before you have information.", "puzzle", dict(missing=True, lbl="WAIT FOR INFO", acc="INVENT INFORMATION")),
    ("Stop assuming intent when you don't have enough information.", "cta", dict(kind="save", lbl="DON'T ASSUME INTENT", acc="ASSUMING INTENT INFORMATION")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="\"IT'S ABOUT ME\"", start=10, end=97, lbl2="ACTUAL EVIDENCE", start2=5, end2=5, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
