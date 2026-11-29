from kit import build, follow_sub, hook

TITLE = ("YOUR ATTENTION", "HAS A DIRECTION")
OUTPUT = "284_Your_Attention_Has_A_Direction_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Every day, your attention moves somewhere.", "compass", dict(lbl="ATTENTION", settle=False, acc="ATTENTION SOMEWHERE")),
    ("Toward problems. Toward entertainment. Toward people. Toward ideas. Toward things you want.", "network", dict(nodes=["PROBLEMS", "ENTERTAINMENT", "PEOPLE", "IDEAS", "WANTS"], tangled=True, acc="PROBLEMS ENTERTAINMENT PEOPLE IDEAS")),
    ("And wherever your attention repeatedly goes, your life begins to follow.", "path", dict(kind="straight", drop=True, acc="WHEREVER REPEATEDLY FOLLOW")),
    ("If you constantly focus on what other people have, you begin measuring your own life against theirs.", "timeline", dict(compare=True, acc="OTHER MEASURING")),
    ("If you constantly focus on every mistake, you begin seeing yourself as someone who always fails.", "sticker", dict(tags=["ALWAYS FAILS"], acc="MISTAKE FAILS")),
    ("If you focus on learning, opportunities that once seemed invisible become easier to recognize.", "door", dict(open_=True, lbl="NOW VISIBLE", acc="LEARNING OPPORTUNITIES RECOGNIZE")),
    ("Attention doesn't magically create reality.", "list", dict(items=["MAGIC"], mode="strike", acc="MAGICALLY REALITY")),
    ("But it determines which parts of reality you notice, which parts you understand, and which parts you act upon.", "list", dict(items=["WHAT YOU NOTICE", "WHAT YOU UNDERSTAND", "WHAT YOU ACT ON"], mode="check", acc="NOTICE UNDERSTAND ACT")),
    ("So before asking why your life is moving in a certain direction, look at where your attention has been moving every day.", "map", dict(a_lbl="ATTENTION", b_lbl="YOUR LIFE", acc="DIRECTION ATTENTION EVERY")),
    ("Your focus is not just something you use.", "key", dict(lbl="FOCUS", acc="FOCUS USE")),
    ("It's something that gradually shapes the person using it.", "mirror", dict(reflect="solid", lbl="SHAPED BY FOCUS", acc="GRADUALLY SHAPES PERSON")),
    ("Share this with someone who needs to protect their attention.", "cta", dict(kind="share", lbl="SEND IT TO THEM", acc="SHARE PROTECT ATTENTION")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="ATTENTION ON THEIR LIFE", start=10, end=90, lbl2="ATTENTION ON YOURS", start2=70, end2=10, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
