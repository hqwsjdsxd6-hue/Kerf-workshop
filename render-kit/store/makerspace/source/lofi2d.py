"""Kerf's night shift: a flat, illustrated 2D lo-fi loop (60 s, seamless) drawn with PIL.
Foreground desk (lamp, steaming mug, plan pad, finished plans, plant). Kerf draws a plan on the pad at the desk,
files the sheet, then works at the back bench with his back to us (on a long step): fetches a board, measures,
saws, sands, puts the pieces away and loads the 3D printer, then comes back to the desk; snow past the window.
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
KERF_W = 507                 # Kerf's size (same at the desk and at the bench)
BENCH_KY = 905               # body centre when standing on the step in front of the bench
DESK_KX, DESK_KY = 400, 1230  # body centre when sitting behind the front desk (lower half hidden by the desk)
STEP_Y = 1118                # top of the long step along the bench
STATIONS = dict(crate=380, saw=370, sand=430, printer=700)
CRATE = (40, 900, 190, 1002)
BOARD = (300, 985, 820, 1000)   # on the bench top when placed
CUT_X = 690
DESK_UP = 120
# plan pad on the desk and the pile of finished plans (screen coordinates, desk already shifted up)
PAD_Q = [(200, 1430), (428, 1430), (442, 1548), (186, 1548)]          # TL, TR, BR, BL


def _stack_quad():
    cx0 = sum(x for x, _ in PAD_Q) / 4; cy0 = sum(y for _, y in PAD_Q) / 4
    cx1, cy1, k, a = 588, 1496, 0.92, math.radians(-5)
    out = []
    for x, y in PAD_Q:
        dx, dy = (x - cx0) * k, (y - cy0) * k
        out.append((cx1 + dx * math.cos(a) - dy * math.sin(a), cy1 + dx * math.sin(a) + dy * math.cos(a)))
    return out


STACK_Q = _stack_quad()
PENCIL_REST = ((222, 1578), (350, 1560))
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


def draw_step():
    im = canvas(); d = ImageDraw.Draw(im)
    # long step along the bench so Kerf can reach the top
    for x in (40, 520, 1000):
        rect(d, x, STEP_Y + 14, x + 38, 1400, C("6E4A2C"))
    rect(d, 40, 1250, 1040, 1268, C("7A5433"))
    poly(d, [(25, STEP_Y), (1055, STEP_Y), (1062, STEP_Y + 8), (18, STEP_Y + 8)], C("D4A673"))
    rect(d, 18, STEP_Y + 8, 1062, STEP_Y + 26, WOOD_M)
    line(d, [(18, STEP_Y + 9), (1062, STEP_Y + 9)], C("E6C08E"), 2)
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



# ======================================================================= the plan sheet (a planter, drawn stroke by stroke)
def qpt(q, u, v):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = q
    tx, ty = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
    bx, by = x3 + (x2 - x3) * u, y3 + (y2 - y3) * u
    return tx + (bx - tx) * v, ty + (by - ty) * v


SKETCH = [   # polylines in page units (u across, v down)
    [(0.08, 0.13), (0.42, 0.13)], [(0.08, 0.2), (0.3, 0.2)],                       # title lines
    [(0.2, 0.66), (0.72, 0.66), (0.7, 0.38), (0.22, 0.38), (0.2, 0.66)],           # front of the box
    [(0.22, 0.38), (0.34, 0.27), (0.83, 0.27), (0.7, 0.38)],                       # top edge
    [(0.72, 0.66), (0.84, 0.55), (0.83, 0.27)],                                    # side
    [(0.21, 0.52), (0.71, 0.52)],                                                  # slat line
    [(0.25, 0.66), (0.27, 0.82)], [(0.67, 0.66), (0.66, 0.82)], [(0.8, 0.59), (0.8, 0.74)],   # legs
    [(0.2, 0.9), (0.72, 0.9)], [(0.2, 0.86), (0.2, 0.94)], [(0.72, 0.86), (0.72, 0.94)],      # dimension
    [(0.88, 0.3), (0.88, 0.66)], [(0.86, 0.3), (0.9, 0.3)], [(0.86, 0.66), (0.9, 0.66)],
]
_SL = [sum(math.dist(a, b) for a, b in zip(pl, pl[1:])) for pl in SKETCH]
SKETCH_LEN = sum(_SL)


def draw_sheet(d, q, prog, paper=True):
    """Paper with a faint grid, then the sketch drawn up to prog (0..1). Returns the pencil tip point."""
    if paper:
        poly(d, q, C("F8F2E4"))
        for k in range(1, 10):
            line(d, [qpt(q, k / 10, 0.02), qpt(q, k / 10, 0.98)], C("B8C8D8", 90), 1)
            line(d, [qpt(q, 0.02, k / 10), qpt(q, 0.98, k / 10)], C("B8C8D8", 90), 1)
    left = prog * SKETCH_LEN; tip = qpt(q, *SKETCH[0][0])
    for pl, L in zip(SKETCH, _SL):
        if left <= 0: break
        pts = [pl[0]]; rem = left
        for a, b in zip(pl, pl[1:]):
            seg = math.dist(a, b)
            if rem >= seg: pts.append(b); rem -= seg
            else:
                t = rem / seg; pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); rem = 0; break
        left -= L
        sp = [qpt(q, u, v) for u, v in pts]
        if len(sp) > 1: line(d, sp, C("4A4A52"), 2.2)
        tip = sp[-1]
    return tip


def lerp_q(a, b, u, lift=0.0):
    return [(lerp(x0, x1, u), lerp(y0, y1, u) - lift) for (x0, y0), (x1, y1) in zip(a, b)]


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
    # plan pad (spiral top) and the pile of finished plans
    dq = lambda q, dx=0, dy=0: [(x + dx, y + DESK_UP + dy) for x, y in q]
    pq = dq(PAD_Q)
    poly(d, [(pq[0][0] - 10, pq[0][1] - 8), (pq[1][0] + 10, pq[1][1] - 8), (pq[2][0] + 12, pq[2][1] + 10), (pq[3][0] - 12, pq[3][1] + 10)], NAVY)
    draw_sheet(d, pq, 0.0)
    for k in range(11):
        x = lerp(pq[0][0] + 14, pq[1][0] - 14, k / 10)
        circle(d, x, pq[0][1] - 1, 6, None, outline=C("B9BEC2"), width=2)
    sq = dq(STACK_Q)
    for k, (ox, oy, col) in enumerate(((-9, 7, C("E4DCC9")), (6, 4, C("EDE5D3")), (-3, 2, C("F2EBDC")))):
        poly(d, [(x + ox, y + oy) for x, y in sq], col)
    draw_sheet(d, sq, 1.0)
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
    rect(d, 708, 1480, 760, 1580, ORANGE, r=8)
    for k, col in enumerate((MUSTARD, NAVY, MUSTARD)):
        line(d, [(717 + k * 16, 1485), (714 + k * 17, 1400 + k * 8)], col, 7)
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


def _make_back():
    """Kerf from behind: the mark mirrored, the face painted over with spines and a few shavings."""
    im = KERF_IMG.transpose(Image.FLIP_LEFT_RIGHT).copy()
    a = np.array(im).astype(int)
    yy, xx = np.mgrid[0:1024, 0:1024]
    face = (((xx - 511.5) / 292) ** 2 + ((yy - 668) / 240) ** 2 <= 1.0) & (a[..., 3] > 0)
    a[face, 0], a[face, 1], a[face, 2] = 123, 74, 46
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    rnd = random.Random(5)
    for row in range(6):                           # rows of darker spine ticks, pointing down and out
        y = 430 + row * 72
        for k in range(9 - abs(row - 2)):
            x = 512 + (k - (8 - abs(row - 2)) / 2) * 78 + (row % 2) * 30 + rnd.uniform(-8, 8)
            if ((x - 511.5) / 300) ** 2 + ((y - 640) / 260) ** 2 > 1: continue
            sgn = 1 if x > 512 else -1
            d.polygon([(x - 15, y - 14), (x + 15, y - 14), (x + sgn * 8, y + 26)], fill=(106, 63, 38, 255))
    for x, y, r in ((380, 560, 26), (640, 700, 24), (520, 800, 22)):   # wood-shaving curls
        d.arc([x - r, y - r, x + r, y + r], 30, 320, fill=(217, 119, 58, 255), width=14)
    return im


KERF_BACK = _make_back()


def kerf_body(blink, tilt, squash, back=False, sx=1.0):
    w = int(KERF_W * S); h = int(KERF_W * S * (1 + squash))
    im = (KERF_BACK if back else KERF_IMG).resize((w, h), Image.LANCZOS)
    if blink and not back:
        d = ImageDraw.Draw(im)
        for ex in (426, 616):       # eye centres in the 1024 mark
            cx, cy, r = ex * w / 1024, 616 * h / 1024, 44 * w / 1024
            d.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], fill=C("E5D8C4"))
            d.arc([cx - r, cy - r * 0.6, cx + r, cy + r * 0.9], 20, 160, fill=C("1F3B4D"), width=int(9 * S))
    if sx < 0.999:
        im = im.resize((max(2, int(w * sx)), h), Image.LANCZOS)
    if tilt:
        im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return im


def shoulder(kx, ky, side, back=False):
    if back: return (kx + side * KERF_W * 0.36, ky - KERF_W * 0.02)
    return (kx + side * KERF_W * 0.34, ky + KERF_W * 0.24)


AK = KERF_W / 390.0     # arms and tools grow with Kerf


def arm_to(d, sh, target, reach=200):
    """Draw a stubby arm from the shoulder toward the target, length clamped. Returns the paw centre."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]; L = math.hypot(dx, dy) or 1
    k = min(1.0, reach / L); paw = (sh[0] + dx * k, sh[1] + dy * k)
    line(d, [sh, paw], WALNUT_D, 30 * AK)
    circle(d, paw[0], paw[1], 21 * AK, C("6B4127"))
    circle(d, paw[0] - 5 * AK, paw[1] - 6 * AK, 7 * AK, C("8A5A3A"))
    return paw


def tool_sprite(d, name, paw, ang, k=AK):
    ca, sa = math.cos(ang), math.sin(ang)
    R = lambda x, y: (paw[0] + k * (x * ca - y * sa), paw[1] + k * (x * sa + y * ca))
    if name == "pencil":
        line(d, [R(0, -10), R(0, 60)], MUSTARD, 8 * k); poly(d, [R(-4, 60), R(4, 60), R(0, 74)], C("E3B98A"))
        circle(d, *R(0, 74), 2 * k, C("3A3A3A"))
    elif name == "saw":
        poly(d, [R(-10, 8), R(-10, 110), R(14, 104), R(14, 8)], C("C9D2D7"))
        for j in range(8): poly(d, [R(14, 16 + j * 12), R(20, 22 + j * 12), R(14, 28 + j * 12)], C("AEB8BE"))
        circle(d, paw[0], paw[1], 24 * k, WOOD_L); circle(d, paw[0], paw[1], 21 * k, C("6B4127"))
    elif name == "sander":
        poly(d, [R(-34, 14), R(34, 14), R(34, 34), R(-34, 34)], NAVY); poly(d, [R(-34, 34), R(34, 34), R(34, 39), R(-34, 39)], C("C9A46A"))
        circle(d, paw[0], paw[1], 21 * k, C("6B4127"))


def pencil_paw(tip, ang, k=AK):
    """Paw position so that the pencil's point lands on tip."""
    return (tip[0] + 74 * k * math.sin(ang), tip[1] - 74 * k * math.cos(ang))


# ======================================================================= the routine (in 12 fps frames)
# each segment: (start, end, function(u) -> pose dict)
DRAW_A, DRAW_B = 14, 136
THINK = ((50, 64), (100, 112))
DRAW_FRAMES = [g for g in range(DRAW_A, DRAW_B) if not any(a <= g < b for a, b in THINK)]


def sketch_prog(f):
    if f < DRAW_A: return 0.0
    n = sum(1 for g in DRAW_FRAMES if g < f)
    return min(1.0, n / len(DRAW_FRAMES))


def pose_at(f):
    """Everything that moves, for drawing f (0..719). At f=0 and after f=716 Kerf sits at the desk, pencil down."""
    P = dict(x=DESK_KX, y=DESK_KY, back=False, sx=1.0, hop=0.0, tilt=0.0, L=None, R=None, tool=None, tool_ang=0.0,
             arms="desk", board=None, pieces=None, tape=0.0, mark=False, spool=0.0, led=0.0,
             sketch=0.0, sheet=None, pencil="rest")
    pad_c = (sum(x for x, _ in PAD_Q) / 4, sum(y for _, y in PAD_Q) / 4)
    DL, DR = (pad_c[0] - 60, pad_c[1] + 30), (PAD_Q[2][0] + 10, PAD_Q[2][1] - 30)    # paws resting on the desk

    def hop(a, b, xa, xb, ya, yb, u_f, h=16):
        u = (u_f - a) / (b - a); n = max(1, round(math.hypot(xb - xa, yb - ya) / 90))
        P["x"] = lerp(xa, xb, ease(u)); P["y"] = lerp(ya, yb, ease(u)); P["hop"] = h * abs(math.sin(math.pi * u * n))

    def turn(a, b, u_f, to_back):
        u = (u_f - a) / (b - a)
        P["sx"] = max(0.08, abs(math.cos(math.pi * u)))
        P["back"] = (u >= 0.5) == to_back
        P["arms"] = None

    ky = BENCH_KY
    PANG = -0.35                                  # pencil lean at the desk
    # A. desk: pick up the pencil, draw the plan, put the pencil down, file the sheet (0-160)
    if f < 160:
        P["sketch"] = sketch_prog(f)
        if 8 <= f < 14:
            u = (f - 8) / 6
            P["L"] = (lerp(DL[0], PENCIL_REST[0][0] + 50, ease(min(1, u * 2))), lerp(DL[1], PENCIL_REST[0][1] - 20, ease(min(1, u * 2))))
            if f >= 11: P["pencil"] = "held"; P["tool"] = "pencil"; P["tool_ang"] = PANG
        elif DRAW_A <= f < DRAW_B:
            P["pencil"] = "held"; P["tool"] = "pencil"; P["tool_ang"] = PANG
            q = PAD_Q
            tip = draw_sheet(ImageDraw.Draw(Image.new("RGBA", (1, 1))), q, P["sketch"], paper=False)
            think = [(a, b) for a, b in THINK if a <= f < b]
            if think:
                a, b = think[0]; w = math.sin(math.pi * (f - a) / (b - a))
                P["tilt"] = 7 * w; tip = (tip[0] + 10 * w, tip[1] - 40 * w)
            else:
                tip = (tip[0] + 1.5 * math.sin(f * 2.3), tip[1] + 1.5 * math.cos(f * 1.7))
            P["L"] = pencil_paw(tip, PANG)
        elif DRAW_B <= f < 142:
            u = (f - DRAW_B) / 6
            P["L"] = (PENCIL_REST[0][0] + 50, PENCIL_REST[0][1] - 20)
            if f < 139: P["pencil"] = "held"; P["tool"] = "pencil"; P["tool_ang"] = PANG
        elif f >= 142:
            # tear the finished sheet off and lay it on the pile
            if f < 146:
                P["R"] = (PAD_Q[1][0] - 10, PAD_Q[1][1] + 12)
            else:
                u = ease((f - 146) / 14); P["sheet"] = u; P["sketch"] = None
                q = lerp_q(PAD_Q, STACK_Q, u, 60 * math.sin(math.pi * u))
                P["R"] = (q[1][0] - 10, q[1][1] + 12)
            if f >= 159: P["sheet"] = None
    # B. turn round and hop back to the crate on the step (160-196)
    elif f < 168: turn(160, 168, f, True); P["sketch"] = None
    elif f < 196:
        hop(168, 196, DESK_KX, STATIONS["crate"], DESK_KY, ky, f, 30); P["back"] = True; P["arms"] = "back"; P["sketch"] = None
    # C. lift a board from the crate, carry it overhead, lay it on the bench (196-250)
    elif f < 250:
        P["back"] = True; P["arms"] = "back"; P["sketch"] = None; P["y"] = ky
        if f < 216:
            P["x"] = STATIONS["crate"]; u = (f - 196) / 20
            P["L"] = (CRATE[0] + 100, CRATE[1] - 30 - 100 * ease(u)); P["board"] = ("lift", u)
        elif f < 236:
            hop(216, 236, STATIONS["crate"], STATIONS["saw"], ky, ky, f, 10)
            P["L"] = (P["x"] - 240, ky - 200); P["R"] = (P["x"] + 240, ky - 200); P["board"] = ("carry", P["x"], ky - P["hop"])
        else:
            P["x"] = STATIONS["saw"]; u = (f - 236) / 14
            yb = lerp(ky - 205, BOARD[1], ease(u))
            P["board"] = ("drop", u, ky); P["L"] = (P["x"] - 245, yb + 5); P["R"] = (P["x"] + 250, yb + 5)
    # D. measure and mark (250-330)
    elif f < 330:
        P.update(back=True, arms="back", sketch=None, y=ky, x=STATIONS["saw"], board=("on", 0)); u = f - 250
        P["tape"] = ease(min(1, u / 25)) if u < 60 else ease(max(0, 1 - (u - 60) / 12))
        P["L"] = (P["x"] + 120, BOARD[1] - 10)
        P["R"] = (BOARD[0] + (CUT_X + 20 - BOARD[0]) * P["tape"], BOARD[1] - 8)
        if 28 <= u < 60:
            P["tool"] = "pencil"; P["tool_ang"] = 0.3
            P["R"] = pencil_paw((CUT_X + 2 * math.sin(u), BOARD[1] - (4 if u % 8 < 4 else 0)), 0.3); P["mark"] = u >= 36
        if u >= 60: P["mark"] = True
    # E. saw (330-440)
    elif f < 440:
        P.update(back=True, arms="back", sketch=None, y=ky, x=STATIONS["saw"], board=("on", 0), mark=True, tool="saw")
        u = f - 330; stroke = math.sin(u / 11 * TAU); ang = -0.55 + 0.06 * stroke
        P["tool_ang"] = ang
        t = 62 + 22 * stroke                              # how far down the blade the cut sits
        P["R"] = (CUT_X - AK * (t * math.sin(-ang)) , BOARD[1] - 2 - AK * t * math.cos(ang))
        P["L"] = (P["x"] + 130, BOARD[1] - 10)
        P["hop"] = -3 * (1 + stroke)
        if u > 100: P["board"] = ("cut", min(1, (u - 100) / 8))
    # F. sand the short piece (440-535)
    elif f < 535:
        P.update(back=True, arms="back", sketch=None, y=ky, board=("cut", 1))
        if f < 450: hop(440, 450, STATIONS["saw"], STATIONS["sand"], ky, ky, f)
        else: P["x"] = STATIONS["sand"]
        u = f - 440
        if f >= 450:
            P["tool"] = "sander"; P["R"] = (CUT_X + 70 + 28 * math.sin(u / 14 * TAU), BOARD[1] - 40 * AK)
        P["L"] = (P["x"] + 120, BOARD[1] - 10)
    # G. put the pieces away in the crate (535-590)
    elif f < 590:
        P.update(back=True, arms="back", sketch=None, y=ky); u = (f - 535) / 55
        if f < 555:
            P["x"] = STATIONS["sand"]; P["L"] = (P["x"] - 240, BOARD[1] - 20); P["R"] = (P["x"] + 250, BOARD[1] - 20)
        else:
            hop(555, 590, STATIONS["sand"], STATIONS["crate"], ky, ky, f)
            P["L"] = (P["x"] - 240, ky - 60); P["R"] = (P["x"] + 240, ky - 60)
        P["pieces"] = ("away", u)
    # H. the 3D printer (590-690)
    elif f < 690:
        P.update(back=True, arms="back", sketch=None, y=ky)
        if f < 615: hop(590, 615, STATIONS["crate"], STATIONS["printer"], ky, ky, f)
        else:
            P["x"] = STATIONS["printer"]; u = f - 615
            sp = (PRN[0] + 95, PRN[1] - 40)
            if u < 30:
                P["spool"] = ease(min(1, u / 10)) if u < 20 else ease(1 - (u - 20) / 10)
                P["R"] = (sp[0] - 5, sp[1] - 60 * P["spool"] + 25)
            elif u < 45:
                P["R"] = (PRN[0] + 150, PRN[3] - 18); P["led"] = 1.0 if u > 38 else 0.0
            else:
                P["led"] = 1.0 if u < 62 else max(0.0, 1 - (u - 62) / 8); P["tilt"] = -6 * math.sin(math.pi * min(1, (u - 45) / 25))
    # I. turn round and hop back to the desk (690-716), settle (716-720)
    elif f < 696:
        P.update(x=STATIONS["printer"], y=ky, sketch=0.0); turn(690, 696, f, False)
    elif f < 716:
        hop(696, 716, STATIONS["printer"], DESK_KX, ky, DESK_KY, f, 30); P["arms"] = None; P["sketch"] = 0.0
    if P["arms"] == "desk":
        P["L"] = P["L"] or DL; P["R"] = P["R"] or DR
    return P


def board_rect(P):
    b = P["board"]
    if not b: return None
    if b[0] == "lift":
        u = b[1]; return ("tilt", (CRATE[0] + 95, CRATE[1] - 40 - 110 * ease(u)), 80 * (1 - u))
    if b[0] == "carry":
        return ("flat", (b[1] - 260, b[2] - 212, b[1] + 260, b[2] - 197))
    if b[0] == "drop":
        u = ease(b[1]); y0 = lerp(b[2] - 212, BOARD[1], u); return ("flat", (BOARD[0], y0, BOARD[2], y0 + 15))
    return ("flat", BOARD)


# ======================================================================= dust particles (pre-computed, all gone by the loop end)
rng = random.Random(21)
DUST = []
for k in range(36):       # sawing
    t0 = rng.uniform(335, 430); DUST.append((t0, CUT_X + rng.uniform(-6, 6), BOARD[1], rng.uniform(-40, 40), rng.uniform(-60, -10)))
for k in range(16):       # sanding
    t0 = rng.uniform(452, 528); DUST.append((t0, CUT_X + 70 + rng.uniform(-40, 40), BOARD[1] - 10, rng.uniform(-30, 30), rng.uniform(-40, -5)))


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
BG = draw_background(); BENCH = draw_bench(); WFRAME = draw_window_frame(); STEP = draw_step()
_desk = draw_desk(); DESK = Image.new("RGBA", (W, H), (0, 0, 0, 0)); DESK.alpha_composite(_desk, (0, -DESK_UP))
ImageDraw.Draw(DESK).rectangle([0, H - DESK_UP - 2, W, H], fill=C("1A1622"))
VIG = Image.new("RGBA", (W, H))
yy, xx = np.mgrid[0:H, 0:W]
dv = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.55) / (H * 0.7)) ** 2)
va = (np.clip(dv - 0.55, 0, 1) * 230).astype(np.uint8)
VIG = Image.fromarray(np.dstack([np.zeros_like(va)] * 3 + [va]), "RGBA")
GRAIN = [Image.fromarray(np.dstack([np.full((H, W), 128, np.uint8)] * 3 + [(np.random.default_rng(s).random((H, W)) * 18).astype(np.uint8)]), "RGBA") for s in range(4)]


def draw_feet(d, kx, ky):
    for side in (-1, 1):
        x = kx + side * KERF_W * 0.13; y = ky + KERF_W * 0.37
        d.ellipse([(x - KERF_W * 0.085) * S, (y - KERF_W * 0.036) * S, (x + KERF_W * 0.085) * S, (y + KERF_W * 0.036) * S], fill=WALNUT_D)


def draw_arms(d, P, kx, ky, back):
    sL, sR = shoulder(kx, ky, -1, back), shoulder(kx, ky, 1, back)
    if back: restL, restR = (kx - 90, ky + 60), (kx + 90, ky + 60)        # hidden behind him
    else: restL, restR = (sL[0] + 20, sL[1] + 110), (sR[0] - 20, sR[1] + 110)
    pawL = arm_to(d, sL, P["L"] or restL)
    pawR = arm_to(d, sR, P["R"] or restR)
    if P["tool"]:
        pencil_in_left = (not back)
        paw = pawL if (P["tool"] == "pencil" and pencil_in_left) else pawR
        tool_sprite(d, P["tool"], paw, P["tool_ang"])


def frame(f):
    P = pose_at(f)
    im = BG.copy()
    lay = canvas(); d = ImageDraw.Draw(lay)
    draw_snow(d, f)
    im.alpha_composite(down(lay)); im.alpha_composite(WFRAME)
    im.alpha_composite(BENCH)
    # props on the bench that change
    lay = canvas(); d = ImageDraw.Draw(lay)
    br = board_rect(P)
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
        rect(d, BOARD[0], BOARD[1] - 3, BOARD[0] + (CUT_X + 20 - BOARD[0]) * P["tape"], BOARD[1] + 3, C("F2D06B"))
    # printer head (always working), spool, LED
    hx = PRN[0] + 95 + 45 * per(f, 60)
    rect(d, PRN[0] + 20, PRN[1] + 60, PRN[2] - 20, PRN[1] + 70, C("2E2F31"))
    rect(d, hx - 18, PRN[1] + 50, hx + 18, PRN[1] + 85, ORANGE, r=5)
    sp_y = PRN[1] - 40 - 60 * P["spool"]
    circle(d, PRN[0] + 95, sp_y, 34, ORANGE); circle(d, PRN[0] + 95, sp_y, 11, C("2E2F31"))
    led_on = P["led"] > 0.5 and (f % 6 < 4)
    circle(d, PRN[0] + 150, PRN[3] - 15, 5, C("66AAFF") if led_on else C("33475E"))
    im.alpha_composite(down(lay))
    im.alpha_composite(STEP)
    # Kerf
    kx, ky = P["x"], P["y"] - P["hop"]
    back = P["back"]
    lay = canvas(); d = ImageDraw.Draw(lay)
    draw_feet(d, kx, ky)
    if back and P["arms"]:
        draw_arms(d, P, kx, ky, True)
    if br and br[0] == "flat" and br[1][1] < BENCH_TOP - 30:        # board held up in front of him
        x0, y0, x1, y1 = br[1]; rect(d, x0, y0, x1, y1, C("D19A6A"), r=2, outline=C("94573A"), width=2)
    im.alpha_composite(down(lay))
    blink = any(0 <= f - b < 2 for b in range(40, N - 10, 53))
    squash = 0.012 * per(f, 20)
    body = kerf_body(blink, P["tilt"], squash, back, P["sx"])
    bl = down(body); im.alpha_composite(bl, (int(kx - bl.width / 2), int(ky - bl.height / 2)))
    lay = canvas(); d = ImageDraw.Draw(lay)
    draw_dust(d, f)
    im.alpha_composite(down(lay))
    im.alpha_composite(DESK)
    # the desk: plan in progress, the sheet being filed, the pencil, Kerf's paws
    lay = canvas(); d = ImageDraw.Draw(lay)
    if P["sketch"]:
        draw_sheet(d, PAD_Q, P["sketch"], paper=False)
    if P["sheet"] is not None:
        u = P["sheet"]; q = lerp_q(PAD_Q, STACK_Q, u, 60 * math.sin(math.pi * u))
        poly(d, [(x + 6, y + 8 + 40 * math.sin(math.pi * u)) for x, y in q], C("000000", 50))
        draw_sheet(d, q, 1.0)
    if P["pencil"] == "rest":
        (x0, y0), (x1, y1) = PENCIL_REST
        line(d, [(x0, y0), (x1, y1)], MUSTARD, 9)
        ux, uy = (x1 - x0) / math.dist((x0, y0), (x1, y1)), (y1 - y0) / math.dist((x0, y0), (x1, y1))
        poly(d, [(x1 - uy * 5, y1 + ux * 5), (x1 + uy * 5, y1 - ux * 5), (x1 + ux * 18, y1 + uy * 18)], C("E3B98A"))
        circle(d, x1 + ux * 18, y1 + uy * 18, 2.5, C("3A3A3A"))
    if not back and P["arms"] == "desk":
        draw_arms(d, P, kx, ky, False)
    im.alpha_composite(down(lay))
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
