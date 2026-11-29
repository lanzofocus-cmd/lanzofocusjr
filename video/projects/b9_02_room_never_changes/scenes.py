from kit import build, follow_sub, hook

TITLE = ("THE ROOM THAT", "NEVER CHANGES")
OUTPUT = "282_The_Room_That_Never_Changes_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Imagine walking into the same room every day.", "door", dict(open_=True, lbl="SAME ROOM", acc="SAME ROOM")),
    ("Same walls. Same furniture. Same lighting. Same objects in exactly the same places.", "list", dict(items=["SAME WALLS", "SAME FURNITURE", "SAME LIGHT", "SAME PLACES"], mode="check", acc="SAME")),
    ("Eventually, you stop noticing anything.", "fog", dict(lbl="INVISIBLE NOW", acc="NOTICING")),
    ("Your environment becomes invisible because your brain has already decided that nothing here is new.", "brain", dict(says="NOTHING NEW HERE.", acc="INVISIBLE NOTHING NEW")),
    ("And sometimes, life works the same way.", "loop", dict(items=["SAME", "SAME", "SAME", "SAME"], acc="LIFE SAME")),
    ("You become so familiar with your habits, your problems, your surroundings, and your routine that you stop questioning them.", "ring", dict(tags=["HABITS", "PROBLEMS", "SURROUNDINGS", "ROUTINE"], acc="FAMILIAR QUESTIONING")),
    ("You stop noticing that you're unhappy with something because you've experienced it for so long.", "gauge", dict(lbl="UNHAPPINESS", start=0.6, end=0.6, acc="UNHAPPY LONG")),
    ("Familiarity can make something feel normal without making it good.", "scale", dict(left="NORMAL", right="GOOD", tip=-1, drop=True, acc="FAMILIARITY NORMAL GOOD")),
    ("You don't always need to escape your entire life.", "list", dict(items=["ESCAPE EVERYTHING"], mode="strike", acc="ESCAPE")),
    ("Sometimes you simply need to look at it again with fresh eyes.", "sunrise", dict(acc="FRESH EYES")),
    ("Ask yourself what you've accepted merely because you've gotten used to it.", "hud", dict(lbl="ACCEPTED", start=10, end=80, lbl2="CHOSEN", start2=10, end2=12, icons=None, crowd=0, acc="ACCEPTED USED")),
    ("Because the moment you notice something clearly, you finally have the ability to change it.", "key", dict(lbl="NOTICED = CHANGEABLE", acc="NOTICE CLEARLY CHANGE")),
    ("Save this for the next time you feel stuck in the same routine.", "cta", dict(kind="save", lbl="LOOK AGAIN", acc="SAVE STUCK ROUTINE")),
    ("", "follow"),
]
_HOOK = ("loop", dict(items=["SAME ROOM", "SAME DAY", "SAME HABIT", "SAME ROOM"], lbl="NOTICED?"))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
