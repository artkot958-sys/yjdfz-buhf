"""Build the farm dance-party video: animated sprites + voiceover + synth music -> mp4."""
import os
import subprocess
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import imageio_ffmpeg

SR = 48000
W, H = 1920, 1080
FPS = 30
BEAT = 0.5                      # 120 BPM
BAR = 2.0
FF = imageio_ffmpeg.get_ffmpeg_exe()

FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def fnt(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


# --------------------------------------------------------------------------
# scenes
# --------------------------------------------------------------------------
# (start, end, background, animal, caption, voiceover, color)
SCENES = [
    (0.0, 8.0, "day", None, "Welcome to the Farm!", "vo_01_intro", (255, 224, 88)),
    (8.0, 15.0, "day", "cow", "The Cow says MOO!", "vo_02_cow", (255, 168, 201)),
    (15.0, 22.0, "day", "pig", "The Pig says OINK!", "vo_03_pig", (255, 138, 178)),
    (22.0, 29.0, "day", "chicken", "The Chicken says CLUCK!", "vo_04_chicken", (255, 214, 92)),
    (29.0, 36.0, "day", "sheep", "The Sheep says BAA!", "vo_05_sheep", (186, 231, 255)),
    (36.0, 43.0, "day", "duck", "The Duck says QUACK!", "vo_06_duck", (255, 232, 122)),
    (43.0, 50.0, "day", "horse", "The Horse says NEIGH!", "vo_07_horse", (255, 186, 140)),
    (50.0, 60.0, "day", None, "Everybody Dance!", "vo_08_group", (255, 140, 200)),
    (60.0, 68.0, "sunset", None, "Great job, little dancers!", "vo_09_outro", (255, 210, 140)),
    (68.0, 72.0, "sunset", None, "", None, (255, 210, 140)),
]
DUR = SCENES[-1][1]

ANIMALS = ["cow", "pig", "chicken", "sheep", "duck", "horse"]


def load_bg(kind):
    path = "assets/bg_farm_day.png" if kind == "day" else "assets/bg_farm_sunset.png"
    im = Image.open(path).convert("RGB")
    # cover-resize to 16:9
    scale = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    left = (im.width - W) // 2
    top = int((im.height - H) * 0.62)     # keep the sky, crop the bottom grass
    top = min(top, im.height - H)
    return im.crop((left, top, left + W, top + H)).convert("RGBA")


def load_bg_big(kind):
    path = "assets/bg_farm_day.png" if kind == "day" else "assets/bg_farm_sunset.png"
    im = Image.open(path).convert("RGB")
    scale = max(W * 1.07 / im.width, H * 1.07 / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    left = (im.width - W - 70) // 2
    top = int((im.height - H - 70) * 0.62)
    top = max(0, min(top, im.height - int(H * 1.07)))
    return im.crop((left, top, left + int(W * 1.07), top + int(H * 1.07))).convert("RGBA")


BG = {"day": load_bg_big("day"), "sunset": load_bg_big("sunset")}
SPRITE_CACHE = {}


def cached_sprite(name, h):
    key = (name, h)
    if key not in SPRITE_CACHE:
        base = STAGE[name]
        w = max(1, int(base.width * h / base.height))
        if len(SPRITE_CACHE) > 220:
            SPRITE_CACHE.clear()
        SPRITE_CACHE[key] = base.resize((w, h), Image.BILINEAR)
    return SPRITE_CACHE[key]


def load_stage(name):
    return Image.open(f"build/sprites/{name}_stage.png").convert("RGBA")


STAGE = {n: load_stage(n) for n in ANIMALS}
META = __import__("json").load(open("build/sprites/meta.json"))


# --------------------------------------------------------------------------
# drawing helpers
# --------------------------------------------------------------------------
def text_with_outline(draw, xy, text, font, fill, outline=(255, 255, 255), width=6, anchor="mm"):
    for dx in range(-width, width + 1, 2):
        for dy in range(-width, width + 1, 2):
            if dx * dx + dy * dy <= width * width:
                draw.text((xy[0] + dx, xy[1] + dy), text, font=font, fill=outline, anchor=anchor)
    draw.text(xy, text, font=font, fill=fill, anchor=anchor)


def pop_scale(t, start, dur=0.45):
    """Elastic pop-in scale factor."""
    u = (t - start) / dur
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2 + 0.0  # ~overshoot


def make_border(color, alpha=255):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = tuple(color) + (alpha,)
    t = 18
    d.rectangle([0, 0, W, t], fill=c)
    d.rectangle([0, H - t, W, H], fill=c)
    d.rectangle([0, 0, t, H], fill=c)
    d.rectangle([W - t, 0, W, H], fill=c)
    return layer


BORDERS = {}


def border_for(color):
    key = tuple(color)
    if key not in BORDERS:
        BORDERS[key] = make_border(color, 150)
    return BORDERS[key]


def draw_note(draw, x, y, size, color, rot=0.0):
    """Simple eighth-note glyph."""
    layer = Image.new("RGBA", (int(size * 2), int(size * 2.4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w = size * 0.28
    d.ellipse([0, size * 1.5, size * 0.75, size * 2.0], fill=color)
    d.rectangle([size * 0.62, size * 0.2, size * 0.62 + w, size * 1.8], fill=color)
    d.polygon([(size * 0.62 + w, size * 0.2), (size * 1.35, size * 0.55),
               (size * 1.35, size * 0.95), (size * 0.62 + w, size * 0.62)], fill=color)
    layer = layer.rotate(rot, resample=Image.BICUBIC, expand=False)
    return layer


def composite_note(frame, cx, cy, size, color, rot, alpha_scale=1.0):
    note = draw_note(None, 0, 0, size, color, rot)
    if alpha_scale < 1.0:
        a = note.getchannel("A").point(lambda v: int(v * alpha_scale))
        note.putalpha(a)
    frame.alpha_composite(note, (int(cx - note.width / 2), int(cy - note.height / 2)))


# --------------------------------------------------------------------------
# per-frame renderer
# --------------------------------------------------------------------------
NOTES_COLORS = [(255, 255, 255), (255, 240, 140), (255, 190, 220), (190, 235, 255)]


def render(t, scene, idx):
    start, end, bgname, animal, caption, vo, color = scene
    local = t - start
    bg = BG[bgname]

    # --- slow ken-burns drift on the background (pre-scaled, cheap crop)
    bw, bh = bg.size
    ox = (bw - W) / 2 + np.sin(local * 0.7) * 30
    oy = (bh - H) / 2 + np.cos(local * 0.55) * 24
    ox = max(0, min(ox, bw - W - 1))
    oy = max(0, min(oy, bh - H - 1))
    frame = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))

    # --- floating clouds / sparkles in the sky
    d = ImageDraw.Draw(frame)
    for k in range(3):
        cx = ((local * 40 + k * 700) % (W + 400)) - 200
        cy = 110 + k * 70
        r = 46 + 8 * np.sin(local * 2 + k)
        for j in range(3):
            d.ellipse([cx + j * r * 0.9, cy - r * 0.4, cx + j * r * 0.9 + r * 1.5, cy + r * 0.7],
                      fill=(255, 255, 255, 120))

    # --- bouncing music notes
    for k in range(6):
        ph = local * 1.6 + k * 1.05
        nx = (k * 337 + 160) % W
        ny = 220 + 190 * abs(np.sin(ph))
        size = 40 + 14 * np.sin(ph)
        rot = np.sin(ph) * 18
        composite_note(frame, nx, ny, size, NOTES_COLORS[k % 4], rot,
                       alpha_scale=0.55 + 0.4 * abs(np.sin(ph)))

    # --- confetti
    for k in range(26):
        sp = 120 + (k % 5) * 55
        px = (k * 179 + local * sp * 0.35) % W
        py = (k * 311 + local * sp) % (H + 80) - 40
        c = NOTES_COLORS[k % 4] + (230,)
        w2 = 16 if k % 3 else 12
        d.rectangle([px, py, px + w2, py + 26], fill=c)

    # --- the animal
    if animal:
        hero = STAGE[animal]
        s = pop_scale(local, 0.15, 0.5)
        if s > 0:
            # dance: bounce on the beat + sway
            beat_phase = (local / BEAT) % 1.0
            bounce = abs(np.sin(np.pi * beat_phase)) * 46
            sway = np.sin(local * 2 * np.pi / (BEAT * 2)) * 9
            cw = META[animal]["content_w_at_560h"]
            base_scale = min(760 / 560.0, 1180.0 / cw)     # canvas px per stage px
            scale = min(s * (1 + 0.03 * np.sin(np.pi * beat_phase)), 1.06)
            hh = int(640 * base_scale * scale)
            hh = max(2, hh - hh % 6)
            spr = cached_sprite(animal, hh)
            spr = spr.rotate(sway * 0.6, resample=Image.BICUBIC, expand=True)
            # soft shadow on the grass
            sw = int(min(spr.width * 0.62, 900))
            shadow = Image.new("RGBA", (sw + 80, 80), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shadow)
            sd.ellipse([40, 16, sw + 40, 66], fill=(34, 66, 26, 70))
            shadow = shadow.filter(ImageFilter.GaussianBlur(14))
            gy = H - 52
            frame.alpha_composite(shadow, ((W - shadow.width) // 2, gy - 30))
            frame.alpha_composite(spr, ((W - spr.width) // 2, int(gy - spr.height + 6 - bounce)))

    # --- caption bubble
    if caption:
        font = fnt(96)
        tw = d.textlength(caption, font=font)
        bob = 10 * np.sin(local * 3.0)
        top = 74 + bob
        pad_x, pad_y = 56, 34
        box = [W / 2 - tw / 2 - pad_x, top, W / 2 + tw / 2 + pad_x, top + 160 + pad_y]
        bubble = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bubble)
        bd.rounded_rectangle(box, radius=54, fill=tuple(color) + (240,),
                             outline=(255, 255, 255, 255), width=9)
        frame.alpha_composite(bubble)
        d2 = ImageDraw.Draw(frame)
        cx = W / 2
        d2.polygon([(cx - 34, box[3] - 2), (cx + 34, box[3] - 2), (cx, box[3] + 40)],
                   fill=tuple(color) + (240,))
        text_with_outline(d2, (cx, box[1] + 80), caption, font, (52, 40, 60),
                          outline=(255, 255, 255), width=5)

    # --- dance floor spotlight
    if animal and local < 1.0:
        flash = int(120 * (1 - local))
        frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, flash)))

    # --- title / group scenes: show all six animals in a line-up
    if not animal:
        lineup = STAGE_ORDER
        n = len(lineup)
        spacing = W // (n + 1)
        limit = 1 if len(lineup) == 6 else 1
        for i, name in enumerate(lineup):
            app = pop_scale(local, 0.35 + i * 0.28, 0.5)
            if app <= 0:
                continue
            h2 = int(560 * app)
            h2 = max(2, h2 - h2 % 6)
            im = cached_sprite(name, h2)
            ph = local * 2 * np.pi / (BEAT * 2) + i * 0.9
            bounce = abs(np.sin(np.pi * ((local / BEAT) % 1.0) + i * 0.6)) * 40
            im = im.rotate(np.sin(ph) * 7, resample=Image.BICUBIC, expand=True)
            frame.alpha_composite(im, (spacing * (i + 1) - im.width // 2,
                                       int(H - 80 - im.height - bounce)))

    frame.alpha_composite(border_for(color))
    return frame.convert("RGB")


STAGE_ORDER = ANIMALS


# --------------------------------------------------------------------------
# audio: music + voiceover mix
# --------------------------------------------------------------------------
def read_wav_mono(path, stereo=False):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def resample(x, sr_in, sr_out):
    n = int(len(x) * sr_out / sr_in)
    xi = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    return xi


music, msr = read_wav_mono("build/music.wav")
if msr != SR:
    music = resample(music, msr, SR)
total = int(DUR * SR)
mix = np.zeros(total, dtype=np.float32)
m = music[:total]
mix[: len(m)] = m * 0.55

for start, end, bgname, animal, caption, vo, color in SCENES:
    if not vo:
        continue
    x, sr = read_wav_mono(f"build/vo/{vo}.wav")
    if sr != SR:
        x = resample(x, sr, SR)
    # duck the music under the voice
    at = int((start + 0.35) * SR)
    seg = int(len(x)) + int(0.2 * SR)
    lo, hi = at, min(total, at + seg)
    mix[lo:hi] *= np.linspace(1.0, 0.45, hi - lo) if hi > lo else 1.0
    # restore ducking after the line
    r0, r1 = hi, min(total, hi + int(0.6 * SR))
    if r1 > r0:
        mix[r0:r1] *= np.linspace(0.45, 1.0, r1 - r0)
    x = x / max(1e-6, np.max(np.abs(x))) * 0.92
    # tiny fade in/out on the voice clip
    fi = int(0.01 * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    fo = int(0.03 * SR)
    x[-fo:] *= np.linspace(1, 0, fo)
    j = min(total, at + len(x))
    mix[at:j] += x[: j - at]

mix = np.tanh(mix * 1.05)
mix /= max(1e-6, np.max(np.abs(mix))) 
mix *= 0.95
fo = int(1.2 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)
pcm = (np.stack([mix, mix], axis=1) * 32767).astype(np.int16)
with wave.open("build/final_audio.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("audio mixed", DUR)

# --------------------------------------------------------------------------
# video encode: pipe raw frames into ffmpeg
# --------------------------------------------------------------------------
out = "output/farm_dance_party.mp4"
os.makedirs("output", exist_ok=True)
cmd = [FF, "-y", "-v", "error",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", "build/final_audio.wav",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
nframes = int(DUR * FPS)
prev_scene = None
frames = []
for i in range(nframes):
    t = i / FPS
    idx = 0
    for k, sc in enumerate(SCENES):
        if sc[0] <= t < sc[1]:
            idx = k
            break
    else:
        idx = len(SCENES) - 1
    scene = SCENES[idx]
    if idx != prev_scene:
        prev_scene = idx
    fr = render(t, scene, idx)
    proc.stdin.write(np.asarray(fr, dtype=np.uint8).tobytes())
    if i % 150 == 0:
        print(f"frame {i}/{nframes}", flush=True)
proc.stdin.close()
proc.wait()
print("done", out, os.path.getsize(out))
