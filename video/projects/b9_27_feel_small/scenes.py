from kit import build, follow_sub, hook

TITLE = ("THE PEOPLE WHO", "MAKE YOU FEEL SMALL")
OUTPUT = "307_The_People_Who_Make_You_Feel_Small_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Pay attention to how certain interactions affect you.", "battery", dict(lbl="AFTER TALKING", start=0.8, end=0.4, drains=1, acc="INTERACTIONS AFFECT")),
    ("Some people encourage you to think.", "brain", dict(says="GOOD QUESTION.", acc="ENCOURAGE THINK")),
    ("They challenge you without humiliating you.", "bubbles", dict(texts=["HAVE YOU CONSIDERED...?"], acc="CHALLENGE HUMILIATING")),
    ("They can disagree while still respecting you.", "scale", dict(left="DISAGREE", right="RESPECT", tip=0, acc="DISAGREE RESPECTING")),
    ("Others make every conversation feel like a competition.", "stage", dict(lbl="WHO WINS?", acc="COMPETITION")),
    ("They dismiss your ideas.", "bubbles", dict(texts=["THAT'S DUMB."], acc="DISMISS")),
    ("They make you feel foolish for trying.", "sticker", dict(tags=["FOOLISH"], acc="FOOLISH TRYING")),
    ("They constantly compare.", "timeline", dict(compare=True, acc="COMPARE")),
    ("Not every uncomfortable interaction is toxic.", "list", dict(items=["EVERYTHING IS TOXIC"], mode="strike", acc="UNCOMFORTABLE TOXIC")),
    ("But repeated disrespect shouldn't be ignored simply because you're familiar with the person.", "loop", dict(items=["DISMISS", "MOCK", "COMPARE", "DISMISS"], lbl="REPEATED", acc="REPEATED DISRESPECT FAMILIAR")),
    ("Healthy relationships allow room for disagreement without making someone feel worthless.", "ring", dict(center_tag="ROOM TO DISAGREE", acc="HEALTHY DISAGREEMENT WORTHLESS")),
    ("You don't need to win every conversation.", "list", dict(items=["WIN EVERY CONVERSATION"], mode="strike", acc="WIN")),
    ("But you should be able to exist in a conversation without constantly defending your dignity.", "shield", dict(front="DIGNITY", back="YOU", drop=True, acc="EXIST DEFENDING DIGNITY")),
    ("Share this with someone who values respectful communication.", "cta", dict(kind="share", lbl="SEND IT TO THEM", acc="SHARE RESPECTFUL")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="YOUR VOICE", start=90, end=15, icons="thumbdown", tag="AFTER EVERY TALK", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
