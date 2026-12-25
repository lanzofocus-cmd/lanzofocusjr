"""Run after tts/speak.py + tts/words.py: fixes whisper's drift on the numbers and line starts, writes sfx.json."""
import json, os
P = os.path.dirname(os.path.abspath(__file__))
w = json.load(open(P + "/words.json"))
seg = json.load(open(P + "/timings.json"))["segments"]
n = lambda x: x["w"].lower().strip('.,?!"')
sizes = [7, 6, 13, 1, 16, 24, 22, 12, 13, 18, 6, 11, 7]
assert sum(sizes) == len(w), (sum(sizes), len(w))
k, L = 0, []
for i, s in enumerate(sizes):
    L.append(w[k:k + s]); k += s
    L[i][0]["s"] = seg[i][0]
    for x in L[i]: x["s"] = max(x["s"], seg[i][0])
at = lambda i, key, m=0: [x["s"] for x in L[i] if n(x) == key][m]
def put(i, key, t): next(x for x in L[i] if n(x) == key)["s"] = round(t, 3)
put(0, "days", at(0, "this") - .33)     # "365" is one long token
put(0, "didn't", .16); put(0, "live", .44); put(0, "365", .74)
put(1, "times", seg[1][1] - .42)
json.dump(w, open(P + "/words.json", "w"), indent=0)
sfx = [["whoosh", 0, .4], ["thump", at(1, "one") + .3, .7], ["whoosh", at(2, "march") - .1, .5],
       ["pop", at(4, "woke"), .4], ["pop", at(4, "phone") - .2, .4], ["pop", at(4, "start"), .4],
       ["whoosh", at(5, "blur"), .5], ["ding", at(6, "one"), .3], ["whoosh", at(6, "did") + .02, .4], ["thump", at(6, "anyway") + .3, .6],
       ["boom", seg[7][0] - .1, .25], ["thump", at(8, "january") + .5, .6], ["ding", at(8, "different"), .3],
       ["ding", at(10, "again"), .22], ["ding", at(10, "next"), .22], ["ding", at(10, "week"), .22], ["ding", at(12, "tomorrow"), .3]]
json.dump([[a, round(max(0, b), 2), c] for a, b, c in sfx], open(P + "/sfx.json", "w"))
