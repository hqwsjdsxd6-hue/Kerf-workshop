# Rendering on the M2 (Blender 5.3 app, Metal GPU)

Get the kit from GitHub: repo hqwsjdsxd6-hue/kerf-workshop, branch `claude/project-thread-6o1mbt`, folder `render-kit/store/`.
Then, from `render-kit/store/makerspace`:

    B=/Applications/Blender.app/Contents/MacOS/Blender

    # v2: Kerf builds the Linden planter himself (1242 frames, about 52 s)
    $B -b --python source/scene.py -- --build builds/linden.json --out out/kerfbuild_frames \
       --kerfbuild --gpu --res 1080 --samples 32

    # night loop with big Kerf (240 frames, 10 s seamless)
    $B -b --python source/scene.py -- --build builds/linden.json --out out/loop2_frames \
       --loop 240 --gpu --res 1080 --samples 48

    # quick checks first: add --frames 88,640,1200 --res 540 --samples 12 to render a few stills

Notes
- `--gpu` picks Metal when Cycles finds it. At --res 1080 the frames are 1080x1920 (9:16).
- Frames land as out/.../f_0001.png ... plus timeline.json (captions and sound cues).
- Compose after rendering (needs Python 3 with Pillow and numpy, and ffmpeg):
      python3 source/compose.py out/kerfbuild_frames out/linden_kerf_builds.mp4
      python3 source/compose.py out/kerfbuild_frames out/linden_kerf_builds_35s.mp4 --cut35   # trimmed Reel cut
      python3 source/compose_loop.py out/loop2_frames out/kerf_night_loop.mp4
  compose.py upscales to 1080x1920 and adds captions + original synthesized sounds. If the Mac lacks
  Pillow/ffmpeg, copy the frame folders back to project files and compose in the cloud (takes ~10 min).
- Rough time: the Metal speed test was 6 s/frame on a simple scene, so budget 10-20 s/frame here:
  v2 about 3.5-7 h at 1080; the loop about 40-80 min. --res 720 cuts that roughly in half.
