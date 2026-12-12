"""Ocean Party: third AI kids video — bubbles, sea animals dancing, moonlit finale."""
import json
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import imageio_ffmpeg

SR = 48000
W, H = 1920, 1080
FPS = 30
BEAT = 60.0 / 116.0
FF = imageio_ffmpeg.get_ffmpeg_exe()
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

ANIMALS = ["fish", "octopus", "crab", "turtle", "seahorse", "dolphin"]
INFO = {
    "fish": ("FISH", "Splish, splash!", (255, 128, 48)),
    "octopus": ("OCTOPUS", "Eight arms!", (160, 96, 220)),
    "crab": ("CRAB", "Click, click!", (232, 66, 72)),
    "turtle": ("TURTLE", "Slow and steady!", (72, 176, 96)),
    "seahorse": ("SEAHORSE", "Up and down!", (246, 176, 32)),
    "dolphin": ("DOLPHIN", "Jump, jump!", (64, 150, 230)),
}

# start, end, kind, animal, voiceover
SCENES = [
    (0.0, 8.0, "intro", None, "vo_01_intro"),
    (8.0, 15.0, "animal", "fish", "vo_02_fish"),
    (15.0, 23.5, "animal", "octopus", "vo_03_octopus"),
    (23.5, 30.5, "animal", "crab", "vo_04_crab"),
    (30.5, 37.5, "animal", "turtle", "vo_05_turtle"),
    (37.5, 44.0, "animal", "seahorse", "vo_06_seahorse"),
    (44.0, 50.5, "animal", "dolphin", "vo_07_dolphin"),
    (50.5, 60.5, "finale", None, "vo_08_finale"),
    (60.5, 70.0, "outro", None, "vo_09_outro"),
]
DUR = SCENES[-1][1]


# ------------------------------------------------------------------ assets
def load_bg(name):
    im = Image.open(f"assets/{name}.png").convert("RGB")
    scale = max(W * 1.08 / im.width, H * 1.08 / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    left = (im.width - int(W * 1.08)) // 2
    top = int((im.height - int(H * 1.08)) * 0.5)
    top = max(0, min(top, im.height - int(H * 1.08)))
    return im.crop((left, top, left + int(W * 1.08), top + int(H * 1.08))).convert("RGBA")


BG = {"day": load_bg("bg_underwater_reef"), "night": load_bg("bg_underwater_sunset")}
META = json.load(open("build/sprites_ocean/meta.json"))
STAGE = {n: Image.open(f"build/sprites_ocean/{n}_stage.png").convert("RGBA") for n in ANIMALS}
CACHE = {}


def sprite(name, h):
    h = max(2, int(h) - int(h) % 6)
    key = (name, h)
    if key not in CACHE:
        if len(CACHE) > 200:
            CACHE.clear()
        b = STAGE[name]
        CACHE[key] = b.resize((max(1, int(b.width * h / b.height)), h), Image.BILINEAR)
    return CACHE[key]


def fnt(sz, bold=True):
    return ImageFont.truetype(FB if bold else FR, sz)


def outlined(d, xy, text, font, fill, outline=(255, 255, 255), w=7, anchor="mm"):
    for dx in range(-w, w + 1, 2):
        for dy in range(-w, w + 1, 2):
            if dx * dx + dy * dy <= w * w:
                d.text((xy[0] + dx, xy[1] + dy), text, font=font, fill=outline, anchor=anchor)
    d.text(xy, text, font=font, fill=fill, anchor=anchor)


def pop(t, start, dur=0.45):
    u = (t - start) / dur
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return 1 + 2.4 * (u - 1) ** 3 + 1.3 * (u - 1) ** 2


# Pre-generate a deterministic bubble field.
rnd = random.Random(42)
BUBBLES = [(rnd.random(), rnd.random(), rnd.uniform(6, 34), rnd.uniform(20, 70),
            rnd.uniform(0, 0.6)) for _ in range(46)]


def draw_bubbles(frame, t, speed=1.0, alpha=150, count=46):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for bx, by, r, sp, ph in BUBBLES[:count]:
        x = bx * W + math.sin(t * 1.4 + ph * 6) * 26
        y = (by * H - t * sp * speed) % (H + 120) - 60
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, alpha),
                  width=max(2, int(r * 0.22)))
        if r > 14:
            d.arc([x - r * 0.55, y - r * 0.55, x + r * 0.1, y + r * 0.1], 200, 320,
                  fill=(255, 255, 255, min(255, alpha + 60)), width=3)
    frame.alpha_composite(lay)


def draw_fish_silhouettes(frame, t, alpha=70):
    """Distant little fish swimming across the water."""
    for i in range(5):
        x = (i * 430 + t * (55 + i * 14)) % (W + 300) - 150
        y = 250 + i * 120 + math.sin(t + i) * 26
        s = 26 + i % 3 * 8
        c = (255, 255, 255, alpha)
        d = ImageDraw.Draw(frame)
        d.ellipse([x - s, y - s * 0.55, x + s, y + s * 0.55], fill=c)
        d.polygon([(x - s, y), (x - s * 1.9, y - s * 0.7), (x - s * 1.9, y + s * 0.7)], fill=c)


def light_rays(frame, t, color=(255, 255, 255), alpha=26):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(7):
        x0 = 140 + i * 280 + math.sin(t * 0.5 + i) * 30
        d.polygon([(x0, 0), (x0 + 150, 0), (x0 + 420, H), (x0 + 200, H)], fill=color + (alpha,))
    lay = lay.filter(ImageFilter.GaussianBlur(26))
    frame.alpha_composite(lay)


def card(size, color, radius=46):
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius,
                        fill=(255, 255, 255, 200), outline=tuple(color) + (245,), width=14)
    return lay


def render(t, sc):
    start, end, kind, animal, vo = sc
    local = t - start
    bg = BG["night"] if kind in ("finale", "outro") else BG["day"]

    bw, bh = bg.size
    ox = max(0, min((bw - W) / 2 + math.sin(local * 0.6) * 30, bw - W - 1))
    oy = max(0, min((bh - H) / 2 + math.cos(local * 0.5) * 24, bh - H - 1))
    frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))
    light_rays(frame, t, alpha=22 if kind != "night" else 14)
    draw_fish_silhouettes(frame, t, alpha=55 if kind != "outro" else 35)
    d = ImageDraw.Draw(frame)

    beat = (t / BEAT) % 1.0
    bounce = abs(math.sin(math.pi * beat))

    # ---------------- INTRO
    if kind == "intro":
        title = "Ocean Dance Party"
        s = pop(local, 0.1, 0.6)
        if s > 0:
            outlined(d, (W / 2, 300), title, fnt(int(118 * min(s, 1))), (24, 120, 210), w=9)
            outlined(d, (W / 2, 400), "Dive in and dance with our sea friends!",
                     fnt(int(52 * min(s, 1)), False), (16, 70, 120), w=5)
        for i, name in enumerate(ANIMALS):
            ap = pop(local, 0.8 + i * 0.35, 0.5)
            if ap <= 0:
                continue
            hh = int(300 * min(ap, 1.1))
            im = sprite(name, hh)
            x = W / 2 - 620 + i * 250
            y = H - 140 - im.height + 24 * math.sin(local * 2.6 + i)
            frame.alpha_composite(im, (int(x - im.width / 2), int(y)))

    # ---------------- ANIMAL SCENE
    elif kind == "animal":
        name = animal
        title, slogan, color = INFO[name]
        cw = META[name]["content_w_at_560h"]
        base = min(820 / 560.0, 1180.0 / cw)
        ap = pop(local, 0.15, 0.5)
        if ap > 0:
            hh = 640 * base * min(ap * (1 + 0.035 * bounce), 1.06)
            im = sprite(name, hh)
            im = im.rotate(math.sin(local * 2 * math.pi / (BEAT * 2)) * 6,
                           resample=Image.BICUBIC, expand=True)
            # swimming bob rather than a ground bounce
            bob = 46 * math.sin(local * 2.2)
            cx = W / 2 + 110 + 40 * math.sin(local * 1.1)
            frame.alpha_composite(im, (int(cx - im.width / 2), int(H / 2 + 60 - im.height / 2 + bob - 26 * bounce)))
            # splash ring behind the character
            ring = int(260 + 40 * math.sin(local * 3))
            lay = Image.new("RGBA", (ring * 2, ring * 2), (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse([0, 0, ring * 2 - 1, ring * 2 - 1], outline=color + (70,), width=10)
            frame.alpha_composite(lay, (int(cx - ring), int(H / 2 - ring + 60)))

        # name card
        cp = pop(local, 0.2, 0.45)
        if cp > 0:
            cs = min(cp, 1.08)
            w2, h2 = int(520 * cs), int(190 * cs)
            if w2 > 10:
                lay = card((w2, h2), color, 54)
                frame.alpha_composite(lay, (100, int(150 - (cs - 1) * 30)))
                d = ImageDraw.Draw(frame)
                f = fnt(int(84 * min(cp, 1)))
                d.text((100 + w2 / 2, 150 + h2 * 0.34), title, font=f, fill=color, anchor="mm")
                f2 = fnt(int(40 * min(cp, 1)), False)
                d.text((100 + w2 / 2, 150 + h2 * 0.72), slogan, font=f2, fill=(70, 90, 110), anchor="mm")

        # octopus counts its arms
        if name == "octopus" and local > 2.2:
            for k in range(8):
                ap2 = pop(local, 2.2 + k * 0.45, 0.3)
                if ap2 <= 0:
                    continue
                cx2 = W / 2 - 420 + (k % 4) * 108
                cy2 = H - 260 + (k // 4) * 118
                r = int(38 * min(ap2, 1.15))
                d.ellipse([cx2 - r, cy2 - r, cx2 + r, cy2 + r], fill=color + (255,),
                          outline=(255, 255, 255), width=6)
                d.text((cx2, cy2), str(k + 1), font=fnt(int(r * 1.1)), fill="white", anchor="mm")

    # ---------------- FINALE: all six + big title
    elif kind == "finale":
        n = len(ANIMALS)
        spacing = W // (n + 1)
        for i, name in enumerate(ANIMALS):
            ap = pop(local, 0.2 + i * 0.2, 0.5)
            if ap <= 0:
                continue
            hh = int(400 * ap)
            im = sprite(name, hh)
            im = im.rotate(math.sin(local * 2.2 + i) * 6, resample=Image.BICUBIC, expand=True)
            bob = 22 * math.sin(local * 2.4 + i)
            x = spacing * (i + 1) - im.width // 2
            y = H - 150 - im.height + bob
            frame.alpha_composite(im, (int(max(20, min(x, W - im.width - 20))), int(y)))
        cp = pop(local, 1.4, 0.6)
        if cp > 0:
            outlined(d, (W / 2, 200), "Everybody Dance!", fnt(int(104 * min(cp, 1))), (255, 226, 120), w=9)

    # ---------------- OUTRO
    else:
        import importlib.util
        cp = pop(local, 0.1, 0.6)
        if cp > 0:
            outlined(d, (W / 2, H / 2 - 60), "Bye bye, sea friends!",
                     fnt(int(96 * min(cp, 1))), (255, 240, 200), w=9)
            outlined(d, (W / 2, H / 2 + 50), "See you next time in the ocean!",
                     fnt(int(48 * min(cp, 1)), False), (200, 230, 255), w=5)
        for i, name in enumerate(ANIMALS):
            im = sprite(name, int(220 + 10 * math.sin(local * 2 + i)))
            x = W / 2 - 620 + i * 250
            y = H - 120 - im.height + 18 * math.sin(local * 1.8 + i)
            frame.alpha_composite(im, (int(x - im.width / 2), int(y)))

    draw_bubbles(frame, t, speed=1.0, alpha=140)

    if local < 0.3:
        frame.alpha_composite(Image.new("RGBA", (W, H), (200, 240, 255, int(120 * (1 - local / 0.3)))))
    return frame.convert("RGB")


# ------------------------------------------------------------------ audio
def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def rs(x, a, b):
    n = int(len(x) * b / a)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


music, msr = read_wav("build/music_ocean.wav")
if msr != SR:
    music = rs(music, msr, SR)
total = int(DUR * SR)
mix = np.zeros(total, dtype=np.float32)
m = music[:total]
mix[: len(m)] += m * 0.52

for start, end, kind, animal, vo in SCENES:
    x, sr = read_wav(f"build/vo_ocean/{vo}.wav")
    if sr != SR:
        x = rs(x, sr, SR)
    at = int((start + 0.35) * SR)
    lo, hi = at, min(total, at + len(x))
    mix[lo:hi] *= np.linspace(1, 0.45, hi - lo)
    r0, r1 = hi, min(total, hi + int(0.6 * SR))
    if r1 > r0:
        mix[r0:r1] *= np.linspace(0.45, 1, r1 - r0)
    x = x / max(1e-6, abs(x).max()) * 0.94
    fi, fo = int(0.01 * SR), int(0.03 * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    j = min(total, at + len(x))
    mix[at:j] += x[: j - at]

mix = np.tanh(mix * 1.05)
mix /= max(1e-6, abs(mix).max())
mix *= 0.95
fo = int(1.5 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)
with wave.open("build/final_audio_ocean.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.stack([mix, mix], axis=1) * 32767).astype(np.int16).tobytes())
print("audio ready", DUR)

# ------------------------------------------------------------------ encode
out = "output/ocean_dance_party.mp4"
os.makedirs("output", exist_ok=True)
cmd = [FF, "-y", "-v", "error",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", "build/final_audio_ocean.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
nf = int(DUR * FPS)
for i in range(nf):
    t = i / FPS
    sc = SCENES[-1]
    for s in SCENES:
        if s[0] <= t < s[1]:
            sc = s
            break
    proc.stdin.write(np.asarray(render(t, sc), dtype=np.uint8).tobytes())
    if i % 150 == 0:
        print(f"frame {i}/{nf}", flush=True)
proc.stdin.close()
proc.wait()
print("done", out, os.path.getsize(out))
