from kit import build, follow_sub, hook

TITLE = ("PEOPLE WHO NEVER CELEBRATE", "SMALL WINS")
OUTPUT = "319_The_People_Who_Never_Celebrate_Small_Wins_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Some people only recognize major achievements.", "crown", dict(lbl="ONLY THE BIG ONES", acc="MAJOR ACHIEVEMENTS")),
    ("They ignore the small improvements.", "list", dict(items=["SMALL WINS"], mode="strike", acc="IGNORE SMALL")),
    ("The first attempt. The difficult conversation. The day they finally understood something. The task they completed despite being uncertain.", "list", dict(items=["FIRST ATTEMPT", "HARD CONVERSATION", "FINALLY GOT IT", "DID IT ANYWAY"], mode="check", acc="ATTEMPT CONVERSATION UNDERSTOOD UNCERTAIN")),
    ("But small wins are important because they provide evidence.", "doc", dict(title="SMALL WIN", empty=False, stamp="EVIDENCE", acc="SMALL WINS EVIDENCE")),
    ("Evidence that you can learn. Evidence that you can improve. Evidence that effort can lead somewhere.", "stairs", dict(n=6, climb=3, acc="LEARN IMPROVE EFFORT")),
    ("Celebrating doesn't mean becoming satisfied with everything.", "list", dict(items=["SATISFIED FOREVER"], mode="strike", acc="CELEBRATING SATISFIED")),
    ("It means acknowledging progress honestly.", "hud", dict(lbl="PROGRESS", start=0, end=40, icons="heart", crowd=0, tag="ACKNOWLEDGED", acc="ACKNOWLEDGING HONESTLY")),
    ("If you only recognize yourself at the final destination, the entire journey becomes a series of moments where you feel like you're not enough yet.", "timeline", dict(n=10, progress=0.6, tag="\"NOT ENOUGH YET\"", drop=True, acc="ONLY DESTINATION JOURNEY ENOUGH")),
    ("You can recognize progress while continuing to grow.", "plant", dict(height=0.6, roots=True, lbl="STILL GROWING", acc="RECOGNIZE CONTINUING")),
    ("What small improvement have you made recently that deserves recognition?", "cta", dict(kind="comment", lbl="YOUR SMALL WIN", acc="SMALL IMPROVEMENT RECOGNITION")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="SMALL WINS", start=5, end=90, lbl2="WINS CELEBRATED", start2=0, end2=0, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
