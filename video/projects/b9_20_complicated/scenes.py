from kit import build, follow_sub, hook

TITLE = ("THE PEOPLE WHO MAKE", "EVERYTHING COMPLICATED")
OUTPUT = "300_The_People_Who_Make_Everything_Complicated_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Some people turn simple situations into complicated ones.", "tangle", dict(lbl="SIMPLE?", acc="SIMPLE COMPLICATED")),
    ("They overanalyze every message.", "phone", dict(lbl="\"K.\" = ???", acc="OVERANALYZE")),
    ("They assume hidden intentions.", "iceberg", dict(top="THE MESSAGE", bottom="IMAGINED MOTIVES", acc="HIDDEN INTENTIONS")),
    ("They create problems before anything has happened.", "frame", dict(who="NOT REAL YET", dashed_fig=True, acc="PROBLEMS BEFORE")),
    ("They make decisions based on possibilities instead of facts.", "scale", dict(left="POSSIBILITIES", right="FACTS", tip=-1, acc="POSSIBILITIES FACTS")),
    ("And eventually, their minds become exhausting places to live.", "battery", dict(lbl="MENTAL ENERGY", start=0.9, end=0.05, drains=0, acc="EXHAUSTING")),
    ("Not every situation requires a complicated explanation.", "list", dict(items=["COMPLICATED EXPLANATION"], mode="strike", acc="COMPLICATED EXPLANATION")),
    ("Sometimes the message means exactly what it says.", "bubbles", dict(texts=["OKAY."], acc="EXACTLY SAYS")),
    ("Sometimes the answer is simply no.", "big", dict(text="NO.", sub="JUST NO", acc="NO")),
    ("Sometimes the problem is straightforward.", "path", dict(kind="straight", acc="STRAIGHTFORWARD")),
    ("Sometimes you don't have enough information yet.", "puzzle", dict(missing=True, lbl="NOT ENOUGH INFO", acc="INFORMATION YET")),
    ("Learning to separate facts from assumptions can save enormous amounts of unnecessary stress.", "hud", dict(lbl="FACTS", start=10, end=80, lbl2="STRESS", start2=90, end2=15, icons=None, crowd=0, drop=True, acc="SEPARATE FACTS ASSUMPTIONS STRESS")),
    ("Your mind is powerful.", "brain", dict(says="POWERFUL.", acc="POWERFUL")),
    ("But it doesn't need to invent a mystery every time something is uncertain.", "question", dict(a_lbl="NO MYSTERY", b_lbl="NEEDED", acc="INVENT MYSTERY UNCERTAIN")),
    ("Save this for when you catch yourself overcomplicating something simple.", "cta", dict(kind="save", lbl="KEEP IT SIMPLE", acc="SAVE OVERCOMPLICATING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="ACTUAL FACTS", start=10, end=10, lbl2="IMAGINED SCENARIOS", start2=10, end2=99, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
