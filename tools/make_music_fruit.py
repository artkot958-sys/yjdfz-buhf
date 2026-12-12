"""Second tune: bouncy ukulele/marimba-style fruit song (108 BPM, key of F)."""
import numpy as np
import wave

SR = 48000
BPM = 108.0
BEAT = 60.0 / BPM
BAR = BEAT * 4
BARS = 34
DUR = BAR * BARS
rng = np.random.default_rng(11)


def env(n, a=0.006, d=0.1, sus=0.55, r=0.2, hold=0.0):
    n = max(4, n)
    t = np.arange(n) / SR
    e = np.full(n, sus, dtype=np.float32)
    ai = min(n, int(a * SR))
    di = min(n - ai, int(d * SR))
    ri = min(n // 2, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai)
    if di:
        e[ai:ai + di] = np.linspace(1, sus, di)
    if ri:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def hz(name):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
             "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    p, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((12 * (o + 1) + names[p] - 69) / 12)


def osc(freq, dur, kind, amp):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    if kind == "marimba":       # FM-ish mallet tone
        w = np.sin(ph) * 0.75 + np.sin(2 * ph) * 0.18 + np.sin(3.01 * ph) * 0.07
        e = np.exp(-t * 9)
        return w * e * amp
    if kind == "glock":
        w = np.sin(ph) + 0.4 * np.sin(2.76 * ph) + 0.2 * np.sin(5.4 * ph)
        e = np.exp(-t * 6)
        return w * e * amp
    if kind == "uke":           # plucked string
        w = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph) + 0.1 * np.sin(4 * ph)
        e = np.exp(-t * 7)
        return w * e * amp
    if kind == "bass":
        w = 2 / np.pi * np.arcsin(np.sin(ph))
        e = np.exp(-t * 4.5)
        return w * e * amp
    if kind == "pad":
        w = np.sin(ph) * 0.7 + np.sin(2 * ph) * 0.2
        return w * amp
    raise ValueError(kind)


def add(buf, sig, at, g=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * g


def kick(amp=0.85):
    n = int(0.24 * SR)
    t = np.arange(n) / SR
    f = 105 * np.exp(-t * 26) + 48
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 15) * amp


def shaker(amp=0.13):
    n = int(0.07 * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    x = x - np.convolve(x, np.ones(10) / 10, "same")
    return x * np.exp(-t * 60) * amp


def clap(amp=0.18):
    n = int(0.15 * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    x = x - np.convolve(x, np.ones(20) / 20, "same")
    return x * np.exp(-t * 26) * amp


def woodblock(amp=0.2):
    n = int(0.1 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 900 * t) + 0.5 * np.sin(2 * np.pi * 1500 * t)) * np.exp(-t * 45) * amp


full = np.zeros(int(DUR * SR) + SR, dtype=np.float32)

PROG = [
    ("F", ["F3", "A3", "C4"]),
    ("C", ["C4", "E4", "G4"]),
    ("D", ["D3", "F3", "A3"]),
    ("A#", ["A#3", "D4", "F4"]),
]

for bar in range(BARS):
    t0 = bar * BAR
    name, ch = PROG[bar % 4]
    # bass: root, fifth, root, octave
    add(full, osc(hz(ch[0]) / 2, BEAT * 1.6, "bass", 0.30), t0)
    add(full, osc(hz(ch[2]) / 2, BEAT * 0.7, "bass", 0.22), t0 + 1.5 * BEAT)
    add(full, osc(hz(ch[0]) / 2, BEAT * 0.9, "bass", 0.26), t0 + 2 * BEAT)
    add(full, osc(hz(ch[0]), BEAT * 0.6, "bass", 0.16), t0 + 3 * BEAT)
    # ukulele strum pattern: down on 1, up on &2, down on &3
    for k, off in [(0, 0.0), (1, 1.5), (2, 2.0), (3, 3.5)]:
        for p in ch:
            add(full, osc(hz(p) * 2, BEAT * 0.55, "uke", 0.055), t0 + off * BEAT)
    # drums
    add(full, kick(), t0)
    add(full, kick(0.55), t0 + 2.5 * BEAT)
    add(full, clap(), t0 + 1 * BEAT)
    add(full, clap(), t0 + 3 * BEAT)
    for k in range(8):
        add(full, shaker(0.10 if k % 2 else 0.15), t0 + k * BEAT * 0.5)
    # woodblock accents
    add(full, woodblock(0.12), t0 + 3.5 * BEAT)

# marimba + glockenspiel melody (different shape than the farm tune)
MEL = [
    "C5 F5 A5 G5 F5 C5 D5 F5",
    "E5 G5 C6 B5 G5 E5 D5 C5",
    "D5 F5 A5 C6 A5 F5 D5 E5",
    "F5 A5 C6 A5 G5 F5 D5 C5",
]
for bar in range(BARS):
    if bar < 2:
        continue
    pat = MEL[bar % 4].split()
    t0 = bar * BAR
    step = BAR / len(pat)
    for i, nn in enumerate(pat):
        add(full, osc(hz(nn), step * 1.1, "marimba", 0.13), t0 + i * step)
        if i % 2 == 0:
            add(full, osc(hz(nn) * 2, step * 0.8, "glock", 0.045), t0 + i * step)

# airy pad
for bar in range(BARS):
    _, ch = PROG[bar % 4]
    t0 = bar * BAR
    for p in ch:
        n = int(BAR * SR)
        sig = osc(hz(p) * 2, BAR, "pad", 0.022) * env(n, 0.2, 0.4, 0.5, 0.4)
        add(full, sig, t0)

full = full[: int(DUR * SR)]
fi = int(0.05 * SR)
full[:fi] *= np.linspace(0, 1, fi)
fo = int(2.2 * SR)
full[-fo:] *= np.linspace(1, 0, fo)
full = np.tanh(full * 1.1) * 0.85
full = full / np.max(np.abs(full)) * 0.9
stereo = np.clip(np.stack([full, np.roll(full, int(0.013 * SR))], axis=1), -1, 1)
with wave.open("build/music_fruit.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((stereo * 32767).astype(np.int16).tobytes())
print("music_fruit.wav", round(DUR, 2), "s")
