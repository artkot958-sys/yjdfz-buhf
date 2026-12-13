"""Third tune: bubbly underwater dance track (116 BPM, key of G, steel-drum-ish lead)."""
import numpy as np
import wave

SR = 48000
BPM = 122.0
BEAT = 60.0 / BPM
BAR = BEAT * 4
BARS = 36
DUR = BAR * BARS
rng = np.random.default_rng(23)


def hz(name):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
             "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    p, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((12 * (o + 1) + names[p] - 69) / 12)


def osc(freq, dur, kind, amp=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    if kind == "steel":
        w = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph) + 0.12 * np.sin(4.5 * ph)
        return (w * np.exp(-t * 5.5) * amp).astype(np.float32)
    if kind == "bell":
        w = np.sin(ph) + 0.3 * np.sin(2.7 * ph)
        return (w * np.exp(-t * 3.5) * amp).astype(np.float32)
    if kind == "bass":
        w = np.tanh(1.6 * np.sin(ph) + 0.3 * np.sin(2 * ph))
        return (w * np.exp(-t * 4.0) * amp).astype(np.float32)
    if kind == "pad":
        return ((np.sin(ph) * 0.7 + np.sin(2 * ph) * 0.2) * amp).astype(np.float32)
    raise ValueError(kind)


def add(buf, sig, at, g=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * g


def kick(amp=0.85):
    n = int(0.26 * SR)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 24) + 46
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 14) * amp).astype(np.float32)


def splash(amp=0.16):
    """Short watery shaker / bubble noise."""
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n).astype(np.float32)
    x = x - np.convolve(x, np.ones(24) / 24, "same")
    return x * np.exp(-t * 34) * amp


def bubble(amp=0.09):
    n = int(0.14 * SR)
    t = np.arange(n) / SR
    f = 620 + 520 * t / 0.14
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 22) * amp).astype(np.float32)


full = np.zeros(int(DUR * SR) + SR, dtype=np.float32)

PROG = [
    ("A", ["A3", "C4", "E4"]),
    ("F", ["F3", "A3", "C4"]),
    ("C", ["C4", "E4", "G4"]),
    ("G", ["G3", "B3", "D4"]),
]

for bar in range(BARS):
    t0 = bar * BAR
    name, ch = PROG[bar % 4]
    add(full, osc(hz(ch[0]) / 2, BEAT * 1.7, "bass", 0.32), t0)
    add(full, osc(hz(ch[2]) / 2, BEAT * 0.8, "bass", 0.22), t0 + 1.5 * BEAT)
    add(full, osc(hz(ch[0]) / 2, BEAT * 1.0, "bass", 0.26), t0 + 2 * BEAT)
    add(full, osc(hz(ch[0]), BEAT * 0.55, "bass", 0.16), t0 + 3 * BEAT)
    for p in ch:
        for off in (0.0, 1.5, 2.0, 3.5):
            add(full, osc(hz(p) * 2, BEAT * 0.5, "steel", 0.05), t0 + off * BEAT)
    add(full, kick(), t0)
    add(full, kick(0.5), t0 + 2.5 * BEAT)
    for k in range(8):
        add(full, splash(0.11 if k % 2 else 0.16), t0 + k * BEAT * 0.5)
    for off in (1 * BEAT, 3 * BEAT):
        add(full, bubble(0.12), t0 + off)
    add(full, bubble(0.10), t0 + 3.75 * BEAT)

MEL = [
    "E5 A5 C6 B5 A5 E5 F5 A5",
    "F5 A5 C6 E6 C6 A5 F5 E5",
    "C5 E5 G5 C6 G5 E5 D5 C5",
    "D5 G5 B5 D6 B5 G5 A5 G5",
]
for bar in range(BARS):
    if bar < 2:
        continue
    pat = MEL[bar % 4].split()
    t0 = bar * BAR
    step = BAR / len(pat)
    for i, nn in enumerate(pat):
        add(full, osc(hz(nn), step * 1.2, "steel", 0.125), t0 + i * step)
        if i % 2 == 0:
            add(full, osc(hz(nn) * 2, step * 0.7, "bell", 0.04), t0 + i * step)

for bar in range(0, BARS, 2):
    _, ch = PROG[bar % 4]
    t0 = bar * BAR
    for k in range(8):
        nn = ch[k % 3]
        add(full, osc(hz(nn) * 8, 0.18, "bell", 0.03), t0 + k * BEAT * 0.5)

for bar in range(BARS):
    _, ch = PROG[bar % 4]
    t0 = bar * BAR
    for p in ch:
        n = int(BAR * SR)
        t = np.arange(n) / SR
        e = np.minimum(1, t / 0.25) * np.minimum(1, (BAR - t) / 0.4)
        add(full, (osc(hz(p) * 2, BAR, "pad", 0.02) * e).astype(np.float32), t0)

full = full[: int(DUR * SR)]
fi = int(0.05 * SR)
full[:fi] *= np.linspace(0, 1, fi)
fo = int(2.5 * SR)
full[-fo:] *= np.linspace(1, 0, fo)
full = np.tanh(full * 1.05) * 0.85
full = full / np.max(np.abs(full)) * 0.9
stereo = np.clip(np.stack([full, np.roll(full, int(0.012 * SR))], axis=1), -1, 1)
with wave.open("build/music_space.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((stereo * 32767).astype(np.int16).tobytes())
print("music_space.wav", round(DUR, 2), "s")
