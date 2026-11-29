from kit import build, follow_sub, hook

TITLE = ("THE PERSON WHO NEVER", "ASKS FOR HELP")
OUTPUT = "311_The_Person_Who_Never_Asks_For_Help_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Some people believe asking for help means they failed.", "sticker", dict(tags=["FAILED?"], acc="ASKING FAILED")),
    ("They try to solve everything alone.", "alone", dict(tag="SOLVING IT ALONE", others=4, acc="EVERYTHING ALONE")),
    ("They hide confusion. They avoid questions.", "iceberg", dict(top="I'VE GOT IT", bottom="CONFUSED", acc="HIDE AVOID")),
    ("They struggle silently because they think needing assistance makes them less capable.", "gauge", dict(lbl="STRUGGLE", start=0.3, end=0.9, acc="SILENTLY ASSISTANCE CAPABLE")),
    ("But asking for help can be a skill.", "key", dict(lbl="A SKILL", acc="ASKING SKILL")),
    ("It requires recognizing what you don't know.", "list", dict(items=["KNOW WHAT YOU DON'T KNOW"], mode="check", acc="RECOGNIZING")),
    ("It requires explaining the problem clearly.", "list", dict(items=["KNOW WHAT YOU DON'T KNOW", "EXPLAIN IT CLEARLY"], mode="check", acc="EXPLAINING CLEARLY")),
    ("It requires being willing to learn from someone else.", "list", dict(items=["KNOW WHAT YOU DON'T KNOW", "EXPLAIN IT CLEARLY", "LEARN FROM OTHERS"], mode="check", acc="WILLING LEARN")),
    ("Independence doesn't mean refusing every form of support.", "list", dict(items=["REFUSE ALL SUPPORT"], mode="strike", acc="INDEPENDENCE REFUSING")),
    ("It means developing the ability to make decisions while knowing when other people can help you make better ones.", "network", dict(nodes=["MENTOR", "FRIEND", "EXPERT"], tangled=False, acc="DECISIONS HELP BETTER")),
    ("You don't become less capable by learning from someone.", "list", dict(items=["LESS CAPABLE"], mode="strike", acc="LESS CAPABLE")),
    ("You become capable of things you couldn't do alone.", "hud", dict(lbl="WHAT YOU CAN DO", start=30, end=95, icons=None, crowd=3, tag="WITH HELP", drop=True, acc="CAPABLE ALONE")),
    ("Don't let pride prevent you from learning something important.", "cta", dict(kind="save", lbl="ASK SOONER", acc="PRIDE LEARNING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="STRUGGLING ALONE", start=10, end=95, lbl2="QUESTIONS ASKED", start2=0, end2=0, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
