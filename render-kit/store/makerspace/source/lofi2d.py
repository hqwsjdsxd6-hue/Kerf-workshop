"""Kerf's night shift: a flat, illustrated 2D lo-fi loop (60 s, seamless) drawn with PIL.
Foreground desk (lamp, steaming mug, open sketchbook, plant), Kerf at the bench behind it drawing plans,
fetching a board, measuring, sawing, sanding, putting it away and loading the 3D printer; snow past the window.
Animated on 12 fps like hand-drawn animation; output is doubled to 24 fps.
python3 lofi2d.py <out_dir> [--frames 0,120,400] [--all]
"""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = os.path.join(HERE, "..", "..", "brand")
F = "/usr/share/fonts/truetype/crosextra/"
W, H = 1080, 1920
S = 2                        # supersampling for anti-aliased shapes
FPS = 12
N = 60 * FPS                 # 720 drawings, seamless
TAU = 2 * math.pi
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)


def C(h, a=255):
    h = h.lstrip("#"); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


NAVY, ORANGE, MUSTARD, WALNUT, WALNUT_D = C("1F3B4D"), C("D9773A"), C("E0A93B"), C("7B4A2E"), C("5E3721")
INK = C("2B2520")
WALL_T, WALL_B = C("262B48"), C("3A3652")
WOOD_L, WOOD_M, WOOD_D = C("C99A66"), C("A9794A"), C("7E5432")
WARM = C("FFC57A")


def per(f, cycles, phase=0.0):
    return math.sin(TAU * (cycles * f / N + phase))


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return a + (b - a) * u


def canvas(w=W, h=H, col=(0, 0, 0, 0)): return Image.new("RGBA", (w * S, h * S), col)


def down(im): return im.resize((im.width // S, im.height // S), Image.LANCZOS)


def sc(pts): return [(x * S, y * S) for x, y in pts]


def vgrad(w, h, top, bot):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, float)[None, None, :]; b = np.array(bot, float)[None, None, :]
    arr = (a + (b - a) * t) * np.ones((1, w, 1))
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def radial(w, h, cx, cy, r, col, power=1.6):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** power
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = col[:3]; arr[..., 3] = (a * col[3]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def poly(d, pts, fill, outline=None, width=0):
    d.polygon(sc(pts), fill=fill, outline=outline, width=width * S if width else 0)


def rect(d, x0, y0, x1, y1, fill, r=0, outline=None, width=0):
    if r: d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=fill, outline=outline, width=width * S)
    else: d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, outline=outline, width=width * S)


def circle(d, x, y, r, fill, outline=None, width=0):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill, outline=outline, width=width * S)


def line(d, pts, fill, width):
    d.line(sc(pts), fill=fill, width=int(width * S), joint="curve")
    for p in (pts[0], pts[-1]): circle(d, p[0], p[1], width / 2, fill)


# ======================================================================= layout
BENCH_TOP = 995              # y of the bench's top surface (front edge at 1030)
WIN = (80, 300, 470, 790)    # back-wall window
KERF_Y = 830                 # Kerf's body centre
KERF_W = 390
STATIONS = dict(draw=320, crate=250, saw=520, sand=470, printer=735, home=320)
PAPER = (330, 975, 500, 1002)
CRATE = (40, 900, 190, 1002)
BOARD = (300, 985, 820, 1000)   # on the bench top when placed
CUT_X = 650
DESK_UP = 120
PRN = (840, 760, 1030, 1000)    # printer box

# ======================================================================= static layers
def draw_background():
    im = vgrad(W * S, H * S, WALL_T, WALL_B)
    d = ImageDraw.Draw(im)
    # floor
    rect(d, 0, 1130, W, H, C("1E1A2A"))
    # window: sky, moon, stars, rooftops (the glass; frame drawn later over the snow)
    x0, y0, x1, y1 = WIN
    sky = vgrad((x1 - x0) * S, (y1 - y0) * S, C("16213F"), C("33456E"))
    im.alpha_composite(sky, (x0 * S, y0 * S))
    rnd = random.Random(3)
    for _ in range(70):
        x, y = rnd.uniform(x0 + 8, x1 - 8), rnd.uniform(y0 + 8, y0 + (y1 - y0) * 0.7)
        circle(d, x, y, rnd.choice((1.2, 1.5, 2.2)), C("FFF4DD", rnd.randint(140, 255)))
    mx, my = x1 - 95, y0 + 95
    im.alpha_composite(radial(W * S, H * S, mx * S, my * S, 120 * S, C("9FB6E0", 90)))
    circle(d, mx, my, 42, C("FFF0CF"))
    circle(d, mx + 14, my - 10, 9, C("EEDDB8")); circle(d, mx - 12, my + 12, 6, C("EEDDB8"))
    hx = x0
    while hx < x1:
        bw = rnd.randint(60, 100); bh = rnd.randint(90, 170)
        poly(d, [(hx, y1), (hx, y1 - bh), (hx + bw / 2, y1 - bh - 40), (hx + bw, y1 - bh), (hx + bw, y1)], C("0F1626"))
        if rnd.random() < 0.7:
            rect(d, hx + bw * 0.35, y1 - bh + 25, hx + bw * 0.6, y1 - bh + 50, C("F6C06F"))
        # snow on the roofs
        line(d, [(hx + 2, y1 - bh - 2), (hx + bw / 2, y1 - bh - 42), (hx + bw - 2, y1 - bh - 2)], C("DDE6F5"), 5)
        hx += bw + rnd.randint(-5, 10)
    # pegboard with tool silhouettes
    px0, py0, px1, py1 = 545, 360, 1040, 700
    rect(d, px0, py0, px1, py1, C("6E5A48"))
    for yy in range(py0 + 14, py1 - 6, 24):
        for xx in range(px0 + 14, px1 - 6, 24):
            circle(d, xx, yy, 2.5, C("4A3B30"))
    rect(d, px0 - 8, py0 - 10, px1 + 8, py0 + 2, WOOD_M); rect(d, px0 - 8, py1 - 2, px1 + 8, py1 + 10, WOOD_M)
    # hand saw
    poly(d, [(580, 430), (760, 445), (760, 480), (580, 470)], C("AEB8BE"))
    rect(d, 555, 425, 600, 480, WOOD_L, r=10)
    # mallet, square, clamps, chisels
    rect(d, 800, 410, 860, 445, WOOD_L, r=6); rect(d, 822, 445, 838, 560, WOOD_M, r=4)
    rect(d, 890, 420, 1000, 432, C("AEB8BE")); rect(d, 890, 420, 904, 500, WOOD_D)
    for i in range(3):
        x = 900 + i * 42
        rect(d, x, 540, x + 6, 665, C("AEB8BE")); rect(d, x, 540, x + 30, 555, ORANGE, r=3); rect(d, x, 640, x + 30, 655, ORANGE, r=3)
    for i in range(4):
        x = 600 + i * 38
        rect(d, x, 560, x + 12, 610, WOOD_L, r=4); rect(d, x + 3, 610, x + 9, 650, C("AEB8BE"))
    # shelf with plants and printed bits above the pegboard
    rect(d, 560, 265, 1040, 280, WOOD_M)
    for i, (x, col) in enumerate(((600, C("C0673F")), (660, C("E5D8C4")), (980, C("C0673F")))):
        poly(d, [(x - 22, 265), (x + 22, 265), (x + 18, 225), (x - 18, 225)], col)
        if col[0] == 0xC0:
            for k in range(5):
                a = -1.2 + k * 0.6
                poly(d, [(x, 228), (x + 30 * math.sin(a) - 6, 228 - 40 * math.cos(a)), (x + 30 * math.sin(a) + 6, 228 - 40 * math.cos(a))], C("5E8F45"))
    for x, col in ((720, NAVY), (760, MUSTARD), (800, ORANGE)):
        poly(d, [(x - 14, 265), (x + 14, 265), (x + 14, 240), (x, 232), (x - 14, 240)], col)
    # shop sign
    try:
        logo = Image.open(os.path.join(BRAND, "logo", "kerf-workshop-horizontal-1200.png")).convert("RGBA")
        plate = canvas(360, 74); pd = ImageDraw.Draw(plate); rect(pd, 0, 0, 359, 73, C("EFE6D6"), r=8, outline=ORANGE, width=3)
        lg = logo.resize((320 * S, int(320 * S * logo.height / logo.width)), Image.LANCZOS)
        plate.alpha_composite(lg, (20 * S, (74 * S - lg.height) // 2))
        im.alpha_composite(plate, (680 * S, 165 * S))
    except Exception:
        pass
    # pendant lamp: cord and shade (glow is a separate, flickering layer)
    line(d, [(520, 0), (520, 150)], C("151515"), 4)
    poly(d, [(465, 215), (575, 215), (540, 150), (500, 150)], NAVY)
    circle(d, 520, 218, 16, C("FFE2A8"))
    # bench legs and lower shelf, behind the desk
    for x in (60, 1010):
        rect(d, x, 1030, x + 40, 1400, WOOD_D)
    rect(d, 60, 1300, 1050, 1325, WOOD_M)
    return down(im)


def draw_bench():
    im = canvas(); d = ImageDraw.Draw(im)
    poly(d, [(20, BENCH_TOP), (1060, BENCH_TOP), (1075, 1030), (5, 1030)], WOOD_L)
    rnd = random.Random(8)
    for k in range(9):                                     # grain lines on the top
        y = BENCH_TOP + 3 + k * 3.6
        line(d, [(30 + rnd.uniform(0, 60), y), (1040 - rnd.uniform(0, 60), y + rnd.uniform(-1, 1))], C("B9895A", 150), 1.2)
    rect(d, 5, 1030, 1075, 1110, WOOD_M)
    line(d, [(5, 1031), (1075, 1031)], C("E0B888"), 3)
    for k in range(4):
        line(d, [(20, 1050 + k * 14), (1060, 1052 + k * 14)], C("94673F", 120), 1.5)
    # plan paper
    poly(d, [(PAPER[0], PAPER[3]), (PAPER[2], PAPER[3]), (PAPER[2] - 8, PAPER[1]), (PAPER[0] + 8, PAPER[1])], C("F4EEDF"))
    for k in range(3):
        line(d, [(PAPER[0] + 25, PAPER[1] + 6 + k * 6), (PAPER[2] - 30 - k * 20, PAPER[1] + 6 + k * 6)], C("6B6660"), 1.4)
    # crate with board ends sticking up (same every frame, so the loop holds)
    x0, y0, x1, y1 = CRATE
    for k in range(4):
        rect(d, x0 + 18 + k * 30, y0 - 95 + (k % 2) * 14, x0 + 40 + k * 30, y0 + 10, C("D19A6A"), outline=C("94573A"), width=1)
    rect(d, x0, y0, x1, y1, WOOD_D, r=4)
    for k in range(3): line(d, [(x0 + 6, y0 + 18 + k * 30), (x1 - 6, y0 + 18 + k * 30)], C("5A3A22"), 3)
    # 3D printer frame on the right end
    px0, py0, px1, py1 = PRN
    rect(d, px0, py1 - 30, px1, py1, C("2E2F31"), r=4)
    rect(d, px0 + 8, py0, px0 + 22, py1 - 30, C("2E2F31")); rect(d, px1 - 22, py0, px1 - 8, py1 - 30, C("2E2F31"))
    rect(d, px0 + 8, py0, px1 - 8, py0 + 14, C("2E2F31"))
    rect(d, px0 + 30, py1 - 42, px1 - 30, py1 - 32, C("9AA3A8"))
    # little printed planter in progress
    poly(d, [(px0 + 75, py1 - 42), (px0 + 115, py1 - 42), (px0 + 112, py1 - 70), (px0 + 78, py1 - 70)], C("E5D8C4"))
    return down(im)


def draw_desk():
    im = canvas(); d = ImageDraw.Draw(im)
    # desk top (seen from above, slight perspective) and front
    poly(d, [(-20, 1500), (W + 20, 1500), (W + 80, 1720), (-80, 1720)], C("B07E50"))
    rnd = random.Random(12)
    for k in range(14):
        y = 1508 + k * 15
        line(d, [(-10, y), (W + 10, y + rnd.uniform(-3, 3))], C("9A6B40", 140), 2)
    rect(d, -80, 1720, W + 80, 1800, C("8A5D36"))
    line(d, [(-80, 1721), (W + 80, 1721)], C("D8A874"), 4)
    rect(d, -80, 1800, W + 80, H, C("1A1622"))
    # open sketchbook
    bx, by = 370, 1560
    poly(d, [(bx - 185, by + 110), (bx + 195, by + 110), (bx + 175, by - 10), (bx - 165, by - 10)], NAVY)
    poly(d, [(bx - 175, by + 100), (bx + 5, by + 104), (bx + 5, by - 4), (bx - 155, by - 2)], C("F6F0E2"))
    poly(d, [(bx + 5, by + 104), (bx + 185, by + 100), (bx + 165, by - 2), (bx + 5, by - 4)], C("FBF6EA"))
    line(d, [(bx + 5, by - 4), (bx + 5, by + 104)], C("D6CDBA"), 2)
    g = C("5E5852")   # planter sketch on the right page
    poly(d, [(bx + 45, by + 70), (bx + 140, by + 70), (bx + 135, by + 25), (bx + 50, by + 25)], None, outline=g, width=2)
    line(d, [(bx + 50, by + 25), (bx + 70, by + 10), (bx + 150, by + 10), (bx + 135, by + 25)], g, 2)
    line(d, [(bx + 55, by + 70), (bx + 58, by + 90)], g, 2); line(d, [(bx + 130, by + 70), (bx + 128, by + 90)], g, 2)
    line(d, [(bx + 48, by + 47), (bx + 137, by + 47)], g, 1.5)
    for k in range(5):
        line(d, [(bx - 150, by + 12 + k * 16), (bx - 40 - (k % 2) * 30, by + 12 + k * 16)], C("8C857C"), 1.5)
    line(d, [(bx + 20, by + 125), (bx + 150, by + 92)], MUSTARD, 8); poly(d, [(bx + 150, by + 92), (bx + 166, by + 86), (bx + 150, by + 100)], C("E3B98A"))
    # desk lamp on the left
    lx = 120
    poly(d, [(lx - 70, 1585), (lx + 70, 1585), (lx + 55, 1560), (lx - 55, 1560)], NAVY)
    line(d, [(lx, 1565), (lx + 30, 1330)], NAVY, 14); line(d, [(lx + 30, 1330), (lx + 150, 1270)], NAVY, 12)
    circle(d, lx + 30, 1330, 12, C("2C4E63"))
    poly(d, [(lx + 110, 1240), (lx + 200, 1262), (lx + 230, 1350), (lx + 100, 1320)], NAVY)
    circle(d, lx + 168, 1330, 18, C("FFE6B5"))
    # mug
    mx, my = 820, 1560
    rect(d, mx - 48, my - 85, mx + 48, my + 20, NAVY, r=12)
    rect(d, mx - 48, my - 55, mx + 48, my - 38, ORANGE)
    d.arc([(mx + 30) * S, (my - 70) * S, (mx + 85) * S, (my - 5) * S], -90, 90, fill=NAVY, width=12 * S)
    d.ellipse([(mx - 44) * S, (my - 95) * S, (mx + 44) * S, (my - 75) * S], fill=C("3B2416"))
    # plant and pencil cup
    qx = 985
    poly(d, [(qx - 45, 1590), (qx + 45, 1590), (qx + 35, 1500), (qx - 35, 1500)], C("C0673F"))
    rnd = random.Random(4)
    for k in range(9):
        a = -1.3 + k * 0.33; L = rnd.uniform(80, 130)
        tip = (qx + L * math.sin(a), 1500 - L * math.cos(a))
        poly(d, [(qx - 6, 1502), tip, (qx + 6, 1502)], C("5E8F45") if k % 2 else C("77A455"))
    rect(d, 640, 1480, 700, 1580, ORANGE, r=8)
    for k, col in enumerate((MUSTARD, NAVY, MUSTARD)):
        line(d, [(650 + k * 18, 1485), (646 + k * 20, 1400 + k * 8)], col, 7)
    return down(im)


def draw_window_frame():
    im = canvas(); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = WIN
    fw = 16
    rect(d, x0 - fw, y0 - fw, x1 + fw, y0, WOOD_M); rect(d, x0 - fw, y1, x1 + fw, y1 + 26, WOOD_L)
    rect(d, x0 - fw, y0, x0, y1, WOOD_M); rect(d, x1, y0, x1 + fw, y1, WOOD_M)
    rect(d, (x0 + x1) / 2 - 5, y0, (x0 + x1) / 2 + 5, y1, WOOD_M); rect(d, x0, (y0 + y1) / 2 - 5, x1, (y0 + y1) / 2 + 5, WOOD_M)
    return down(im)


# ======================================================================= Kerf
KERF_IMG = Image.open(os.path.join(BRAND, "logo", "kerf-mark-1024.png")).convert("RGBA")
KS = KERF_W / 1024.0


def kerf_body(blink, tilt, squash):
    w = int(KERF_W * S); h = int(KERF_W * S * (1 + squash))
    im = KERF_IMG.resize((w, h), Image.LANCZOS)
    if blink:
        d = ImageDraw.Draw(im)
        for ex in (426, 616):       # eye centres in the 1024 mark
            cx, cy, r = ex * w / 1024, 616 * h / 1024, 44 * w / 1024
            d.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], fill=C("E5D8C4"))
            d.arc([cx - r, cy - r * 0.6, cx + r, cy + r * 0.9], 20, 160, fill=C("1F3B4D"), width=int(7 * S))
    if tilt:
        im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return im


def shoulder(kx, ky, side):
    return (kx + side * KERF_W * 0.34, ky + KERF_W * 0.24)


def arm_to(d, sh, target, reach=118):
    """Draw a stubby arm from the shoulder toward the target, length clamped. Returns the paw centre."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]; L = math.hypot(dx, dy) or 1
    k = min(1.0, reach / L); paw = (sh[0] + dx * k, sh[1] + dy * k)
    line(d, [sh, paw], WALNUT_D, 30)
    circle(d, paw[0], paw[1], 21, C("6B4127"))
    circle(d, paw[0] - 5, paw[1] - 6, 7, C("8A5A3A"))
    return paw


def tool_sprite(d, name, paw, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    R = lambda x, y: (paw[0] + x * ca - y * sa, paw[1] + x * sa + y * ca)
    if name == "pencil":
        line(d, [R(0, -10), R(0, 60)], MUSTARD, 8); poly(d, [R(-4, 60), R(4, 60), R(0, 74)], C("E3B98A"))
    elif name == "saw":
        poly(d, [R(-10, 8), R(-10, 110), R(14, 104), R(14, 8)], C("C9D2D7"))
        for k in range(8): poly(d, [R(-10, 16 + k * 12), R(-16, 22 + k * 12), R(-10, 28 + k * 12)], C("AEB8BE"))
        rect(d, R(-20, -26)[0] - 1, R(-20, -26)[1] - 1, R(-20, -26)[0] + 1, R(-20, -26)[1] + 1, WOOD_L)
        circle(d, paw[0], paw[1], 24, WOOD_L); circle(d, paw[0], paw[1], 21, C("6B4127"))
    elif name == "sander":
        poly(d, [R(-34, 14), R(34, 14), R(34, 34), R(-34, 34)], NAVY); poly(d, [R(-34, 34), R(34, 34), R(34, 39), R(-34, 39)], C("C9A46A"))
        circle(d, paw[0], paw[1], 21, C("6B4127"))


# ======================================================================= the routine (in 12 fps frames)
# each segment: (start, end, function(u) -> pose dict)
def pose_at(f):
    P = dict(x=STATIONS["home"], hop=0.0, tilt=0.0, L=None, R=None, tool=None, board=None, pieces=None, tape=0.0, mark=False,
             spool=0.0, led=0.0)
    def hop(a, b, xa, xb, u_f):
        u = (u_f - a) / (b - a); n = max(1, round(abs(xb - xa) / 90))
        P["x"] = lerp(xa, xb, ease(u)); P["hop"] = 16 * abs(math.sin(math.pi * u * n))
    ky = KERF_Y
    # A. draw plans 12-150
    if 12 <= f < 150:
        u = f - 12
        P["tool"] = "pencil"
        think = (40 <= u < 58) or (100 <= u < 118)
        if think:
            P["tilt"] = 6 * math.sin(math.pi * ((u - 40 if u < 60 else u - 100) / 18)); P["R"] = (PAPER[0] + 90, PAPER[1] - 20)
        else:
            P["R"] = (PAPER[0] + 50 + 60 * (u % 26) / 26 + 8 * math.sin(u * 1.3), PAPER[1] + 4 + 5 * math.sin(u * 2.1))
        P["L"] = (PAPER[0] + 20, PAPER[1] + 8)
    # B. fetch a board from the crate 150-270
    elif 150 <= f < 175: hop(150, 175, STATIONS["home"], STATIONS["crate"], f)
    elif 175 <= f < 200:
        P["x"] = STATIONS["crate"]; u = (f - 175) / 25
        P["L"] = P["R"] = (CRATE[0] + 80, CRATE[1] - 60 - 90 * ease(u))
        P["L"] = (CRATE[0] + 60, P["L"][1]); P["R"] = (CRATE[0] + 110, P["R"][1])
        P["board"] = ("lift", u)
    elif 200 <= f < 235:
        hop(200, 235, STATIONS["crate"], STATIONS["saw"], f)
        P["L"] = (P["x"] - 90, ky - 170); P["R"] = (P["x"] + 90, ky - 170); P["board"] = ("carry", P["x"])
    elif 235 <= f < 250:
        P["x"] = STATIONS["saw"]; u = (f - 235) / 15
        P["board"] = ("drop", u); P["L"] = (BOARD[0] + 60, lerp(ky - 170, BOARD[1] - 10, ease(u))); P["R"] = (BOARD[2] - 80, lerp(ky - 170, BOARD[1] - 10, ease(u)))
    # C. measure and mark 250-330
    elif 250 <= f < 330:
        P["x"] = STATIONS["saw"]; P["board"] = ("on", 0); u = f - 250
        P["tape"] = ease(min(1, u / 25)) if u < 60 else ease(max(0, 1 - (u - 60) / 12))
        P["L"] = (BOARD[0] + 20 + (CUT_X - BOARD[0] - 40) * P["tape"], BOARD[1] + 2)
        if u >= 28:
            P["tool"] = "pencil"; P["R"] = (CUT_X + 4 * math.sin(u), BOARD[1] - 30 + (6 if u % 8 < 4 else 0)); P["mark"] = u >= 36
        if u >= 60: P["mark"] = True
    # D. saw 330-440
    elif 330 <= f < 440:
        P["x"] = STATIONS["saw"]; P["board"] = ("on", 0); P["mark"] = True; P["tool"] = "saw"
        u = f - 330; stroke = math.sin(u / 11 * TAU)
        P["R"] = (CUT_X - 6 + 18 * stroke, BOARD[1] - 26 + 8 * stroke); P["L"] = (BOARD[0] + 110, BOARD[1] + 2); P["saw_a"] = 0.35 + 0.08 * stroke
        P["hop"] = -3 * (1 + stroke)
        if u > 100: P["board"] = ("cut", min(1, (u - 100) / 8))
    # E. sand 440-535
    elif 440 <= f < 535:
        if f < 450: hop(440, 450, STATIONS["saw"], STATIONS["sand"], f)
        else: P["x"] = STATIONS["sand"]
        P["board"] = ("cut", 1); u = f - 440; P["tool"] = "sander" if f >= 450 else None
        if f >= 450: P["R"] = (CUT_X - 70 + 45 * math.sin(u / 14 * TAU), BOARD[1] - 40)
        P["L"] = (BOARD[0] + 70, BOARD[1] + 2)
    # F. put the pieces away 535-590
    elif 535 <= f < 590:
        u = (f - 535) / 55
        if f < 555: P["x"] = STATIONS["sand"]; P["L"] = (BOARD[0] + 100, BOARD[1] - 20); P["R"] = (CUT_X + 60, BOARD[1] - 20)
        else: hop(555, 590, STATIONS["sand"], STATIONS["crate"] + 30, f); P["L"] = (P["x"] - 80, ky - 165); P["R"] = (P["x"] + 80, ky - 165)
        P["pieces"] = ("away", u)
    # G. printer 590-690
    elif 590 <= f < 690:
        if f < 620: hop(590, 620, STATIONS["crate"] + 30, STATIONS["printer"], f)
        else:
            P["x"] = STATIONS["printer"]; u = f - 620
            sp = (PRN[0] + 95, PRN[1] - 40)
            if u < 30:
                P["spool"] = ease(min(1, u / 10)) if u < 20 else ease(1 - (u - 20) / 10)
                P["R"] = (sp[0] - 10, sp[1] - 60 * P["spool"] + 20); P["L"] = (PRN[0] + 10, PRN[1] + 60)
            elif u < 45:
                P["R"] = (PRN[0] + 150, PRN[3] - 18); P["led"] = 1.0 if u > 38 else 0.0
            else:
                P["led"] = 1.0 if u < 62 else max(0.0, 1 - (u - 62) / 8); P["tilt"] = -6 * math.sin(math.pi * min(1, (u - 45) / 25))
    # H. home 690-715, idle to 720
    elif 690 <= f < 715: hop(690, 715, STATIONS["printer"], STATIONS["home"], f)
    return P


def board_rect(P):
    b = P["board"]
    if not b: return None
    if b[0] == "lift":
        u = b[1]; return ("tilt", (CRATE[0] + 95, CRATE[1] - 40 - 110 * ease(u)), 80 * (1 - u))
    if b[0] == "carry":
        return ("flat", (b[1] - 260, KERF_Y - 210, b[1] + 260, KERF_Y - 195))
    if b[0] == "drop":
        u = ease(b[1]); y0 = lerp(KERF_Y - 210, BOARD[1], u); return ("flat", (BOARD[0], y0, BOARD[2], y0 + 15))
    return ("flat", BOARD)


# ======================================================================= dust particles (pre-computed, all gone by the loop end)
rng = random.Random(21)
DUST = []
for k in range(36):       # sawing
    t0 = rng.uniform(335, 430); DUST.append((t0, CUT_X + rng.uniform(-6, 6), BOARD[1], rng.uniform(-40, 40), rng.uniform(-60, -10)))
for k in range(16):       # sanding
    t0 = rng.uniform(452, 528); DUST.append((t0, CUT_X - 70 + rng.uniform(-40, 40), BOARD[1] - 10, rng.uniform(-30, 30), rng.uniform(-40, -5)))


def draw_dust(d, f):
    for t0, x0, y0, vx, vy in DUST:
        t = (f - t0) / FPS
        if t < 0 or t > 4.5: continue
        tt = min(t, 0.6)
        x = x0 + vx * tt; y = min(BENCH_TOP + 24, y0 + vy * tt + 0.5 * 600 * tt * tt)
        a = int(255 * (1 if t < 2.5 else max(0, 1 - (t - 2.5) / 2)))
        circle(d, x, y, 2.6, C("EFD3A6", a))


# ======================================================================= snow, steam, glow
SNOW = [(rng.uniform(WIN[0] + 6, WIN[2] - 6), rng.random(), rng.choice((6, 8, 10, 12)), rng.uniform(1.6, 3.4)) for _ in range(70)]


def draw_snow(d, f):
    x0, y0, x1, y1 = WIN
    for sx, ph, cyc, r in SNOW:
        u = (f / N * cyc + ph) % 1.0
        y = y0 + (y1 - y0 + 10) * u - 5
        x = sx + 12 * math.sin(TAU * (u * 2 + ph))
        if y0 < y < y1: circle(d, x, y, r, C("F2F6FF", 230))


def draw_steam(d, f):
    mx, my = 820, 1475 - DESK_UP
    for k in range(3):
        pts = []
        for j in range(14):
            v = j / 13
            u = (f / N * 20 + k / 3) % 1.0
            x = mx - 18 + k * 18 + 14 * math.sin(TAU * (v * 1.2 + u)) * v * 1.5
            y = my - 180 * v - 30 * u
            pts.append((x, y))
        a = int(70 * math.sin(math.pi * ((f / N * 20 + k / 3) % 1.0)) + 25)
        d.line(sc(pts), fill=C("FFF3E4", a), width=int(7 * S), joint="curve")


def glow_layers(f):
    fl = 1 + 0.03 * per(f, 37) + 0.02 * per(f, 91, 0.3)        # tiny, periodic flicker
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g.alpha_composite(radial(W, H, 520, 330, int(600 * fl), C("FFC57A", 75), 1.3))     # pendant
    g.alpha_composite(radial(W, H, 300, 1560 - DESK_UP, int(460 * fl), C("FFC57A", 95), 1.4))    # desk lamp
    return g


# ======================================================================= compose one frame
BG = draw_background(); BENCH = draw_bench(); WFRAME = draw_window_frame()
_desk = draw_desk(); DESK = Image.new("RGBA", (W, H), (0, 0, 0, 0)); DESK.alpha_composite(_desk, (0, -DESK_UP))
ImageDraw.Draw(DESK).rectangle([0, H - DESK_UP - 2, W, H], fill=C("1A1622"))
VIG = Image.new("RGBA", (W, H))
yy, xx = np.mgrid[0:H, 0:W]
dv = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.55) / (H * 0.7)) ** 2)
va = (np.clip(dv - 0.55, 0, 1) * 230).astype(np.uint8)
VIG = Image.fromarray(np.dstack([np.zeros_like(va)] * 3 + [va]), "RGBA")
GRAIN = [Image.fromarray(np.dstack([np.full((H, W), 128, np.uint8)] * 3 + [(np.random.default_rng(s).random((H, W)) * 18).astype(np.uint8)]), "RGBA") for s in range(4)]


def frame(f):
    P = pose_at(f)
    im = BG.copy()
    lay = canvas(); d = ImageDraw.Draw(lay)
    draw_snow(d, f)
    im.alpha_composite(down(lay)); im.alpha_composite(WFRAME)
    # Kerf's body, behind the bench
    blink = any(0 <= f - b < 2 for b in range(40, N - 10, 53))
    squash = 0.012 * per(f, 20)
    body = kerf_body(blink, P["tilt"], squash)
    kx, ky = P["x"], KERF_Y - P["hop"]
    bl = down(body); im.alpha_composite(bl, (int(kx - bl.width / 2), int(ky - bl.height / 2)))
    # board being carried above the head goes in front of the body
    lay = canvas(); d = ImageDraw.Draw(lay)
    br = board_rect(P)
    if br and br[0] == "flat" and br[1][1] < BENCH_TOP - 30:
        x0, y0, x1, y1 = br[1]; rect(d, x0, y0, x1, y1, C("D19A6A"), r=2, outline=C("94573A"), width=2)
    im.alpha_composite(down(lay))
    im.alpha_composite(BENCH)
    # props on the bench that change
    lay = canvas(); d = ImageDraw.Draw(lay)
    if br and br[0] == "tilt":
        (cx, cy), ang = br[1], br[2]
        a = math.radians(ang); hx, hy = 130 * math.cos(a), 130 * math.sin(a)
        line(d, [(cx - hx, cy + hy), (cx + hx, cy - hy)], C("D19A6A"), 14)
    elif br and br[1][1] >= BENCH_TOP - 30:
        x0, y0, x1, y1 = br[1]
        cut = P["board"][0] == "cut"
        if cut:
            gap = 14 * P["board"][1]
            rect(d, x0, y0, CUT_X - 1, y1, C("D19A6A"), r=2, outline=C("94573A"), width=2)
            rect(d, CUT_X + 1 + gap, y0, x1 + gap, y1, C("D19A6A"), r=2, outline=C("94573A"), width=2)
        else:
            rect(d, x0, y0, x1, y1, C("D19A6A"), r=2, outline=C("94573A"), width=2)
        if P["mark"] and not cut: line(d, [(CUT_X, y0 - 1), (CUT_X, y1 + 1)], NAVY, 3)
    if P["pieces"]:
        u = ease(P["pieces"][1])
        for k, (xa, xb) in enumerate(((BOARD[0], CUT_X), (CUT_X + 14, BOARD[2] + 14))):
            cx = lerp((xa + xb) / 2, CRATE[0] + 75, u); cy = lerp(BOARD[1] + 7, CRATE[1] - 20, u) - 180 * math.sin(math.pi * u)
            half = (xb - xa) / 2 * (1 - 0.8 * u)
            if u < 0.97: rect(d, cx - half, cy - 7, cx + half, cy + 7, C("D19A6A"), r=2, outline=C("94573A"), width=2)
    if P["tape"] > 0:
        rect(d, BOARD[0] - 26, BOARD[1] - 6, BOARD[0] - 2, BOARD[1] + 18, MUSTARD, r=5)
        rect(d, BOARD[0], BOARD[1] - 3, BOARD[0] + (CUT_X - BOARD[0]) * P["tape"], BOARD[1] + 3, C("F2D06B"))
    # printer head (always working), spool, LED
    hx = PRN[0] + 95 + 45 * per(f, 60)
    rect(d, PRN[0] + 20, PRN[1] + 60, PRN[2] - 20, PRN[1] + 70, C("2E2F31"))
    rect(d, hx - 18, PRN[1] + 50, hx + 18, PRN[1] + 85, ORANGE, r=5)
    sp_y = PRN[1] - 40 - 60 * P["spool"]
    circle(d, PRN[0] + 95, sp_y, 34, ORANGE); circle(d, PRN[0] + 95, sp_y, 11, C("2E2F31"))
    led_on = P["led"] > 0.5 and (f % 6 < 4)
    circle(d, PRN[0] + 150, PRN[3] - 15, 5, C("66AAFF") if led_on else C("33475E"))
    # arms and tools
    sL, sR = shoulder(kx, ky, -1), shoulder(kx, ky, 1)
    tL = P["L"] or (sL[0] - 30, sL[1] + 110); tR = P["R"] or (sR[0] + 30, sR[1] + 110)
    arm_to(d, sL, tL)
    pawR = arm_to(d, sR, tR)
    if P["tool"]:
        ang = {"pencil": 0.45, "saw": P.get("saw_a", 0.35), "sander": 0.0}[P["tool"]]
        tool_sprite(d, P["tool"], pawR, ang)
    draw_dust(d, f)
    im.alpha_composite(down(lay))
    im.alpha_composite(DESK)
    lay = canvas(); d = ImageDraw.Draw(lay); draw_steam(d, f)
    im.alpha_composite(down(lay).filter(ImageFilter.GaussianBlur(2)))
    im.alpha_composite(glow_layers(f))
    im.alpha_composite(VIG)
    out = ImageChops.overlay(im.convert("RGB"), GRAIN[f % 4].convert("RGB"))
    return Image.blend(im.convert("RGB"), out, 0.35)


if __name__ == "__main__":
    if "--frames" in sys.argv:
        fr = [int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
    elif "--part" in sys.argv:
        k, n = [int(x) for x in sys.argv[sys.argv.index("--part") + 1].split("/")]
        fr = [f for f in range(N) if f % n == k]
    else:
        fr = range(N)
    for f in fr:
        frame(f).save(os.path.join(OUT, f"l_{f:04d}.png"))
    print("done", len(fr))
