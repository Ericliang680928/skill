"""Synthesised 120 bpm bed whose hits line up with the cuts in scene.js."""
import sys, wave
import numpy as np
SR, DUR = 44100, 9.0
n = int(SR * DUR); L = np.zeros(n); R = np.zeros(n); rng = np.random.default_rng(7)
def add(t, s, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= n: return
    s = s[: n - i]; L[i:i + len(s)] += s * g * (1 - max(pan, 0)); R[i:i + len(s)] += s * g * (1 + min(pan, 0))
T = lambda d: np.arange(int(d * SR)) / SR
def lowpass(x, k): # moving average, applied twice
    w = np.ones(k) / k; return np.convolve(np.convolve(x, w, 'same'), w, 'same')
def kick(d=.38): t = T(d); return np.sin(2 * np.pi * (46 * t + 5.2 * (1 - np.exp(-t * 26)))) * np.exp(-t * 9)
def hat(d=.05): x = rng.standard_normal(int(d * SR)); return (x - lowpass(x, 5)) * np.exp(-T(d) * 90)
def clap(d=.2): x = rng.standard_normal(int(d * SR)); return (lowpass(x, 3) - lowpass(x, 24)) * np.exp(-T(d) * 24)
def boom(d=1.5): t = T(d); return np.sin(2 * np.pi * (38 * t + 6 * (1 - np.exp(-t * 14)))) * np.exp(-t * 3)
def whoosh(d):
    m = T(d) / d; x = rng.standard_normal(len(m))
    return (lowpass(x, 40) * (1 - m) * 3 + (x - lowpass(x, 8)) * m * .5) * m ** 2.2 * np.minimum(1, (1 - m) * 60)
def pluck(f, d=.7): t = T(d); return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (5 + 3 * k)) / k for k in (1, 2, 3)) * np.minimum(1, t * 300)
def pad(notes, d):
    t = T(d); e = np.minimum(1, t / .25) * np.minimum(1, (d - t) / .25)
    return sum(np.sin(2 * np.pi * f * (1 + dt) * t) + .3 * np.sin(4 * np.pi * f * (1 + dt) * t) for f in notes for dt in (-.0025, .0025)) * e / len(notes)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = [[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 67]]
for i in range(5):
    c = CH[i % 4]; d = 2.2 if i < 4 else 1.0
    add(i * 2, pad([hz(m) for m in c], d), .1)
    if i: add(i * 2, np.sin(2 * np.pi * hz(c[0] - 24) * T(d)) * np.exp(-T(d) * .9), .2)
for b in np.arange(1.5, 5.0, .5): add(b, kick(), .75)
for k, b in enumerate(np.arange(1.5, 6.0, .125)): add(b, hat(), .1 if k % 2 else .17, .3 if k % 2 else -.3)
for b in (2.0, 3.0, 4.0, 5.0): add(b, clap(), .5)
for k, b in enumerate(np.arange(1.5, 8.5, .25)): add(b, pluck(hz(CH[int(b // 2) % 4][[0, 2, 1, 3][k % 4]] + 12)), .11, .5 if k % 2 else -.5)
add(.15, whoosh(.85), .55); add(1.0, boom(), .8); add(1.0, clap(), .5)
for k in range(24): add(5.42 + k / 24 * .6, hat(.03), .3, rng.uniform(-.7, .7)) # clips snapping into the timeline
add(4.9, whoosh(1.1), .3); add(6.2, whoosh(1.2), .6); add(7.4, boom(), .75); add(7.4, clap(), .35)
x = np.tanh(np.stack([L, R], 1) * 1.1); x *= .89 / abs(x).max(); f = int(.25 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None]
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
