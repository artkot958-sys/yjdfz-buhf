"""Space Dance Party: fourth AI kids video — rocket, astronaut, alien, star, planet, moon."""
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
BEAT = 60.0 / 122.0
FF = imageio_ffmpeg.get_ffmpeg_exe()
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FRIENDS = ["rocket", "astronaut", "alien", "star", "planet", "moonfriend"]
INFO = {
    "rocket": ("ROCKET", "Whoosh!", (232, 66, 72)),
    "astronaut": ("ASTRONAUT", "Floating!", (255, 146, 48)),
    "alien": ("ALIEN", "Hello!", (106, 196, 72)),
    "star": ("STAR", "Twinkle!", (250, 205, 45)),
    "planet": ("PLANET", "Round and round!", (150, 96, 210)),
    "moonfriend": ("MOON", "Goodnight!", (250, 230, 150)),
}

SCENES = [
    (0.0, 9.5, "intro", None, "vo_01_intro"),
    (9.5, 15.5, "friend", "rocket", "vo_02_rocket"),
    (15.5, 23.0, "friend", "astronaut", "vo_03_astronaut"),
    (23.0, 29.5, "friend", "alien", "vo_04_alien"),
    (29.5, 38.0, "friend", "star", "vo_05_star"),
    (38.0, 43.5, "friend", "planet", "vo_06_planet"),
    (43.5, 50.0, "friend", "moonfriend", "vo_07_moon"),
    (50.0, 60.0, "finale", None, "vo_08_finale"),
    (60.0, 68.0, "outro", None, "vo_09_outro"),
]
DUR = SCENES[-1][1]


def load_bg(name, focus=0.5):
    im = Image.open(f"assets/{name}.png").convert("RGB")
    scale = max(W * 1.08 / im.width, H * 1.08 / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    left = (im.width - int(W * 1.08)) // 2
    top = int((im.height - int(H * 1.08)) * focus)
    top = max(0, min(top, im.height - int(H * 1.08)))
    return im.crop((left, top, left + int(W * 1.08), top + int(H * 1.08))).convert("RGBA")


BG = {"space": load_bg("bg_space", 0.5), "moon": load_bg("bg_moon", 0.62)}
META = json.load(open("build/sprites_space/meta.json"))
STAGE = {n: Image.open(f"build/sprites_space/{n}_stage.png").convert("RGBA") for n in FRIENDS}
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


rnd = random.Random(9)
STARS = [(rnd.random(), rnd.random(), rnd.uniform(1.6, 4.2), rnd.uniform(1.4, 4.0), rnd.uniform(0, 6.3))
         for _ in range(190)]


def twinkling_stars(frame, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for bx, by, r, sp, ph in STARS:
        a = int(120 + 110 * abs(math.sin(t * sp + ph)))
        x, y = bx * W, by * H
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
        if r > 3.4:
            d.line([x - r * 2.4, y, x + r * 2.4, y], fill=(255, 255, 255, a // 2), width=2)
            d.line([x, y - r * 2.4, x, y + r * 2.4], fill=(255, 255, 255, a // 2), width=2)
    frame.alpha_composite(lay)


def nebula_glow(frame, t, color=(120, 90, 230), alpha=40):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(3):
        cx = W * (0.2 + 0.3 * i) + math.sin(t * 0.3 + i) * 60
        cy = H * (0.3 + 0.2 * (i % 2)) + math.cos(t * 0.25 + i) * 40
        r = 320 + 40 * math.sin(t * 0.5 + i)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha // 3,))
    lay = lay.filter(ImageFilter.GaussianBlur(70))
    frame.alpha_composite(lay)


def card(size, color, radius=46):
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius,
                        fill=(255, 255, 255, 250), outline=tuple(color) + (255,), width=14)
    return lay


def render(t, sc):
    start, end, kind, friend, vo = sc
    local = t - start
    bg = BG["moon"] if kind in ("finale", "outro") else BG["space"]

    bw, bh = bg.size
    ox = max(0, min((bw - W) / 2 + math.sin(local * 0.55) * 34, bw - W - 1))
    oy = max(0, min((bh - H) / 2 + math.cos(local * 0.45) * 26, bh - H - 1))
    frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))
    nebula_glow(frame, t, alpha=34 if kind == "friend" else 22)
    twinkling_stars(frame, t)
    d = ImageDraw.Draw(frame)

    beat = (t / BEAT) % 1.0
    bounce = abs(math.sin(math.pi * beat))
    floaty = math.sin(local * 2.0) * 34          # gentle zero-gravity bobbing

    # ---------------- INTRO
    if kind == "intro":
        s = pop(local, 0.1, 0.6)
        if s > 0:
            outlined(d, (W / 2, 250), "Space Dance Party", fnt(int(118 * min(s, 1))), (255, 226, 110), w=9)
            outlined(d, (W / 2, 355), "3  2  1  BLAST OFF!", fnt(int(62 * min(s, 1)), False),
                     (170, 220, 255), w=6)
        # countdown rocket launch
        rk = sprite("rocket", 520)
        lift = min(local, 3.0) * 90
        frame.alpha_composite(rk, (W // 2 - rk.width // 2, int(H - 260 - rk.height + lift)))
        for i in range(3):
            p = pop(local, 0.9 + i * 0.7, 0.4)
            if p <= 0:
                continue
            cx = W / 2 - 300 + i * 300
            cy = 520 - 30 * abs(math.sin(math.pi * (local * 1.5 - i * 0.2)))
            r = int(70 * min(p, 1.1))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 90, 60, 255),
                      outline=(255, 255, 255), width=8)
            d.text((cx, cy), str(3 - i), font=fnt(int(r * 1.2)), fill="white", anchor="mm")
        # planets drifting
        for i, nm in enumerate(["star", "planet", "alien"]):
            ap = pop(local, 1.6 + i * 0.5, 0.5)
            if ap <= 0:
                continue
            im = sprite(nm, int(230 * ap))
            frame.alpha_composite(im, (int(W - 520 + i * 190), int(380 + 90 * math.sin(local + i))))

    # ---------------- FRIEND SCENE
    elif kind == "friend":
        name = friend
        title, slogan, color = INFO[name]
        cw = META[name]["content_w_at_560h"]
        base = min(760 / 560.0, 1080.0 / cw)
        ap = pop(local, 0.15, 0.5)
        if ap > 0:
            hh = 640 * base * min(ap * (1 + 0.03 * bounce), 1.06)
            im = sprite(name, hh)
            tilt = math.sin(local * 2 * math.pi / (BEAT * 2)) * 7
            im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
            cx = W / 2 + 110 + 34 * math.sin(local * 0.9)
            cy = H / 2 + 70 + floaty
            frame.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

            # orbiting sparkles
            for k in range(6):
                ph = local * 2.2 + k * math.pi / 3
                sx = cx + math.cos(ph) * (im.width * 0.62)
                sy = cy + math.sin(ph) * (im.height * 0.52)
                r = 9 + 6 * abs(math.sin(ph * 1.7))
                lay = Image.new("RGBA", (int(r * 6), int(r * 6)), (0, 0, 0, 0))
                dd = ImageDraw.Draw(lay)
                c = tuple(color) + (200,)
                cxp, cyp = r * 3, r * 3
                dd.polygon([(cxp, cyp - r * 2), (cxp + r * 0.6, cyp - r * 0.6), (cxp + r * 2, cyp),
                            (cxp + r * 0.6, cyp + r * 0.6), (cxp, cyp + r * 2),
                            (cxp - r * 0.6, cyp + r * 0.6), (cxp - r * 2, cyp),
                            (cxp - r * 0.6, cyp - r * 0.6)], fill=c)
                frame.alpha_composite(lay, (int(sx - cxp), int(sy - cyp)))

        # rocket exhaust trail
        if name == "rocket":
            for k in range(7):
                p = (local * 3 + k * 0.2) % 1.0
                r = int(40 * (1 - p)) + 6
                lay = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0))
                ImageDraw.Draw(lay).ellipse([0, 0, r * 2 - 1, r * 2 - 1],
                                            fill=(255, 180, 60, int(160 * (1 - p))))
                frame.alpha_composite(lay, (int(W / 2 + 90 - r), int(H / 2 + 380 + k * 34 + p * 170)))

        # star counting
        if name == "star" and local > 2.0:
            for k in range(5):
                ap2 = pop(local, 2.0 + k * 0.55, 0.3)
                if ap2 <= 0:
                    continue
                cx2 = 150 + k * 105
                cy2 = 400
                r = int(38 * min(ap2, 1.15))
                d.ellipse([cx2 - r, cy2 - r, cx2 + r, cy2 + r], fill=(250, 205, 45, 255),
                          outline=(255, 255, 255), width=6)
                d.text((cx2, cy2), str(k + 1), font=fnt(int(r * 1.15)), fill=(120, 80, 0), anchor="mm")

        # name card
        cp = pop(local, 0.2, 0.45)
        if cp > 0:
            cs = min(cp, 1.08)
            w2, h2 = int(560 * cs), int(190 * cs)
            if w2 > 10:
                frame.alpha_composite(card((w2, h2), color, 54), (100, int(120 - (cs - 1) * 30)))
                d = ImageDraw.Draw(frame)
                lum = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
                tcol = color if lum < 165 else tuple(int(c * 0.55) for c in color)
                d.text((100 + w2 / 2, 120 + h2 * 0.34), title, font=fnt(int(84 * min(cp, 1))),
                       fill=tcol, anchor="mm")
                d.text((100 + w2 / 2, 120 + h2 * 0.72), slogan, font=fnt(int(40 * min(cp, 1)), False),
                       fill=(70, 80, 110), anchor="mm")

    # ---------------- FINALE on the moon
    elif kind == "finale":
        n = len(FRIENDS)
        spacing = W // (n + 1)
        for i, name in enumerate(FRIENDS):
            ap = pop(local, 0.2 + i * 0.2, 0.5)
            if ap <= 0:
                continue
            hh = int(330 * ap)
            im = sprite(name, hh)
            im = im.rotate(math.sin(local * 2.2 + i) * 6, resample=Image.BICUBIC, expand=True)
            bob = 30 * abs(math.sin(math.pi * ((t / BEAT) % 1.0) + i * 0.5))
            cx = 250 + i * (W - 500) / (n - 1)
            x = cx - im.width // 2
            y = H - 120 - im.height - bob
            frame.alpha_composite(im, (int(max(20, min(x, W - im.width - 20))), int(y)))
        cp = pop(local, 1.3, 0.6)
        if cp > 0:
            outlined(d, (W / 2, 170), "Everybody Dance!", fnt(int(104 * min(cp, 1))), (255, 226, 120), w=9)
            outlined(d, (W / 2, 265), "on the Moon", fnt(int(56 * min(cp, 1)), False), (170, 220, 255), w=5)

    # ---------------- OUTRO
    else:
        cp = pop(local, 0.1, 0.6)
        if cp > 0:
            outlined(d, (W / 2, H / 2 - 90), "Goodnight, space friends!",
                     fnt(int(92 * min(cp, 1))), (255, 240, 200), w=9)
            outlined(d, (W / 2, H / 2 + 20), "See you next time!",
                     fnt(int(56 * min(cp, 1)), False), (170, 220, 255), w=5)
        rk = sprite("rocket", 300)
        fly = min(local * 300, H * 0.78)
        frame.alpha_composite(rk, (int(W - 330 + math.sin(local) * 26),
                                   int(H - 120 - fly)))
        for i, name in enumerate(["star", "planet", "moonfriend", "alien"]):
            im = sprite(name, int(200 + 8 * math.sin(local * 2 + i)))
            x = 160 + i * 380
            y = H - 190 - im.height + 16 * math.sin(local * 1.7 + i)
            frame.alpha_composite(im, (int(x), int(y)))

    if local < 0.3:
        frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - local / 0.3)))))
    return frame.convert("RGB")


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


music, msr = read_wav("build/music_space.wav")
if msr != SR:
    music = rs(music, msr, SR)
total = int(DUR * SR)
mix = np.zeros(total, dtype=np.float32)
m = music[:total]
mix[: len(m)] += m * 0.52

for start, end, kind, friend, vo in SCENES:
    x, sr = read_wav(f"build/vo_space/{vo}.wav")
    if sr != SR:
        x = rs(x, sr, SR)
    at = int((start + 0.3) * SR)
    lo, hi = at, min(total, at + len(x))
    mix[lo:hi] *= np.linspace(1, 0.45, hi - lo)
    r0, r1 = hi, min(total, hi + int(0.55 * SR))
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
with wave.open("build/final_audio_space.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.stack([mix, mix], axis=1) * 32767).astype(np.int16).tobytes())
print("audio ready", DUR)

out = "output/space_dance_party.mp4"
os.makedirs("output", exist_ok=True)
cmd = [FF, "-y", "-v", "error",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", "build/final_audio_space.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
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
