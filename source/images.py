"""Copy product thumbnails and diary covers into site/img as small JPEGs.
Run: python3 source/images.py  (from store/site)"""
import json, os, sys
from PIL import Image
STORE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = os.path.join(STORE, "site")
data = json.load(open(os.path.join(SITE, "data", "kerf.json")))
os.makedirs(os.path.join(SITE, "img"), exist_ok=True)
def out(src, name, size, crop=None):
    im = Image.open(os.path.join(STORE, src)).convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0]*w), int(crop[1]*h), int(crop[2]*w), int(crop[3]*h)))
    im.thumbnail(size)
    dst = os.path.join(SITE, "img", name)
    im.save(dst, "JPEG", quality=84, optimize=True, progressive=True)
    return os.path.getsize(dst)
for p in data["products"] + data["coming"]:
    print(p["img"], out(p["src"], p["img"], (480, 480)))
for e in data["diary"]:
    print(e["img"], out(e["src"], e["img"], (720, 405), e.get("crop")))
