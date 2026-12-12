"""Build RGBA sprites for the fruit video (reuses the white-background cutout logic)."""
import importlib.util
import json
import os

import cv2

spec = importlib.util.spec_from_file_location("cutout", os.path.join(os.path.dirname(__file__), "cutout.py"))
co = importlib.util.module_from_spec(spec)
spec.loader.exec_module(co)

OUT = "build/sprites_fruit"
os.makedirs(OUT, exist_ok=True)
NAMES = ["apple", "banana", "orange", "strawberry", "grapes", "watermelon", "blender", "smoothie_glass"]

meta = {}
for n in NAMES:
    cut = co.cutout(f"assets/{n}.png")
    cv2.imwrite(f"{OUT}/{n}.png", cut)
    co.hero_bottom(cut).save(f"{OUT}/{n}_stage.png")
    h, w = cut.shape[:2]
    meta[n] = {"content_w_at_560h": w * 560.0 / h}
    print(n, cut.shape)
json.dump(meta, open(f"{OUT}/meta.json", "w"), indent=1)
