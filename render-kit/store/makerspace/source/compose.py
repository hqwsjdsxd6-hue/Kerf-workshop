"""Turn rendered frames into a branded 1080x1920 Reel: text overlays, wood-knock sounds, H.264 MP4.
Run with system python3:  python3 compose.py ../out/linden_frames ../out/linden_reel.mp4
"""
import json, os, sys, math, subprocess, wave, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = os.path.join(HERE, "..", "..", "brand")
F = "/usr/share/fonts/truetype/crosextra/"
W, H = 1080, 1920
NAVY, ORANGE, LINEN, INK, MUTED, CREAM = (31, 59, 77), (217, 119, 58), (243, 237, 227), (43, 37, 32), (122, 106, 90), (255, 251, 243)

src, out = sys.argv[1], sys.argv[2]
T = json.load(open(os.path.join(src, "timeline.json")))
FPS, END = T["fps"], T["end"]
font = lambda name, size: ImageFont.truetype(F + name, size)
HEAD, HEAD_S = font("Caladea-Bold.ttf", 78), font("Caladea-Bold.ttf", 60)
KICK, BODY, BODY_B, SMALL = font("Carlito-Bold.ttf", 34), font("Carlito-Regular.ttf", 40), font("Carlito-Bold.ttf", 44), font("Carlito-Regular.ttf", 30)
logo = Image.open(os.path.join(BRAND, "logo", "kerf-workshop-horizontal-1200.png")).convert("RGBA")


def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def fade(f, a, b, ramp=8):
    """1 inside [a, b], easing in and out over `ramp` frames."""
    if f < a or f > b: return 0.0
    return min(ease((f - a) / ramp), ease((b - f) / ramp))


def panel(size, radius=28, fill=LINEN + (238,)):
    p = Image.new("RGBA", size, (0, 0, 0, 0))
    sh = Image.new("RGBA", (size[0] + 40, size[1] + 40), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([20, 26, size[0] + 20, size[1] + 20], radius, fill=(0, 0, 0, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    ImageDraw.Draw(p).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius, fill=fill)
    return p, sh


def kerf_line(d, x0, x1, y, dash=14, gap=8, w=5):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=ORANGE, width=w); x += dash + gap


def place(canvas, layer, xy, alpha, dy=0):
    if alpha <= 0: return
    if alpha < 1:
        a = layer.split()[3].point(lambda v: int(v * alpha)); layer = layer.copy(); layer.putalpha(a)
    canvas.alpha_composite(layer, (int(xy[0]), int(xy[1] + (1 - alpha) * dy)))


def card(lines, width, pad=(44, 34), kicker=None, line_gap=10):
    """lines: list of (text, font, color). Returns RGBA card with a soft shadow."""
    dd = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    hs = []
    if kicker: hs.append(dd.textbbox((0, 0), kicker, font=KICK)[3] + 16)
    for t, fnt, _ in lines: hs.append(dd.textbbox((0, 0), t, font=fnt)[3] + line_gap)
    h = sum(hs) + 2 * pad[1]
    p, sh = panel((width, h))
    d = ImageDraw.Draw(p); y = pad[1]
    if kicker:
        d.text((pad[0], y), kicker, font=KICK, fill=ORANGE); y += hs[0]
    for (t, fnt, col), hh in zip(lines, hs[1:] if kicker else hs):
        d.text((pad[0], y), t, font=fnt, fill=col); y += hh
    full = Image.new("RGBA", (width + 40, h + 40), (0, 0, 0, 0))
    full.alpha_composite(sh, (0, 0)); full.alpha_composite(p, (20, 20))
    return full


# ---------------- static layers
hook = card([("Tiny paws. Can't hold a saw.", HEAD_S, NAVY), ("So I test-build every plan in 3D.", HEAD_S, NAVY)], 980,
            kicker="KERF'S TEST BENCH")
if T.get("sounds"):
    hook = card([("Today I build the planter", HEAD_S, NAVY), ("from my own plan, start to finish.", HEAD_S, NAVY)], 980, kicker="KERF'S WORKSHOP")
steps = T["steps"]; n_parts = T["parts"]
step_cards = []
for i, (title, sub, a, b) in enumerate(steps):
    step_cards.append(card([(f"Step {i + 1} of {len(steps)} \u00b7 {title}", BODY_B, NAVY), (sub, BODY, INK)], 760, pad=(38, 26)))
fit_ok = not T["fit_issues"]
result = card([("Dry fit: all %d parts fit" % n_parts if fit_ok else "Dry fit found a problem", BODY_B, NAVY),
               ("No overlaps, every cut length matches the plan" if fit_ok else T["fit_issues"][0][:46], BODY, INK)], 900, pad=(38, 26))
end_p, end_sh = panel((960, 520), radius=36, fill=LINEN + (246,))
d = ImageDraw.Draw(end_p)
lg = logo.resize((560, int(560 * logo.height / logo.width)), Image.LANCZOS)
end_p.alpha_composite(lg, (200, 40))
d.text((480, 170), T["name"], font=HEAD, fill=NAVY, anchor="ma")
d.text((480, 268), "3 cedar fence pickets + two 2x2s", font=BODY, fill=INK, anchor="ma")
d.text((480, 318), "Beginner friendly \u00b7 one afternoon", font=BODY, fill=INK, anchor="ma")
kerf_line(d, 180, 780, 392)
d.text((480, 418), "Printable plan: link in bio", font=BODY_B, fill=ORANGE, anchor="ma")
d.text((480, 474), "3D test build rendered by Kerf, an AI hedgehog", font=SMALL, fill=MUTED, anchor="ma")
end_card = Image.new("RGBA", (1000, 560), (0, 0, 0, 0)); end_card.alpha_composite(end_sh, (0, 0)); end_card.alpha_composite(end_p, (20, 20))

lands = T["lands"]
CUT = "--cut35" in sys.argv
FMAP = list(range(1, END + 1))         # output frame i shows source frame FMAP[i]
if CUT:
    a0, b0 = T["intro"], END - 130
    target = 35 * FPS
    k = (b0 - a0) / max(1, target - a0 - (END - b0))
    mid, x = [], float(a0)
    while x < b0: mid.append(int(round(x))); x += k
    FMAP = list(range(1, a0)) + mid + list(range(b0, END + 1))
OUT_T = {}
for i, sf in enumerate(FMAP):
    OUT_T.setdefault(sf, i / FPS)


def out_time(sf):
    while sf not in OUT_T and sf > 0: sf -= 1
    return OUT_T.get(sf, 0.0)


def counter_layer(k):
    c = card([(f"{k}/{n_parts} parts", BODY_B, NAVY)], 250, pad=(30, 16))
    return c


counters = {k: counter_layer(k) for k in range(0, n_parts + 1)}


def frame_overlay(f):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    intro = T["intro"]; build_end = T["build_end"]
    place(ov, hook, (30, 170), fade(f, 4, intro + 30, 10), dy=-30)
    for i, (title, sub, a, b) in enumerate(steps):
        place(ov, step_cards[i], (30, 1290), fade(f, a + 2, b - 2, 7), dy=40)
    if T["intro"] <= f <= build_end + 20:
        k = sum(1 for x in lands if x <= f)
        place(ov, counters[k], (W - 300, 170 if f > intro + 30 else 2000), fade(f, intro + 30, build_end + 20, 6))
    place(ov, result, (70, 1290), fade(f, build_end + 4, END - 70, 8), dy=40)
    place(ov, end_card, (40, 560), fade(f, END - 62, END + 30, 10), dy=40)
    return ov


def render_frames(tmp):
    os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(FMAP, 1):
        base = Image.open(os.path.join(src, f"f_{f:04d}.png")).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
        base.alpha_composite(frame_overlay(f))
        if f > END - 62:     # gently soften the background behind the end card
            k = fade(f, END - 62, END + 30, 12)
            blur = base.filter(ImageFilter.GaussianBlur(6 * k)); base = Image.blend(base, blur, k)
            base.alpha_composite(frame_overlay(f))
        base.convert("RGB").save(os.path.join(tmp, f"c_{i:04d}.png"))


def synth_audio(path, sr=48000):
    n = int(sr * (len(FMAP) / FPS + 0.5)); a = np.zeros(n)
    rng = np.random.default_rng(3)

    def knock(t0, pitch=210.0, gain=0.5):
        i0 = int(t0 * sr); L = int(0.25 * sr); t = np.arange(L) / sr
        body = np.sin(2 * np.pi * pitch * t) * np.exp(-t * 28) + 0.5 * np.sin(2 * np.pi * pitch * 2.7 * t) * np.exp(-t * 45)
        click = rng.standard_normal(L) * np.exp(-t * 180) * 0.6
        s = (body + click) * gain
        a[i0:i0 + L] += s[: max(0, min(L, n - i0))]

    def noise_burst(t0, dur, lo, gain):
        i0 = int(t0 * sr); L = int(dur * sr); t = np.arange(L) / sr
        nz = rng.standard_normal(L); k = max(1, int(sr / lo)); nz = nz - np.convolve(nz, np.ones(k) / k, mode="same")
        env = np.sin(np.pi * np.minimum(1, t / dur)) ** 0.7
        s = nz * env * gain; a[i0:i0 + L] += s[: max(0, min(L, n - i0))]

    def buzz(t0, dur=0.3, gain=0.18):
        i0 = int(t0 * sr); L = int(dur * sr); t = np.arange(L) / sr
        s = gain * np.sign(np.sin(2 * np.pi * 170 * t)) * np.minimum(1, t * 60) * np.minimum(1, (dur - t) * 60)
        a[i0:i0 + L] += s[: max(0, min(L, n - i0))]

    if T.get("sounds"):     # v2: Kerf builds it himself
        for j, (fr, kind) in enumerate(T["sounds"]):
            t0 = out_time(fr)
            if kind == "saw": noise_burst(t0, 0.22, 900, 0.25)
            elif kind == "drill": buzz(t0)
            elif kind == "tape": noise_burst(t0, 0.35, 2500, 0.08)
            elif kind == "pop": knock(t0, pitch=480 + 60 * (j % 3), gain=0.16)
            elif kind == "knock": knock(t0 - 0.02, pitch=190 + 25 * (j % 4), gain=0.45)
    else:
        for j, lf in enumerate(lands):
            knock(out_time(lf) - 0.02, pitch=190 + 25 * (j % 4), gain=0.45)
    # soft pops for the plants, and a little three-note chime when the fit check passes
    for k in range(3):
        knock(out_time(T["build_end"] + 14 + k * 6), pitch=520 + 90 * k, gain=0.18)
    for k, fr in enumerate((523.25, 659.25, 783.99)):
        i0 = int(out_time(T["build_end"] + 6 + k * 4) * sr); L = int(1.2 * sr); t = np.arange(L) / sr
        s = 0.12 * np.sin(2 * np.pi * fr * t) * np.exp(-t * 3.2) * np.minimum(1, t * 200)
        a[i0:i0 + L] += s[: max(0, min(L, n - i0))]
    # quiet room tone so it never sounds dead
    tone = rng.standard_normal(n); tone = np.convolve(tone, np.ones(400) / 400, mode="same") * 0.02
    a += tone
    a = np.tanh(a * 1.2) * 0.8
    pcm = (a * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    tmp = os.path.join(os.path.dirname(out), "_composite")
    if "--only-cover" not in sys.argv:
        render_frames(tmp)
        wav = os.path.join(tmp, "sound.wav"); synth_audio(wav)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "c_%04d.png"),
                        "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "18", "-preset", "slow",
                        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
        print("wrote", out)
    # cover image for the Reel: last build frame with the hook
    f = T["build_end"] + 60
    base = Image.open(os.path.join(src, f"f_{f:04d}.png")).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    place(base, hook, (30, 170), 1.0)
    base.convert("RGB").save(out.replace(".mp4", "_cover.png"))
    print("cover done")
