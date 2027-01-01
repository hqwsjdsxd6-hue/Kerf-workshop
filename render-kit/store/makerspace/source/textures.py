"""Make the flat textures the makerspace uses (pegboard, signs). Run with system python3."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "..", "assets"); os.makedirs(A, exist_ok=True)
BRAND = os.path.join(HERE, "..", "..", "brand")
F = "/usr/share/fonts/truetype/crosextra/"

# pegboard: sawdust board with a 1-inch grid of holes
W, H = 2048, 1024; im = Image.new("RGB", (W, H), (214, 196, 168)); d = ImageDraw.Draw(im)
step = 32
for y in range(step // 2, H, step):
    for x in range(step // 2, W, step):
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(92, 70, 52))
im.save(os.path.join(A, "pegboard.png"))

# shop sign: linen plank with the horizontal logo
sw, sh = 1600, 360
sign = Image.new("RGBA", (sw, sh), (243, 237, 227, 255))
logo = Image.open(os.path.join(BRAND, "logo", "kerf-workshop-horizontal-1200.png")).convert("RGBA")
logo = logo.resize((1320, 220), Image.LANCZOS)
sign.alpha_composite(logo, ((sw - 1320) // 2, (sh - 220) // 2))
ImageDraw.Draw(sign).rectangle([0, 0, sw - 1, sh - 1], outline=(217, 119, 58, 255), width=10)
sign.convert("RGB").save(os.path.join(A, "sign.png"))

# small chalk-style note: "TEST BUILDS" board in navy
nb = Image.new("RGB", (800, 560), (31, 59, 77)); d = ImageDraw.Draw(nb)
d.text((60, 50), "TEST BENCH", font=ImageFont.truetype(F + "Carlito-Bold.ttf", 86), fill=(255, 251, 243))
for i, t in enumerate(["measure twice", "dry fit in 3D", "then cut once"]):
    d.text((70, 190 + i * 100), "\u2022 " + t, font=ImageFont.truetype(F + "Carlito-Regular.ttf", 62), fill=(229, 216, 196))
d.rectangle([0, 0, 799, 559], outline=(123, 74, 46), width=24)
nb.save(os.path.join(A, "board.png"))
print("ok")

# night window: deep blue gradient, stars, a soft moon
import random as _r
_r.seed(5)
nw, nh = 1100, 1000
win = Image.new("RGB", (nw, nh))
px = win.load()
for y in range(nh):
    t = y / nh
    c = (int(18 + 22 * t), int(28 + 34 * t), int(58 + 40 * t))
    for x in range(nw): px[x, y] = c
d = ImageDraw.Draw(win)
for _ in range(140):
    x, y = _r.randrange(nw), _r.randrange(int(nh * 0.75)); s = _r.choice((1, 1, 2, 2, 3))
    d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 246, 225))
for r, a in ((120, 30), (90, 60), (70, 255)):
    col = (255, 240, 205) if a == 255 else (int(18 + 0.9 * a), int(40 + 0.8 * a), int(80 + 0.6 * a))
    d.ellipse([780 - r, 220 - r, 780 + r, 220 + r], fill=col)
# rooftops silhouette along the bottom
for i in range(9):
    x0 = i * 130 - 30; hgt = _r.randrange(120, 230)
    d.polygon([(x0, nh), (x0, nh - hgt), (x0 + 65, nh - hgt - 50), (x0 + 130, nh - hgt), (x0 + 130, nh)], fill=(12, 18, 32))
    if _r.random() < 0.6:
        d.rectangle([x0 + 50, nh - hgt + 30, x0 + 75, nh - hgt + 60], fill=(240, 190, 110))
win.save(os.path.join(A, "night_window.png"))

# sketch paper: linen sheet with a pencil sketch of a planter and a few notes
sp = Image.new("RGB", (900, 640), (248, 243, 232)); d = ImageDraw.Draw(sp)
for y in range(60, 640, 40): d.line([(0, y), (900, y)], fill=(214, 226, 236), width=2)
g = (70, 66, 62)
d.line([(220, 220), (640, 220), (640, 420), (220, 420), (220, 220)], fill=g, width=5)
d.line([(220, 220), (300, 160), (720, 160), (640, 220)], fill=g, width=5)
d.line([(720, 160), (720, 360), (640, 420)], fill=g, width=5)
for x0 in (240, 600):
    d.line([(x0, 420), (x0 + 10, 540)], fill=g, width=6); d.line([(x0 + 30, 420), (x0 + 22, 540)], fill=g, width=6)
d.line([(220, 320), (640, 320)], fill=g, width=3)
d.line([(220, 580), (640, 580)], fill=(217, 119, 58), width=4)
d.text((360, 590), "27 in.", font=ImageFont.truetype(F + "Carlito-Bold.ttf", 34), fill=(217, 119, 58))
d.text((60, 60), "next build?", font=ImageFont.truetype(F + "Carlito-Italic.ttf", 44), fill=g)
sp.save(os.path.join(A, "sketch.png"))
print("night ok")
