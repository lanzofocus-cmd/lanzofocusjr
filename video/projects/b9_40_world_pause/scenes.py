from kit import build, follow_sub, hook

TITLE = ("THE WORLD", "DOESN'T PAUSE")
OUTPUT = "320_The_Moment_You_Realize_The_World_Doesnt_Pause_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes you need time.", "hourglass", dict(acc="TIME")),
    ("Time to recover. Time to think. Time to understand what happened.", "list", dict(items=["RECOVER", "THINK", "UNDERSTAND"], mode="check", acc="RECOVER THINK UNDERSTAND")),
    ("And that's normal.", "list", dict(items=["NORMAL"], mode="check", acc="NORMAL")),
    ("But while you're waiting, the world continues.", "timeline", dict(n=10, progress=0.7, tag="STILL MOVING", acc="WAITING CONTINUES")),
    ("Opportunities change. People make decisions. Circumstances move.", "network", dict(nodes=["OPPORTUNITIES", "PEOPLE", "CIRCUMSTANCES"], tangled=False, acc="OPPORTUNITIES DECISIONS CIRCUMSTANCES")),
    ("This can feel unfair.", "scale", dict(left="YOU", right="THE WORLD", tip=1, acc="UNFAIR")),
    ("But it also means you don't need to wait for everything to become perfect before participating again.", "door", dict(open_=True, lbl="COME BACK IN", acc="PERFECT PARTICIPATING")),
    ("You can take a small step.", "stairs", dict(n=6, climb=1, acc="SMALL STEP")),
    ("You can adjust.", "path", dict(kind="fork", labels=("OLD WAY", "ADJUSTED"), acc="ADJUST")),
    ("You can begin from where you are.", "map", dict(a_lbl="YOU ARE HERE", b_lbl="NEXT", acc="BEGIN WHERE")),
    ("The world doesn't pause until you feel completely ready.", "hud", dict(lbl="FEELING READY", start=10, end=40, icons=None, crowd=4, acc="PAUSE READY")),
    ("And you don't need to be completely ready to take part in it.", "beam", dict(lbl="TAKE PART", tags=("NOT READY YET",), drop=True, acc="COMPLETELY READY PART")),
    ("Start from your current situation, not from the situation you wish you had.", "cta", dict(kind="save", lbl="START FROM HERE", acc="CURRENT SITUATION WISH")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WAITING TO FEEL READY", start=10, end=96, lbl2="WORLD WAITING FOR YOU", start2=0, end2=0, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
