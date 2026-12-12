"""Synthesize a cheerful, royalty-free farm-party tune (numpy only -> 48 kHz stereo WAV)."""
import numpy as np
import wave

SR = 48000
BPM = 120.0
BEAT = 60.0 / BPM          # 0.5 s
BAR = BEAT * 4             # 2.0 s
BARS = 44
DUR = BAR * BARS

rng = np.random.default_rng(7)


def env(n, a=0.01, d=0.12, s=0.6, r=0.15, sus=0.7):
    """Simple ADSR envelope of length n samples."""
    t = np.arange(n) / SR
    e = np.ones(n) * sus
    ai = min(n, int(a * SR))
    di = min(n - ai, int(d * SR))
    ri = min(n // 2, int(r * SR))
    e[:ai] = np.linspace(0, 1, max(1, ai))
    e[ai:ai + di] = np.linspace(1, sus, max(1, di))
    e[-ri:] *= np.linspace(1, 0, max(1, ri))
    return e


def note_hz(name):
    """'C5' -> frequency."""
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
             "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    pitch, octave = name[:-1], int(name[-1])
    midi = 12 * (octave + 1) + names[pitch]
    return 440.0 * 2 ** ((midi - 69) / 12)


def tone(freq, dur, kind="square", amp=0.3, detune=0.0, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + detune)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 5.5 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    if kind == "square":
        w = np.sign(np.sin(ph)) * 0.6 + np.sin(ph) * 0.4
    elif kind == "tri":
        w = 2 / np.pi * np.arcsin(np.sin(ph))
    elif kind == "sine":
        w = np.sin(ph)
    else:  # saw
        w = 2 * (ph / (2 * np.pi) % 1.0) - 1
    return w * amp


def add(buf, sig, at, gain=1.0):
    i = int(at * SR)
    j = min(len(buf), i + len(sig))
    if i >= len(buf):
        return
    buf[i:j] += sig[: j - i] * gain


def kick(dur=0.22, amp=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 120 * np.exp(-t * 28) + 46
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 16) * amp


def snare(dur=0.18, amp=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    # crude band-pass
    b = np.convolve(noise, np.ones(3) / 3, "same")
    b = b - np.convolve(b, np.ones(30) / 30, "same")
    body = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 30)
    return (b * 0.8 + body * 0.5) * np.exp(-t * 14) * amp


def hat(dur=0.06, amp=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    hp = noise - np.convolve(noise, np.ones(12) / 12, "same")
    return hp * np.exp(-t * 70) * amp


def clap(amp=0.22):
    d = snare(0.16, amp)
    n = len(d)
    e = np.exp(-np.arange(n) / SR * 22)
    return d * e


full = np.zeros(int(DUR * SR) + SR)

# ---- chord progression -------------------------------------------------
PROG = [
    ("C", ["C4", "E4", "G4"]),
    ("A", ["A3", "C4", "E4"]),
    ("F", ["F3", "A3", "C4"]),
    ("G", ["G3", "B3", "D4"]),
]

for bar in range(BARS):
    t0 = bar * BAR
    name, chord = PROG[bar % 4]
    root = chord[0]
    # bass: root on beats 1 and 3, octave on the "and" of 2 and 4
    add(full, tone(note_hz(root) / 2, BEAT * 0.9, "tri", 0.34), t0 + 0.0)
    add(full, tone(note_hz(root) / 2, BEAT * 0.6, "tri", 0.30), t0 + 2 * BEAT)
    add(full, tone(note_hz(root), BEAT * 0.45, "tri", 0.20), t0 + 1.5 * BEAT)
    add(full, tone(note_hz(root), BEAT * 0.45, "tri", 0.22), t0 + 3.5 * BEAT)
    # chord stabs (ukulele-ish) on off-beats
    for k in range(4):
        for p in chord:
            add(full, tone(note_hz(p), BEAT * 0.28, "square", 0.055),
                t0 + k * BEAT + BEAT * 0.5)
    # drums
    add(full, kick(), t0 + 0.0)
    add(full, kick(), t0 + 2 * BEAT)
    add(full, snare(), t0 + BEAT)
    add(full, snare(), t0 + 3 * BEAT)
    add(full, clap(), t0 + BEAT)
    add(full, clap(), t0 + 3 * BEAT)
    for k in range(8):
        add(full, hat(), t0 + k * BEAT * 0.5, 1.0 if k % 2 else 0.7)

# ---- lead melody -------------------------------------------------------
MEL = [
    "E5 G5 A5 G5 E5 D5 C5 D5",
    "E5 G5 A5 C6 A5 G5 E5 D5",
    "C5 E5 G5 A5 G5 E5 F5 G5",
    "D5 F5 A5 G5 F5 D5 B4 C5",
]
for bar in range(BARS):
    if bar < 2:          # intro: melody waits
        continue
    pat = MEL[bar % 4].split()
    t0 = bar * BAR
    step = BAR / len(pat)
    for i, nn in enumerate(pat):
        add(full, tone(note_hz(nn), step * 0.92, "square", 0.11,
                       detune=0.0015, vib=0.004) * env(int(step * 0.92 * SR), 0.008, 0.08), t0 + i * step)
        # sparkle double an octave up, quieter
        add(full, tone(note_hz(nn) * 2, step * 0.5, "sine", 0.035,
                       vib=0.006) * env(int(step * 0.5 * SR), 0.004, 0.05), t0 + i * step)

# ---- gentle pad under everything --------------------------------------
for bar in range(BARS):
    name, chord = PROG[bar % 4]
    t0 = bar * BAR
    for p in chord:
        n = int(BAR * SR)
        sig = tone(note_hz(p) * 2, BAR, "sine", 0.024, vib=0.002)
        sig *= env(n, 0.15, 0.3, 0.55, 0.3)
        add(full, sig, t0)

# ---- sprinkle: hand-clap groove accents -------------------------------
for bar in range(0, BARS, 4):
    add(full, clap(0.16), bar * BAR + 3.75 * BEAT)

# ---- fade in / out, master ------------------------------------------
full = full[: int(DUR * SR)]
fi = int(0.04 * SR)
full[:fi] *= np.linspace(0, 1, fi)
fo = int(2.0 * SR)
full[-fo:] *= np.linspace(1, 0, fo)
full = np.tanh(full * 1.15) * 0.82
peak = np.max(np.abs(full))
full = full / peak * 0.9

stereo = np.stack([full, np.roll(full, int(0.011 * SR))], axis=1)
stereo = np.clip(stereo, -1, 1)
pcm = (stereo * 32767).astype(np.int16)
with wave.open("build/music.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("music.wav", DUR, "s")
