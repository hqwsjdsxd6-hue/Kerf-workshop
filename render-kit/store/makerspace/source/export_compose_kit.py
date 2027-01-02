"""Pre-make everything compose.py would add (captions as full-frame transparent PNGs, the sound track, the frame map)
so the Reel can be assembled with Blender alone (compose_blender.py) on a Mac without Pillow or ffmpeg.
python3 export_compose_kit.py <timeline.json dir> <out_dir> [--cut35]"""
import sys, os, json, shutil
src_dir, out_dir = sys.argv[1], sys.argv[2]
cut = "--cut35" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["compose.py", src_dir, os.path.join(out_dir, "x.mp4")] + (["--cut35"] if cut else [])
code = open(os.path.join(HERE, "compose.py")).read().split('if __name__ == "__main__":')[0]
g = {"__name__": "compose_kit", "__file__": os.path.join(HERE, "compose.py")}
exec(code, g)
os.makedirs(os.path.join(out_dir, "cards"), exist_ok=True)
Image, W, H = g["Image"], g["W"], g["H"]


def full(layer, xy, name):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); c.alpha_composite(layer, (int(xy[0]), int(xy[1])))
    c.save(os.path.join(out_dir, "cards", name)); return "cards/" + name


T, FPS, END, fmap = g["T"], g["FPS"], g["END"], g["FMAP"]
ot = lambda sf: int(round(g["out_time"](sf) * FPS)) + 1          # output frame (1-based) for a source frame
ov = []
intro, bend = T["intro"], T["build_end"]
ov.append(dict(png=full(g["hook"], (30, 170), "hook.png"), a=ot(4), b=ot(intro + 30), ramp=10))
for i, (title, sub, a, b) in enumerate(T["steps"]):
    ov.append(dict(png=full(g["step_cards"][i], (30, 1290), f"step{i}.png"), a=ot(a + 2), b=ot(b - 2), ramp=7))
lands = sorted(T["lands"])
edges = [intro + 30] + [l for l in lands if l > intro + 30] + [bend + 20]
for k in range(len(edges) - 1):
    n_done = sum(1 for l in lands if l <= edges[k])
    ov.append(dict(png=full(g["counters"][n_done], (W - 300, 170), f"count{n_done:02d}.png"), a=ot(edges[k]), b=ot(edges[k + 1]) - 1, ramp=0))
ov.append(dict(png=full(g["result"], (70, 1290), "result.png"), a=ot(bend + 4), b=ot(END - 70), ramp=8))
ov.append(dict(png=full(g["end_card"], (40, 560), "endcard.png"), a=ot(END - 62), b=len(fmap) + 30, ramp=10))
tag = "35s" if cut else "full"
g["synth_audio"](os.path.join(out_dir, f"sound_{tag}.wav"))
json.dump(dict(fps=FPS, frames=fmap, overlays=ov, sound=f"sound_{tag}.wav", width=W, height=H),
          open(os.path.join(out_dir, f"plan_{tag}.json"), "w"))
print(tag, len(fmap), "frames,", len(ov), "overlays")
