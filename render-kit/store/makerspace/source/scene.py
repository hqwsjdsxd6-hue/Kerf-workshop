"""Kerf's virtual makerspace: builds the shop, Kerf, and an animated test build from a plan JSON.

Run with the bpy venv:
  python scene.py --build ../builds/linden.json --out ../out/frames/ [--still FRAME] [--res 1080] [--samples 40]
               [--start 1 --end 480] [--save-blend shop.blend]
"""
import bpy, bmesh, json, math, os, sys, argparse, random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
STORE = os.path.join(HERE, "..", "..")

ap = argparse.ArgumentParser()
ap.add_argument("--build", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--still", type=int, default=0)
ap.add_argument("--res", type=int, default=1080)      # width; height = 16/9 * width
ap.add_argument("--samples", type=int, default=40)
ap.add_argument("--start", type=int, default=1)
ap.add_argument("--end", type=int, default=0)
ap.add_argument("--save-blend", default="")
ap.add_argument("--cam", default="video")
ap.add_argument("--frames", default="")
ap.add_argument("--threads", type=int, default=0)
ap.add_argument("--loop", type=int, default=0)   # frames in a seamless loop (night scene)
ap.add_argument("--kerfbuild", action="store_true")   # v2: character-size Kerf builds the plan himself
ap.add_argument("--gpu", action="store_true")         # use the GPU (Metal on a Mac) if Cycles finds one
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
args = ap.parse_args(argv)
CHAR = bool(args.loop or args.kerfbuild)   # character-size Kerf standing behind the bench

FPS = 24
random.seed(7)


def hexc(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)


NAVY, ORANGE, LINEN, SAWDUST, MUSTARD = hexc("#1F3B4D"), hexc("#D9773A"), hexc("#F3EDE3"), hexc("#E5D8C4"), hexc("#E0A93B")
WALNUT, WALNUT_D, CREAM, INK = hexc("#7B4A2E"), hexc("#5E3721"), hexc("#FFFBF3"), hexc("#2B2520")
CHEEK = hexc("#E2A27A")

# ------------------------------------------------------------------ reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
coll = scene.collection


# ------------------------------------------------------------------ materials
def mat_basic(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit is not None:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def mat_image(name, path, rough=0.7, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(path))
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m


def mat_wood(name, light, dark, axis="X", ring_scale=90.0, rough=0.62, bump=0.0, var=0.12):
    """Procedural wood: noisy rings around the grain axis (object coords, metres)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    sc = {"X": (0.08, 1, 1), "Y": (1, 0.08, 1), "Z": (1, 1, 0.08)}[axis]
    mp.inputs["Scale"].default_value = sc
    mp.inputs["Location"].default_value = (0.37, 0.53, 0.21)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; nz.inputs["Detail"].default_value = 2
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "VECTOR"; mix.inputs["Factor"].default_value = 0.06
    L.new(mp.outputs["Vector"], mix.inputs["A"]); L.new(nz.outputs["Color"], mix.inputs["B"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.rings_direction = axis
    wv.inputs["Scale"].default_value = ring_scale; wv.inputs["Distortion"].default_value = 7.0
    wv.inputs["Detail"].default_value = 0.0
    L.new(mix.outputs["Result"], wv.inputs["Vector"])
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 180.0; fine.inputs["Detail"].default_value = 0
    L.new(mp.outputs["Vector"], fine.inputs["Vector"])
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY_ADD"
    L.new(fine.outputs["Fac"], mm.inputs[0]); mm.inputs[1].default_value = 0.35
    L.new(wv.outputs["Fac"], mm.inputs[2])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = light
    cr.color_ramp.elements[1].position = 1.25; cr.color_ramp.elements[1].color = dark
    L.new(mm.outputs["Value"], cr.inputs["Fac"])
    oi = N.new("ShaderNodeObjectInfo")
    hsv = N.new("ShaderNodeHueSaturation")
    vmath = N.new("ShaderNodeMapRange"); vmath.inputs["To Min"].default_value = 1 - var; vmath.inputs["To Max"].default_value = 1 + var
    L.new(oi.outputs["Random"], vmath.inputs["Value"])
    L.new(vmath.outputs["Result"], hsv.inputs["Value"])
    L.new(cr.outputs["Color"], hsv.inputs["Color"])
    L.new(hsv.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
        L.new(mm.outputs["Value"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


# ------------------------------------------------------------------ mesh helpers
def link(ob):
    coll.objects.link(ob); return ob


def mesh_from_faces(name, faces, mat=None, bevel=0.0015, smooth=False):
    """faces: list of polygons, each a list of (x,y,z). Welds vertices, drops faces shared by two solids."""
    key = lambda p: (round(p[0], 6), round(p[1], 6), round(p[2], 6))
    verts, idx = [], {}
    polys = []
    for f in faces:
        ids = []
        for p in f:
            k = key(p)
            if k not in idx: idx[k] = len(verts); verts.append(k)
            ids.append(idx[k])
        polys.append(ids)
    cnt = {}
    for pl in polys: cnt[frozenset(pl)] = cnt.get(frozenset(pl), 0) + 1
    polys = [pl for pl in polys if cnt[frozenset(pl)] == 1 and len(set(pl)) >= 3]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], polys); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    # origin at centre of the bounding box so animation pivots nicely
    c = sum((Vector(v.co) for v in me.vertices), Vector()) / len(me.vertices)
    me.transform(__import__("mathutils").Matrix.Translation(-c)); ob.location = c
    if mat: me.materials.append(mat)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = "ANGLE"
    if smooth: me.shade_smooth()
    return ob


def cube(name, size, loc, mat, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name; ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 2
    return ob


def cyl(name, r, depth, loc, mat, rot=(0, 0, 0), verts=32, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object; ob.name = name; ob.data.materials.append(mat)
    if smooth: ob.data.shade_smooth()
    return ob


def sphere(name, r, loc, mat, scale=(1, 1, 1), seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    ob = bpy.context.active_object; ob.name = name; ob.scale = scale; ob.data.materials.append(mat)
    ob.data.shade_smooth(); return ob


def plane_img(name, w, h, loc, rot, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name; ob.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); ob.data.materials.append(mat); return ob


def parent_keep(child, parent):
    bpy.context.view_layer.update()
    child.parent = parent; child.matrix_parent_inverse = parent.matrix_world.inverted()


# ------------------------------------------------------------------ the shop
BENCH_H, BENCH_W, BENCH_D = 0.88, 1.9, 0.8
BENCH_Y = 0.0
if CHAR:
    BENCH_D, BENCH_Y = 0.62, -0.55
WALL_Y = 0.75     # back wall plane (y), bench is centred at y=0, camera at -y

m_floor = bpy.data.materials.new("floor"); m_floor.use_nodes = True
nt = m_floor.node_tree; b = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 3
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = hexc("#8F877C"); cr.color_ramp.elements[1].color = hexc("#B7AFA3")
nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.85

m_wall = mat_basic("wall", LINEN, 0.9)
m_wall2 = mat_basic("wall_side", hexc("#E9E0D2"), 0.9)
m_bench = mat_wood("bench_maple", hexc("#D8B88A"), hexc("#BE9566"), "X", ring_scale=30, var=0.05)
m_benchleg = mat_wood("bench_leg", hexc("#C9A273"), hexc("#9C7247"), "Z", ring_scale=60, var=0.04)
m_peg = mat_image("pegboard", os.path.join(ASSETS, "pegboard.png"), 0.8)
m_sign = mat_image("sign", os.path.join(ASSETS, "sign.png"), 0.6)
m_board = mat_image("board", os.path.join(ASSETS, "board.png"), 0.85)
m_metal = mat_basic("steel", hexc("#9AA3A8"), 0.35, 0.9)
m_dark = mat_basic("dark", hexc("#2E2F31"), 0.5, 0.2)
m_orange = mat_basic("orange", ORANGE, 0.45)
m_navy = mat_basic("navy", NAVY, 0.45)
m_mustard = mat_basic("mustard", MUSTARD, 0.5)
m_terra = mat_basic("terracotta", hexc("#C0673F"), 0.8)
m_leaf = mat_basic("leaf", hexc("#4E7D3A"), 0.55)
m_leaf2 = mat_basic("leaf2", hexc("#6E9B45"), 0.55)
m_soil = mat_basic("soil", hexc("#3A2A1E"), 0.95)
m_window = mat_basic("window", (1, 1, 1, 1), 0.2, emit=hexc("#FFF1DC"), emit_strength=3.0)
m_handle = mat_wood("handle", hexc("#C8955F"), hexc("#8E5E36"), "X", ring_scale=200)

# floor and walls
cube("floor", (8, 8, 0.02), (0, 0, -0.01), m_floor)
cube("back_wall", (8, 0.05, 3.0), (0, WALL_Y + 0.025, 1.5), m_wall)
cube("left_wall", (0.05, 8, 3.0), (-1.9, 0, 1.5), m_wall2)
cube("right_wall", (0.05, 8, 3.0), (2.3, 0, 1.5), m_wall2)
cube("ceiling", (8, 8, 0.05), (0, 0, 3.0), mat_basic("ceiling", hexc("#F6F1E8"), 0.9))
# baseboard
cube("baseboard", (8, 0.02, 0.1), (0, WALL_Y - 0.01, 0.05), mat_basic("trim", hexc("#FFFBF3"), 0.5))
# window on left wall (light source)
win = cube("window", (0.02, 1.1, 1.0), (-1.87, 0.0, 1.65), m_window)
cube("window_frame_t", (0.06, 1.2, 0.06), (-1.86, 0.0, 2.18), m_bench)
cube("window_frame_b", (0.08, 1.2, 0.06), (-1.86, 0.0, 1.12), m_bench)
cube("window_frame_m", (0.05, 0.04, 1.0), (-1.86, 0.0, 1.65), m_bench)

# workbench: thick top, legs, stretchers, lower shelf
cube("bench_top", (BENCH_W, BENCH_D, 0.06), (0, BENCH_Y, BENCH_H - 0.03), m_bench, bevel=0.004)
for sx in (-1, 1):
    for sy in (-1, 1):
        cube(f"bench_leg{sx}{sy}", (0.08, 0.08, BENCH_H - 0.06), (sx * (BENCH_W / 2 - 0.1), BENCH_Y + sy * (BENCH_D / 2 - 0.08), (BENCH_H - 0.06) / 2), m_benchleg, bevel=0.003)
cube("bench_shelf", (BENCH_W - 0.12, BENCH_D - 0.1, 0.03), (0, BENCH_Y, 0.18), m_bench, bevel=0.003)
cube("bench_apron", (BENCH_W - 0.2, 0.03, 0.1), (0, BENCH_Y - BENCH_D / 2 + 0.06, BENCH_H - 0.11), m_benchleg, bevel=0.002)
# a stack of cedar pickets on the lower shelf (the raw stock)
m_cedar_raw = mat_wood("cedar_raw", hexc("#C48555"), hexc("#8C4F31"), "X", ring_scale=55)
for i in range(0):
    cube(f"stock{i}", (1.5, 0.14, 0.016), (-0.05 + i * 0.01, -0.05 + i * 0.02, 0.204 + i * 0.016), m_cedar_raw, bevel=0.001)

# pegboard + tools
PEG_Z0, PEG_Z1 = 1.05, 1.95
plane_img("pegboard", 1.7, PEG_Z1 - PEG_Z0, (0, WALL_Y - 0.02, (PEG_Z0 + PEG_Z1) / 2), (math.pi / 2, 0, 0), m_peg)
cube("peg_frame_t", (1.76, 0.03, 0.04), (0, WALL_Y - 0.025, PEG_Z1 + 0.02), m_benchleg)
cube("peg_frame_b", (1.76, 0.03, 0.04), (0, WALL_Y - 0.025, PEG_Z0 - 0.02), m_benchleg)
TY = WALL_Y - 0.04
# hand saw: steel blade + wooden handle
blade = bpy.data.meshes.new("saw_blade")
bl = [(0, 0, 0), (0.5, 0, 0.03), (0.5, 0, 0.11), (0, 0, 0.13)]
blade.from_pydata(bl, [], [(0, 1, 2, 3)]); blade.update()
sb = bpy.data.objects.new("saw_blade", blade); link(sb); sb.location = (-0.75, TY, 1.62)
sol = sb.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.002; blade.materials.append(m_metal)
cube("saw_handle", (0.12, 0.025, 0.12), (-0.8, TY, 1.685), m_handle, bevel=0.01)
# try square
cube("square_blade", (0.3, 0.004, 0.03), (-0.1, TY, 1.75), m_metal)
cube("square_stock", (0.03, 0.018, 0.16), (-0.25, TY, 1.69), m_handle, bevel=0.002)
# mallet
cube("mallet_head", (0.13, 0.07, 0.07), (0.2, TY - 0.02, 1.8), m_handle, bevel=0.006)
cube("mallet_handle", (0.025, 0.02, 0.28), (0.2, TY - 0.02, 1.63), m_handle, bevel=0.004)
# three orange F-clamps
for i in range(3):
    x = 0.45 + i * 0.12
    cube(f"clamp_bar{i}", (0.012, 0.006, 0.38), (x, TY, 1.55), m_metal)
    cube(f"clamp_jaw_t{i}", (0.07, 0.02, 0.03), (x + 0.03, TY - 0.01, 1.72), m_orange, bevel=0.004)
    cube(f"clamp_jaw_b{i}", (0.07, 0.02, 0.03), (x + 0.03, TY - 0.01, 1.45), m_orange, bevel=0.004)
    cyl(f"clamp_grip{i}", 0.014, 0.08, (x + 0.05, TY - 0.01, 1.40), m_navy)
# tape measure
cyl("tape", 0.04, 0.03, (-0.45, TY - 0.015, 1.25), m_mustard, rot=(math.pi / 2, 0, 0))
# chisels in a rack
cube("chisel_rack", (0.34, 0.05, 0.03), (0.0, TY - 0.02, 1.32), m_benchleg, bevel=0.003)
for i in range(4):
    x = -0.12 + i * 0.08
    cube(f"chisel_blade{i}", (0.012 + i * 0.004, 0.004, 0.09), (x, TY - 0.02, 1.27), m_metal)
    cyl(f"chisel_handle{i}", 0.011, 0.09, (x, TY - 0.02, 1.38), m_handle)

# shop sign above pegboard
cube("sign_back", (1.12, 0.03, 0.27), (0, WALL_Y - 0.02, 2.22), m_benchleg, bevel=0.004)
plane_img("sign_face", 1.06, 0.2385, (0, WALL_Y - 0.036, 2.22), (math.pi / 2, 0, 0), m_sign)
# "test bench" board on the left
plane_img("test_board", 0.34, 0.238, (-1.2, WALL_Y - 0.02, 1.55), (math.pi / 2, 0, 0), m_board)

# garden corner: wall shelf with potted plants, upper left
cube("plant_shelf", (0.6, 0.18, 0.025), (1.25, WALL_Y - 0.09, 1.95), m_bench, bevel=0.002)


def potted(x, y, z, r, n_leaves, seed):
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_cone_add(radius1=r * 0.78, radius2=r, depth=r * 1.6, location=(x, y, z + r * 0.8), vertices=32)
    pot = bpy.context.active_object; pot.data.materials.append(m_terra); pot.data.shade_smooth()
    cyl("soil_d", r * 0.94, 0.005, (x, y, z + r * 1.58), m_soil)
    for k in range(n_leaves):
        a = rnd.uniform(0, 2 * math.pi); tilt = rnd.uniform(0.3, 0.9)
        L = r * rnd.uniform(1.4, 2.4)
        cx, cy = x + math.cos(a) * L * 0.35 * math.sin(tilt), y + math.sin(a) * L * 0.35 * math.sin(tilt)
        lf = sphere("leaf", L * 0.5, (cx, cy, z + r * 1.6 + L * 0.42 * math.cos(tilt)), m_leaf if k % 2 else m_leaf2, (0.32, 0.12, 1.0), seg=16)
        lf.rotation_euler = (tilt * math.sin(a), -tilt * math.cos(a), a)


potted(1.05, WALL_Y - 0.09, 1.9625, 0.045, 7, 1)
potted(1.25, WALL_Y - 0.09, 1.9625, 0.055, 9, 2)
potted(1.45, WALL_Y - 0.09, 1.9625, 0.04, 6, 3)
# shelf of printed parts on the left
cube("print_shelf", (0.6, 0.16, 0.025), (-1.2, WALL_Y - 0.08, 1.95), m_bench, bevel=0.002)
for i, (col, h) in enumerate(((SAWDUST, 0.07), (ORANGE, 0.05), (NAVY, 0.06), (MUSTARD, 0.045))):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.03 + 0.006 * (i % 2), depth=h, location=(-1.4 + i * 0.13, WALL_Y - 0.08, 1.9625 + h / 2), vertices=6 if i % 2 == 0 else 24)
    bpy.context.active_object.data.materials.append(mat_basic(f"pla{i}", col, 0.4))
# floor plant
potted(-1.6, 0.4, 0.0, 0.12, 14, 4)

# 3D printer side bench on the right
PB_X = 1.55
cube("pbench_top", (0.6, 0.6, 0.04), (PB_X, 0.2, 0.92), m_bench, bevel=0.003)
for sx in (-1, 1):
    for sy in (-1, 1):
        cube(f"pbench_leg{sx}{sy}", (0.05, 0.05, 0.9), (PB_X + sx * 0.26, 0.2 + sy * 0.26, 0.45), m_benchleg)
PZ = 0.94
cube("printer_base", (0.42, 0.4, 0.06), (PB_X, 0.25, PZ + 0.03), m_dark, bevel=0.004)
for sx in (-1, 1):
    cube(f"printer_post{sx}", (0.03, 0.03, 0.46), (PB_X + sx * 0.19, 0.35, PZ + 0.29), m_dark)
cube("printer_gantry", (0.42, 0.03, 0.03), (PB_X, 0.35, PZ + 0.34), m_dark)
cube("printer_top", (0.42, 0.03, 0.03), (PB_X, 0.35, PZ + 0.52), m_dark)
cube("printer_bed", (0.3, 0.3, 0.008), (PB_X, 0.2, PZ + 0.07), m_metal)
head = cube("printer_head", (0.07, 0.06, 0.07), (PB_X, 0.3, PZ + 0.32), m_orange, bevel=0.006)
cyl("spool", 0.09, 0.06, (PB_X + 0.12, 0.45, PZ + 0.62), m_orange, rot=(0, math.pi / 2, 0))
cyl("spool_hub", 0.035, 0.065, (PB_X + 0.12, 0.45, PZ + 0.62), m_dark, rot=(0, math.pi / 2, 0))
# the print in progress: a small hexagonal planter growing during the video
bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.09, location=(PB_X, 0.2, PZ + 0.074), vertices=6)
printed = bpy.context.active_object; printed.name = "print_job"; printed.data.materials.append(mat_basic("pla", SAWDUST, 0.4))
printed.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.045)))

# lumber leaning against the left wall
for i in range(5):
    cube(f"lumber{i}", (0.04, 0.09, 2.2), (-1.8 + i * 0.012, -0.6 + i * 0.11, 1.05), m_cedar_raw, bevel=0.002,
         rot=(0, math.radians(-8 + i), 0))

# ------------------------------------------------------------------ the build
data = json.load(open(args.build))
meta = data["meta"]
size = [v * 0.0254 for v in meta["size_in"]]
# put the build centred on the bench top, a little toward the camera
OFF = Vector((-0.12 - size[0] / 2, -0.12 - size[1] / 2, BENCH_H))
if args.loop:
    OFF = Vector((0.32, BENCH_Y - 0.05 - size[1] / 2, BENCH_H))
if args.kerfbuild:
    OFF = Vector((0.05, BENCH_Y - 0.12 - size[1] / 2, BENCH_H))
if CHAR:   # the step Kerf stands on behind the bench
    cube("kerf_step", (BENCH_W, 0.5, BENCH_H), (0, BENCH_Y + BENCH_D / 2 + 0.27, BENCH_H / 2), m_benchleg, bevel=0.004)
m_cedar = mat_wood("cedar_X", hexc("#C48555"), hexc("#8C4F31"), "X", ring_scale=55)
m_cedarY = mat_wood("cedar_Y", hexc("#C48555"), hexc("#8C4F31"), "Y", ring_scale=55)
m_cedarZ = mat_wood("cedar_Z", hexc("#BD7E50"), hexc("#83492E"), "Z", ring_scale=55)
byaxis = {0: m_cedar, 1: m_cedarY, 2: m_cedarZ}

parts = []   # (obj, step_index, order)
for si, st in enumerate(data["steps"]):
    for pi, p in enumerate(st["parts"]):
        faces = [[[c[0] + OFF.x, c[1] + OFF.y, c[2] + OFF.z] for c in f] for s in p["solids"] for f in s]
        xs = [c[0] for f in faces for c in f]; ys = [c[1] for f in faces for c in f]; zs = [c[2] for f in faces for c in f]
        ext = [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)]
        ob = mesh_from_faces(f"part_{p['key']}", faces, byaxis[ext.index(max(ext))], bevel=0.0012)
        parts.append((ob, si, pi))

# soil + plants that grow in at the end
sr = [v * 0.0254 for v in meta["soil_rect_in"]]
soil_top = (meta["soil_top_in"] + meta["z_shift_in"]) * 0.0254 + OFF.z
soil = cube("soil_fill", (sr[2] - sr[0] - 0.004, sr[3] - sr[1] - 0.004, 0.03),
            (OFF.x + (sr[0] + sr[2]) / 2, OFF.y + (sr[1] + sr[3]) / 2, soil_top - 0.015), m_soil)
plants = []
rnd = random.Random(11)
for k in range(3):
    px = OFF.x + sr[0] + (sr[2] - sr[0]) * (0.2 + 0.3 * k); py = OFF.y + (sr[1] + sr[3]) / 2
    em = bpy.data.objects.new(f"plant{k}", None); link(em); em.location = (px, py, soil_top)
    for j in range(9 + k * 2):
        a = j * 2.4 + rnd.uniform(-0.2, 0.2); tilt = rnd.uniform(0.25, 0.85); L = rnd.uniform(0.09, 0.16)
        lf = sphere("pleaf", L * 0.5, (px + math.cos(a) * L * 0.3 * math.sin(tilt), py + math.sin(a) * L * 0.3 * math.sin(tilt),
                                      soil_top + L * 0.45 * math.cos(tilt)), m_leaf if j % 2 else m_leaf2, (0.34, 0.13, 1.0), seg=16)
        lf.rotation_euler = (tilt * math.sin(a), -tilt * math.cos(a), a)
        parent_keep(lf, em)
    plants.append(em)

BUILD_C = Vector((OFF.x + size[0] / 2, OFF.y + size[1] / 2, BENCH_H + size[2] * 0.45))

# ------------------------------------------------------------------ Kerf
KX, KY = OFF.x + size[0] + 0.19, OFF.y + size[1] * 0.1
kerf = bpy.data.objects.new("Kerf", None); link(kerf); kerf.location = (KX, KY, BENCH_H)
R = 0.095
m_spine = mat_basic("spine", WALNUT, 0.75); m_spine_d = mat_basic("spine_dark", WALNUT_D, 0.75)
m_face = mat_basic("face", SAWDUST, 0.8); m_eye = mat_basic("eye", NAVY, 0.15)
m_white = mat_basic("white", (1, 1, 1, 1), 0.1); m_cheek = mat_basic("cheek", CHEEK, 0.8)
body = sphere("k_body", R, (KX, KY, BENCH_H + R * 1.05), m_spine, (1.0, 0.92, 1.0))
face = sphere("k_face", R * 0.78, (KX, KY - R * 0.5, BENCH_H + R * 0.95), m_face, (0.92, 0.6, 0.82))
for sx in (-1, 1):
    sphere("k_eye", R * 0.12, (KX + sx * R * 0.3, KY - R * 0.98, BENCH_H + R * 1.12), m_eye, (1, 0.6, 1.1))
    sphere("k_glint", R * 0.04, (KX + sx * R * 0.3 + R * 0.04, KY - R * 1.05, BENCH_H + R * 1.18), m_white)
    sphere("k_cheek", R * 0.13, (KX + sx * R * 0.52, KY - R * 0.86, BENCH_H + R * 0.82), m_cheek, (1, 0.35, 0.8))
    sphere("k_foot", R * 0.2, (KX + sx * R * 0.45, KY - R * 0.45, BENCH_H + R * 0.12), m_spine_d, (1, 1.3, 0.6))
sphere("k_nose", R * 0.13, (KX, KY - R * 1.04, BENCH_H + R * 0.86), m_eye, (1.25, 0.8, 0.85))
sphere("k_nose_glint", R * 0.035, (KX + R * 0.03, KY - R * 1.13, BENCH_H + R * 0.9), m_white)
# smile: a short arc of a torus
bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.16, minor_radius=R * 0.022, location=(KX, KY - R * 1.0, BENCH_H + R * 0.74),
                                 rotation=(math.pi / 2, 0, 0), major_segments=32, minor_segments=8)
smile = bpy.context.active_object; smile.name = "k_smile"; smile.data.materials.append(m_eye)
bm = bmesh.new(); bm.from_mesh(smile.data)
kill = [v for v in bm.verts if v.co.y > -R * 0.05]   # keep the lower arc (local y after rotation maps to z)
bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(smile.data); bm.free(); smile.data.shade_smooth()

# spines: cones on the back and top of the body, pointing outward
bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.0, depth=0.085, vertices=12)
cone_proto = bpy.context.active_object; cone_proto.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.0425)))
cone_me = cone_proto.data; bpy.data.objects.remove(cone_proto)
n = 140; golden = math.pi * (3 - math.sqrt(5))
centre = Vector((KX, KY, BENCH_H + R * 1.05))
spines = []
for i in range(n):
    yv = 1 - (i / (n - 1)) * 2; rad = math.sqrt(max(0, 1 - yv * yv)); th = golden * i
    d = Vector((math.cos(th) * rad, yv, math.sin(th) * rad))
    # skip the face area (front, -y) and the underside
    if d.y < -0.25 and d.z < 0.55: continue
    if d.z < -0.45: continue
    d.y += 0.25; d.normalize()
    ob = bpy.data.objects.new("k_spine", cone_me.copy()); link(ob)
    ob.data.materials.append(m_spine if i % 3 else m_spine_d)
    ob.location = centre + Vector((d.x * R * 0.9, d.y * R * 0.85, d.z * R * 0.9))
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    s = random.uniform(0.85, 1.2); ob.scale = (s, s, s * random.uniform(0.9, 1.25))
    spines.append(ob)
# three orange shaving curls tucked in the spines
for (ax_, az_) in ((-0.55, 0.55), (0.05, 0.92), (0.6, 0.6)):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.018, minor_radius=0.005, location=centre + Vector((ax_ * R * 1.05, 0.0, az_ * R * 1.05)),
                                     rotation=(math.pi / 2 + 0.3, 0.2, ax_), major_segments=24, minor_segments=8)
    c = bpy.context.active_object; c.name = "k_curl"; c.data.materials.append(m_orange); c.data.shade_smooth()
# carpenter's pencil tucked behind on the right
pen = cyl("k_pencil", 0.011, 0.16, centre + Vector((R * 0.65, 0.01, R * 0.85)), m_mustard, rot=(0, math.radians(32), 0), verts=6, smooth=False)
bpy.ops.mesh.primitive_cone_add(radius1=0.011, radius2=0.002, depth=0.03, vertices=6,
                                location=centre + Vector((R * 0.65 + 0.095 * math.sin(math.radians(32)), 0.01, R * 0.85 + 0.095 * math.cos(math.radians(32)))),
                                rotation=(0, math.radians(32), 0))
tip = bpy.context.active_object; tip.name = "k_pencil_tip"; tip.data.materials.append(mat_wood("pencilwood", hexc("#E3B98A"), hexc("#C99A6A"), "Z", 300))
band = cyl("k_pencil_band", 0.0115, 0.012, centre + Vector((R * 0.65 + 0.06 * math.sin(math.radians(32)), 0.01, R * 0.85 + 0.06 * math.cos(math.radians(32)))),
           m_orange, rot=(0, math.radians(32), 0), verts=6, smooth=False)

# stubby arms: a pivot at each shoulder, arm + paw hang from it, a socket empty at the paw holds tools
arm_piv, paw_socket = {}, {}
for sx, nm in ((-1, "L"), (1, "R")):
    sh = Vector((KX + sx * R * 0.8, KY - R * 0.3, BENCH_H + R * 0.82))
    pv = bpy.data.objects.new(f"k_armpiv_{nm}", None); link(pv); pv.location = sh; pv.empty_display_size = R * 0.2
    a = cyl(f"ka_arm_{nm}", R * 0.13, R * 0.75, sh + Vector((0, 0, -R * 0.37)), m_spine_d, verts=20)
    pw = sphere(f"ka_paw_{nm}", R * 0.18, sh + Vector((0, 0, -R * 0.8)), m_spine_d, (1, 1, 0.9), seg=24)
    so = bpy.data.objects.new(f"ka_socket_{nm}", None); link(so); so.location = sh + Vector((0, 0, -R * 0.85))
    for o in (a, pw, so): parent_keep(o, pv)
    arm_piv[nm], paw_socket[nm] = pv, so
    pv.rotation_euler = (math.radians(-35), 0, sx * math.radians(-8))
    if not CHAR:
        for o in (a, pw): o.hide_render = True
kerf_parts = [o for o in bpy.data.objects if o.name.startswith("k_")]
for o in kerf_parts: parent_keep(o, kerf)
eyes = [o for o in kerf_parts if o.name.startswith("k_eye") or o.name.startswith("k_glint")]
kerf.rotation_euler = (0, 0, math.radians(18))   # turned a little toward the build
KS = 1.0
if CHAR:
    KS = 3.6
    kerf.scale = (KS, KS, KS); kerf.rotation_euler = (0, 0, 0)
    kerf.location = (-0.35, BENCH_Y + BENCH_D / 2 + 0.2, BENCH_H + 0.01)
    for o in kerf_parts:
        if o.name.startswith("k_foot"): o.hide_render = True

# ------------------------------------------------------------------ lights
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = hexc("#CFC4B4")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.2


def area(name, loc, size, power, color, target):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = power; ld.color = color[:3]
    ob = bpy.data.objects.new(name, ld); link(ob); ob.location = loc
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); return ob


area("key", (-0.6, -1.7, 2.5), 1.6, 150, (1.0, 0.93, 0.84), BUILD_C)
area("fill", (1.6, -1.4, 1.6), 2.0, 45, (0.88, 0.92, 1.0), BUILD_C)
area("rim", (0.6, 0.6, 2.6), 1.0, 70, (1.0, 0.85, 0.7), BUILD_C)
area("top", (0, -0.3, 2.9), 3.0, 50, (1.0, 0.96, 0.9), (0, 0, 0))

if args.loop:
    exec(open(os.path.join(HERE, "loop_extras.py")).read())
elif args.kerfbuild:
    exec(open(os.path.join(HERE, "kerfbuild_extras.py")).read())
else:
    # ------------------------------------------------------------------ animation timeline
    INTRO = 48
    STAGGER = 7
    SETTLE = 12
    HOLD = 22
    t = INTRO
    step_frames = []      # (title, sub, start, end)
    land_frames = []      # frame each part lands (for sound)
    for si, st in enumerate(data["steps"]):
        start = t
        for ob, s, pi in [p for p in parts if p[1] == si]:
            t0 = t; t1 = t + SETTLE
            final = ob.location.copy(); final_rot = ob.rotation_euler.copy()
            lift = Vector((0, -0.05, 0.32)) if si != 0 else Vector((0, 0, 0.35))
            ob.location = final + lift; ob.rotation_euler = (final_rot.x + random.uniform(-0.15, 0.15), final_rot.y + random.uniform(-0.15, 0.15), final_rot.z + random.uniform(-0.3, 0.3))
            ob.scale = (0.001, 0.001, 0.001)
            ob.keyframe_insert("location", frame=t0); ob.keyframe_insert("rotation_euler", frame=t0); ob.keyframe_insert("scale", frame=t0 - 1)
            ob.scale = (1, 1, 1); ob.keyframe_insert("scale", frame=t0 + 2)
            ob.location = final; ob.rotation_euler = final_rot
            ob.keyframe_insert("location", frame=t1); ob.keyframe_insert("rotation_euler", frame=t1)
            land_frames.append(t1)
            t += STAGGER
        t += SETTLE + HOLD
        step_frames.append((st["title"], st["sub"], start, t))
    BUILD_END = t
    def fcurves_of(ob):
        ad = ob.animation_data
        if not (ad and ad.action): return []
        act = ad.action
        if hasattr(act, "fcurves"): return list(act.fcurves)
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return list(cb.fcurves) if cb else []


    for ob, *_ in parts:
        for fc in fcurves_of(ob):
            if fc.data_path == "scale": continue
            for kp in fc.keyframe_points:
                kp.interpolation = "BACK"; kp.easing = "EASE_OUT"; kp.back = 1.15

    # soil + plants pop in after the build
    SOIL_T = BUILD_END
    soil.hide_render = True; soil.keyframe_insert("hide_render", frame=1); soil.keyframe_insert("hide_render", frame=SOIL_T - 1)
    soil.hide_render = False; soil.keyframe_insert("hide_render", frame=SOIL_T)
    soil.scale = (1, 1, 0.001); soil.keyframe_insert("scale", frame=SOIL_T)
    soil.scale = (1, 1, 1); soil.keyframe_insert("scale", frame=SOIL_T + 10)
    for k, em in enumerate(plants):
        em.scale = (0.001,) * 3; em.keyframe_insert("scale", frame=SOIL_T + 8 + k * 6)
        em.scale = (1, 1, 1); em.keyframe_insert("scale", frame=SOIL_T + 24 + k * 6)
    END = SOIL_T + 24 + 6 * 2 + 96
    scene.frame_start, scene.frame_end = 1, END

    # print job grows across the whole clip, head follows
    printed.scale = (1, 1, 0.05); printed.keyframe_insert("scale", frame=1)
    printed.scale = (1, 1, 1); printed.keyframe_insert("scale", frame=END)
    head.keyframe_insert("location", frame=1)
    for f in range(1, END + 1, 12):
        head.location.x = PB_X + 0.04 * math.sin(f * 0.9); head.location.z = PZ + 0.32 + 0.0
        head.keyframe_insert("location", frame=f)

    # Kerf: idle bob + blinks, hop after each step and a big hop at the end
    kerf_base = kerf.location.copy()
    hops = [e for (_, _, _, e) in step_frames] + [END - 70]
    for f in range(1, END + 1, 4):
        z = 0.006 * math.sin(f / FPS * 2 * math.pi * 0.8)
        for h in hops:
            u = (f - (h - 10)) / 14.0
            if 0 <= u <= 1: z += (0.09 if h == hops[-1] else 0.05) * math.sin(u * math.pi)
        kerf.location = kerf_base + Vector((0, 0, z)); kerf.keyframe_insert("location", frame=f)
        turn = 18 + 6 * math.sin(f / FPS * 0.9)
        if f > END - 80: turn = 18 - min(1, (f - (END - 80)) / 20) * 28     # turns to the camera at the end
        kerf.rotation_euler = (0, 0, math.radians(turn)); kerf.keyframe_insert("rotation_euler", frame=f)
    for o in eyes:
        base = o.scale.copy()
        for bf in list(range(40, END, 61)):
            for df, sz in ((0, 1.0), (2, 0.1), (4, 0.1), (6, 1.0)):
                o.scale = (base.x, base.y, base.z * sz); o.keyframe_insert("scale", frame=bf + df)

    # ------------------------------------------------------------------ camera
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 26; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36 * 16 / 9 * 0.5625 * 1.0
    cam_d.sensor_height = 36.0
    cam = bpy.data.objects.new("cam", cam_d); link(cam); scene.camera = cam
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 4.0
    focus = bpy.data.objects.new("focus", None); link(focus)
    look = BUILD_C + Vector((0.13, 0, -0.02))
    focus.location = look; cam_d.dof.focus_object = focus
    trk = cam.constraints.new("TRACK_TO"); trk.target = focus; trk.track_axis = "TRACK_NEGATIVE_Z"; trk.up_axis = "UP_Y"


    def cam_at(f, az, el, dist, look_off=(0, 0, 0)):
        a, e = math.radians(az), math.radians(el)
        cam.location = look + Vector((math.sin(a) * math.cos(e) * dist, -math.cos(a) * math.cos(e) * dist, math.sin(e) * dist))
        cam.keyframe_insert("location", frame=f)
        focus.location = look + Vector(look_off); focus.keyframe_insert("location", frame=f)


    if args.cam == "video":
        sf = [x[2] for x in step_frames]
        cam_at(1, -2, 12, 2.7, (0.3, 0.3, 0.45))
        cam_at(INTRO - 4, -10, 18, 1.75, (0, 0, 0.18))
        cam_at(sf[1], -5, 21, 1.7, (0, 0, 0.16))
        cam_at(sf[2], 5, 30, 1.65, (0, 0, 0.12))
        cam_at(sf[3], 11, 38, 1.6, (0, 0, 0.08))
        cam_at(BUILD_END, 15, 37, 1.6, (0, 0, 0.08))
        cam_at(END - 50, 18, 31, 1.6, (-0.02, 0, 0.1))
        cam_at(END, 20, 29, 1.65, (-0.02, 0, 0.1))
    elif args.cam == "wide":
        cam_d.lens = 22; cam_at(1, -5, 18, 3.1, (0, 0.2, 0.35))
    else:
        cam_at(1, 28, 16, 1.25)


# ------------------------------------------------------------------ render settings
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
if args.gpu:
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                cp.compute_device_type = t; cp.get_devices()
                if any(d.type == t for d in cp.devices):
                    for d in cp.devices: d.use = True
                    scene.cycles.device = "GPU"; print("GPU:", t); break
            except Exception:
                pass
    except Exception as e:
        print("no GPU", e)
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2; scene.cycles.glossy_bounces = 1; scene.cycles.transmission_bounces = 1
scene.cycles.transparent_max_bounces = 2; scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
scene.cycles.blur_glossy = 1.0
scene.cycles.adaptive_threshold = 0.05
if args.loop:
    scene.cycles.transparent_max_bounces = 16; scene.view_settings.exposure = 0.0
scene.cycles.use_auto_tile = False
scene.cycles.use_adaptive_sampling = True
r.resolution_x = args.res; r.resolution_y = int(round(args.res * 16 / 9 / 2) * 2)
if args.cam == "wide":
    r.resolution_y = args.res; r.resolution_x = int(args.res * 16 / 9)
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
try:
    scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
r.use_persistent_data = True
scene.view_settings.exposure = -0.9

os.makedirs(args.out, exist_ok=True)
timeline = dict(fps=FPS, end=END, intro=INTRO, build_end=BUILD_END, steps=step_frames, lands=land_frames,
                parts=len(parts), name=meta["name"], sounds=globals().get("timeline_extra", {}).get("sounds", []), fit_issues=data["fit_issues"], fit_notes=data["fit_notes"])
json.dump(timeline, open(os.path.join(args.out, "timeline.json"), "w"), indent=1)
if args.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
if args.threads:
    r.threads_mode = "FIXED"; r.threads = args.threads
if args.frames:
    for fr in [int(x) for x in args.frames.split(",")]:
        scene.frame_set(fr); r.filepath = os.path.join(args.out, f"key_{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
elif args.still:
    scene.frame_set(args.still); r.filepath = os.path.join(args.out, f"still_{args.cam}_{args.still:04d}.png")
    bpy.ops.render.render(write_still=True)
else:
    scene.frame_start = args.start; scene.frame_end = args.end or END
    r.filepath = os.path.join(args.out, "f_")
    bpy.ops.render.render(animation=True)
print("DONE end", END)
