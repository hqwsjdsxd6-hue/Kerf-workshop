# Executed inside scene.py with --lofi N: a calm snowy-night makerspace, seamless N-frame loop (1440 = 60 s).
# Foreground: a cozy desk (lamp, steaming mug, open sketchbook, little plant), nobody sitting there.
# Background: Kerf at the bench in turn draws plans, fetches a board, measures, saws, sands, puts it away,
# and loads the 3D printer; then he is back where he started. Snow falls past a window on the back wall.
from mathutils import Matrix, Quaternion

LOOPN = args.lofi
END = LOOPN; INTRO = 0; BUILD_END = 0; step_frames = []; land_frames = []
TAU = 2 * math.pi
FPS_ = FPS
rnd2 = random.Random(17)
sounds = []
BY = BENCH_Y
KZ = BENCH_H + 0.01
KY = BY + 0.27
X0 = -0.42              # Kerf's home spot (start and end of the loop)


def per(f, cycles=1, phase=0.0):
    return math.sin(TAU * (cycles * (f - 1) / LOOPN + phase))


# ---------------------------------------------------------------- tidy the room for this scene
for o in list(bpy.data.objects):
    n = o.name
    if n.startswith("part_") or n in ("soil_fill",) or n.startswith("plant") or n.startswith("pleaf") or n.startswith("lumber") \
            or n.startswith("pbench_") or n in ("test_board", "print_shelf") or n.startswith("pla") and o.type == "MESH" and n != "pla":
        o.hide_render = True
for o in bpy.data.objects:                      # pegboard wall moves right to make room for a window
    if o.name.startswith(("pegboard", "peg_frame", "saw_", "square_", "mallet_", "clamp_", "tape", "chisel_", "sign_")):
        o.location.x += 0.62
for o in bpy.data.objects:                      # the printer moves onto the right end of the bench
    if o.name.startswith(("printer_", "spool", "print_job")):
        o.location += Vector((0.74 - PB_X, BY + 0.02 - 0.25, BENCH_H - 0.94))
PRN = Vector((0.74, BY + 0.02, BENCH_H))
for o in ("window", "window_frame_t", "window_frame_b", "window_frame_m"):
    bpy.data.objects[o].hide_render = True

# ---------------------------------------------------------------- night lighting
for o in bpy.data.objects:
    if o.type == "LIGHT":
        o.data.energy *= {"key": 0.05, "fill": 0.06, "rim": 0.2, "top": 0.0}.get(o.name, 0.1)
world.node_tree.nodes["Background"].inputs["Color"].default_value = hexc("#18223A")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.1

# window on the back wall, left of the pegboard, with a wooden frame and a sill
WIN_C = Vector((-0.72, WALL_Y - 0.01, 1.55)); WW, WH = 0.86, 0.96
win_mat = mat_image("night_window", os.path.join(ASSETS, "night_window.png"), 0.3, emit=1.4)
plane_img("night_view", WW, WH, WIN_C, (math.pi / 2, 0, 0), win_mat)
for nm_, sz, off in (("wf_t", (WW + 0.1, 0.05, 0.05), (0, -0.02, WH / 2 + 0.025)), ("wf_b", (WW + 0.16, 0.12, 0.04), (0, -0.05, -WH / 2 - 0.02)),
                     ("wf_l", (0.05, 0.05, WH), (-WW / 2 - 0.025, -0.02, 0)), ("wf_r", (0.05, 0.05, WH), (WW / 2 + 0.025, -0.02, 0)),
                     ("wf_mv", (0.025, 0.03, WH), (0, -0.015, 0)), ("wf_mh", (WW, 0.03, 0.025), (0, -0.015, 0.05))):
    cube(nm_, sz, WIN_C + Vector(off), m_bench, bevel=0.003)
area("moon", (WIN_C.x, WALL_Y - 0.25, 1.6), 0.8, 18, hexc("#9DB4D8"), (X0, KY, 1.1))
# a warm pendant lamp over the bench
PEND = Vector((0.0, BY + 0.05, 2.15))
cyl("pend_cord", 0.004, 3.0 - PEND.z - 0.05, (PEND.x, PEND.y, (3.0 + PEND.z) / 2), m_dark, verts=8)
bpy.ops.mesh.primitive_cone_add(radius1=0.17, radius2=0.04, depth=0.16, vertices=48, end_fill_type="NOTHING", location=PEND)
pshade = bpy.context.active_object; pshade.data.materials.append(m_navy); pshade.data.shade_smooth()
pshade.modifiers.new("t", "SOLIDIFY").thickness = 0.004
m_bulb = mat_basic("bulb", (1, 1, 1, 1), 0.2, emit=hexc("#FFD9A0"), emit_strength=20)
sphere("pend_bulb", 0.035, PEND + Vector((0, 0, -0.05)), m_bulb, seg=24)
ps = bpy.data.lights.new("pend_spot", "SPOT"); ps.energy = 120; ps.color = (1.0, 0.8, 0.55)
ps.spot_size = math.radians(110); ps.spot_blend = 0.7; ps.shadow_soft_size = 0.08
pso = bpy.data.objects.new("pend_spot", ps); link(pso); pso.location = PEND + Vector((0, 0, -0.06))
pg = bpy.data.lights.new("pend_glow", "POINT"); pg.energy = 10; pg.color = (1.0, 0.75, 0.5); pg.shadow_soft_size = 0.15
pgo = bpy.data.objects.new("pend_glow", pg); link(pgo); pgo.location = PEND + Vector((0, -0.1, -0.12))

# ---------------------------------------------------------------- foreground desk
DESK = Vector((0.08, BY - 1.15, 0.74))    # top centre
DW, DD = 0.95, 0.42
cube("desk_top", (DW, DD, 0.035), DESK + Vector((0, 0, -0.0175)), m_bench, bevel=0.004)
for sx in (-1, 1):
    for sy in (-1, 1):
        cube(f"desk_leg{sx}{sy}", (0.04, 0.04, DESK.z - 0.035), (DESK.x + sx * (DW / 2 - 0.05), DESK.y + sy * (DD / 2 - 0.05), (DESK.z - 0.035) / 2), m_benchleg)
# desk lamp on the left, aimed at the sketchbook
BOOK = DESK + Vector((-0.02, 0.0, 0.0))
LAMP = DESK + Vector((-0.34, 0.1, 0.0))
cyl("dlamp_base", 0.065, 0.025, LAMP + Vector((0, 0, 0.0125)), m_navy)
HEADP = LAMP + Vector((0.16, -0.06, 0.38))
cube("dlamp_arm1", (0.018, 0.018, 0.36), LAMP + Vector((0.03, 0, 0.19)), m_navy, rot=(0, math.radians(8), 0))
cube("dlamp_arm2", (0.18, 0.016, 0.016), (LAMP + Vector((0.06, 0, 0.37)) + HEADP) / 2, m_navy, rot=(0, 0, math.radians(-20)))
bpy.ops.mesh.primitive_cone_add(radius1=0.075, radius2=0.03, depth=0.11, vertices=40, end_fill_type="NOTHING", location=HEADP)
dsh = bpy.context.active_object; dsh.data.materials.append(m_navy); dsh.data.shade_smooth()
dsh.modifiers.new("t", "SOLIDIFY").thickness = 0.004
aim = (BOOK - HEADP).normalized()
dsh.rotation_mode = "QUATERNION"; dsh.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(aim)
sphere("dlamp_bulb", 0.025, HEADP + aim * 0.02, m_bulb, seg=20)
dl = bpy.data.lights.new("dlamp_spot", "SPOT"); dl.energy = 22; dl.color = (1.0, 0.78, 0.5)
dl.spot_size = math.radians(85); dl.spot_blend = 0.6; dl.shadow_soft_size = 0.03
dlo = bpy.data.objects.new("dlamp_spot", dl); link(dlo); dlo.location = HEADP + aim * 0.03
dlo.rotation_mode = "QUATERNION"; dlo.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(aim)
# open sketchbook: two pages, slightly V-shaped, with the planter sketch
m_sketch = mat_image("sketch", os.path.join(ASSETS, "sketch.png"), 0.85)
m_page = mat_basic("page", hexc("#F8F3E8"), 0.9)
for side in (-1, 1):
    pg_ = plane_img(f"book_page{side}", 0.2, 0.27, BOOK + Vector((side * 0.101, 0, 0.006)), (0, side * math.radians(-6), math.radians(8)), m_sketch if side > 0 else m_page)
cube("book_cover", (0.42, 0.28, 0.006), BOOK + Vector((0, 0, 0.002)), m_navy, rot=(0, 0, math.radians(8)))
cyl("book_pencil", 0.005, 0.15, BOOK + Vector((0.1, -0.17, 0.009)), m_mustard, rot=(math.pi / 2, 0, math.radians(60)), verts=6, smooth=False)
# mug with steam on the right
MUG = DESK + Vector((0.3, -0.06, 0.0))
m_mug = mat_basic("mug", NAVY, 0.3)
bpy.ops.mesh.primitive_cylinder_add(radius=0.042, depth=0.1, location=MUG + Vector((0, 0, 0.05)), vertices=40)
mug = bpy.context.active_object; mug.data.materials.append(m_mug); mug.data.shade_smooth()
cyl("mug_band", 0.0425, 0.015, MUG + Vector((0, 0, 0.072)), m_orange)
cyl("coffee", 0.038, 0.004, MUG + Vector((0, 0, 0.093)), mat_basic("coffee", hexc("#3B2416"), 0.1))
bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.007, location=MUG + Vector((-0.044, 0, 0.05)), rotation=(math.pi / 2, 0, 0))
bpy.context.active_object.data.materials.append(m_mug)
m_steam = bpy.data.materials.new("steam"); m_steam.use_nodes = True
nts = m_steam.node_tree; outn = nts.nodes["Material Output"]
for nn in list(nts.nodes):
    if nn != outn: nts.nodes.remove(nn)
tr = nts.nodes.new("ShaderNodeBsdfTransparent"); em = nts.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1, 0.93, 0.85, 1); em.inputs["Strength"].default_value = 0.5
mx = nts.nodes.new("ShaderNodeMixShader")
lw = nts.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.6
inv = nts.nodes.new("ShaderNodeMath"); inv.operation = "MULTIPLY"; inv.inputs[1].default_value = 0.16
nts.links.new(lw.outputs["Facing"], inv.inputs[0])
sub = nts.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[0].default_value = 0.16
nts.links.new(inv.outputs["Value"], sub.inputs[1]); nts.links.new(sub.outputs["Value"], mx.inputs["Fac"])
nts.links.new(tr.outputs[0], mx.inputs[1]); nts.links.new(em.outputs[0], mx.inputs[2]); nts.links.new(mx.outputs[0], outn.inputs["Surface"])
steam = [sphere(f"steam{k}", 0.016, MUG + Vector((0, 0, 0.1)), m_steam, seg=16) for k in range(10)]
# a little plant and a pencil cup
potted(DESK.x + 0.12, DESK.y + 0.14, DESK.z, 0.04, 7, 9)
cyl("pcup", 0.03, 0.09, DESK + Vector((0.42, 0.12, 0.045)), m_orange)
for k in range(3):
    cyl(f"pcup_pencil{k}", 0.004, 0.14, DESK + Vector((0.41 + 0.01 * k, 0.12 + 0.008 * (k - 1), 0.11)), m_mustard if k != 1 else m_navy,
        rot=(math.radians(8 * (k - 1)), math.radians(6), 0), verts=6, smooth=False)

# ---------------------------------------------------------------- Kerf rig helpers (as in kerfbuild)
K = {}


def key(ob, ch, f, v):
    K.setdefault((ob, ch), {})[int(round(f))] = v


kerf.location = (X0, KY, KZ); kerf.rotation_euler = (0, 0, 0)
for nm in ("L", "R"): arm_piv[nm].rotation_mode = "QUATERNION"
bpy.context.view_layer.update()
state = dict(x=X0, yaw=0.0)
SH_OFF = {"L": Vector((-R * 0.8, -R * 0.3, R * 0.82)) * KS, "R": Vector((R * 0.8, -R * 0.3, R * 0.82)) * KS}
REST = {"L": Quaternion((1, 0, 0), math.radians(-30)) @ Quaternion((0, 0, 1), math.radians(8)),
        "R": Quaternion((1, 0, 0), math.radians(-30)) @ Quaternion((0, 0, 1), math.radians(-8))}
UP = {"L": Quaternion((0, 1, 0), math.radians(-150)), "R": Quaternion((0, 1, 0), math.radians(150))}
arm_q = {"L": REST["L"].copy(), "R": REST["R"].copy()}


def kpose(f, x=None, yaw=None, z=0.0, pitch=0.0):
    if x is not None: state["x"] = x
    if yaw is not None: state["yaw"] = yaw
    key(kerf, "location", f, (state["x"], KY, KZ + z))
    key(kerf, "rotation_euler", f, (math.radians(pitch), 0, math.radians(state["yaw"])))


def arm(f, nm, q):
    arm_q[nm] = q.copy(); key(arm_piv[nm], "rotation_quaternion", f, tuple(q))


def aim_q(nm, target, lean=0.0):
    yw = math.radians(state["yaw"])
    rot = Matrix.Rotation(yw, 3, "Z") @ Matrix.Rotation(math.radians(lean), 3, "X")
    sh = Vector((state["x"], KY, KZ)) + rot @ SH_OFF[nm]
    d = rot.inverted() @ (Vector(target) - sh)
    return Vector((0, 0, -1)).rotation_difference(d.normalized())


def hop_to(x1, f0, yaw=None, step=0.2, fph=7, height=0.04):
    x0 = state["x"]; dist = abs(x1 - x0)
    n = max(1, int(math.ceil(dist / step))) if dist > 0.01 else 0
    if yaw is not None: state["yaw"] = yaw
    f = f0; kpose(f)
    for i in range(n):
        for j in range(1, fph + 1):
            u = (i + j / fph) / n
            kpose(f + j, x=x0 + (x1 - x0) * u, z=height * math.sin(math.pi * j / fph), pitch=-3 * math.sin(math.pi * j / fph))
        f += fph
    state["x"] = x1; kpose(f, x=x1)
    return f


def hold_arms(f):
    for nm in ("L", "R"): arm(f, nm, arm_q[nm])


# tools in the right paw (drawn along the arm, -Z), shown one at a time
m_steel = m_metal
tools = {}


def tool_group(name, pieces):
    root = bpy.data.objects.new(name, None); link(root)
    for p in pieces: p.parent = root
    return root


saw_blade = bpy.data.meshes.new("lf_sawblade")
saw_blade.from_pydata([(0, -0.012, -0.03), (0, 0.045, -0.03), (0, 0.03, -0.3), (0, -0.012, -0.3)], [], [(0, 1, 2, 3)])
sbo = bpy.data.objects.new("lf_sawblade", saw_blade); link(sbo); saw_blade.materials.append(m_steel)
sbo.modifiers.new("t", "SOLIDIFY").thickness = 0.0025
tools["saw"] = tool_group("lf_saw", [sbo, cube("lf_sawhandle", (0.028, 0.07, 0.09), (0, 0.01, 0.0), m_handle, bevel=0.01)])
p1 = cyl("lf_pencil", 0.0065, 0.14, (0, 0, -0.03), m_mustard, verts=6, smooth=False)
bpy.ops.mesh.primitive_cone_add(radius1=0.0065, radius2=0.0014, depth=0.022, vertices=6, location=(0, 0, -0.111), rotation=(math.pi, 0, 0))
p2 = bpy.context.active_object; p2.data.materials.append(bpy.data.materials["pencilwood"])
tools["pencil"] = tool_group("lf_pencilg", [p1, p2])
m_sandpaper = mat_basic("sandpaper", hexc("#C9A46A"), 0.95)
tools["sander"] = tool_group("lf_sander", [cube("lf_block", (0.05, 0.11, 0.035), (0, 0, -0.03), m_navy, bevel=0.006),
                                            cube("lf_grit", (0.052, 0.112, 0.004), (0, 0, -0.049), m_sandpaper)])
for t in tools.values():
    t.parent = paw_socket["R"]; t.matrix_parent_inverse = Matrix.Identity(4); t.scale = (1.5 / KS,) * 3
cur_tool = {"name": None}
for n_, t in tools.items():
    for c in t.children: key(c, "hide_render", 1, True); key(c, "hide_render", LOOPN + 1, True)


def tool(f, name):
    for n_, t in tools.items():
        for c in t.children:
            key(c, "hide_render", f - 1, n_ != cur_tool["name"]); key(c, "hide_render", f, n_ != name)
    cur_tool["name"] = name


# props on the bench: plan paper, a crate of boards, tape measure
m_sketch2 = mat_image("sketch2", os.path.join(ASSETS, "sketch.png"), 0.85)
PAPER = Vector((X0 + 0.1, BY - 0.12, BENCH_H + 0.001))
plane_img("plan_paper", 0.3, 0.21, PAPER, (0, 0, math.radians(-4)), m_sketch2)
CRATE = Vector((-0.8, BY + 0.05, BENCH_H))
for nm_, sz, off in (("crate_f", (0.24, 0.015, 0.2), (0, -0.1, 0.1)), ("crate_b", (0.24, 0.015, 0.2), (0, 0.1, 0.1)),
                     ("crate_l", (0.015, 0.2, 0.2), (-0.115, 0, 0.1)), ("crate_r", (0.015, 0.2, 0.2), (0.115, 0, 0.1)),
                     ("crate_bot", (0.24, 0.2, 0.012), (0, 0, 0.006))):
    cube(nm_, sz, CRATE + Vector(off), m_benchleg, bevel=0.002)
for k in range(4):     # board ends peeking out of the crate (always the same, so the loop holds)
    cube(f"crate_stock{k}", (0.03, 0.14, 0.42), CRATE + Vector((-0.07 + k * 0.045, 0, 0.2)), byaxis[2], bevel=0.001, rot=(0, math.radians(-6 + 3 * k), 0))
m_tape = mat_basic("tape_yellow", MUSTARD, 0.4)
tape_body = cyl("lf_tape", 0.035, 0.03, (0, 0, 0), m_mustard)
tape_blade = cube("lf_tapeblade", (1.0, 0.018, 0.0015), (0, 0, 0), m_tape)
tape_blade.data.transform(Matrix.Translation((0.5, 0, 0)))
mark = cube("lf_mark", (0.003, 0.14, 0.0008), (0, 0, 0), m_navy)
m_dust = mat_basic("sawdust", hexc("#E2C49A"), 0.9)
for o in (tape_body, tape_blade, mark):
    key(o, "hide_render", 1, True); key(o, "hide_render", LOOPN + 1, True)

# the board Kerf works on, and the two pieces it becomes
t_, w_, L_ = 0.016, 0.14, 0.62
STOCK_Y = BY - 0.27
SX0 = -0.42             # left end of the board on the bench
XC = SX0 + 0.44         # cut line
board = cube("lf_board", (L_, w_, t_), (SX0 + L_ / 2, STOCK_Y, BENCH_H + t_ / 2), byaxis[0], bevel=0.001)
pieceA = cube("lf_pieceA", (XC - SX0, w_, t_), ((SX0 + XC) / 2, STOCK_Y, BENCH_H + t_ / 2), byaxis[0], bevel=0.001)
pieceB = cube("lf_pieceB", (SX0 + L_ - XC, w_, t_), ((XC + SX0 + L_) / 2, STOCK_Y, BENCH_H + t_ / 2), byaxis[0], bevel=0.001)
for o in (board, pieceA, pieceB):
    key(o, "hide_render", 1, True); key(o, "hide_render", LOOPN + 1, True)


def dust(f0, f1, at, n=14, spread=0.25, up=(0.15, 0.4)):
    for k in range(n):
        o = sphere("lf_dust", rnd2.uniform(0.003, 0.006), at, m_dust, seg=8)
        t0 = rnd2.uniform(f0, f1 - 6)
        key(o, "scale", 1, (0.001,) * 3); key(o, "scale", t0 - 1, (0.001,) * 3); key(o, "scale", t0, (1, 1, 1))
        v = Vector((rnd2.uniform(-spread, spread), rnd2.uniform(-0.1, 0.15), rnd2.uniform(*up)))
        pos = Vector(at); tt = t0
        key(o, "location", 1, tuple(at)); key(o, "location", t0, tuple(at))
        while tt < t0 + 30:
            dt = 2 / FPS_; v.z -= 9.8 * dt; pos = pos + v * dt; tt += 2
            if pos.z < BENCH_H + 0.004: pos.z = BENCH_H + 0.004; v = Vector((0, 0, 0))
            key(o, "location", tt, tuple(pos))
        key(o, "scale", tt + 30, (1, 1, 1)); key(o, "scale", tt + 60, (0.001,) * 3)    # settles, then fades away
        key(o, "scale", LOOPN + 1, (0.001,) * 3)


# ---------------------------------------------------------------- the routine
f = 1
kpose(f, x=X0, yaw=0); hold_arms(f)
f = 24
# A. draw plans at the paper (slow, thoughtful strokes, a pause to look)
kpose(f); hold_arms(f)
tool(f + 1, "pencil")
for s_ in range(12):
    tip = PAPER + Vector((-0.08 + 0.015 * s_, 0.03 * math.sin(s_ * 1.7), 0.02))
    arm(f + 4, "R", aim_q("R", tip + Vector((0, 0, 0.08))))
    arm(f + 12, "R", aim_q("R", tip + Vector((0.05, -0.02, 0.06))))
    if s_ % 4 == 3:        # looks up and thinks
        kpose(f + 14, pitch=5); kpose(f + 26, pitch=-3); f += 10
    f += 16
    sounds.append((f - 10, "pencil"))
arm(f, "R", REST["R"]); tool(f + 2, None)
kpose(f, pitch=0); f += 12
# B. fetch a board from the crate, set it on the bench, measure and mark it
f = hop_to(-0.62, f, yaw=-12)
arm(f, "L", aim_q("L", CRATE + Vector((0, 0, 0.3)))); arm(f, "R", aim_q("R", CRATE + Vector((0.05, 0, 0.3))))
key(board, "hide_render", f, False)
key(board, "location", f, (CRATE.x, CRATE.y, BENCH_H + 0.2)); key(board, "rotation_euler", f, (0, math.radians(-80), 0))
key(board, "location", f + 14, (CRATE.x + 0.2, CRATE.y - 0.1, BENCH_H + 0.45)); key(board, "rotation_euler", f + 14, (0, math.radians(-20), 0))
f += 14
f2 = hop_to(-0.2, f, yaw=0)
key(board, "location", f2, (SX0 + L_ / 2, STOCK_Y + 0.05, BENCH_H + 0.12)); key(board, "rotation_euler", f2, (0, 0, 0))
arm(f2, "L", aim_q("L", (SX0 + 0.1, STOCK_Y, BENCH_H + 0.05))); arm(f2, "R", aim_q("R", (SX0 + 0.5, STOCK_Y, BENCH_H + 0.05)))
f = f2 + 12
key(board, "location", f, (SX0 + L_ / 2, STOCK_Y, BENCH_H + t_ / 2)); sounds.append((f, "knock"))
arm(f + 6, "L", REST["L"]); arm(f + 6, "R", REST["R"]); f += 14
# measure
key(tape_body, "hide_render", f, False); key(tape_body, "location", f, (SX0 - 0.03, STOCK_Y + w_ / 2 + 0.03, BENCH_H + 0.015))
key(tape_blade, "hide_render", f, False); key(tape_blade, "location", f, (SX0, STOCK_Y + w_ / 2 - 0.004, BENCH_H + t_ + 0.001))
key(tape_blade, "scale", f, (0.001, 1, 1)); key(tape_blade, "scale", f + 16, (XC - SX0, 1, 1)); key(tape_blade, "scale", f + 34, (XC - SX0, 1, 1))
arm(f, "L", aim_q("L", (SX0 + 0.05, STOCK_Y, BENCH_H + 0.03))); arm(f + 16, "L", aim_q("L", (XC - 0.05, STOCK_Y, BENCH_H + 0.03)))
sounds.append((f + 2, "tape"))
tool(f + 20, "pencil")
arm(f + 22, "R", aim_q("R", (XC, STOCK_Y + 0.03, BENCH_H + t_ + 0.1)))
arm(f + 30, "R", aim_q("R", (XC, STOCK_Y - 0.03, BENCH_H + t_ + 0.06)))
key(mark, "hide_render", f + 29, True); key(mark, "hide_render", f + 30, False); key(mark, "location", f + 30, (XC, STOCK_Y, BENCH_H + t_ + 0.0006))
key(mark, "scale", f + 29, (1, 0.001, 1)); key(mark, "scale", f + 38, (1, 1, 1))
arm(f + 38, "R", aim_q("R", (XC, STOCK_Y + 0.04, BENCH_H + t_ + 0.06)))
key(tape_blade, "scale", f + 44, (0.001, 1, 1)); key(tape_blade, "hide_render", f + 44, True); key(tape_body, "hide_render", f + 44, True)
arm(f + 44, "L", REST["L"]); tool(f + 46, None); arm(f + 46, "R", REST["R"])
f += 52
# C. saw, slow and steady
f = hop_to(XC - SH_OFF["R"].x - 0.02, f)
tool(f, "saw")
fs0 = f
for s_ in range(9):
    arm(f, "R", aim_q("R", (XC, STOCK_Y + 0.08, BENCH_H + t_ + 0.02), lean=-4))
    arm(f + 5, "R", aim_q("R", (XC, STOCK_Y - 0.12, BENCH_H + t_ - 0.01), lean=-9))
    kpose(f, pitch=0); kpose(f + 5, z=-0.005, pitch=-4)
    sounds.append((f, "saw")); f += 10
kpose(f, pitch=0)
dust(fs0, f, Vector((XC, STOCK_Y - w_ / 2, BENCH_H + t_)))
key(board, "hide_render", f, True); key(mark, "hide_render", f, True)
for o in (pieceA, pieceB): key(o, "hide_render", f - 1, True); key(o, "hide_render", f, False)
key(pieceB, "location", f, tuple(pieceB.location)); key(pieceB, "location", f + 6, (pieceB.location.x + 0.04, pieceB.location.y, pieceB.location.z))
sounds.append((f, "knock"))
tool(f + 3, None); arm(f + 3, "R", REST["R"]); f += 16
# D. sand the cut end of piece A, slow strokes, a little dust
f = hop_to(XC - 0.05 - SH_OFF["R"].x - 0.08, f)
tool(f, "sander")
fd0 = f
sand_at = Vector((XC - 0.08, STOCK_Y, BENCH_H + t_ + 0.03))
arm(f, "L", aim_q("L", (SX0 + 0.08, STOCK_Y, BENCH_H + 0.03)))
for s_ in range(10):
    arm(f, "R", aim_q("R", sand_at + Vector((-0.06, 0, 0))))
    arm(f + 7, "R", aim_q("R", sand_at + Vector((0.05, 0, 0))))
    sounds.append((f, "sand")); f += 14
dust(fd0, f, sand_at + Vector((0, 0, -0.02)), n=10, spread=0.12, up=(0.05, 0.2))
tool(f, None); arm(f, "R", REST["R"]); arm(f, "L", REST["L"]); f += 12
# E. put both pieces away in the crate
arm(f, "L", aim_q("L", pieceA.location)); arm(f, "R", aim_q("R", pieceB.location))
fE = f + 10
for k, o in enumerate((pieceA, pieceB)):
    p0 = Vector(o.location) + (Vector((0.04, 0, 0)) if o is pieceB else Vector())
    key(o, "location", fE + k * 8, tuple(p0)); key(o, "rotation_euler", fE + k * 8, (0, 0, 0))
    key(o, "location", fE + k * 8 + 12, ((p0.x + CRATE.x) / 2, (p0.y + CRATE.y) / 2, BENCH_H + 0.5))
    key(o, "location", fE + k * 8 + 24, (CRATE.x, CRATE.y, BENCH_H + 0.18)); key(o, "rotation_euler", fE + k * 8 + 24, (0, math.radians(-85), 0))
    key(o, "hide_render", fE + k * 8 + 25, False); key(o, "hide_render", fE + k * 8 + 26, True)
    sounds.append((fE + k * 8 + 26, "knock"))
arm(fE + 12, "L", UP["L"]); arm(fE + 12, "R", UP["R"]); arm(fE + 30, "L", REST["L"]); arm(fE + 30, "R", REST["R"])
f = fE + 40
# F. load the 3D printer: lift the spool off, seat it again, press go, watch the first layer
f = hop_to(0.36, f, yaw=28)
spool_o, hub_o = bpy.data.objects["spool"], bpy.data.objects["spool_hub"]
s0 = spool_o.location.copy(); h0 = hub_o.location.copy()
arm(f, "L", aim_q("L", s0)); arm(f, "R", aim_q("R", s0))
for o, p in ((spool_o, s0), (hub_o, h0)):
    key(o, "location", f + 6, tuple(p)); key(o, "location", f + 20, tuple(p + Vector((-0.08, -0.12, -0.05))))
    key(o, "location", f + 46, tuple(p + Vector((-0.08, -0.12, -0.05)))); key(o, "location", f + 60, tuple(p))
    key(o, "location", 1, tuple(p)); key(o, "location", LOOPN + 1, tuple(p))
arm(f + 20, "L", aim_q("L", s0 + Vector((-0.08, -0.12, -0.05)))); arm(f + 20, "R", aim_q("R", s0 + Vector((-0.08, -0.12, -0.05))))
arm(f + 60, "L", aim_q("L", s0)); arm(f + 60, "R", aim_q("R", s0))
sounds.append((f + 60, "click"))
f += 70
# press the button: a small light on the printer base blinks blue
m_led = mat_basic("led", (0.2, 0.5, 1, 1), 0.3, emit=(0.3, 0.6, 1.0, 1), emit_strength=0.0)
led = sphere("printer_led", 0.008, PRN + Vector((0.15, -0.2, 0.05)), m_led, seg=12)
arm(f, "R", aim_q("R", led.location + Vector((0, -0.02, 0.02))))
arm(f + 10, "R", aim_q("R", led.location + Vector((0, 0, 0.0))))
sounds.append((f + 10, "beep"))
es = m_led.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for fr, v in ((1, 0.0), (f + 9, 0.0), (f + 10, 8.0), (f + 90, 8.0), (f + 100, 0.0), (LOOPN + 1, 0.0)):
    es.default_value = v; es.keyframe_insert("default_value", frame=fr)
arm(f + 20, "R", REST["R"]); arm(f + 20, "L", REST["L"])
# watch the printer a moment, head tilting
kpose(f + 24, pitch=0); kpose(f + 50, pitch=6); kpose(f + 90, pitch=6); kpose(f + 110, pitch=0)
f += 116
# back home
f = hop_to(X0, f, yaw=0)
kpose(f); hold_arms(f)
if f > LOOPN - 6:
    print("WARNING: routine runs past the loop:", f, LOOPN)
kpose(LOOPN + 1, x=X0, yaw=0); arm(LOOPN + 1, "L", REST["L"]); arm(LOOPN + 1, "R", REST["R"])
step_frames = [("Night shift", "", 1, LOOPN)]

# ---------------------------------------------------------------- always-on gentle motion (all periodic over the loop)
for fr in range(1, LOOPN + 2, 6):
    key(kerf, "scale", fr, (KS, KS, KS * (1 + 0.012 * per(fr, 24))))
for o in eyes:
    base = o.scale.copy()
    key(o, "scale", 1, tuple(base)); key(o, "scale", LOOPN + 1, tuple(base))
    for bf in range(70, LOOPN - 20, 97):
        for df, szz in ((0, 1.0), (2, 0.1), (4, 0.1), (6, 1.0)):
            key(o, "scale", bf + df, (base.x, base.y, base.z * szz))
for fr in range(1, LOOPN + 2, 3):
    for k, o in enumerate(steam):
        u = ((fr - 1) / LOOPN * 18 + k / len(steam)) % 1.0           # 18 rises per minute
        key(o, "location", fr, tuple(MUG + Vector((0.014 * math.sin(TAU * (u * 1.5 + k * 0.3)), 0.01 * math.cos(TAU * u), 0.1 + 0.2 * u))))
        env = math.sin(math.pi * u); key(o, "scale", fr, ((0.6 + 1.8 * u) * env + 0.001,) * 3)
m_snow = mat_basic("snow", (1, 1, 1, 1), 0.5, emit=(0.9, 0.93, 1.0, 1), emit_strength=2.0)
for k in range(60):
    x0s, ph, sz = rnd2.uniform(WIN_C.x - WW / 2 + 0.02, WIN_C.x + WW / 2 - 0.02), rnd2.random(), rnd2.uniform(0.0035, 0.007)
    o = sphere(f"snow{k}", sz, (x0s, WALL_Y - 0.02, 2.0), m_snow, seg=8)
    cyc = rnd2.choice((10, 12, 15, 20))        # falls per loop: slow, gentle
    for fr in range(1, LOOPN + 2, 3):
        u = ((fr - 1) / LOOPN * cyc + ph) % 1.0
        key(o, "location", fr, (x0s + 0.025 * math.sin(TAU * (u * 2 + ph)), WALL_Y - 0.02, WIN_C.z + WH / 2 - 0.02 - (WH - 0.04) * u))
        env = 1.0 if 0.03 < u < 0.97 else 0.001
        key(o, "scale", fr, (env,) * 3)
HEAD0 = head.location.copy()
for fr in range(1, LOOPN + 2, 4):
    key(head, "location", fr, (HEAD0.x + 0.05 * per(fr, 60), HEAD0.y + 0.03 * per(fr, 24, 0.25), HEAD0.z))
key(printed, "scale", 1, (1, 1, 0.6)); key(printed, "scale", LOOPN // 2, (1, 1, 0.75)); key(printed, "scale", LOOPN + 1, (1, 1, 0.6))

# ---------------------------------------------------------------- write keyframes, linear where dense
for (ob, ch), kv in K.items():
    for fr in sorted(kv):
        v = kv[fr]
        if ch == "hide_render":
            ob.hide_render = bool(v); ob.keyframe_insert("hide_render", frame=fr)
        else:
            setattr(ob, ch, v); ob.keyframe_insert(ch, frame=fr)
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not (ad and ad.action): continue
    act = ad.action
    if hasattr(act, "fcurves"): fcs = act.fcurves
    else:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot); fcs = cb.fcurves if cb else []
    for fc in fcs:
        if ob.name.startswith(("snow", "steam", "printer_head")) or (ob is kerf and fc.data_path == "scale"):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

# ---------------------------------------------------------------- camera: still, low, desk in front, Kerf and the window behind
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 27; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36.0
cam = bpy.data.objects.new("cam", cam_d); link(cam); scene.camera = cam
cam.location = (0.1, BY - 2.05, 1.08)
look = Vector((-0.08, BY + 0.6, 1.3))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 4.5
cam_d.dof.focus_distance = (Vector((X0, KY, 1.2)) - cam.location).length
scene.frame_start, scene.frame_end = 1, LOOPN
timeline_extra = dict(sounds=sounds)
