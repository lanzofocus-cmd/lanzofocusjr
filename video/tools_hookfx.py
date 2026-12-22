"""Impact sound effects for the 3D hook (launch thump, membrane boing, whooshes, explosion).
Usage: python3 tools_hookfx.py projects/<name> out.wav   (silent file when the project has no known hook events)"""
import json, os, re, sys
import numpy as np, soundfile as sf
SR = 44100
proj, out = sys.argv[1], sys.argv[2]
tim = json.load(open(os.path.join(proj, "timings.json")))
src = open(os.path.join(proj, "scenes.py")).read()
buf = np.zeros((int((tim["end"] + 1) * SR), 2), np.float32)
rng = np.random.default_rng(5)
# (type, scene-time seconds) on the 10.12 s hook timeline of the gridrocket film; video time = scene / ts
EVENTS = {"gridrocket": [("thump", 1.75), ("whoosh", 1.9), ("boing", 3.45), ("whoosh", 3.55), ("whoosh", 4.65), ("boing", 5.4), ("press", 5.4), ("boing", 6.5), ("whoosh", 6.6), ("boom", 9.0)]}


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def add(sig, at, gain, pan=0.0):
    i = int(at * SR)
    if i < 0 or i >= len(buf): return
    sig = sig[:len(buf) - i]
    buf[i:i + len(sig), 0] += sig * gain * (1 - pan) * .5 * 2
    buf[i:i + len(sig), 1] += sig * gain * (1 + pan) * .5 * 2


def lp(x, k): return np.convolve(x, np.ones(k) / k, mode="same")


def make(kind):
    if kind == "thump":
        n = int(1.0 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * (95 - 55 * t) * t) * np.exp(-t * 7) + lp(rng.standard_normal(n), 12) * np.exp(-t * 18) * .8).astype(np.float32)
    if kind == "whoosh":
        n = int(0.8 * SR); t = np.arange(n) / SR; nz = rng.standard_normal(n)
        e = np.sin(np.pi * np.clip(t / .8, 0, 1)) ** 2
        return ((lp(nz, 40) * (1 - t / .8) + np.diff(nz, prepend=0) * .25 * (t / .8)) * e * 1.2).astype(np.float32)
    if kind == "boing":
        n = int(0.9 * SR); t = np.arange(n) / SR
        f = 140 + 60 * np.sin(2 * np.pi * 7 * t) * np.exp(-t * 4) + 30 * np.exp(-t * 3)
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5) * .9 + lp(rng.standard_normal(n), 30) * np.exp(-t * 25) * .6).astype(np.float32)
    if kind == "press":
        n = int(1.0 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * np.cumsum(90 + 120 * t) / SR) * np.sin(np.pi * t) * .35).astype(np.float32)
    if kind == "boom":
        n = int(2.4 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * (70 - 40 * np.clip(t, 0, 1)) * t) * np.exp(-t * 2.2) * 1.2 + lp(rng.standard_normal(n), 25) * np.exp(-t * 3.2) * 1.0).astype(np.float32)


def pop_():
    t = np.arange(int(.18 * SR)) / SR
    return (np.sin(2 * np.pi * np.cumsum(520 + 900 * t) / SR) * np.exp(-t * 28)).astype(np.float32)


def ding():
    t = np.arange(int(1.4 * SR)) / SR
    return (sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1318.5, 1), (1975.5, .5), (2637, .25))) * np.exp(-t * 4) * .6).astype(np.float32)


# a project's own sfx.json = [[kind, video seconds, gain]] wins over the stunt events
_own = os.path.join(proj, "sfx.json")
if os.path.exists(_own):
    for kind, at, gain in json.load(open(_own)):
        sig = pop_() if kind == "pop" else ding() if kind == "ding" else make(kind)
        add(sig, at, gain, pan=float(rng.uniform(-.2, .2)))
    sf.write(out, np.tanh(buf * .9), SR)
    sys.exit()

_ef = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook3d", "v2", "stunts")
_m0 = re.search(r'stunt\s*=\s*"(\w+)"', src) or re.search(r"stunt\s*=\s*'(\w+)'", src)
if _m0 and os.path.exists(os.path.join(_ef, _m0.group(1) + ".events.json")):
    EVENTS[_m0.group(1)] = [tuple(e) for e in json.load(open(os.path.join(_ef, _m0.group(1) + ".events.json")))]
m = _m0
if m and m.group(1) in EVENTS:
    total = tim["segments"][1][0]; ts = 10.12 / total
    for kind, st in EVENTS[m.group(1)]:
        add(make(kind), st / ts, {"thump": .9, "whoosh": .5, "boing": .7, "press": .4, "boom": 1.0}[kind], pan=float(rng.uniform(-.3, .3)))
buf = np.tanh(buf * .9)
sf.write(out, buf, SR)
