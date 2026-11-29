from kit import build, follow_sub, hook

TITLE = ("YOU'RE NOT", "LISTENING")
OUTPUT = "298_The_Moment_You_Realize_Youre_Not_Listening_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes you're not actually listening to someone.", "bubbles", dict(texts=["...AND THAT'S WHY I..."], acc="LISTENING")),
    ("You're preparing your response.", "doc", dict(title="MY REPLY", empty=False, acc="PREPARING RESPONSE")),
    ("You're waiting for your turn.", "hourglass", dict(acc="WAITING TURN")),
    ("You're trying to prove your point.", "stage", dict(lbl="MY POINT", acc="PROVE POINT")),
    ("You're searching for the part of their argument you can challenge.", "puzzle", dict(missing=True, lbl="THE WEAK SPOT", acc="SEARCHING CHALLENGE")),
    ("And while all of that is happening, the person speaking may be telling you something important.", "iceberg", dict(top="WHAT YOU HEAR", bottom="WHAT THEY MEAN", acc="SPEAKING IMPORTANT")),
    ("Listening doesn't mean agreeing.", "scale", dict(left="LISTEN", right="AGREE", tip=0, acc="LISTENING AGREEING")),
    ("It doesn't mean abandoning your own opinion.", "list", dict(items=["ABANDON YOUR VIEW"], mode="strike", acc="ABANDONING OPINION")),
    ("It means giving someone enough attention to understand what they actually mean before deciding how you feel about it.", "hud", dict(lbl="UNDERSTANDING", start=10, end=90, icons=None, crowd=0, tag="BEFORE REACTING", drop=True, acc="ATTENTION UNDERSTAND BEFORE")),
    ("You might still disagree afterward.", "bubbles", dict(texts=["I SEE IT DIFFERENTLY."], acc="DISAGREE")),
    ("But now you're disagreeing with what they said, not with the version of their argument you invented in your head.", "brain", dict(says="THE VERSION I INVENTED", acc="SAID INVENTED HEAD")),
    ("That difference can completely change a conversation.", "network", dict(nodes=["YOU", "THEM"], tangled=False, acc="COMPLETELY CONVERSATION")),
    ("In your next conversation, focus on understanding before responding.", "cta", dict(kind="save", lbl="UNDERSTAND, THEN RESPOND", acc="UNDERSTANDING RESPONDING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="LISTENING", start=80, end=5, lbl2="PLANNING YOUR REPLY", start2=10, end2=98, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
