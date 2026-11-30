"""BOOM-CLANG of the gate, torch crackle, Motivation's sprint and a bright shimmer that dies, a slam and sizzle as
each used door is burned shut, Ego's long door creak into dead silence, Obsession's rattling handle, the lamp's
tick-tick-tick, the collapse (rumble, falling stones), then sudden silence and a dawn swell for the payoff."""
import story_sfx as X
from story import windows

WHOOSH_LEVEL = 0.3
SFX_VOLUME = 0.34


def creak(sec, gain=0.15):
    n = int(sec * 44100)
    tt = X.np.linspace(0, sec, n)
    sig = X.np.sin(2 * X.np.pi * (180 + 90 * X.np.sin(tt * 3)) * tt) * (0.6 + 0.4 * X.np.sin(tt * 37))
    return X.faded(sig.astype(X.np.float32) * 0.6 + X.lp(X.noise(sec), 8) * 0.4, 0.1, 0.3, gain)


def extra(out, tim, SR, rng):
    w = windows(tim, len(tim["segments"]))
    m = X.Mixer(out)
    m.bed(X.fire(w[6][1] - w[0][0], 0.05), w[0][0])
    a, b = w[0]
    m.add(X.low_hit(1.0, 3.0), a + 0.45)
    m.add(X.clank(0.8, 0.6, 1.6), a + 0.48)
    m.add(X.whoosh(0.7, 0.3), a + (b - a) * 0.3)
    a, b = w[1]
    tt = a + (b - a) * 0.05
    while tt < a + (b - a) * 0.45:
        m.add(X.step(0.4, 1.3), tt, pan=-0.3)
        tt += 0.17
    m.add(X.chime(0.25, 880.0, 1.4), a + (b - a) * 0.15)
    m.add(X.power_down(1.2, 0.3), a + (b - a) * 0.38)
    m.add(X.thud(0.7, 0.9), a + (b - a) * 0.6)
    m.add(X.spark(0.3), a + (b - a) * 0.62)
    a, b = w[2]
    for j in range(5):
        m.add(X.step(0.3, 1.0), a + (b - a) * (0.05 + j * 0.06))
    m.add(creak((b - a) * 0.25, 0.18), a + (b - a) * 0.38)
    m.add(X.thud(0.7, 0.8), a + (b - a) * 0.8)
    m.add(X.spark(0.3), a + (b - a) * 0.82)
    a, b = w[3]
    tt = a + (b - a) * 0.45
    while tt < a + (b - a) * 0.95:
        m.add(X.clank(0.22, 1.8 + rng.uniform(-0.2, 0.2), 0.25), tt, pan=0.2)
        tt += 0.14
    a, b = w[4]
    for j in range(3):
        for k in range(3):
            m.add(X.tick(0.3, 2.0), a + (b - a) * 0.45 + j * 1.8 + k * 0.3)
    a, b = w[5]
    m.add(X.thunder(0.9, 3.0), a)
    m.add(X.faded(X.hum(b - a + (w[6][1] - w[6][0]) * 0.9, 1.0, 40), 0.5, 0.05, 0.22), a)
    for j in range(16):
        m.add(X.thud(0.3, rng.uniform(0.7, 1.3), 0.4), a + rng.uniform(0, (b - a) + (w[6][1] - w[6][0]) * 0.85), pan=rng.uniform(-0.8, 0.8))
    m.add(creak(1.2, 0.15), a + (b - a) * 0.6)
    a, b = w[6]
    for k in range(3):
        m.add(X.step(0.35, 1.2), a + (b - a) * (0.25 + k * 0.18))
    m.add(X.low_hit(0.6, 1.5), a + (b - a) * 0.88)
    a, b = w[7]
    m.add(X.swell(b - a, 0.3, bright=True), a + 0.3)
    m.add(X.chime(0.3, 523.25, 3.5), a + (b - a) * 0.12)
    m.add(X.chime(0.35, 392.0, 4.5), w[8][0] + 0.2)
