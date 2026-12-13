"""Transport Party: fifth AI kids video — car, bus, train, plane, boat, bicycle."""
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
BEAT = 60.0 / 128.0
FF = imageio_ffmpeg.get_ffmpeg_exe()
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

RIDES = ["car", "bus", "train", "plane", "boat", "bicycle"]
INFO = {
    "car": ("CAR", "Beep beep!", (226, 58, 62)),
    "bus": ("BUS", "Honk honk!", (240, 190, 40)),
    "train": ("TRAIN", "Choo choo!", (56, 110, 210)),
    "plane": ("PLANE", "Zoom!", (70, 150, 220)),
    "boat": ("BOAT", "Rock, rock!", (240, 130, 50)),
    "bicycle": ("BICYCLE", "Ring ring!", (70, 175, 90)),
}

SCENES = [
    (0.0, 8.5, "intro", None, "vo_01_intro"),
    (8.5, 15.0, "ride", "car", "vo_02_car"),
    (15.0, 21.5, "ride", "bus", "vo_03_bus"),
    (21.5, 27.5, "ride", "train", "vo_04_train"),
    (27.5, 34.0, "ride", "plane", "vo_05_plane"),
    (34.0, 40.0, "ride", "boat", "vo_06_boat"),
    (40.0, 46.0, "ride", "bicycle", "vo_07_bicycle"),
    (46.0, 56.5, "finale", None, "vo_08_finale"),
    (56.5, 64.0, "outro", None, "vo_09_outro"),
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


BG = {"road": load_bg("bg_road", 0.62), "town": load_bg("bg_city_sunset", 0.55)}
META = json.load(open("build/sprites_transport/meta.json"))
STAGE = {n: Image.open(f"build/sprites_transport/{n}_stage.png").convert("RGBA") for n in RIDES}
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


rnd = random.Random(31)
CLOUDS = [(rnd.random(), rnd.uniform(60, 320), rnd.uniform(0.7, 1.5), rnd.uniform(8, 26)) for _ in range(7)]


def clouds(frame, t):
    for cx, cy, sc, sp in CLOUDS:
        x = (cx * W + t * sp) % (W + 400) - 200
        r = 46 * sc
        lay = Image.new("RGBA", (int(r * 5), int(r * 3)), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for j in range(3):
            d.ellipse([j * r * 0.95, r * 0.6, j * r * 0.95 + r * 1.5, r * 1.7],
                      fill=(255, 255, 255, 165))
        frame.alpha_composite(lay, (int(x), int(cy)))


def motion_lines(frame, t, color=(255, 255, 255), alpha=90, n=16):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(n):
        y = 120 + k * 56
        phase = (t * 2.4 + k * 0.37) % 1.0
        x = W - phase * (W + 320)
        ln = 90 + (k % 4) * 40
        d.line([x, y, x + ln, y], fill=color + (alpha,), width=5)
    frame.alpha_composite(lay)


def card(size, color, radius=46):
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius,
                        fill=(255, 255, 255, 250), outline=tuple(color) + (255,), width=14)
    return lay


def render(t, sc):
    start, end, kind, ride, vo = sc
    local = t - start
    bg = BG["town"] if kind in ("finale", "outro") else BG["road"]

    bw, bh = bg.size
    ox = max(0, min((bw - W) / 2 + math.sin(local * 0.5) * 26, bw - W - 1))
    oy = max(0, min((bh - H) / 2 + math.cos(local * 0.4) * 20, bh - H - 1))
    frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))
    clouds(frame, t)
    d = ImageDraw.Draw(frame)

    beat = (t / BEAT) % 1.0
    bounce = abs(math.sin(math.pi * beat))

    road_y = 900          # wheels roughly here in ride scenes

    # ---------------- INTRO
    if kind == "intro":
        s = pop(local, 0.1, 0.6)
        if s > 0:
            outlined(d, (W / 2, 240), "Transport Party", fnt(int(120 * min(s, 1))), (24, 92, 190), w=9)
            outlined(d, (W / 2, 345), "Beep beep! Honk honk! Choo choo!", fnt(int(56 * min(s, 1)), False),
                     (28, 60, 90), w=6)
        # parade along the road, driving left to right
        for i, name in enumerate(RIDES):
            ap = pop(local, 0.7 + i * 0.32, 0.45)
            if ap <= 0:
                continue
            im = sprite(name, int(210 * min(ap, 1)))
            x = -260 + ((local * 260 + i * 330) % (W + 640))
            y = road_y - im.height + 12 * abs(math.sin(math.pi * ((t / BEAT) % 1.0) + i))
            frame.alpha_composite(im, (int(x), int(y)))

    # ---------------- RIDE
    elif kind == "ride":
        name = ride
        title, slogan, color = INFO[name]
        cw = META[name]["content_w_at_560h"]
        # vehicles are wide: fit by width, not height
        target_w = 1040
        hh = int(target_w * 560 / cw)
        ap = pop(local, 0.12, 0.45)
        if ap > 0:
            im = sprite(name, int(hh * min(ap, 1.05)))
            bob = 16 * abs(math.sin(math.pi * beat)) if name != "plane" else 30 * math.sin(local * 2.4)
            # gentle forward drift + tiny tilt
            drift = 40 * math.sin(local * 1.2)
            tilt = math.sin(local * 3) * 3
            im2 = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
            if name == "plane":
                base_y = 300
            elif name == "boat":
                base_y = 620
            else:
                base_y = road_y - im2.height + 10
            cx = W / 2 + drift
            # shadow under grounded vehicles
            if name in ("car", "bus", "train", "bicycle"):
                sw = int(min(im2.width * 0.85, 1100))
                sh = Image.new("RGBA", (sw + 90, 90), (0, 0, 0, 0))
                ImageDraw.Draw(sh).ellipse([45, 20, sw + 45, 74], fill=(30, 40, 30, 80))
                sh = sh.filter(ImageFilter.GaussianBlur(16))
                frame.alpha_composite(sh, (int(cx - sh.width / 2), int(road_y - 40)))
            frame.alpha_composite(im2, (int(cx - im2.width / 2), int(base_y - bob)))
            # wheels/wake motion lines
            if name in ("boat",):
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                dd = ImageDraw.Draw(lay)
                for k in range(5):
                    r = 40 + k * 26 + 8 * math.sin(local * 6 + k)
                    dd.arc([cx - r * 2, base_y + im2.height - 40 - r * 0.5,
                            cx + r * 2, base_y + im2.height + r * 0.5], 200, 340,
                           fill=(255, 255, 255, 170), width=6)
                frame.alpha_composite(lay)
            if name == "plane":
                for k in range(3):
                    cy2 = base_y + im2.height * (0.4 + k * 0.22)
                    d.arc([cx - im2.width * 0.7, cy2 - 90, cx + im2.width * 0.7, cy2 + 90],
                          160, 340, fill=(255, 255, 255, 130), width=7)

        motion_lines(frame, t, alpha=60, n=10)

        cp = pop(local, 0.2, 0.45)
        if cp > 0:
            cs = min(cp, 1.06)
            w2, h2 = int(560 * cs), int(180 * cs)
            if w2 > 10:
                frame.alpha_composite(card((w2, h2), color, 52), (100, int(110 - (cs - 1) * 26)))
                d = ImageDraw.Draw(frame)
                lum = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
                tcol = color if lum < 165 else tuple(int(c * 0.55) for c in color)
                d.text((100 + w2 / 2, 110 + h2 * 0.34), title, font=fnt(int(80 * min(cp, 1))),
                       fill=tcol, anchor="mm")
                d.text((100 + w2 / 2, 110 + h2 * 0.72), slogan, font=fnt(int(38 * min(cp, 1)), False),
                       fill=(80, 90, 100), anchor="mm")

    # ---------------- FINALE: race along the town street
    elif kind == "finale":
        n = len(RIDES)
        for i, name in enumerate(RIDES):
            ap = pop(local, 0.2 + i * 0.22, 0.5)
            if ap <= 0:
                continue
            cw = META[name]["content_w_at_560h"]
            hh = int(250 * 560 / cw * min(ap, 1))
            im = sprite(name, max(60, hh))
            x = 90 + i * 268 + 30 * math.sin(local * 1.1 + i)
            y = (770 - (i % 2) * 96) - im.height + 14 * abs(math.sin(math.pi * beat + i))
            frame.alpha_composite(im, (int(x), int(y)))
        motion_lines(frame, t, alpha=50, n=8)
        cp = pop(local, 1.4, 0.6)
        if cp > 0:
            outlined(d, (W / 2, 170), "Let's race to the sunset!", fnt(int(88 * min(cp, 1))), (255, 226, 120), w=9)

    # ---------------- OUTRO
    else:
        cp = pop(local, 0.1, 0.6)
        if cp > 0:
            outlined(d, (W / 2, 230), "What a fun ride!", fnt(int(100 * min(cp, 1))), (255, 240, 200), w=9)
            outlined(d, (W / 2, 340), "Bye bye, little engines!", fnt(int(52 * min(cp, 1)), False),
                     (230, 225, 255), w=5)
        for i, name in enumerate(RIDES):
            cw = META[name]["content_w_at_560h"]
            im = sprite(name, int(220 * 560 / cw))
            x = 120 + i * 270
            y = 860 - im.height + 12 * math.sin(local * 1.6 + i)
            frame.alpha_composite(im, (int(x), int(y)))

    if local < 0.3:
        frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(105 * (1 - local / 0.3)))))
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


music, msr = read_wav("build/music_transport.wav")
if msr != SR:
    music = rs(music, msr, SR)
total = int(DUR * SR)
mix = np.zeros(total, dtype=np.float32)
m = music[:total]
mix[: len(m)] += m * 0.52

for start, end, kind, ride, vo in SCENES:
    x, sr = read_wav(f"build/vo_transport/{vo}.wav")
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
fo = int(1.4 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)
with wave.open("build/final_audio_transport.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.stack([mix, mix], axis=1) * 32767).astype(np.int16).tobytes())
print("audio ready", DUR)

out = "output/transport_party.mp4"
os.makedirs("output", exist_ok=True)
cmd = [FF, "-y", "-v", "error",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", "build/final_audio_transport.wav",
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
