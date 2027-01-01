"""Seamless loop Reel: upscale frames to 1080x1920, H.264, silent. Also writes a 3x version (30 s) and a cover.
python3 compose_loop.py ../out/loop_frames ../out/kerf_night_loop.mp4"""
import os, sys, subprocess, glob
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
fr = sorted(glob.glob(os.path.join(src, "f_*.png")))
tmp = os.path.join(os.path.dirname(out), "_loopc"); os.makedirs(tmp, exist_ok=True)
for i, p in enumerate(fr, 1):
    Image.open(p).convert("RGB").resize((1080, 1920), Image.LANCZOS).save(os.path.join(tmp, f"c_{i:04d}.png"))
enc = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "17", "-preset", "slow", "-movflags", "+faststart"]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(tmp, "c_%04d.png")] + enc + [out], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "2", "-i", out, "-c", "copy", out.replace(".mp4", "_30s.mp4")], check=True)
Image.open(os.path.join(tmp, "c_0001.png")).save(out.replace(".mp4", "_cover.png"))
print("ok", len(fr), "frames")
