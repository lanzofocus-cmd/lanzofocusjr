from kit import build, follow_sub, hook

TITLE = ("THE SKILL OF", "BEING BORED")
OUTPUT = "290_The_Skill_Of_Being_Bored_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Boredom isn't always a problem that needs to be solved immediately.", "list", dict(items=["SOLVE IT NOW"], mode="strike", acc="BOREDOM IMMEDIATELY")),
    ("Sometimes it's simply a moment without stimulation.", "pulse", dict(acc="WITHOUT STIMULATION")),
    ("But we're becoming increasingly uncomfortable with those moments.", "gauge", dict(lbl="DISCOMFORT", start=0.2, end=0.8, acc="UNCOMFORTABLE")),
    ("The second nothing is happening, we reach for something. A video. A notification. A conversation. Anything to fill the silence.", "notifs", dict(items=["NEW VIDEO", "NEW NOTIFICATION", "NEW MESSAGE", "ANYTHING"], acc="NOTHING REACH SILENCE")),
    ("And gradually, we lose the ability to stay with a thought without interruption.", "hud", dict(lbl="ATTENTION SPAN", start=80, end=6, icons=None, crowd=0, acc="LOSE THOUGHT INTERRUPTION")),
    ("Boredom can be where ideas begin.", "brain", dict(says="WAIT... WHAT IF?", drop=True, acc="BOREDOM IDEAS")),
    ("It's where your mind connects things you weren't actively thinking about.", "dots", dict(connect=True, acc="CONNECTS")),
    ("Where you notice your surroundings.", "ring", dict(acc="NOTICE SURROUNDINGS")),
    ("Where you begin asking questions instead of consuming answers.", "question", dict(a_lbl="ASKING", b_lbl="NOT SCROLLING", acc="QUESTIONS CONSUMING")),
    ("You don't need to turn every quiet moment into productivity.", "list", dict(items=["PRODUCTIVE EVERY MINUTE"], mode="strike", acc="QUIET PRODUCTIVITY")),
    ("But you also don't need to eliminate every quiet moment.", "sunrise", dict(acc="ELIMINATE QUIET")),
    ("Sometimes, doing nothing for a little while gives your mind room to do something important.", "hourglass", dict(acc="NOTHING ROOM IMPORTANT")),
    ("Try spending a few minutes without immediately reaching for your phone.", "cta", dict(kind="save", lbl="5 MINUTES, NO PHONE", acc="MINUTES PHONE")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="SECONDS OF SILENCE", start=60, end=1, lbl2="PHONE PICKUPS", start2=10, end2=100, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
