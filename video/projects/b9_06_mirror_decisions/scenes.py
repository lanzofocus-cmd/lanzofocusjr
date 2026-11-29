from kit import build, follow_sub, hook

TITLE = ("THE MIRROR OF", "YOUR DECISIONS")
OUTPUT = "286_The_Mirror_Of_Your_Decisions_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("People often want to understand who they are.", "mirror", dict(reflect="dashed", lbl="WHO AM I?", acc="UNDERSTAND WHO")),
    ("They look for personality tests, labels, descriptions, and explanations.", "sticker", dict(tags=["INTROVERT", "TYPE A", "CREATIVE", "LEADER"], acc="PERSONALITY LABELS")),
    ("But one of the clearest ways to understand yourself is to examine your decisions.", "doc", dict(title="YOUR DECISIONS", empty=False, acc="CLEAREST DECISIONS")),
    ("What do you repeatedly choose when nobody is watching?", "alone", dict(tag="NOBODY WATCHING", acc="REPEATEDLY NOBODY")),
    ("What do you prioritize when two things compete for your time?", "scale", dict(left="THIS", right="THAT", tip=0, acc="PRIORITIZE COMPETE")),
    ("What do you protect? What do you sacrifice? What do you keep returning to?", "list", dict(items=["PROTECT", "SACRIFICE", "RETURN TO"], mode="empty", acc="PROTECT SACRIFICE RETURNING")),
    ("You might say you value health, but your decisions reveal how much attention you actually give it.", "hud", dict(lbl="SAY: HEALTH", start=90, end=90, lbl2="DO: HEALTH", start2=10, end2=20, icons=None, crowd=0, acc="HEALTH REVEAL")),
    ("You might say you value relationships, but your decisions reveal whether you make time for people.", "hud", dict(lbl="SAY: PEOPLE", start=90, end=90, lbl2="DO: PEOPLE", start2=10, end2=25, icons=None, crowd=0, acc="RELATIONSHIPS TIME PEOPLE")),
    ("Your identity isn't determined by one decision.", "list", dict(items=["ONE DECISION"], mode="strike", acc="IDENTITY ONE")),
    ("But your repeated decisions create a pattern.", "dots", dict(connect=True, acc="REPEATED PATTERN")),
    ("And patterns are often more honest than descriptions.", "scale", dict(left="PATTERNS", right="DESCRIPTIONS", tip=-1, drop=True, acc="PATTERNS HONEST DESCRIPTIONS")),
    ("If you want to understand yourself, don't only ask who you believe you are.", "brain", dict(says="WHO AM I?", acc="BELIEVE")),
    ("Look at what your choices consistently show.", "mirror", dict(reflect="solid", lbl="YOUR CHOICES", acc="CHOICES CONSISTENTLY")),
    ("What is one decision that reveals more about a person than their words?", "cta", dict(kind="comment", lbl="THE REVEALING CHOICE", acc="DECISION REVEALS WORDS")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WHAT YOU SAY MATTERS", start=40, end=95, lbl2="WHAT YOU CHOOSE", start2=40, end2=20, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
