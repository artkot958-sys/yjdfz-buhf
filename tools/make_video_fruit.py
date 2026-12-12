"""Fruit counting party: second AI video (fruit scenario, counting + smoothie finale)."""
import json
import math
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import imageio_ffmpeg

SR = 48000
W, H = 1920, 1080
FPS = 30
BEAT = 60.0 / 108.0
BAR = BEAT * 4
FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FRUITS = ["apple", "banana", "orange", "strawberry", "grapes", "watermelon"]

# name, colour word, accent rgb, caption line
INFO = {
    "apple": ("APPLE", "red", (240, 68, 74), "1 red apple"),
    "banana": ("BANANA", "yellow", (250, 205, 45), "2 yellow bananas"),
    "orange": ("ORANGE", "orange", (250, 146, 40), "3 juicy oranges"),
    "strawberry": ("STRAWBERRY", "red", (226, 62, 74), "4 sweet strawberries"),
    "grapes": ("GRAPES", "purple", (146, 96, 200), "5 purple grapes"),
    "watermelon": ("WATERMELON", "green", (72, 176, 96), "6 cool watermelons"),
}

# (start, end, kind, slug, number, voiceover)
SCENES = [
    (0.0, 8.6, "intro", None, 0, "vo_01_intro"),
    (8.6, 15.4, "fruit", "apple", 1, "vo_02_apple"),
    (15.4, 23.0, "fruit", "banana", 2, "vo_03_banana"),
    (23.0, 30.6, "fruit", "orange", 3, "vo_04_orange"),
    (30.6, 38.0, "fruit", "strawberry", 4, "vo_05_strawberry"),
    (38.0, 44.7, "fruit", "grapes", 5, "vo_06_grapes"),
    (44.7, 52.5, "fruit", "watermelon", 6, "vo_07_watermelon"),
    (52.5, 60.5, "mixing", None, 0, "vo_08_smoothie"),
    (60.5, 75.5, "finale", None, 0, "vo_09_outro"),
]
DUR = SCENES[-1][1]


# ---------------------------------------------------------------- loading
def load_bg(name):
    im = Image.open(f"assets/{name}.png").convert("RGB")
    scale = max(W * 1.07 / im.width, H * 1.07 / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    left = (im.width - int(W * 1.07)) // 2
    top = int((im.height - int(H * 1.07)) * 0.60)
    top = max(0, min(top, im.height - int(H * 1.07)))
    return im.crop((left, top, left + int(W * 1.07), top + int(H * 1.07))).convert("RGBA")


BG = {"day": load_bg("bg_orchard_day"), "sunset": load_bg("bg_picnic_sunset")}
META = json.load(open("build/sprites_fruit/meta.json"))
STAGE = {n: Image.open(f"build/sprites_fruit/{n}_stage.png").convert("RGBA")
         for n in META}
CACHE = {}


def sprite(name, h):
    h = max(2, int(h) - int(h) % 6)
    key = (name, h)
    if key not in CACHE:
        base = STAGE[name]
        if len(CACHE) > 240:
            CACHE.clear()
        CACHE[key] = base.resize((max(1, int(base.width * h / base.height)), h), Image.BILINEAR)
    return CACHE[key]


def fnt(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def outlined(draw, xy, text, font, fill, outline=(255, 255, 255), w=6, anchor="mm"):
    for dx in range(-w, w + 1, 2):
        for dy in range(-w, w + 1, 2):
            if dx * dx + dy * dy <= w * w:
                draw.text((xy[0] + dx, xy[1] + dy), text, font=font, fill=outline, anchor=anchor)
    draw.text(xy, text, font=font, fill=fill, anchor=anchor)


def pop(t, start, dur=0.45):
    u = (t - start) / dur
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return 1 + 2.4 * (u - 1) ** 3 + 1.3 * (u - 1) ** 2


def note(draw, size, color, rot=0.0):
    lay = Image.new("RGBA", (int(size * 2.2), int(size * 2.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    w = size * 0.3
    d.ellipse([0, size * 1.55, size * 0.8, size * 2.05], fill=color)
    d.rectangle([size * 0.66, size * 0.2, size * 0.66 + w, size * 1.85], fill=color)
    d.polygon([(size * 0.66 + w, size * 0.2), (size * 1.4, size * 0.58),
               (size * 1.4, size * 1.0), (size * 0.66 + w, size * 0.66)], fill=color)
    return lay.rotate(rot, resample=Image.BICUBIC)


def sparkle(frame, cx, cy, r, color, alpha=230):
    lay = Image.new("RGBA", (int(r * 2.4), int(r * 2.4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = tuple(color) + (alpha,)
    x, y = r * 1.2, r * 1.2
    d.polygon([(x, y - r), (x + r * 0.22, y - r * 0.22), (x + r, y),
               (x + r * 0.22, y + r * 0.22), (x, y + r),
               (x - r * 0.22, y + r * 0.22), (x - r, y),
               (x - r * 0.22, y - r * 0.22)], fill=c)
    frame.alpha_composite(lay, (int(cx - x), int(cy - y)))


def glass_panel(size, color, radius=44, alpha=235):
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius,
                        fill=(255, 255, 255, 205), outline=tuple(color) + (alpha,), width=14)
    return lay


# ---------------------------------------------------------------- render
def render(t, sc):
    start, end, kind, slug, num, vo = sc
    local = t - start
    bg = BG["day"] if kind != "finale" else BG["sunset"]

    bw, bh = bg.size
    ox = (bw - W) / 2 + math.sin(local * 0.65) * 28
    oy = (bh - H) / 2 + math.cos(local * 0.5) * 22
    ox = max(0, min(ox, bw - W - 1))
    oy = max(0, min(oy, bh - H - 1))
    frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))
    d = ImageDraw.Draw(frame)

    # drifting petals / leaves
    for k in range(14):
        px = (k * 211 + local * (60 + (k % 4) * 40)) % W
        py = (k * 157 + local * (95 + (k % 3) * 55)) % H
        r = 7 + (k % 3) * 4
        rot = local * 2 + k
        col = [(255, 255, 255, 150), (255, 226, 150, 170), (200, 240, 190, 160)][k % 3]
        d.ellipse([px, py, px + r * 1.6, py + r], fill=col)

    beat_phase = (t / BEAT) % 1.0
    bounce = abs(math.sin(math.pi * beat_phase))

    # ---------------- INTRO: title + fruit parade along the bottom
    if kind == "intro":
        for i, name in enumerate(FRUITS):
            h = 300
            im = sprite(name, h)
            x = (i * 320 + local * 120) % (W + 400) - 200
            y = H - 90 - im.height + 26 * math.sin(local * 3 + i)
            frame.alpha_composite(im, (int(x), int(y)))
        s = pop(local, 0.1, 0.6)
        if s > 0:
            font = fnt(int(112 * min(s, 1)))
            outlined(d, (W / 2, 175), "Fruit Counting Party", font, (255, 62, 96), w=9)
            font2 = fnt(int(60 * min(s, 1)), False)
            outlined(d, (W / 2, 278), "1  2  3  4  5  6", font2, (46, 90, 60), w=6)
        # big bouncing numeral teaser
        for k in range(6):
            ap = pop(local, 1.2 + k * 0.55, 0.4)
            if ap <= 0:
                continue
            cx = W / 2 - 425 + k * 170
            cy = 415 - 18 * abs(math.sin(math.pi * ((local * 1.4) - k * 0.15)))
            r = int(54 * min(ap, 1.1))
            col = tuple(INFO[f][2] for f in [FRUITS[k]])[0]
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,), outline=(255, 255, 255), width=8)
            outlined(d, (cx, cy), str(k + 1), fnt(int(r * 1.15)), (255, 255, 255), outline=col, w=3)

    # ---------------- FRUIT: numeral card on the left + dancing hero
    elif kind == "fruit":
        name = slug
        title, colword, accent, caption = INFO[name]
        cw = META[name]["content_w_at_560h"]
        base_scale = min(800 / 560.0, 1150.0 / cw)
        ap = pop(local, 0.15, 0.5)
        if ap > 0:
            hh = 640 * base_scale * min(ap * (1 + 0.03 * bounce), 1.06)
            im = sprite(name, hh)
            im2 = im.rotate(math.sin(local * 2 * math.pi / (BEAT * 2)) * 6, resample=Image.BICUBIC, expand=True)
            gy = H - 60
            sw = int(min(im2.width * 0.6, 860))
            sh = Image.new("RGBA", (sw + 80, 80), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([40, 16, sw + 40, 66], fill=(40, 70, 40, 70))
            sh = sh.filter(ImageFilter.GaussianBlur(14))
            frame.alpha_composite(sh, ((W - sh.width) // 2 + 150, gy - 32))
            frame.alpha_composite(im2, ((W - im2.width) // 2 + 150, int(gy - im2.height + 6 - 40 * bounce)))

        # numeral card (left)
        cs = pop(local, 0.0, 0.4)
        if cs > 0:
            w2, h2 = int(330 * min(cs, 1.08)), int(430 * min(cs, 1.08))
            if w2 > 8 and h2 > 8:
                panel = glass_panel((w2, h2), accent)
                frame.alpha_composite(panel, (110, int(300 - h2 / 2 + 20 * math.sin(local * 3))))
                d = ImageDraw.Draw(frame)
                cx, cy = 110 + w2 / 2, 300 + 20 * math.sin(local * 3)
                outlined(d, (cx, cy - 60), str(num), fnt(int(h2 * 0.52)), accent, outline=(255, 255, 255), w=6)
                f = fnt(int(h2 * 0.085), False)
                outlined(d, (cx, cy + h2 * 0.30), f"number {num}", f, (60, 70, 80), outline=(255, 255, 255), w=4)

        # name plate (bottom-left) + colour word
        cp = pop(local, 0.35, 0.4)
        if cp > 0:
            fsize = int(74 * min(cp, 1))
            f = fnt(fsize)
            tw = d.textlength(title, font=f)
            x0 = 110
            y0 = 620
            d.rounded_rectangle([x0, y0, x0 + tw + 70, y0 + fsize + 56], radius=32,
                                fill=accent + (235,), outline=(255, 255, 255), width=8)
            outlined(d, (x0 + (tw + 70) / 2, y0 + (fsize + 56) / 2), title, f, (255, 255, 255), outline=accent, w=3)
            if cp > 0.6:
                f2 = fnt(52, False)
                outlined(d, (x0 + 8, y0 + fsize + 112), caption,
                         f2, (40, 62, 48), outline=(255, 255, 255), w=6, anchor="lm")

        # sparkles around the hero
        for k in range(5):
            ph = local * 3 + k * 1.3
            sparkle(frame, W / 2 + 120 + math.cos(ph) * 330, 520 + math.sin(ph * 1.1) * 200,
                    12 + 7 * abs(math.sin(ph)), (255, 255, 255), 200)

    # ---------------- MIXING: fruits fly into the blender, then a glass appears
    elif kind == "mixing":
        bh_ = 470
        bl = sprite("blender", bh_)
        shake = int(26 * abs(math.sin(local * 26)) * min(1.0, max(0, (local - 1.2))))
        bx = W // 2 - bl.width // 2
        by = H - 110 - bl.height
        # flying ingredients
        for i, name in enumerate(FRUITS):
            t_in = 0.25 + i * 0.42
            u = (local - t_in) / 0.9
            if u < 0:
                continue
            u = min(u, 1.0)
            sx = W / 2 - 640 + i * 256
            sy = 260 + (i % 2) * 90
            tx = W / 2
            ty = by + 60
            x = sx + (tx - sx) * (u ** 1.6)
            y = sy + (ty - sy) * (u ** 1.6) - 120 * math.sin(math.pi * u)
            if u >= 1.0:
                continue
            size = 250 * (1 - 0.5 * u)
            im = sprite(name, size)
            frame.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))
        frame.alpha_composite(bl, (bx + shake, by + abs(shake) // 3))
        # caption
        f = fnt(86)
        outlined(d, (W / 2, 96), "Blend, blend, blend!", f, (255, 120, 60), w=8)
        # smoothie pops out at the end
        gt = 3.6
        if local > gt:
            u = min(1.0, (local - gt) / 0.8)
            h_ = int(420 * (0.6 + 0.4 * u))
            g = sprite("smoothie_glass", h_)
            frame.alpha_composite(g, (int(W / 2 + 420 - g.width / 2), int(H - 100 - g.height)))
            for k in range(6):
                sparkle(frame, W / 2 + 420 + math.cos(local * 4 + k) * 170,
                        360 + math.sin(local * 5 + k) * 150, 16, (255, 240, 160), 220)

    # ---------------- FINALE: all fruits on the picnic blanket
    else:
        n = len(FRUITS)
        spacing = W // (n + 1)
        for i, name in enumerate(FRUITS):
            ap = pop(local, 0.2 + i * 0.22, 0.5)
            if ap <= 0:
                continue
            h_ = int(370 * ap)
            im = sprite(name, h_)
            im = im.rotate(math.sin(local * 2.4 + i) * 5, resample=Image.BICUBIC, expand=True)
            bb = 34 * abs(math.sin(math.pi * ((t / BEAT) % 1.0) + i * 0.7))
            x = spacing * (i + 1) - im.width // 2
            x = max(30, min(x, W - im.width - 30))
            frame.alpha_composite(im, (int(x), int(H - 120 - im.height - bb)))
        # big count line
        cp = pop(local, 1.6, 0.6)
        if cp > 0:
            f = fnt(int(96 * min(cp, 1)))
            outlined(d, (W / 2, 168), "Six fruit friends!", f, (255, 226, 120), w=9)
        for k in range(6):
            ap = pop(local, 2.6 + k * 0.35, 0.32)
            if ap <= 0:
                continue
            cx = W / 2 - 425 + k * 170
            cy = 268
            r = int(46 * min(ap, 1.15))
            col = INFO[FRUITS[k]][2]
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,), outline=(255, 255, 255), width=7)
            outlined(d, (cx, cy), str(k + 1), fnt(int(r * 1.2)), (255, 255, 255), outline=col, w=3)
        if local > 6.6:
            f2 = fnt(54, False)
            outlined(d, (W / 2, 66), "Yummy fruit picnic!", f2, (255, 255, 255), outline=(168, 76, 40), w=6)

    # soft vignette + white flash at scene start
    if local < 0.35:
        frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - local / 0.35)))))

    return frame.convert("RGB")


# ---------------------------------------------------------------- audio
def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def rs(x, sri, sro):
    n = int(len(x) * sro / sri)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


music, msr = read_wav("build/music_fruit.wav")
if msr != SR:
    music = rs(music, msr, SR)
total = int(DUR * SR)
mix = np.zeros(total, dtype=np.float32)
m = music[:total]
mix[: len(m)] += m * 0.55

for start, end, kind, slug, num, vo in SCENES:
    x, sr = read_wav(f"build/vo_fruit/{vo}.wav")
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
with wave.open("build/final_audio_fruit.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.stack([mix, mix], axis=1) * 32767).astype(np.int16).tobytes())
print("audio ready", DUR)

# ---------------------------------------------------------------- encode
out = "output/fruit_counting_party.mp4"
os.makedirs("output", exist_ok=True)
cmd = [FF, "-y", "-v", "error",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", "build/final_audio_fruit.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
nframes = int(DUR * FPS)
for i in range(nframes):
    t = i / FPS
    sc = SCENES[-1]
    for s in SCENES:
        if s[0] <= t < s[1]:
            sc = s
            break
    proc.stdin.write(np.asarray(render(t, sc), dtype=np.uint8).tobytes())
    if i % 150 == 0:
        print(f"frame {i}/{nframes}", flush=True)
proc.stdin.close()
proc.wait()
print("done", out, os.path.getsize(out))
