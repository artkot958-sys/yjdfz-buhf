"""Cut out ocean animal sprites from white-background art."""
import importlib.util, json, os
import cv2

spec = importlib.util.spec_from_file_location("cutout", os.path.join(os.path.dirname(__file__), "cutout.py"))
co = importlib.util.module_from_spec(spec); spec.loader.exec_module(co)

OUT = "build/sprites_space"; os.makedirs(OUT, exist_ok=True)
NAMES = ["rocket", "astronaut", "alien", "star", "planet", "moonfriend"]
meta = {}
for n in NAMES:
    cut = co.cutout(f"assets/{n}.png")
    cv2.imwrite(f"{OUT}/{n}.png", cut)
    co.hero_bottom(cut).save(f"{OUT}/{n}_stage.png")
    h, w = cut.shape[:2]
    meta[n] = {"content_w_at_560h": w * 560.0 / h}
    print(n, cut.shape)
json.dump(meta, open(f"{OUT}/meta.json", "w"), indent=1)
