from kit import build, follow_sub, hook

TITLE = ("THE MOMENT YOU NOTICE", "WHAT YOU HAVE")
OUTPUT = "317_The_Moment_You_Notice_What_You_Have_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("It's easy to become focused on what's missing.", "puzzle", dict(missing=True, lbl="WHAT'S MISSING", acc="FOCUSED MISSING")),
    ("The next achievement. The next opportunity. The next improvement.", "arrows", dict(items=["NEXT", "NEXT", "NEXT"], acc="NEXT")),
    ("And while you're looking forward, the things already present in your life can become invisible.", "fog", dict(lbl="ALREADY HERE", acc="FORWARD PRESENT INVISIBLE")),
    ("People who support you.", "list", dict(items=["PEOPLE WHO SUPPORT YOU"], mode="check", acc="SUPPORT")),
    ("Skills you've developed.", "list", dict(items=["PEOPLE WHO SUPPORT YOU", "SKILLS YOU BUILT"], mode="check", acc="SKILLS")),
    ("Experiences you've survived.", "list", dict(items=["PEOPLE WHO SUPPORT YOU", "SKILLS YOU BUILT", "THINGS YOU SURVIVED"], mode="check", acc="SURVIVED")),
    ("Opportunities you once hoped for.", "list", dict(items=["PEOPLE WHO SUPPORT YOU", "SKILLS YOU BUILT", "THINGS YOU SURVIVED", "ONCE A HOPE"], mode="check", acc="HOPED")),
    ("Appreciating what you have doesn't mean giving up on what you want.", "scale", dict(left="APPRECIATE", right="WANT", tip=0, acc="APPRECIATING GIVING")),
    ("It means recognizing that your current life contains things worth noticing before they disappear into the background.", "frame", dict(who="RIGHT NOW", fade=True, drop=True, acc="CURRENT WORTH NOTICING BACKGROUND")),
    ("You can be ambitious and grateful at the same time.", "list", dict(items=["AMBITIOUS", "GRATEFUL"], mode="check", acc="AMBITIOUS GRATEFUL")),
    ("You can want more while acknowledging what already matters.", "hud", dict(lbl="WANTING MORE", start=60, end=60, lbl2="NOTICING NOW", start2=10, end2=80, icons="heart", crowd=0, acc="MORE ACKNOWLEDGING")),
    ("The future deserves effort.", "bricks", dict(rows=3, lbl="THE FUTURE", uneven=False, acc="FUTURE EFFORT")),
    ("But the present deserves attention too.", "sunrise", dict(acc="PRESENT ATTENTION")),
    ("Take a moment to recognize something in your life you usually overlook.", "cta", dict(kind="comment", lbl="WHAT YOU OVERLOOK", acc="RECOGNIZE OVERLOOK")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WHAT'S MISSING", start=20, end=95, lbl2="WHAT YOU HAVE", start2=80, end2=80, icons="heart", tag="NOTICED?", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
