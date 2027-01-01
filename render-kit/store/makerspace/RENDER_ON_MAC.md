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
- Compose after rendering, with Blender only (captions, sound and the MP4; no Pillow or ffmpeg needed):
      $B -b --python source/compose_blender.py -- out/kerfbuild_frames compose_kit plan_full.json out/linden_kerf_builds.mp4
      $B -b --python source/compose_blender.py -- out/kerfbuild_frames compose_kit plan_35s.json out/linden_kerf_builds_35s.mp4
  The night loop has no captions; to make its MP4 with Blender, use a plain image-sequence render of out/loop2_frames
  (or copy the frames back and run compose_loop.py in the cloud).
- Rough time: the Metal speed test was 6 s/frame on a simple scene, so budget 10-20 s/frame here:
  v2 about 3.5-7 h at 1080; the loop about 40-80 min. --res 720 cuts that roughly in half.
