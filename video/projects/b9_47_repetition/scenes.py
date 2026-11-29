from kit import build, follow_sub, hook

TITLE = ("THE PERSON YOU BECOME", "THROUGH REPETITION")
OUTPUT = "327_The_Person_You_Become_Through_Repetition_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("You don't become skilled through one impressive moment.", "stage", dict(lbl="ONE MOMENT", acc="SKILLED ONE IMPRESSIVE")),
    ("You become skilled through repeated practice.", "loop", dict(items=["PRACTICE", "PRACTICE", "PRACTICE", "PRACTICE"], acc="REPEATED PRACTICE")),
    ("You don't become dependable through one promise.", "doc", dict(title="ONE PROMISE", empty=False, acc="DEPENDABLE PROMISE")),
    ("You become dependable through repeated actions.", "list", dict(items=["KEPT", "KEPT", "KEPT", "KEPT"], mode="check", acc="REPEATED ACTIONS")),
    ("You don't become patient through one calm response.", "gauge", dict(lbl="CALM", start=0.5, end=0.5, acc="PATIENT CALM")),
    ("You become patient through practicing patience in situations where it is difficult.", "stairs", dict(n=7, climb=4, acc="PRACTICING DIFFICULT")),
    ("Character is often built in ordinary moments.", "bricks", dict(rows=5, lbl="ORDINARY MOMENTS", uneven=False, drop=True, acc="CHARACTER ORDINARY")),
    ("The moments that nobody records.", "chairs", dict(n=6, lbl="NOBODY RECORDING", acc="NOBODY RECORDS")),
    ("The moments that don't receive praise.", "stage", dict(lbl="NO APPLAUSE", empty=True, acc="PRAISE")),
    ("The moments when you choose how to respond even though the choice seems insignificant.", "path", dict(kind="fork", labels=("USUAL", "BETTER"), acc="CHOOSE INSIGNIFICANT")),
    ("Over time, repetition creates familiarity.", "timeline", dict(n=10, progress=0.7, tag="OVER TIME", acc="REPETITION FAMILIARITY")),
    ("Familiarity makes certain actions easier.", "hud", dict(lbl="EASE", start=10, end=80, icons=None, crowd=0, acc="FAMILIARITY EASIER")),
    ("And those actions begin becoming part of how you operate.", "mirror", dict(reflect="solid", lbl="WHO YOU ARE NOW", acc="PART OPERATE")),
    ("The person you become is influenced by what you repeatedly practice.", "shed", dict(old="BEFORE", new="WHAT YOU PRACTICED", acc="BECOME REPEATEDLY PRACTICE")),
    ("Choose one quality you want to develop and practice it deliberately today.", "cta", dict(kind="comment", lbl="THE QUALITY YOU'RE BUILDING", acc="QUALITY DELIBERATELY")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="ONE BIG MOMENT", start=50, end=5, lbl2="1,000 REPETITIONS", start2=5, end2=99, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
