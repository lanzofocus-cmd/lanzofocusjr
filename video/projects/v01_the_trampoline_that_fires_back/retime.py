"""Run after tts/speak.py + tts/words.py: re-keys the 3D hook and the sound effects to the new narration.
Writes /tmp/job_v01.json (for hook3d/render2.js) and sfx.json."""
import json, os
P = os.path.dirname(os.path.abspath(__file__))
w = json.load(open(P + "/words.json"))
tm = json.load(open(P + "/timings.json"))
seg, intro = tm["segments"], tm["intro"]


def at(key, i):
    a, b = seg[i]
    return next(round(x["s"] + intro, 2) for x in w if x["w"].lower().strip('.,?!"') == key and a - .2 <= x["s"] + intro <= b)


tot = seg[1][0]
fire, hit, launch, back = at("fire", 0), at("trampoline", 0), at("it", 0), at("back", 0)
boom = min(back + .55, tot - .25)
anchors = [[0, 5.3], [fire, 5.9], [hit + .2, 6.95], [launch, 7.95], [back, 11.3], [boom, 12.35], [tot, 13.0], [tot + .5, 13.6]]
json.dump([{"template": "v01clean", "params": {"anchors": anchors, "grid": 1}, "frames": int(tot * 30) + 7, "total": tot, "tscale": 1,
            "out": P + "/hook3d", "w": 1080, "h": 1920}], open("/tmp/job_v01.json", "w"))
sfx = [["thump", fire, .8], ["whoosh", fire + .05, .45], ["boing", hit + .2, .75], ["boing", launch, .55], ["whoosh", back, .55], ["boom", boom, .75]]
for i in (2, 3, 4):
    sfx.append(["pop", at("now", i), .45])
sfx += [["pop", at("month", 5), .45], ["thump", at("who", 5), .8],   # the stamp
        ["boom", at("not", 6), .6], ["boing", at("throws", 7), .75]]    # the card rips, the launch
for k, dt in (("get", .34), ("message", .08), ("book", .1)):           # the ticks on the to-do cards
    sfx.append(["ding", at(k, 8) + dt, .3])
sfx += [["ding", at("bounce", 9), .35], ["pop", at("more", 10), .4]]
json.dump(sfx, open(P + "/sfx.json", "w"))
print("hook", tot, "drop line starts", seg[2][0], anchors)
