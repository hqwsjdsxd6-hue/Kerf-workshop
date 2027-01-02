# Executed inside scene.py when --loop N is given: a calm late-night shop, Kerf sketching, seamless N-frame loop.
# Every motion below is periodic with a period that divides LOOPN, so frame LOOPN+1 == frame 1.
LOOPN = args.loop
END = LOOPN; INTRO = 0; BUILD_END = 0; step_frames = []; land_frames = []
TAU = 2 * math.pi


def per(f, cycles=1, phase=0.0):
    """sin with `cycles` whole periods across the loop."""
    return math.sin(TAU * (cycles * (f - 1) / LOOPN + phase))


for o in bpy.data.objects:
    if o.name.startswith("lumber"): o.hide_render = True
# ---- night: dim the day lights, dark blue world, night sky in the window
for o in bpy.data.objects:
    if o.type == "LIGHT":
        o.data.energy *= {"key": 0.04, "fill": 0.05, "rim": 0.12, "top": 0.0}.get(o.name, 0.1)
world.node_tree.nodes["Background"].inputs["Color"].default_value = hexc("#1A2438")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12
win_mat = mat_image("night_window", os.path.join(ASSETS, "night_window.png"), 0.3, emit=1.6)
win.data.materials.clear(); win.data.materials.append(win_mat)
# the window is a box; map the image onto the room-facing side by using a plane in front instead
plane_img("night_view", 1.1, 1.0, (-1.855, 0.0, 1.65), (math.pi / 2, 0, math.pi / 2), win_mat)
area("moon", (-1.7, 0.0, 1.75), 1.0, 22, hexc("#9DB4D8"), (-0.6, -0.2, 0.9))
scene.view_settings.exposure = 0.0

# ---- Kerf behind the bench, character size, arms posed for sketching
kerf.location = (-0.42, BENCH_Y + 0.15, BENCH_H + 0.01); kerf.rotation_euler = (math.radians(6), 0, math.radians(8))
arm_piv["R"].rotation_euler = (math.radians(-66), 0, math.radians(-24))
arm_piv["L"].rotation_euler = (math.radians(-46), 0, math.radians(30))
bpy.context.view_layer.update()
SOCK = paw_socket["R"].matrix_world.translation.copy()
PAPER = Vector((SOCK.x - 0.03, SOCK.y - 0.02, BENCH_H + 0.001))
LAMP = Vector((PAPER.x + 0.42, BENCH_Y - 0.02, BENCH_H))
MUG = Vector((PAPER.x + 0.2, BENCH_Y - 0.2, BENCH_H))

# ---- desk lamp, warm spot on the paper
cyl("lamp_base", 0.08, 0.03, LAMP + Vector((0, 0, 0.015)), m_navy)
cube("lamp_arm1", (0.02, 0.02, 0.46), LAMP + Vector((-0.03, 0.0, 0.24)), m_navy, rot=(0, math.radians(-12), 0))
HEADP = LAMP + Vector((-0.24, -0.1, 0.46))
cube("lamp_arm2", (0.26, 0.018, 0.018), (LAMP + Vector((-0.07, 0, 0.47)) + HEADP) / 2, m_navy, rot=(0, math.radians(8), math.radians(32)))
bpy.ops.mesh.primitive_cone_add(radius1=0.09, radius2=0.035, depth=0.13, vertices=40, end_fill_type="NOTHING", location=HEADP)
shade_ = bpy.context.active_object; shade_.name = "lamp_shade"
shade_.data.materials.append(m_navy); shade_.data.shade_smooth()
sol = shade_.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.004
aim = (PAPER - HEADP).normalized()
shade_.rotation_mode = "QUATERNION"; shade_.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(aim)
m_bulb = mat_basic("bulb", (1, 1, 1, 1), 0.2, emit=hexc("#FFD9A0"), emit_strength=25)
sphere("lamp_bulb", 0.03, HEADP + aim * 0.025, m_bulb, seg=24)
sd = bpy.data.lights.new("lamp_spot", "SPOT"); sd.energy = 40; sd.color = (1.0, 0.78, 0.5)
sd.spot_size = math.radians(85); sd.spot_blend = 0.6; sd.shadow_soft_size = 0.03
spot = bpy.data.objects.new("lamp_spot", sd); link(spot); spot.location = HEADP + aim * 0.035
spot.rotation_mode = "QUATERNION"; spot.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(aim)
glow = bpy.data.lights.new("lamp_glow", "POINT"); glow.energy = 8; glow.color = (1.0, 0.72, 0.45); glow.shadow_soft_size = 0.1
g = bpy.data.objects.new("lamp_glow", glow); link(g); g.location = HEADP + Vector((0, -0.08, -0.06))
# a soft warm fill on Kerf's face so he reads in the dark
kf = bpy.data.lights.new("face_fill", "AREA"); kf.size = 0.6; kf.energy = 6; kf.color = (1.0, 0.8, 0.6)
kfo = bpy.data.objects.new("face_fill", kf); link(kfo); kfo.location = (PAPER.x + 0.2, BENCH_Y - 0.9, 1.3)
kfo.rotation_euler = (Vector((-0.42, BENCH_Y + 0.15, 1.2)) - kfo.location).to_track_quat("-Z", "Y").to_euler()

# ---- sketch paper, the pencil in Kerf's paw, a mug with steam
m_sketch = mat_image("sketch", os.path.join(ASSETS, "sketch.png"), 0.85)
paper = plane_img("paper", 0.3, 0.21, PAPER, (0, 0, math.radians(-6)), m_sketch)
m_mug = mat_basic("mug", NAVY, 0.3)
bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.11, location=MUG + Vector((0, 0, 0.055)), vertices=40)
mug = bpy.context.active_object; mug.data.materials.append(m_mug); mug.data.shade_smooth()
cyl("mug_band", 0.0455, 0.016, MUG + Vector((0, 0, 0.078)), m_orange)
cyl("coffee", 0.041, 0.004, MUG + Vector((0, 0, 0.102)), mat_basic("coffee", hexc("#3B2416"), 0.1))
bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.008, location=MUG + Vector((0.047, 0, 0.055)), rotation=(math.pi / 2, 0, 0))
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
steam = [sphere(f"steam{k}", 0.016, MUG + Vector((0, 0, 0.11)), m_steam, seg=16) for k in range(10)]
for f in range(1, LOOPN + 2, 3):
    for k, o in enumerate(steam):
        u = ((f - 1) / LOOPN * 3 + k / len(steam)) % 1.0
        o.location = MUG + Vector((0.014 * math.sin(TAU * (u * 1.5 + k * 0.3)), 0.01 * math.cos(TAU * u), 0.11 + 0.2 * u))
        env = math.sin(math.pi * u); o.scale = ((0.6 + 1.8 * u) * env + 0.001,) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)

# pencil held in the right paw, tip down on the paper
pencil = cyl("pencil2", 0.0065, 0.15, Vector((0, 0, 0)), m_mustard, verts=6, smooth=False)
pencil.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.075)))
bpy.ops.mesh.primitive_cone_add(radius1=0.0065, radius2=0.0014, depth=0.022, vertices=6, location=(0, 0, -0.011), rotation=(math.pi, 0, 0))
ptip = bpy.context.active_object; ptip.data.materials.append(bpy.data.materials["pencilwood"])
ptip.parent = pencil
pencil.location = SOCK + Vector((0.0, -0.01, -0.12))
pencil.rotation_euler = (math.radians(-12), math.radians(14), 0)
bpy.context.view_layer.update()
parent_keep(pencil, paw_socket["R"])
arm_r0 = arm_piv["R"].rotation_euler.copy(); arm_l0 = arm_piv["L"].rotation_euler.copy()
for f in range(1, LOOPN + 2, 2):
    arm_piv["R"].rotation_euler = (arm_r0.x + math.radians(3.5) * per(f, 8) + math.radians(1.2) * per(f, 16, 0.25),
                                   arm_r0.y, arm_r0.z + math.radians(5) * per(f, 8, 0.25) + math.radians(3) * per(f, 1))
    arm_piv["R"].keyframe_insert("rotation_euler", frame=f)
for f in range(1, LOOPN + 2, 4):
    arm_piv["L"].rotation_euler = (arm_l0.x + math.radians(1.0) * per(f, 2), arm_l0.y, arm_l0.z)
    arm_piv["L"].keyframe_insert("rotation_euler", frame=f)
# Kerf breathes and nods along, blinks twice per loop
k0 = kerf.rotation_euler.copy()
for f in range(1, LOOPN + 2, 4):
    kerf.scale = (KS, KS, KS * (1 + 0.012 * per(f, 3))); kerf.keyframe_insert("scale", frame=f)
    kerf.rotation_euler = (k0.x + math.radians(1.5) * per(f, 2), 0, k0.z + math.radians(2.5) * per(f, 1)); kerf.keyframe_insert("rotation_euler", frame=f)
for o in eyes:
    base = o.scale.copy()
    o.scale = base; o.keyframe_insert("scale", frame=1); o.keyframe_insert("scale", frame=LOOPN + 1)
    for bf in (int(LOOPN * 0.3), int(LOOPN * 0.78)):
        for df, szz in ((0, 1.0), (2, 0.1), (4, 0.1), (6, 1.0)):
            o.scale = (base.x, base.y, base.z * szz); o.keyframe_insert("scale", frame=bf + df)

# ---- dust motes drifting in the lamp light
m_mote = mat_basic("mote", (1, 1, 1, 1), 0.5, emit=hexc("#FFE2B0"), emit_strength=3)
rr = random.Random(21)
for k in range(18):
    c0 = HEADP + (PAPER - HEADP) * rr.uniform(0.15, 0.7) + Vector((rr.uniform(0.0, 0.1), rr.uniform(-0.12, -0.02), rr.uniform(-0.02, 0.06)))
    o = sphere(f"mote{k}", rr.uniform(0.0006, 0.0011), c0, m_mote, seg=8)
    cx, cy, cz, ph = rr.choice((1, 2)), rr.choice((1, 2, 3)), rr.choice((1, 2)), rr.random()
    for f in range(1, LOOPN + 2, 6):
        o.location = c0 + Vector((0.03 * per(f, cx, ph), 0.03 * per(f, cy, ph + 0.3), 0.02 * per(f, cz, ph + 0.6)))
        o.keyframe_insert("location", frame=f)

# ---- snow falling past the window (4 falls per loop, staggered)
m_snow = mat_basic("snow", (1, 1, 1, 1), 0.5, emit=(0.9, 0.93, 1.0, 1), emit_strength=2.0)
for k in range(46):
    y0, ph, sz = rr.uniform(-0.5, 0.5), rr.random(), rr.uniform(0.004, 0.008)
    o = sphere(f"snow{k}", sz, (-1.845, y0, 2.1), m_snow, seg=8)
    cyc = rr.choice((2, 3, 4))
    for f in range(1, LOOPN + 2, 3):
        u = ((f - 1) / LOOPN * cyc + ph) % 1.0
        o.location = (-1.845, y0 + 0.03 * math.sin(TAU * (u * 2 + ph)), 2.12 - 0.94 * u)
        env = 1.0 if 0.05 < u < 0.95 else 0.001
        o.scale = (env,) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)

# ---- 3D printer keeps working in the background (head shuttles 6 times per loop)
for f in range(1, LOOPN + 2, 4):
    head.location.x = PB_X + 0.05 * per(f, 6); head.keyframe_insert("location", frame=f)

# linear interpolation everywhere so the loop seam has no ease-in/out hitch
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not (ad and ad.action): continue
    act = ad.action
    if hasattr(act, "fcurves"): fcs = act.fcurves
    else:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot); fcs = cb.fcurves if cb else []
    for fc in fcs:
        for kp in fc.keyframe_points:
            if fc.data_path != "scale" or not ob.name.startswith("k_"): kp.interpolation = "LINEAR"

# ---- camera: still, in front and a little right, window on the left wall in frame
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 30; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36.0
cam = bpy.data.objects.new("cam", cam_d); link(cam); scene.camera = cam
cam.location = (0.35, BENCH_Y - 1.8, 1.4)
look = Vector((-0.46, BENCH_Y + 0.05, 1.13))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 3.5
cam_d.dof.focus_distance = (Vector(kerf.location) + Vector((0, -0.2, 0.3)) - cam.location).length
scene.frame_start, scene.frame_end = 1, LOOPN
