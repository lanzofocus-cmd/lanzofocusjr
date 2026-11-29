from kit import build, follow_sub, hook

TITLE = ("THE PEOPLE WHO SEE", "YOUR OLD VERSION")
OUTPUT = "297_The_People_Who_See_Your_Old_Version_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes the people around you become familiar with a certain version of you.", "frame", dict(who="THAT VERSION", acc="FAMILIAR VERSION")),
    ("They know how you used to behave.", "list", dict(items=["HOW YOU BEHAVED"], mode="tag", tag="THEN", acc="BEHAVE")),
    ("They remember your old habits.", "list", dict(items=["HOW YOU BEHAVED", "OLD HABITS"], mode="tag", tag="THEN", acc="HABITS")),
    ("They expect you to react in the same way.", "list", dict(items=["HOW YOU BEHAVED", "OLD HABITS", "SAME REACTIONS"], mode="tag", tag="EXPECTED", acc="REACT SAME")),
    ("And when you begin changing, their expectations may not change immediately.", "hud", dict(lbl="YOUR CHANGE", start=10, end=80, lbl2="THEIR EXPECTATIONS", start2=10, end2=12, icons=None, crowd=0, acc="CHANGING EXPECTATIONS")),
    ("That can feel frustrating.", "gauge", dict(lbl="FRUSTRATION", start=0.2, end=0.7, acc="FRUSTRATING")),
    ("You may wonder why they don't notice your effort.", "crowd", dict(n=5, dim=True, acc="NOTICE EFFORT")),
    ("But people often update their understanding of you slowly.", "progress", dict(lbl="THEIR UPDATE", value=0.2, acc="UPDATE SLOWLY")),
    ("They see the change through repeated actions, not through a single announcement.", "scale", dict(left="ACTIONS", right="ANNOUNCEMENT", tip=-1, acc="REPEATED ACTIONS ANNOUNCEMENT")),
    ("You don't need to constantly tell everyone that you're different now.", "list", dict(items=["ANNOUNCE IT"], mode="strike", acc="TELL DIFFERENT")),
    ("You can simply continue behaving differently.", "path", dict(kind="straight", acc="CONTINUE DIFFERENTLY")),
    ("Eventually, the pattern becomes difficult to ignore.", "dots", dict(connect=True, drop=True, acc="PATTERN IGNORE")),
    ("And even if some people never update their opinion, your growth doesn't depend on their recognition.", "plant", dict(height=0.8, roots=True, lbl="STILL GROWING", acc="GROWTH RECOGNITION")),
    ("Let your repeated actions introduce the version of you you're building.", "cta", dict(kind="save", lbl="LET ACTIONS INTRODUCE YOU", acc="REPEATED ACTIONS BUILDING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WHO YOU ARE NOW", start=20, end=95, lbl2="WHO THEY SEE", start2=20, end2=20, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
