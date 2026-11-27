"""Cute soundtrack (music bed + sound effects) for the ShikSheek ad.

Everything is synthesised procedurally (no samples, no licensing issues) and timed
from src/timeline.js so it lines up with the picture.

    python3 scripts/make_audio.py build/audio.wav [voice.wav]

If a voiceover file is given (or voice/voiceover.wav exists) it is mixed on top and
the music/SFX are ducked under it automatically.
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "src/timeline.js").read_text(encoding="utf-8")
TL = json.loads(src[src.index("{"): src.rindex("}") + 1])
DUR = TL["duration"]
N = int(SR * DUR)
rng = np.random.default_rng(21)
music = np.zeros((N, 2))
sfx = np.zeros((N, 2))


# ------------------------------------------------------------------ helpers
def tt(d):
    return np.arange(int(SR * d)) / SR


def noise(d):
    return rng.uniform(-1, 1, int(SR * d))


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, btype=kind, fs=SR, output="sos"), x)


def expdec(d, k):
    return np.exp(-tt(d) * k)


def norm(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


def env_ar(n, a=0.004, r=0.03):
    e = np.ones(n)
    na, nr = min(int(a * SR), n), min(int(r * SR), n)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def fm_sine(freq_curve):
    return np.sin(2 * np.pi * np.cumsum(freq_curve) / SR)


def glide(d, f0, f1, curve=1.0):
    x = (tt(d) / d) ** curve
    return fm_sine(f0 * (f1 / f0) ** x)


def place(buf, t0, sig, gain=1.0, pan=0.0):
    if sig.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        sig = np.stack([sig * l * 1.414, sig * r * 1.414], axis=1)
    i0 = int(t0 * SR)
    if i0 >= N or i0 < 0:
        return
    seg = sig[: N - i0]
    buf[i0: i0 + len(seg)] += seg * gain


def mix_into(x, t0, s, g=1.0):
    i = int(t0 * SR)
    m = min(len(s), len(x) - i)
    if m > 0:
        x[i: i + m] += s[:m] * g


# ------------------------------------------------------------------ cute SFX bank
def pop(p=1.0, d=0.09):
    """Bubbly 'blop'."""
    return norm(glide(d, 300 * p, 1200 * p, 0.6) * expdec(d, 45) * env_ar(int(SR * d), 0.001, 0.01))


def boing(f=180, d=0.55):
    """Spring 'boing' — pitch wobble on a rising tone."""
    t = tt(d)
    f_c = f * (1 + 0.9 * (1 - np.exp(-t * 9))) * (1 + 0.12 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4))
    x = fm_sine(f_c) + 0.3 * fm_sine(f_c * 2)
    return norm(x * np.exp(-t * 5) * env_ar(len(t), 0.003, 0.05))


def squeak(f=1400, d=0.16, up=True):
    t = tt(d)
    f_c = f * (1 + (0.6 if up else -0.4) * t / d) * (1 + 0.04 * np.sin(2 * np.pi * 40 * t))
    return norm(fm_sine(f_c) * np.sin(np.pi * t / d) ** 0.7)


def slide_whistle(d, f0, f1):
    t = tt(d)
    f_c = f0 * (f1 / f0) ** (t / d) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t))
    x = fm_sine(f_c) + 0.08 * filt(noise(d), "band", [1500, 5000])
    return norm(x * env_ar(len(t), 0.03, 0.06))


def bell(f, d=0.8, k=4.0):
    t = tt(d)
    parts = [(1, 1.0, 1.0), (2.0, 0.4, 1.6), (3.0, 0.18, 2.4), (4.2, 0.1, 3.5)]
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k * kk) for m, a, kk in parts)
    return norm(x * env_ar(len(t), 0.002, 0.05))


def glock(f, d=0.6):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + 0.25 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 14)
    return norm(x * env_ar(len(t), 0.001, 0.04))


def coin():
    x = np.zeros(int(SR * 0.42))
    sq = lambda f, d: np.sign(np.sin(2 * np.pi * f * tt(d))) * 0.4 + np.sin(2 * np.pi * f * tt(d)) * 0.6
    a = sq(1975.5, 0.06) * env_ar(int(SR * 0.06), 0.001, 0.005)
    b = sq(2637, 0.36) * expdec(0.36, 9)
    mix_into(x, 0, a)
    mix_into(x, 0.06, b)
    return norm(filt(x, "low", 6500))


def coin_drop():
    """Coin landing in the wallet: soft clink + tiny thud."""
    d = 0.3
    x = bell(3100, d, 12) * 0.6 + bell(4300, d, 16) * 0.3
    x[: int(SR * 0.05)] += filt(noise(0.05), "low", 500) * expdec(0.05, 60) * 0.6
    return norm(x)


def whoosh(d=0.35, f0=500, f1=4000):
    n = noise(d)
    out = np.zeros_like(n)
    steps = 24
    L = len(n) // steps
    for i in range(steps):  # crude moving band-pass
        fc = f0 * (f1 / f0) ** (i / (steps - 1))
        seg = filt(n[max(0, i * L - 400): (i + 1) * L], "band", [fc * 0.6, min(fc * 1.6, SR / 2.2)])
        out[i * L: (i + 1) * L] = seg[-L:]
    x = tt(d) / d
    return norm(out * np.sin(np.pi * x) ** 1.4)


def page_flip():
    d = 0.18
    x = filt(noise(d), "band", [1200, 6000]) * np.abs(filt(noise(d), "low", 60)) * np.sin(np.pi * tt(d) / d)
    return norm(x)


def tiny_thud():
    d = 0.18
    return norm(glide(d, 160, 70) * expdec(d, 20))


def wah_wah():
    """Cute 'sad' trombone-ish: three falling notes then a wobble."""
    out = np.zeros(int(SR * 1.3))
    notes = [(0.0, 392, 0.22), (0.25, 370, 0.22), (0.5, 349, 0.22), (0.75, 330, 0.5)]
    for t0, f, d in notes:
        t = tt(d)
        vib = 1 + (0.03 * np.sin(2 * np.pi * 7 * t) if d > 0.3 else 0)
        fc = f * vib * (1 - 0.04 * (t / d) if d > 0.3 else 1)
        x = sum(np.sin(2 * np.pi * np.cumsum(fc * k) / SR) / k ** 1.2 for k in range(1, 6))
        x = filt(x, "low", 1600) * env_ar(len(t), 0.02, 0.06)
        mix_into(out, t0, x)
    return norm(out)


def flutter(d=1.2):
    """Moth wings."""
    t = tt(d)
    am = np.clip(np.sin(2 * np.pi * 26 * t), 0, 1) ** 2
    return norm(filt(noise(d), "band", [300, 1600]) * am * np.sin(np.pi * t / d))


def sparkle(d=0.8, count=14, lo=2600, hi=6200):
    x = np.zeros((int(SR * d), 2))
    for _ in range(count):
        f = rng.uniform(lo, hi)
        s = np.sin(2 * np.pi * f * tt(0.12)) * expdec(0.12, 28)
        i0 = int(rng.uniform(0, d - 0.12) * SR)
        p = rng.uniform(-0.8, 0.8)
        g = rng.uniform(0.3, 1)
        x[i0: i0 + len(s), 0] += s * np.cos((p + 1) * np.pi / 4) * g
        x[i0: i0 + len(s), 1] += s * np.sin((p + 1) * np.pi / 4) * g
    return x / np.max(np.abs(x))


def chime_up(base=1046.5):
    out = np.zeros(int(SR * 1.2))
    for i, m in enumerate([1, 1.25, 1.5, 2]):
        mix_into(out, i * 0.07, glock(base * m, 0.8), 0.8)
    return norm(out)


def msg_in():
    out = np.zeros(int(SR * 0.6))
    mix_into(out, 0, bell(1318.5, 0.4, 9))
    mix_into(out, 0.08, bell(1760, 0.5, 7))
    return norm(out)


def msg_out():
    out = np.zeros(int(SR * 0.3))
    mix_into(out, 0, whoosh(0.16, 1500, 6000) * 0.5)
    mix_into(out, 0.1, pop(1.8))
    return norm(out)


def keytap():
    d = 0.03
    return norm(filt(noise(d), "band", [2000, 7000]) * expdec(d, 200) + np.sin(2 * np.pi * 1800 * tt(d)) * expdec(d, 250) * 0.4)


def tap():
    d = 0.06
    return norm(filt(noise(d), "high", 2000) * expdec(d, 140) + glide(d, 900, 400) * expdec(d, 60) * 0.7)


def ding_ding():
    out = np.zeros(int(SR * 1.0))
    for i in range(4):
        mix_into(out, i * 0.11, bell(1568 if i % 2 == 0 else 1760, 0.5, 6), 0.8 - i * 0.12)
    return norm(out)


def kiss():
    """Wink: short rising 'tsk-ting'."""
    out = np.zeros(int(SR * 0.6))
    mix_into(out, 0, squeak(1800, 0.08), 0.6)
    mix_into(out, 0.07, glock(2637, 0.5), 0.8)
    return norm(out)


def swirl(d=0.6):
    """Dizzy: wobbling descending tone."""
    t = tt(d)
    f_c = 900 * (0.5 ** (t / d)) * (1 + 0.15 * np.sin(2 * np.pi * 9 * t))
    return norm(fm_sine(f_c) * env_ar(len(t), 0.01, 0.1) * 0.8)


def suck_in(d=0.35):
    return norm(slide_whistle(d, 1600, 500) * 0.6 + whoosh(d, 5000, 600) * 0.5)


# ------------------------------------------------------------------ cue sheet
H, P, R, F, B, C = (TL[k] for k in ("hook", "pain", "reveal", "features", "benefit", "cta"))
fs = F["f"]
cues = []
add = lambda t, s, g=0.5, p=0.0: cues.append((t, s, g, p))

# hook — calendar drops, flips, wallet opens: moth!
add(H["cal"] - 0.1, slide_whistle(0.35, 1800, 700), 0.32)
add(H["cal"] + 0.28, boing(150), 0.55)
for f in H["flips"]:
    add(f - 0.1, page_flip(), 0.55, 0.2)
    add(f, pop(1.3), 0.25)
add(H["flips"][2] + 0.12, boing(260, 0.4), 0.4, 0.4)
add(H["line1"], pop(1.0), 0.35)
add(H["calOut"], whoosh(0.3, 800, 5000), 0.35)
add(H["wallet"], boing(200), 0.55)
add(H["open"], squeak(900, 0.14), 0.4)
add(H["moth"], flutter(1.3), 0.22, 0.2)
add(H["line2"], pop(0.9), 0.5)
add(H["line2"] + 0.1, wah_wah(), 0.32)
add(H["line2"] + 0.05, pop(1.4), 0.3, -0.5)
add(H["line2"] + 0.2, pop(1.6), 0.3, 0.5)
add(H["out"] - 0.05, whoosh(0.3, 3000, 600), 0.3)

# pain — coins fly away one by one, wallet gets dizzy
add(P["title"], pop(1.0), 0.4)
for i, c in enumerate(P["coins"]):
    pan = -0.5 if i % 2 == 0 else 0.5
    add(c, slide_whistle(0.32, 700 + i * 90, 1700 + i * 140), 0.22, pan)
    add(c + 0.05, coin(), 0.28, pan)
    add(c + 0.3, pop(1.1 + i * 0.12), 0.45, pan)
add(P["dizzy"], swirl(0.7), 0.2)
add(P["line"], tiny_thud(), 0.5)
for i in range(3):
    add(P["dizzy"] + i * 0.12, pop(1.6 + i * 0.2), 0.25, (i - 1) * 0.6)
add(P["suck"], suck_in(0.35), 0.5)

# reveal — bright pop + chime + confetti
add(R["wipe"], whoosh(0.45, 400, 6000), 0.4)
add(R["wipe"] + 0.05, chime_up(1046.5), 0.5)
for i, t0 in enumerate(R["letters"][:4]):
    add(t0, boing(220 + i * 40, 0.4), 0.38, (i - 1.5) * 0.4)
add(R["letters"][0], sparkle(1.2, 26), 0.35)
add(R["latin"], pop(1.5), 0.35)
add(R["tag"], whoosh(0.25, 1000, 5000), 0.25)
add(R["tag"] + 0.05, pop(1.2), 0.35)
add(R["mascot"], boing(170), 0.5)
add(R["wink"], kiss(), 0.5, 0.2)

# features
add(F["in"], whoosh(0.45, 300, 4000), 0.45)
add(F["phone"] + 0.2, tiny_thud(), 0.4)
for i in (1, 2):
    add(fs[i] - 0.22, whoosh(0.35, 700, 5000), 0.32)
for i in range(3):
    add(fs[i] + 0.02, pop(1.0 + i * 0.15), 0.35)
a = F["f1"]
n_keys = 10
for k in range(n_keys):
    add(fs[0] + a["type"][0] + k * (a["type"][1] - a["type"][0]) / n_keys, keytap(), 0.3, 0.2)
add(fs[0] + a["send"] - 0.04, tap(), 0.4, 0.2)
add(fs[0] + a["send"], msg_out(), 0.45, 0.2)
add(fs[0] + a["reply"], msg_in(), 0.45, -0.2)
add(fs[0] + a["reply"] + 0.35, coin(), 0.22)
b = F["f2"]
add(fs[1] + 0.05, msg_out(), 0.45, 0.2)
add(fs[1] + b["card"], msg_in(), 0.45, -0.2)
add(fs[1] + b["donut"], slide_whistle(0.7, 500, 1500), 0.18)
for k in range(14):
    add(fs[1] + b["donut"] + k * 0.06, keytap(), 0.08)
for i, t0 in enumerate(b["legend"]):
    add(fs[1] + t0, pop(1.2 + i * 0.15), 0.3, 0.3)
c = F["f3"]
add(fs[2] + c["card"], msg_in(), 0.45, -0.2)
add(fs[2] + c["bar"], slide_whistle(0.65, 600, 1300), 0.15)
add(fs[2] + c["bell"], ding_ding(), 0.4)
add(fs[2] + 2.35, msg_out(), 0.45, 0.2)

# benefit — coins rain back into the wallet
add(B["in"], whoosh(0.45, 400, 6000), 0.4)
add(B["wallet"], boing(190), 0.45)
add(B["line1"], pop(1.0), 0.4)
add(B["line2"], chime_up(1318.5), 0.45)
for i in range(12):
    t0 = B["rain"][0] + i * 0.11 + 0.45
    add(t0, coin_drop(), 0.22, rng.uniform(-0.4, 0.4))
add(B["rain"][1] + 0.3, coin(), 0.35)
add(B["spark"], sparkle(1.0, 20), 0.35)

# CTA
add(C["in"], whoosh(0.45, 6000, 400), 0.35)
add(C["head"], boing(220), 0.45)
add(C["sub"], pop(1.1), 0.3)
add(C["qr"], boing(170, 0.5), 0.4)
add(C["qr"] + 0.05, sparkle(0.7, 12), 0.3)
add(C["button"], pop(0.9), 0.5)
add(C["button"] + 0.05, boing(260, 0.45), 0.35)
add(C["hand"], whoosh(0.3, 600, 3000), 0.2, 0.4)
add(C["tap"], tap(), 0.6, 0.2)
add(C["tap"] + 0.02, pop(1.5), 0.4, 0.2)
add(C["added"], chime_up(1568), 0.4)
add(C["hint"], pop(1.2), 0.35)
add(C["end"], kiss(), 0.4)
add(C["end"] + 0.1, sparkle(0.9, 14), 0.25)

for t0, s, g, p in cues:
    place(sfx, t0, s, g, p)

# ------------------------------------------------------------------ music
BPM = 116
BEAT = 60 / BPM
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(n, o):
    return 440 * 2 ** ((NOTE[n[0]] + (1 if n.endswith("#") else -1 if n.endswith("b") and len(n) > 1 else 0) + 12 * (o + 1) - 69) / 12)


def uke(f, d=0.5):
    """Plucked ukulele-ish string (Karplus-Strong)."""
    n = int(SR * d)
    p = max(2, int(SR / f))
    buf = filt(rng.uniform(-1, 1, p), "low", 4000, 1)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return norm(filt(out, "high", 120) * env_ar(n, 0.001, 0.04))


def strum(freqs, t0, gain, down=True):
    fl = freqs if down else freqs[::-1]
    for i, f in enumerate(fl):
        place(music, t0 + i * 0.012, uke(f, BEAT * 1.6), gain, (i - 1.5) * 0.15)


def kick():
    d = 0.25
    return norm(glide(d, 140, 50) * expdec(d, 14))


def clap():
    d = 0.2
    x = np.zeros(int(SR * d))
    n = filt(noise(d), "band", [1000, 5000])
    for o in (0, 0.011, 0.022):
        i = int(o * SR)
        m = len(x) - i
        x[i:] += n[:m] * np.exp(-np.arange(m) / SR * (60 if o < 0.02 else 20))
    return norm(x)


def shaker():
    d = 0.06
    return norm(filt(noise(d), "high", 6000) * np.sin(np.pi * tt(d) / d))


def bass(f, d):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return norm(x * np.exp(-t * 3) * env_ar(len(t), 0.005, 0.03))


# Part A (hook + pain): sneaky pizzicato in A minor, light and playful
a_end = R["wipe"] - 0.05
pizz_line = [("A", 3), ("C", 4), ("E", 4), ("C", 4), ("D", 4), ("F", 4), ("E", 4), ("C", 4),
             ("A", 3), ("C", 4), ("E", 4), ("A", 4), ("G#", 4), ("E", 4), ("B", 3), ("E", 4)]
k = 0
t0 = 0.0
while t0 < a_end - 0.05:
    n, o = pizz_line[k % len(pizz_line)]
    place(music, t0, uke(hz(n, o), 0.35), 0.12, -0.3 if k % 2 else 0.3)
    if k % 2 == 0:
        bn = [("A", 2), ("D", 2), ("A", 2), ("E", 2)][(k // 8) % 4]
        place(music, t0, bass(hz(*bn), BEAT * 0.9), 0.18)
    if t0 >= P["in"] and k % 4 == 2:
        place(music, t0, clap(), 0.06, 0.1)
    if k % 2 == 1:
        place(music, t0, shaker(), 0.05, 0.5)
    t0 += BEAT / 2
    k += 1

# Part B (reveal -> end): happy ukulele + glockenspiel groove in C (I–V–vi–IV)
prog = [("C", [("C", 4), ("E", 4), ("G", 4), ("C", 5)]), ("G", [("G", 3), ("B", 3), ("D", 4), ("G", 4)]),
        ("A", [("A", 3), ("C", 4), ("E", 4), ("A", 4)]), ("F", [("F", 3), ("A", 3), ("C", 4), ("F", 4)])]
melody = [  # (beat offset in bar, note, octave) — simple cheerful hook
    [(0, "E", 5), (1, "G", 5), (2, "C", 6), (3, "G", 5)],
    [(0, "D", 5), (1.5, "B", 4), (2, "D", 5), (3, "G", 5)],
    [(0, "C", 5), (1, "E", 5), (2, "A", 5), (3.5, "G", 5)],
    [(0, "F", 5), (1, "E", 5), (2, "D", 5), (3, "C", 5)],
]
start = R["wipe"]
end = C["end"] + 0.2
bar = 4 * BEAT
nb = int(np.ceil((end - start) / bar))
for bi in range(nb):
    tb = start + bi * bar
    root, chord = prog[bi % 4]
    freqs = [hz(n, o) for n, o in chord]
    feat_soft = F["in"] <= tb < F["out"]  # leave space for chat sounds
    for beat in range(4):
        tbe = tb + beat * BEAT
        if tbe >= end:
            break
        # island strum: D - DU - UDU
        strum(freqs, tbe, 0.05, True)
        if beat in (1, 3):
            strum(freqs, tbe + BEAT / 2, 0.035, False)
        place(music, tbe, kick(), 0.22 if beat in (0, 2) else 0.0)
        if beat in (1, 3):
            place(music, tbe, clap(), 0.11, 0.1)
        place(music, tbe + BEAT / 2, shaker(), 0.05, 0.4)
        place(music, tbe, shaker(), 0.03, -0.4)
        place(music, tbe, bass(hz(root, 2), BEAT * 0.9), 0.2)
    for off, n, o in melody[bi % 4]:
        tm = tb + off * BEAT
        if tm < end:
            place(music, tm, glock(hz(n, o), 0.7), 0.05 if feat_soft else 0.085, 0.2)

# ending: sparkly resolving chord
for i, f in enumerate([hz("C", 4), hz("E", 4), hz("G", 4), hz("C", 5), hz("E", 5), hz("G", 5), hz("C", 6)]):
    place(music, end + i * 0.05, uke(f, 1.4), 0.08, (i - 3) * 0.15)
    place(music, end + i * 0.05, glock(f * 2, 1.0), 0.03)

# light ducking of music under hero moments
duck = np.ones(N)
for t0 in [H["line2"], R["wipe"], B["line2"], C["tap"]]:
    i0 = int(t0 * SR)
    s = 1 - 0.4 * np.exp(-tt(0.6) * 6)
    duck[i0: i0 + len(s)] = np.minimum(duck[i0: i0 + len(s)], s[: N - i0])

# optional voiceover (human recording) — duck the bed while someone talks
voice = np.zeros(N)
vpath = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "voice/voiceover.wav"
if vpath.exists():
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(vpath), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, dtype="<i2") / 32768
    voice[: min(N, len(v))] = v[:N]
    voice = voice / (np.max(np.abs(voice)) + 1e-9) * 0.9
    e = filt(np.abs(voice), "low", 6)
    talk = np.clip(e / (np.max(e) * 0.25), 0, 1)
    hold = int(0.25 * SR)
    talk = np.clip(np.convolve(talk, np.ones(hold) / hold, mode="same") * 2, 0, 1)
    duck = duck * (1 - 0.6 * talk)
    sfx_gain = (1 - 0.35 * talk)[:, None]
    print(f"mixed voiceover from {vpath}")
else:
    sfx_gain = 1.0

mix = music * duck[:, None] * 1.0 + sfx * 0.8 * sfx_gain + voice[:, None]
fade = int(0.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix = mix / np.percentile(np.abs(mix), 99.95)
mix = np.tanh(mix * 0.85)
mix = mix / np.max(np.abs(mix)) * 0.7

out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/audio.wav")
out.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(out), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print(f"wrote {out} ({DUR}s, {len(cues)} sfx cues)")
