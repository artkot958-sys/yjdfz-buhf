"""Remove plain white backgrounds from generated character art and build RGBA sprites."""
import os
import cv2
import numpy as np
from PIL import Image

SRC = "assets"
OUT = "build/sprites"
os.makedirs(OUT, exist_ok=True)

NAMES = ["cow", "pig", "chicken", "sheep", "duck", "horse"]


def cutout(path):
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    h, w = bgr.shape[:2]
    # Flood fill from all border pixels to find the connected background.
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flood = bgr.copy()
    seeds = []
    for x in range(0, w, 6):
        seeds.append((x, 0))
        seeds.append((x, h - 1))
    for y in range(0, h, 6):
        seeds.append((0, y))
        seeds.append((w - 1, y))
    for s in seeds:
        if mask[s[1] + 1, s[0] + 1]:
            continue
        cv2.floodFill(flood, mask, s, (0, 0, 0),
                      loDiff=(18, 18, 18), upDiff=(18, 18, 18),
                      flags=8 | cv2.FLOODFILL_MASK_ONLY | (255 << 8) | cv2.FLOODFILL_FIXED_RANGE)
    bg = mask[1:-1, 1:-1] > 0
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # Soften the edge a touch so the sprite does not look jagged.
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    # Trim to content bounding box (keeps the shadow-free sprite tight).
    ys, xs = np.where(alpha > 30)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    pad = 4
    y0, x0 = max(0, y0 - pad), max(0, x0 - pad)
    y1, x1 = min(h, y1 + pad), min(w, x1 + pad)
    return rgba[y0:y1, x0:x1]


def hero_bottom(cut):
    """Return the alpha image flipped so opaque pixels sit on the bottom edge."""
    a = cut[:, :, 3]
    cols = np.where(a.max(axis=0) > 40)[0]
    rows = np.where(a.max(axis=1) > 40)[0]
    sub = cut[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
    ah, aw = sub.shape[:2]
    s = 560 / ah
    new_w = max(1, int(aw * s))
    x0 = max(0, (new_w - 1300) // 2) if new_w > 1300 else 0
    img = Image.fromarray(cv2.cvtColor(sub, cv2.COLOR_BGRA2RGBA)).resize((new_w, 560), Image.LANCZOS)
    if new_w > 1300:
        img = img.crop((x0, 0, x0 + 1300, 560))
    canvas = Image.new("RGBA", (1300, 640), (0, 0, 0, 0))
    canvas.alpha_composite(img, ((1300 - img.width) // 2, 640 - img.height))
    return canvas


if __name__ == "__main__":
    import json
    meta = {}
    for n in NAMES:
        cut = cutout(f"{SRC}/{n}.png")
        cv2.imwrite(f"{OUT}/{n}.png", cut)
        hero_bottom(cut).save(f"{OUT}/{n}_stage.png")
        h, w = cut.shape[:2]
        meta[n] = {"content_w_at_560h": w * 560.0 / h}
        print(n, cut.shape)
    json.dump(meta, open(f"{OUT}/meta.json", "w"), indent=1)
