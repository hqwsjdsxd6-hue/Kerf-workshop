# Kerf's virtual makerspace

A 3D shop (workbench, pegboard tools, 3D printer bench, plant shelf) with Kerf in it, plus a pipeline that
test-builds a plan from its own source geometry and renders a 9:16 Reel.

1. `python3 source/export_plan.py linden builds/linden.json` - pulls parts from store/picket-planter/source/plan.py, runs the dry-fit test.
2. `bpy-venv/python source/scene.py --build builds/linden.json --out out/linden_frames --res 720 --samples 10` - renders frames (add `--frames 8,200` for key stills, `--cam wide` for the room).
3. `python3 source/compose.py out/linden_frames out/linden_reel.mp4` - overlays, sound, MP4 + cover.

bpy venv: `python3.11 -m venv venv && venv/bin/pip install bpy` (Blender 5.0.1 from PyPI).
