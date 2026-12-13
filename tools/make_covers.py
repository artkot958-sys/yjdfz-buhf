"""Build YouTube-ready 1280x720 thumbnails with bold titles for both videos."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
W, H = 1280, 720


def font(sz):
    return ImageFont.truetype(FB, sz)


def text_block(img, lines, y0, colors, shadows=True, sizes=(96, 96)):
    d = ImageDraw.Draw(img)
    y = y0
    for i, line in enumerate(lines):
        f = font(sizes[i] if i < len(sizes) else sizes[-1])
        tw = d.textlength(line, font=f)
        x = (W - tw) / 2
        if shadows:
            for dx, dy in [(-6, 6), (6, 6), (0, 8)]:
                d.text((x + dx, y + dy), line, font=f, fill=(0, 0, 0, 140))
        d.text((x, y), line, font=f, fill=colors[i], stroke_width=8,
               stroke_fill=(255, 255, 255))
        y += (sizes[i] if i < len(sizes) else sizes[-1]) + 14
    return y


def band(img, y1=330, alpha=150):
    """Translucent header band so titles stay readable over busy backgrounds."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, W, y1], fill=(18, 26, 40, alpha))
    return Image.alpha_composite(img.convert("RGBA"), ov)


# ---------------- 1) farm ----------------
farm = Image.open("output/thumbnail.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
farm = band(farm)
text_block(farm, ["FARM DANCE", "PARTY"], 22, [(255, 232, 96), (255, 255, 255)], sizes=(104, 104))
d = ImageDraw.Draw(farm)
d.rounded_rectangle([W / 2 - 300, 246, W / 2 + 300, 316], radius=36,
                    fill=(255, 120, 180, 245), outline=(255, 255, 255), width=7)
sub = "MOO • OINK • CLUCK • NEIGH"
f = font(37)
d.text((W / 2, 281), sub, font=f, fill=(255, 255, 255), anchor="mm")
farm.convert("RGB").save("output/cover_farm.jpg", quality=92)
print("cover_farm.jpg")

# ---------------- 2) fruit ----------------
fr = Image.open("output/fruit_thumbnail.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
fr = band(fr, 320, 165)
text_block(fr, ["FRUIT COUNTING", "PARTY"], 20, [(255, 214, 70), (255, 255, 255)], sizes=(80, 100))
d = ImageDraw.Draw(fr)
d.rounded_rectangle([W / 2 - 285, 238, W / 2 + 285, 306], radius=34,
                    fill=(232, 62, 84, 245), outline=(255, 255, 255), width=7)
sub = "1 2 3 4 5 6  •  LEARN & COUNT"
f = font(34)
d.text((W / 2, 272), sub, font=f, fill=(255, 255, 255), anchor="mm")
fr.convert("RGB").save("output/cover_fruit.jpg", quality=92)
print("cover_fruit.jpg")


# ---------------- 3) ocean ----------------
oc = Image.open("output/ocean_thumbnail.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
oc = band(oc, 330, 236)
text_block(oc, ["OCEAN DANCE", "PARTY"], 22, [(120, 220, 255), (255, 255, 255)], sizes=(104, 104))
d = ImageDraw.Draw(oc)
d.rounded_rectangle([W / 2 - 310, 248, W / 2 + 310, 314], radius=34,
                    fill=(30, 130, 210, 250), outline=(255, 255, 255), width=7)
sub = "FISH • OCTOPUS • CRAB • TURTLE"
f = font(30)
d.text((W / 2, 281), sub, font=f, fill=(255, 255, 255), anchor="mm")
oc.convert("RGB").save("output/cover_ocean.jpg", quality=92)
print("cover_ocean.jpg")


# ---------------- 4) space ----------------
sp = Image.open("output/space_thumbnail.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
sp = band(sp, 336, 246)
text_block(sp, ["SPACE DANCE", "PARTY"], 22, [(190, 225, 255), (255, 255, 255)], sizes=(104, 104))
d = ImageDraw.Draw(sp)
d.rounded_rectangle([W / 2 - 330, 250, W / 2 + 330, 316], radius=33,
                    fill=(246, 140, 40, 255), outline=(255, 255, 255), width=7)
sub = "ROCKET • ASTRONAUT • ALIEN • STAR"
f = font(29)
d.text((W / 2, 280), sub, font=f, fill=(255, 255, 255), anchor="mm")
sp.convert("RGB").save("output/cover_space.jpg", quality=92)
print("cover_space.jpg")


# ---------------- 5) transport ----------------
tp = Image.open("output/transport_thumbnail.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
tp = band(tp, 330, 240)
text_block(tp, ["TRANSPORT", "PARTY"], 22, [(255, 236, 120), (255, 255, 255)], sizes=(104, 104))
d = ImageDraw.Draw(tp)
d.rounded_rectangle([W / 2 - 320, 248, W / 2 + 320, 314], radius=33,
                    fill=(30, 110, 200, 255), outline=(255, 255, 255), width=7)
sub = "CAR • BUS • TRAIN • PLANE • BOAT"
f = font(28)
d.text((W / 2, 280), sub, font=f, fill=(255, 255, 255), anchor="mm")
tp.convert("RGB").save("output/cover_transport.jpg", quality=92)
print("cover_transport.jpg")
