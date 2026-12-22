"""The typewriter is the soundtrack: a clack for every letter the narrator types (soft, then hard and fast in the
storm, distant in the attic), a carriage-return zip on every new line and a small bell after "YOU QUIT.".
Paper rips as each word tears out, a whoosh as it falls, a stone thud as it lands (STOP slams down with thunder).
The refusal is nearly silent: a low hum, TIRED dropped, the grinding topple and crash of STOP, a shimmer for
"WATCH ME.". Footsteps on the stairs, paper rustling as you climb, the typing stops, a swell as the hood falls,
a heartbeat when you touch the old hand, key clacks under your feet, the peel and toss of QUIT, sparkle as the
gold writes itself, and the bright bell of the return lever. Then QUIT flutters down into the dark."""
import importlib.util
import math
import os

import numpy as np

import story_sfx as X

WHOOSH_LEVEL = 0.12
SFX_VOLUME = 0.4
SR = X.SR

_spec = importlib.util.spec_from_file_location("story_says_quit_scenes",
                                               os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenes.py"))
Z = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Z)


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def key(gain=0.3, pitch=1.0, hard=False):
    """One typewriter key: a sharp type-bar strike on the platen with a little wooden body."""
    L = 0.09 if not hard else 0.12
    t = _t(L)
    strike = X.hp(X.noise(L), 2) * np.exp(-t * (260 if not hard else 190))
    body = np.sin(2 * np.pi * 210 * pitch * t) * np.exp(-t * 70) * (0.5 if not hard else 0.9)
    click = np.sin(2 * np.pi * 3100 * pitch * t) * np.exp(-t * 300) * 0.35
    thump = np.sin(2 * np.pi * 95 * pitch * t) * np.exp(-t * 55) * (0.0 if not hard else 0.7)
    return X.norm(strike + body + click + thump, gain)


def ratchet(length=0.3, gain=0.25, rate=34.0):
    """The carriage sliding back: a quick run of escapement ticks ending in a clunk."""
    out = np.zeros(int((length + 0.25) * SR), dtype=np.float32)
    k = 0.0
    while k < length:
        tk = X.tick(gain * (0.5 + 0.5 * k / length), 0.55 + 0.1 * np.random.rand())
        a = int(k * SR)
        out[a:a + len(tk)] += tk[:len(out) - a]
        k += 1.0 / rate
    cl = X.thud(gain * 1.4, 2.2, 0.2)
    a = int(length * SR)
    out[a:a + len(cl)] += cl[:len(out) - a]
    return out


def bell(gain=0.35, f=1980.0, length=1.6):
    """The end-of-line bell."""
    t = _t(length)
    s = np.zeros(len(t), dtype=np.float32)
    for m, a, dk in ((1.0, 1.0, 2.6), (2.76, 0.45, 4.5), (5.4, 0.22, 7.0), (0.5, 0.2, 3.0)):
        s += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * dk)
    s += X.hp(X.noise(length), 2) * np.exp(-t * 150) * 0.3
    return X.norm(s, gain)


def rip(length=0.38, gain=0.5, seed=0):
    """Paper tearing: crackly bursts of bright noise."""
    rr = np.random.default_rng(seed)
    n = int(length * SR)
    t = np.arange(n) / SR
    crack = np.zeros(n, dtype=np.float32)
    k = 0
    while k < n:
        w = int(rr.uniform(0.004, 0.018) * SR)
        crack[k:k + w] = rr.uniform(0.3, 1.0)
        k += w + int(rr.uniform(0.0, 0.01) * SR)
    crack = X.lp(crack, 40)
    env = np.minimum(1, t / 0.02) * np.minimum(1, (length - t) / 0.08).clip(0, 1)
    sig = X.hp(X.noise(length), 3) * crack * env + X.lp(X.noise(length), 6) * crack * env * 0.4
    return X.norm(sig, gain)


def rustle(length=0.3, gain=0.2):
    t = _t(length)
    s = X.lp(X.hp(X.noise(length), 5), 3) * (0.6 + 0.4 * np.sin(t * 60)) * np.sin(np.pi * t / length) ** 2
    return X.norm(s, gain)


def grind(length=0.6, gain=0.3):
    """Heavy stone tilting on its edge."""
    t = _t(length)
    s = X.lp(X.noise(length), 60) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)) + np.sin(2 * np.pi * 48 * t) * 0.3
    return X.faded(X.norm(s, 1), 0.15, 0.12, gain)


def shimmer(length=1.2, gain=0.2, base=1318.5, seed=2):
    """Rising sparkle for the gold ink."""
    rr = np.random.default_rng(seed)
    out = np.zeros(int((length + 0.8) * SR), dtype=np.float32)
    n = int(length * 22)
    for j in range(n):
        f = base * 2 ** (rr.integers(0, 12) / 6.0 * 0.5 + j / n * 0.6)
        tt = _t(0.6)
        s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9) * rr.uniform(0.3, 1.0)
        a = int(j / n * length * SR)
        out[a:a + len(s)] += s[:len(out) - a]
    return X.norm(out * X.fade_env(len(out), 0.2, 0.6), gain)


def flutter(length=2.6, gain=0.14):
    """A scrap of paper tumbling down: soft rhythmic air."""
    t = _t(length)
    s = X.lp(X.noise(length), 9) * (0.5 + 0.5 * np.sin(2 * np.pi * 4.2 * t) ** 2)
    return X.faded(X.norm(s, 1), 0.3, 0.8, gain)


def cut(sig, length, fade=0.03):
    """Truncate a sound at `length` seconds with a quick fade (the tape stops)."""
    n = int(length * SR)
    if n >= len(sig):
        return sig
    sig = sig[:n].copy()
    f = min(n, int(fade * SR))
    if f > 0:
        sig[n - f:] *= np.linspace(1, 0, f)
    return sig


def whirr(length=1.0, gain=0.3):
    """Tape rewinding: a warbling squeal and hiss that follow the rewind speed (smoothstep: slow, fast, slow)."""
    t = _t(length)
    u = t / length
    sp = 6 * u * (1 - u) / 1.5
    f = 420 + 2300 * sp
    ph = 2 * np.pi * np.cumsum(f) / SR
    garble = 0.55 + 0.45 * np.sin(2 * np.pi * (11 + 26 * sp) * t)
    tone = (np.sin(ph) * 0.5 + np.sin(ph * 2.02) * 0.22 + np.sin(ph * 3.1) * 0.1) * garble
    hiss = X.hp(X.noise(length), 2) * (0.25 + 0.75 * sp)
    s = (tone + hiss * 0.5) * np.clip(sp + 0.12, 0, 1)
    return X.faded(X.norm(s, 1), 0.03, 0.05, gain)


def extra(out, tim, SR_, rng):
    np.random.seed(5)
    m = X.Mixer(out)
    S, E, WIN = Z.S, Z.E, Z.WIN

    # ---- the hook: cold open on day 47 ("You stop."), everything cut off by the rewind
    CO, RW = Z.CO_END, Z.RW_END
    r_stop = Z.ROWS[6]
    for j, ch in enumerate(r_stop["txt"]):
        if ch != " ":
            m.add(key(rng.uniform(0.44, 0.52), rng.uniform(0.8, 0.92), hard=True), Z.co_time(Z.char_time(r_stop, j)))
    t0, t1 = Z.co_time(Z.TEAR_T["STOP"]), Z.co_time(Z.LAND_T["STOP"])
    m.add(rip(0.3, 0.62, seed=21), t0 - 0.04, pan=0.1)
    m.add(X.whoosh(t1 - t0 + 0.05, 0.22), t0 + 0.02, pan=-0.1)
    for sig, at in ((X.low_hit(0.75, 2.6), t1), (X.thud(0.7, 0.7, 0.8), t1), (X.thunder(0.45, 2.4), t1 + 0.02),
                    (X.clank(0.2, 0.45, 1.0), t1 + 0.01)):
        m.add(cut(sig, CO - at), at)
    for k in range(5):
        m.add(X.step(0.12, rng.uniform(1.5, 2.2)), t1 + 0.08 + k * rng.uniform(0.05, 0.09), pan=rng.uniform(-0.6, 0.6))
    # the rewind: button, whirr, the story un-typing at speed, the words flying back up into the page
    m.add(key(0.42, 0.55, hard=True), CO - 0.03)
    m.add(X.tick(0.3, 0.5), CO - 0.02)
    m.add(whirr(RW - CO, 0.42), CO)
    hi = Z.co_G(CO)
    for (tk, kind) in Z.key_events():
        if RW < tk < hi and kind != "feed":
            m.add(X.tick(0.06, rng.uniform(1.1, 1.6)), Z.rw_time(tk), pan=rng.uniform(-0.3, 0.3))
    for name in ("STOP", "TIRED"):
        a_, b_ = Z.rw_time(Z.LAND_T[name]), Z.rw_time(Z.TEAR_T[name])
        m.add(X.whoosh(max(0.08, b_ - a_ + 0.05), 0.12), a_)
        m.add(rip(0.22, 0.3 if name == "STOP" else 0.2, seed=30 + len(name))[::-1].copy(), b_ - 0.2)
    m.add(X.thud(0.32, 1.7, 0.3), RW)          # the tape stops
    m.add(X.tick(0.22, 0.7), RW + 0.01)

    # ---- every keystroke and line feed
    for (tk, kind) in Z.key_events():
        if kind == "key":
            m.add(key(rng.uniform(0.3, 0.38), rng.uniform(0.9, 1.12)), tk, pan=rng.uniform(-0.15, 0.15))
        elif kind == "hard":
            m.add(key(rng.uniform(0.42, 0.5), rng.uniform(0.8, 0.95), hard=True), tk, pan=rng.uniform(-0.2, 0.2))
        elif kind == "attic":
            near = 0.45 + 0.55 * min(1.0, max(0.0, (tk - (Z.C0 + 3.0)) / 2.6))
            m.add(key(rng.uniform(0.28, 0.34) * near, rng.uniform(0.85, 1.0)), tk, pan=0.1)
        elif kind == "feed":
            if tk < WIN[0][0] + 0.9:
                continue
            m.add(ratchet(0.22, 0.2), tk - 0.22, pan=-0.25)
    # the little bell after "YOU QUIT."
    r_quit = Z.ROWS[2]
    m.add(bell(0.28, 1980.0, 1.8), r_quit["t1"] + 0.12, pan=0.3)

    # ---- the run: footsteps, the day counter ticking, rushing air
    ph_prev = Z.run_phase(Z.T_RUN0)
    g = Z.T_RUN0
    day_prev = None
    while g < Z.T_DAY47:
        ph = Z.run_phase(g)
        if math.floor(ph / math.pi) != math.floor(ph_prev / math.pi):
            heavy = g > Z.LAND_T["TIRED"]
            m.add(X.step(0.42 if heavy else 0.3, 0.8 if heavy else 1.15), g, pan=-0.2)
        ph_prev = ph
        g += 1 / 240
    a, b = Z.T_RUN0 + 0.3, Z.T_DAY47
    m.bed(X.faded(X.lp(X.noise(b - a), 14), 0.6, 0.5, 0.05), a)
    g = Z.T_RUN0
    last = -1
    while g < Z.T_DAY47 + 0.05:
        n = int(Z.scroll(g) // 150) + 1
        if n != last and last != -1:
            m.add(X.tick(0.05, 1.6), g, pan=-0.3)
        last = n
        g += 1 / 240

    # ---- words tearing out, falling, landing
    for j, name in enumerate(("TIRED", "STOP", "NOT GOOD ENOUGH", "AHEAD OF YOU", "TOO LATE")):
        t0, t1 = Z.TEAR_T[name], Z.LAND_T[name]
        big = name == "STOP"
        m.add(rip(0.34 if not big else 0.3, 0.5 if not big else 0.62, seed=j), t0 - 0.04, pan=0.1)
        m.add(X.whoosh(t1 - t0 + 0.05, 0.2), t0 + 0.02, pan=-0.1)
        if name == "TIRED":     # lands on your back
            m.add(X.thud(0.55, 0.85, 0.6), t1)
            m.add(X.low_hit(0.3, 1.4), t1)
        elif big:               # slams down in front of you
            m.add(X.low_hit(0.7, 2.6), t1)
            m.add(X.thud(0.65, 0.7, 0.8), t1)
            m.add(X.thunder(0.4, 2.4), t1 + 0.02)
            m.add(X.clank(0.2, 0.45, 1.0), t1 + 0.01)
        else:                   # stones stacking into stairs
            m.add(X.thud(0.65, rng.uniform(0.85, 1.05), 0.6), t1)
            m.add(X.low_hit(0.4, 1.6), t1)
            for k in range(4):
                m.add(X.step(0.12, rng.uniform(1.4, 2.0)), t1 + 0.06 + k * rng.uniform(0.04, 0.08), pan=rng.uniform(-0.5, 0.5))

    # ---- the refusal: almost silence
    R0 = Z.R0
    m.add(X.faded(X.hum(Z.S(9) - R0 + 0.4, 1.0, 46), 1.0, 0.4, 0.09), R0 - 0.2)
    m.add(rustle(0.3, 0.16), Z.T_SHRUG)
    m.add(X.thud(0.55, 0.9, 0.6), Z.T_TIRED_OFF)
    m.add(X.step(0.2, 1.4), Z.T_HANDS)
    m.add(grind(Z.T_CRASH - Z.T_TILT + 0.05, 0.32), Z.T_TILT)
    m.add(X.low_hit(0.65, 2.4), Z.T_CRASH)
    m.add(X.thud(0.6, 0.75, 0.8), Z.T_CRASH)
    m.add(X.snap(0.4), Z.T_CRASH + 0.04)
    for k in range(6):
        m.add(X.step(0.1, rng.uniform(1.5, 2.2)), Z.T_CRASH + 0.12 + k * rng.uniform(0.05, 0.1), pan=rng.uniform(-0.6, 0.6))
    m.add(shimmer(0.9, 0.16), Z.T_WATCH)
    m.add(X.chime(0.12, 659.25, 2.2), Z.T_WATCH + 0.05)
    m.add(X.faded(X.lp(X.noise(0.9), 120), 0.1, 0.5, 0.25), Z.T_SHUDDER - 0.05)
    m.add(rustle(0.5, 0.25), Z.T_SHUDDER)

    # ---- the storm: the narrator types back, hard; a low rumble under it
    a, b = Z.S(9) - 0.1, Z.E(13) + 0.8
    m.bed(X.faded(X.wind(b - a, 1.0), 0.8, 0.8, 0.06), a)
    m.add(X.faded(X.hum(b - a, 1.0, 38), 1.0, 0.8, 0.07), a)
    m.add(X.thud(0.35, 1.3, 0.4), Z.S(9) + 0.06)          # the jolt on "WAIT."

    # ---- the climb
    C0 = Z.C0
    m.steps(C0 + 0.22, C0 + 0.55, 6.0, 0.28, 1.2)
    for (h0, h1) in ((0.55, 0.95), (1.0, 1.4), (1.45, 1.85), (1.9, 2.3)):
        m.add(X.whoosh(0.3, 0.06), C0 + h0)
        m.add(X.step(0.42, 1.0), C0 + h1)
        m.add(X.step(0.18, 1.8), C0 + h1 + 0.03)
    m.steps(C0 + 2.32, C0 + 2.5, 8.0, 0.25, 1.2)
    m.add(rustle(0.4, 0.3), Z.T_GRAB)
    npull = 7
    for k in range(npull):
        tt = Z.T_GRAB + 0.1 + (Z.T_HANG - Z.T_GRAB - 0.1) * (k + 0.35) / npull
        m.add(rustle(0.22, 0.13), tt, pan=0.2 if k % 2 else -0.2)
    m.add(rustle(0.3, 0.2), Z.T_HANG)
    m.add(X.step(0.35, 1.05), Z.T_DESK)
    # the typing stops; the room goes quiet; a low swell as the hood falls
    m.add(X.faded(X.hum(Z.E(16) - Z.T_TYPE_STOP + 1.0, 1.0, 41), 1.2, 1.0, 0.08), Z.T_TYPE_STOP)
    m.add(X.whoosh(0.7, 0.14), Z.T_HOOD - 0.1)
    m.add(rustle(0.6, 0.16), Z.T_HOOD + 0.1)
    m.add(X.swell(3.2, 0.2), Z.T_HOOD + 0.1)
    m.add(X.low_hit(0.4, 2.8), Z.T_HOOD + 0.35)
    # you touch the old hand
    m.add(X.heartbeat(0.45), Z.T_TOUCH)
    m.add(X.heartbeat(0.35), Z.T_TOUCH + 0.9)
    m.add(X.chime(0.1, 392.0, 2.6), Z.T_TOUCH + 0.05)
    # the hands lift away and rest on the desk
    m.add(X.whoosh(0.8, 0.1), Z.T_PALM + 0.1)
    m.add(X.thud(0.25, 1.1, 0.4), Z.T_PALM + 0.9, pan=-0.4)
    m.add(X.thud(0.25, 1.05, 0.4), Z.T_PALM + 0.93, pan=0.4)
    # your feet on the keys: each one clacks
    T = Z.T_PALM
    m.add(key(0.3, 0.9, hard=True), T + 0.85)
    m.add(key(0.3, 0.95, hard=True), T + 1.25)
    g = T + 1.25
    ph_prev = (g - T) * 10
    while g < T + 2.3:
        ph = (g - T) * 10
        if math.floor(ph / math.pi) != math.floor(ph_prev / math.pi):
            m.add(key(0.18, rng.uniform(0.95, 1.1)), g)
        ph_prev = ph
        g += 1 / 240

    # ---- the rewrite
    m.add(rip(0.5, 0.4, seed=9), Z.T_PEEL - 0.05)
    m.add(X.whoosh(0.6, 0.22), Z.T_TOSS - 0.1, pan=-0.3)
    m.add(shimmer(Z.T_DING - Z.T_WRITE - 0.2, 0.16), Z.T_WRITE)
    m.add(X.swell(Z.T_DING - Z.T_WRITE + 0.3, 0.14, bright=True), Z.T_WRITE)
    m.add(ratchet(0.28, 0.22), Z.T_DING - 0.3, pan=-0.3)
    m.add(bell(0.5, 2100.0, 2.6), Z.T_DING)
    m.add(X.low_hit(0.4, 2.6), Z.T_DING)
    m.add(X.chime(0.3, 523.25, 4.0), Z.T_DING + 0.05)
    m.add(X.swell(2.4, 0.18, bright=True), Z.T_DING + 0.1)
    m.add(shimmer(1.4, 0.14, 1760.0, seed=4), Z.T_DING + 0.2)

    # ---- epilogue: QUIT tumbles down into the dark; the question
    a, b = WIN[19]
    m.add(flutter(2.6, 0.12), a + 0.1)
    m.add(X.chime(0.22, 392.0, 4.5), a + 1.75)
    m.add(X.low_hit(0.3, 3.0), a + 1.7)
