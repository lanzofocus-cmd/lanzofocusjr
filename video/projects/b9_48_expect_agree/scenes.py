from kit import build, follow_sub, hook

TITLE = ("WHEN YOU STOP EXPECTING", "EVERYONE TO AGREE")
OUTPUT = "328_The_Moment_You_Stop_Expecting_Everyone_To_Agree_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("You can explain your reasoning.", "doc", dict(title="MY REASONING", empty=False, acc="REASONING")),
    ("You can provide evidence.", "doc", dict(title="EVIDENCE", empty=False, stamp="ATTACHED", acc="EVIDENCE")),
    ("You can communicate honestly.", "bubbles", dict(texts=["HONESTLY, HERE'S WHY."], acc="HONESTLY")),
    ("And someone may still disagree.", "bubbles", dict(texts=["I DON'T AGREE."], acc="DISAGREE")),
    ("That doesn't automatically mean you failed.", "sticker", dict(tags=["FAILED"], strike=True, acc="FAILED")),
    ("People have different experiences. Different priorities. Different information. Different ways of interpreting the same situation.", "ring", dict(tags=["EXPERIENCES", "PRIORITIES", "INFORMATION", "INTERPRETATION"], acc="EXPERIENCES PRIORITIES INFORMATION INTERPRETING")),
    ("The goal of communication isn't always to produce agreement.", "list", dict(items=["PRODUCE AGREEMENT"], mode="strike", acc="COMMUNICATION AGREEMENT")),
    ("Sometimes the goal is simply to understand each other accurately.", "network", dict(nodes=["YOU", "THEM"], tangled=False, drop=True, acc="UNDERSTAND ACCURATELY")),
    ("You can remain respectful without changing every opinion.", "scale", dict(left="RESPECT", right="AGREEMENT", tip=-1, acc="RESPECTFUL OPINION")),
    ("You can disagree without turning the conversation into a battle.", "list", dict(items=["A BATTLE"], mode="strike", acc="DISAGREE BATTLE")),
    ("And you can accept that some people will see things differently without spending your entire day trying to convince them.", "battery", dict(lbl="ENERGY SAVED", start=0.2, end=0.95, drains=0, acc="ACCEPT DIFFERENTLY CONVINCE")),
    ("Remember that understanding and agreement aren't the same thing.", "cta", dict(kind="save", lbl="UNDERSTANDING IS NOT AGREEING", acc="UNDERSTANDING AGREEMENT")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="UNDERSTOOD", start=10, end=90, lbl2="AGREED WITH", start2=10, end2=30, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
