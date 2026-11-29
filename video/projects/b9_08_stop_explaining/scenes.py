from kit import build, follow_sub, hook

TITLE = ("THE MOMENT YOU", "STOP EXPLAINING")
OUTPUT = "288_The_Moment_You_Stop_Explaining_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("There are moments when explaining yourself is useful.", "bubbles", dict(texts=["HERE'S WHY."], acc="EXPLAINING USEFUL")),
    ("It clears misunderstandings. It provides context. It helps people understand your decisions.", "list", dict(items=["CLEARS THINGS UP", "GIVES CONTEXT", "BUILDS UNDERSTANDING"], mode="check", acc="MISUNDERSTANDINGS CONTEXT UNDERSTAND")),
    ("But there are also moments when you've explained something repeatedly to someone who has already decided not to understand.", "loop", dict(items=["EXPLAIN", "IGNORED", "EXPLAIN", "IGNORED"], acc="REPEATEDLY DECIDED UNDERSTAND")),
    ("And eventually, another explanation changes nothing.", "hud", dict(lbl="EXPLANATIONS", start=60, end=100, lbl2="UNDERSTANDING", start2=5, end2=5, icons=None, crowd=0, acc="ANOTHER NOTHING")),
    ("You keep defending your intentions. Repeating your reasoning. Searching for the perfect sentence.", "bubbles", dict(texts=["BUT I MEANT...", "LET ME TRY AGAIN..."], acc="DEFENDING REPEATING PERFECT")),
    ("Meanwhile, your energy disappears into a conversation that isn't moving.", "battery", dict(lbl="YOUR ENERGY", start=0.9, end=0.05, drains=1, acc="ENERGY DISAPPEARS MOVING")),
    ("Not every misunderstanding deserves endless correction.", "list", dict(items=["ENDLESS CORRECTION"], mode="strike", acc="ENDLESS CORRECTION")),
    ("Sometimes you can clarify once, communicate honestly, and allow your actions to speak afterward.", "list", dict(items=["CLARIFY ONCE", "BE HONEST", "LET ACTIONS SPEAK"], mode="check", drop=True, acc="ONCE HONESTLY ACTIONS")),
    ("You don't need to convince everyone of every decision.", "list", dict(items=["CONVINCE EVERYONE"], mode="strike", acc="CONVINCE EVERYONE")),
    ("Some people will understand. Some people won't.", "crowd", dict(n=7, highlight=2, highlight_label="UNDERSTANDS", acc="UNDERSTAND WON'T")),
    ("And learning when to stop explaining can be just as important as learning how to communicate.", "scale", dict(left="STOP", right="COMMUNICATE", tip=0, acc="STOP EXPLAINING COMMUNICATE")),
    ("Save this reminder for conversations that go nowhere.", "cta", dict(kind="save", lbl="YOU SAID ENOUGH", acc="SAVE NOWHERE")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="TIMES EXPLAINED", start=5, end=100, lbl2="TIMES UNDERSTOOD", start2=0, end2=1, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
