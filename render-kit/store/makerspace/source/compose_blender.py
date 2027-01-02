"""Assemble the Reel with Blender only: rendered frames + caption PNGs + sound -> H.264 MP4.
$B -b --python source/compose_blender.py -- <frames_dir> <compose_kit_dir> <plan_full.json|plan_35s.json> <out.mp4>"""
import bpy, json, os, sys
argv = sys.argv[sys.argv.index("--") + 1:]
frames_dir, kit, plan_name, out = [os.path.abspath(a) if i != 2 else a for i, a in enumerate(argv[:4])]
P = json.load(open(os.path.join(kit, plan_name)))
sc = bpy.context.scene
sc.render.fps = P["fps"]; sc.render.resolution_x, sc.render.resolution_y = P["width"], P["height"]; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
se = sc.sequence_editor_create()
S = se.strips if hasattr(se, "strips") else se.sequences
N = len(P["frames"])
files = [f"f_{f:04d}.png" for f in P["frames"]]
base = S.new_image("frames", os.path.join(frames_dir, files[0]), 1, 1, fit_method="FIT")
for fn in files[1:]: base.elements.append(fn)
ch = 2
for o in P["overlays"]:
    a, b = max(1, o["a"]), min(N, o["b"])
    if b <= a: continue
    st = S.new_image(os.path.basename(o["png"]), os.path.join(kit, o["png"]), ch, a)
    st.frame_final_end = b + 1
    st.blend_type = "ALPHA_OVER"
    if o["ramp"]:
        r = o["ramp"]
        for fr, v in ((a, 0.0), (a + r, 1.0), (b - r, 1.0), (b, 0.0)):
            st.blend_alpha = v; st.keyframe_insert("blend_alpha", frame=fr)
    ch += 1
snd = S.new_sound("sound", os.path.join(kit, P["sound"]), ch, 1)
sc.frame_start, sc.frame_end = 1, (int(argv[4]) if len(argv) > 4 else N)
im = sc.render.image_settings
try:
    im.media_type = "VIDEO"
except Exception:
    pass
im.file_format = "FFMPEG"
ff = sc.render.ffmpeg
ff.format = "MPEG4"; ff.codec = "H264"; ff.constant_rate_factor = "HIGH"; ff.ffmpeg_preset = "GOOD"
ff.audio_codec = "AAC"; ff.audio_bitrate = 160; ff.audio_channels = "MONO"
sc.render.use_sequencer = True
sc.render.filepath = out
bpy.ops.render.render(animation=True)
print("wrote", out)
