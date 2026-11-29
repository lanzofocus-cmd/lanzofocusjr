from kit import build, follow_sub, hook

TITLE = ("THE THINGS YOU", "NEVER FINISH")
OUTPUT = "285_The_Things_You_Never_Finish_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("There is a strange feeling that comes from having too many unfinished things.", "list", dict(items=["UNFINISHED", "UNFINISHED", "UNFINISHED"], mode="empty", acc="STRANGE UNFINISHED")),
    ("A project you started. A book you stopped reading. A skill you abandoned. A promise you made to yourself.", "list", dict(items=["THE PROJECT", "THE BOOK", "THE SKILL", "THE PROMISE"], mode="empty", acc="PROJECT BOOK SKILL PROMISE")),
    ("Each one might seem small.", "progress", dict(lbl="EACH ONE", value=0.1, acc="SMALL")),
    ("But together, they create noise.", "tangle", dict(lbl="NOISE", acc="TOGETHER NOISE")),
    ("Your mind remembers that these things still exist, even when you're trying to focus on something else.", "brain", dict(says="DON'T FORGET ME...", says2="AND ME...", acc="REMEMBERS FOCUS")),
    ("And eventually, you begin confusing having many plans with making progress.", "scale", dict(left="PLANS", right="PROGRESS", tip=-1, acc="CONFUSING PLANS PROGRESS")),
    ("Starting is exciting because everything is possible.", "startline", dict(behind=False, acc="STARTING EXCITING")),
    ("Finishing is different. Finishing requires dealing with the boring parts, the difficult parts, and the moments when the original excitement disappears.", "gauge", dict(lbl="EXCITEMENT", start=0.9, end=0.1, acc="FINISHING BORING DIFFICULT")),
    ("You don't need to finish everything you've ever started.", "list", dict(items=["FINISH EVERYTHING"], mode="strike", acc="EVERYTHING")),
    ("But you should become more intentional about what you start.", "compass", dict(lbl="INTENTIONAL", acc="INTENTIONAL START")),
    ("Because a life full of beginnings can still feel strangely empty if nothing ever reaches completion.", "hud", dict(lbl="STARTED", start=10, end=100, lbl2="FINISHED", start2=0, end2=2, icons=None, crowd=0, drop=True, acc="BEGINNINGS EMPTY COMPLETION")),
    ("Pick one unfinished thing and decide honestly whether you're finishing it or letting it go.", "cta", dict(kind="save", lbl="FINISH IT OR FREE IT", acc="ONE FINISHING GO")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="THINGS STARTED", start=5, end=99, lbl2="THINGS FINISHED", start2=0, end2=3, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
