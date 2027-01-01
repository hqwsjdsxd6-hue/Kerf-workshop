# Executed inside scene.py with --kerfbuild: character-size Kerf builds the plan himself.
# Measure, mark and saw each kind of part, then carry every part (balanced on his spines) to the build
# and drive the screws. Timeline facts go to timeline.json for compose.py (captions + sounds).
from mathutils import Matrix, Quaternion

FPS_ = FPS
rnd2 = random.Random(5)
sounds = []            # (frame, kind)
step_frames = []       # (title, sub, start, end)
land_frames = []       # frames a part is set in place
KZ = BENCH_H + 0.01
KY = BENCH_Y + 0.27    # Kerf stands behind the bench, facing the camera (-y)
kerf.location = (-0.5, KY, KZ); kerf.rotation_euler = (0, 0, 0)
for nm in ("L", "R"):
    arm_piv[nm].rotation_mode = "QUATERNION"
bpy.context.view_layer.update()

# per-frame keyed channels, filled by the planner, written as keyframes at the end
K = {}   # (obj, channel) -> {frame: value}


def key(ob, ch, f, v):
    K.setdefault((ob, ch), {})[int(round(f))] = v


# ---------------------------------------------------------------- Kerf helpers
state = dict(f=1, x=-0.5, yaw=0.0)
SH_OFF = {"L": Vector((-R * 0.8, -R * 0.3, R * 0.82)) * KS, "R": Vector((R * 0.8, -R * 0.3, R * 0.82)) * KS}
ARM_LEN = R * 0.85 * KS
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


def aim_q(nm, target, yaw=None, lean=0.0):
    """Quaternion for arm `nm` so it points at a world `target` when Kerf stands at state x/yaw."""
    yw = math.radians(state["yaw"] if yaw is None else yaw)
    rot = Matrix.Rotation(yw, 3, "Z") @ Matrix.Rotation(math.radians(lean), 3, "X")
    sh = Vector((state["x"], KY, KZ)) + rot @ SH_OFF[nm]
    d = rot.inverted() @ (Vector(target) - sh)
    return Vector((0, 0, -1)).rotation_difference(d.normalized())


def hop_to(x1, f0, yaw=None, step=0.24, frames_per_hop=5, height=0.05):
    x0 = state["x"]; dist = abs(x1 - x0)
    n = max(1, int(math.ceil(dist / step))) if dist > 0.01 else 0
    if yaw is not None: state["yaw"] = yaw
    f = f0
    kpose(f)
    for i in range(n):
        for j in range(1, frames_per_hop + 1):
            u = (i + j / frames_per_hop) / n
            xx = x0 + (x1 - x0) * u
            kpose(f + j, x=xx, z=height * math.sin(math.pi * j / frames_per_hop), pitch=-4 * math.sin(math.pi * j / frames_per_hop))
        f += frames_per_hop
    state["x"] = x1
    kpose(f, x=x1)
    return f


def hold(f0, frames):
    kpose(f0); kpose(f0 + frames)
    for nm in ("L", "R"): arm(f0, nm, arm_q[nm]); arm(f0 + frames, nm, arm_q[nm])
    return f0 + frames


# ---------------------------------------------------------------- tools (held in the right paw, along the arm)
m_steel = m_metal
tools = {}


def tool_group(name, pieces):
    root = bpy.data.objects.new(name, None); link(root)
    for p in pieces: p.parent = root
    return root


# saw: handle at the paw, blade out along -Z, teeth on the +Y edge
saw_blade = bpy.data.meshes.new("kb_sawblade")
saw_blade.from_pydata([(0, -0.012, -0.03), (0, 0.045, -0.03), (0, 0.03, -0.3), (0, -0.012, -0.3)], [], [(0, 1, 2, 3)])
sbo = bpy.data.objects.new("kb_sawblade", saw_blade); link(sbo); saw_blade.materials.append(m_steel)
sbo.modifiers.new("t", "SOLIDIFY").thickness = 0.0025
sh_ = cube("kb_sawhandle", (0.028, 0.07, 0.09), (0, 0.01, 0.0), m_handle, bevel=0.01)
tools["saw"] = tool_group("kb_saw", [sbo, sh_])
# inline power driver: orange grip at the paw, navy motor, steel chuck and bit out along -Z
d1 = cyl("kb_dgrip", 0.022, 0.1, (0, 0, 0.0), m_orange); d2 = cyl("kb_dbody", 0.03, 0.07, (0, 0, -0.08), m_navy)
d3 = cyl("kb_dchuck", 0.014, 0.03, (0, 0, -0.13), m_steel); d4 = cyl("kb_dbit", 0.0035, 0.06, (0, 0, -0.175), m_steel, verts=8)
tools["drill"] = tool_group("kb_drill", [d1, d2, d3, d4])
drill_bit = d4
# pencil for marking
p1 = cyl("kb_pencil", 0.0065, 0.14, (0, 0, -0.03), m_mustard, verts=6, smooth=False)
bpy.ops.mesh.primitive_cone_add(radius1=0.0065, radius2=0.0014, depth=0.022, vertices=6, location=(0, 0, -0.111), rotation=(math.pi, 0, 0))
p2 = bpy.context.active_object; p2.data.materials.append(bpy.data.materials["pencilwood"])
tools["pencil"] = tool_group("kb_pencilg", [p1, p2])
for nm_, t in tools.items():
    t.parent = paw_socket["R"]; t.matrix_parent_inverse = Matrix.Identity(4)
    t.scale = (1.5 / KS,) * 3        # socket lives under Kerf's scaled hierarchy; tools drawn a bit big so they read
    for c in t.children: c.hide_render = True
cur_tool = {"name": None}
for n, t in tools.items():
    for c in t.children: key(c, "hide_render", 1, True)


def tool(f, name):
    """Show tool `name` (or None) from frame f."""
    for n, t in tools.items():
        for c in t.children:
            key(c, "hide_render", f - 1, n != cur_tool["name"]); key(c, "hide_render", f, n != name)
    cur_tool["name"] = name


# tape measure body + blade (on the bench, not held)
m_tape = mat_basic("tape_yellow", MUSTARD, 0.4)
tape_body = cyl("kb_tape", 0.035, 0.03, (0, 0, 0), m_mustard, rot=(0, 0, 0))
tape_blade = cube("kb_tapeblade", (1.0, 0.018, 0.0015), (0, 0, 0), m_tape)
tape_blade.data.transform(Matrix.Translation((0.5, 0, 0)))   # origin at its left end, grows along +x
mark = cube("kb_mark", (0.003, 0.16, 0.0008), (0, 0, 0), m_navy)
for o in (tape_body, tape_blade, mark): o.hide_render = True

# ---------------------------------------------------------------- parts: pile poses, labels, cut stock
info = []
for si, st in enumerate(data["steps"]):
    for pi, p in enumerate(st["parts"]):
        ob = [q for q in parts if q[1] == si and q[2] == pi][0][0]
        dims = [v.co for v in ob.data.vertices]
        ext = [max(c[i] for c in dims) - min(c[i] for c in dims) for i in range(3)]
        info.append(dict(ob=ob, label=p["label"], step=si, ext=ext, final_loc=ob.location.copy(), final_rot=ob.rotation_euler.copy()))


def lay_flat_rot(ext):
    a_long = ext.index(max(ext)); a_thin = ext.index(min(ext)); a_mid = 3 - a_long - a_thin
    M = Matrix.Identity(3)
    cols = {a_long: Vector((1, 0, 0)), a_thin: Vector((0, 0, 1)), a_mid: Vector((0, 1, 0))}
    for i in range(3): M.col[i] = cols[i]
    if M.determinant() < 0: M.col[a_mid] = Vector((0, -1, 0))
    return M.to_euler(), sorted(ext)   # sorted: thin, mid, long


BY = BENCH_Y
PILE = {   # type -> (x of left end, y centre, base z, across-offset step)
    "B": (-0.92, BY + 0.11, BENCH_H), "D": (-0.86, BY + 0.11, None), "E": (-0.2, BY + 0.11, BENCH_H),
    "C": (-0.92, BY + 0.24, BENCH_H), "F": (-0.92, BY + 0.24, None), "A": (-0.6, BY + 0.24, BENCH_H),
}
stack_top = {}
by_label = {}
for it in info: by_label.setdefault(it["label"], []).append(it)
order_cut = ["A", "B", "C", "D", "E", "F"]
for lab in order_cut:
    x0, yc, z0 = PILE[lab]
    if z0 is None:     # stacks on another pile
        z0 = stack_top["B" if lab == "D" else "C"]
    for k, it in enumerate(by_label[lab]):
        rot, (t, w, L) = lay_flat_rot(it["ext"])
        if lab == "A":      # legs side by side
            loc = Vector((x0 + L / 2, yc - 0.06 + k * (w + 0.004), z0 + t / 2))
            top = z0 + t
        else:
            loc = Vector((x0 + L / 2, yc, z0 + t / 2 + k * (t + 0.001))); top = z0 + (k + 1) * (t + 0.001)
        it["pile_loc"], it["pile_rot"] = loc, rot
        it["tw"] = (t, w, L)
    stack_top[lab] = top

for it in info:
    ob = it["ob"]
    key(ob, "scale", 1, (0.001,) * 3)

# ---------------------------------------------------------------- sawdust
m_dust = mat_basic("sawdust", hexc("#E2C49A"), 0.9)
dust_pool = []


def sawdust_burst(f0, f1, at):
    for k in range(22):
        o = sphere("kb_dust", rnd2.uniform(0.003, 0.006), at, m_dust, seg=8); dust_pool.append(o)
        t0 = rnd2.uniform(f0, f1 - 4)
        v = Vector((rnd2.uniform(-0.3, 0.3), rnd2.uniform(-0.12, 0.2), rnd2.uniform(0.15, 0.5)))
        key(o, "scale", 1, (0.001,) * 3); key(o, "scale", t0 - 1, (0.001,) * 3); key(o, "scale", t0, (1, 1, 1))
        pos = Vector(at); vel = v.copy(); tt = t0
        key(o, "location", 1, tuple(at)); key(o, "location", t0, tuple(at))
        while pos.z > BENCH_H + 0.004 or tt < t0 + 2:
            dt = 2 / FPS_
            vel.z -= 9.8 * dt; pos = pos + vel * dt; tt += 2
            if pos.z < BENCH_H + 0.004: pos.z = BENCH_H + 0.004
            key(o, "location", tt, tuple(pos))
            if tt > t0 + 40: break


# ---------------------------------------------------------------- timeline: intro
f = 1
kpose(f, x=-0.5, yaw=0)
for nm in ("L", "R"): arm(f, nm, REST[nm])
# wave hello
f = hold(f, 10)
for i in range(3):
    arm(f + i * 8, "R", Quaternion((0, 1, 0), math.radians(120)) @ Quaternion((1, 0, 0), math.radians(-20)))
    arm(f + i * 8 + 4, "R", Quaternion((0, 1, 0), math.radians(140)) @ Quaternion((1, 0, 0), math.radians(20)))
f += 26; arm(f, "R", REST["R"])
INTRO = f + 4
f = INTRO

# ---------------------------------------------------------------- cutting: measure, mark, saw each kind of part
STOCK_Y = BY - 0.27
cut_start = f
for ci, lab in enumerate(order_cut):
    fast = ci >= 2
    sp = 0.45 if fast else 1.0
    t, w, L = by_label[lab][0]["tw"]
    x0 = -0.78; xc = x0 + L
    stock = cube(f"kb_stock_{lab}", (L + 0.14, w, t), (x0 + (L + 0.14) / 2, STOCK_Y, BENCH_H + t / 2), byaxis[0], bevel=0.001)
    piece = cube(f"kb_piece_{lab}", (L, w, t), (x0 + L / 2, STOCK_Y, BENCH_H + t / 2), byaxis[0], bevel=0.001)
    off = cube(f"kb_off_{lab}", (0.14, w, t), (xc + 0.07, STOCK_Y, BENCH_H + t / 2), byaxis[0], bevel=0.001)
    for o in (stock, piece, off): key(o, "hide_render", 1, True)
    # slide the stock in
    key(stock, "hide_render", f, False)
    key(stock, "location", f, (stock.location.x - 0.6, STOCK_Y, stock.location.z))
    key(stock, "location", f + 6, tuple(stock.location))
    stand = max(-0.78, xc - SH_OFF["R"].x - 0.02)
    f = hop_to(stand, f, yaw=0)
    # measure: tape at the left end, blade runs to the cut line
    if not fast:
        key(tape_body, "hide_render", f, False); key(tape_body, "location", f, (x0 - 0.02, STOCK_Y + w / 2 + 0.03, BENCH_H + 0.015))
        key(tape_blade, "hide_render", f, False); key(tape_blade, "location", f, (x0, STOCK_Y + w / 2 - 0.004, BENCH_H + t + 0.001))
        key(tape_blade, "scale", f, (0.001, 1, 1)); key(tape_blade, "scale", f + 8, (L, 1, 1)); key(tape_blade, "scale", f + 14, (L, 1, 1))
        arm(f, "L", aim_q("L", (x0 + 0.05, STOCK_Y, BENCH_H + 0.02)))
        arm(f + 8, "L", aim_q("L", (xc - 0.05, STOCK_Y, BENCH_H + 0.02)))
        key(tape_blade, "scale", f + 18, (0.001, 1, 1)); key(tape_blade, "hide_render", f + 18, True); key(tape_body, "hide_render", f + 18, True)
        arm(f + 18, "L", REST["L"])
        sounds.append((f + 2, "tape"))
        f += 18
    # mark with the pencil
    tool(f, "pencil")
    arm(f, "R", aim_q("R", (xc, STOCK_Y + 0.02, BENCH_H + t + 0.1)))
    arm(f + int(4 * sp) + 1, "R", aim_q("R", (xc, STOCK_Y - 0.03, BENCH_H + t + 0.06)))
    key(mark, "hide_render", f + int(4 * sp) + 1, False); key(mark, "location", f + int(4 * sp) + 1, (xc, STOCK_Y, BENCH_H + t + 0.0006))
    key(mark, "scale", f + int(4 * sp), (1, 0.001, 1)); key(mark, "scale", f + int(8 * sp) + 1, (1, w / 0.16, 1))
    arm(f + int(8 * sp) + 1, "R", aim_q("R", (xc, STOCK_Y + 0.04, BENCH_H + t + 0.06)))
    f += int(10 * sp) + 2
    # saw: strokes back and forth along the board's width, sawdust flying
    tool(f, "saw")
    strokes = 2 if fast else 4
    fs0 = f
    for s_ in range(strokes):
        arm(f, "R", aim_q("R", (xc, STOCK_Y + 0.08, BENCH_H + t + 0.02), lean=-4))
        arm(f + 3, "R", aim_q("R", (xc, STOCK_Y - 0.12, BENCH_H + t - 0.01), lean=-9))
        kpose(f, z=0.0, pitch=0); kpose(f + 3, z=-0.006, pitch=-5)
        sounds.append((f, "saw"))
        f += 6
    kpose(f, pitch=0)
    sawdust_burst(fs0, f, Vector((xc, STOCK_Y - w / 2, BENCH_H + t)))
    # the board parts
    key(stock, "hide_render", f, True); key(mark, "hide_render", f, True)
    for o in (piece, off): key(o, "hide_render", f, False)
    key(off, "location", f, tuple(off.location)); key(off, "location", f + 5, (off.location.x + 0.04, off.location.y, off.location.z))
    sounds.append((f, "knock"))
    tool(f + 2, None); arm(f + 2, "R", REST["R"])
    f += int(12 * sp) + 2
    # the finished pieces of this kind pop onto the pile (Kerf cuts the rest off-screen)
    for o in (piece, off): key(o, "hide_render", f, True)
    for k, it in enumerate(by_label[lab]):
        ob = it["ob"]
        key(ob, "location", f + k * 2, tuple(it["pile_loc"])); key(ob, "rotation_euler", f + k * 2, tuple(it["pile_rot"]))
        key(ob, "scale", f + k * 2 - 1, (0.001,) * 3); key(ob, "scale", f + k * 2 + 3, (1, 1, 1))
        sounds.append((f + k * 2, "pop"))
    f += 6 + len(by_label[lab]) * 2
step_frames.append(("Measure, mark, cut", "Every part from the cut list", cut_start, f))

# ---------------------------------------------------------------- assembly: carry each part on his spines, set it, drive screws
HEAD_TOP = KZ + 1.02 * KS / 3.6 + 0.06
ctr = Vector((OFF.x + size[0] / 2, OFF.y + size[1] / 2, BENCH_H))


def screw_spots(it):
    """2 screws at each end of a part, on the face away from the build's centre (top face for cleats/slats)."""
    loc = it["final_loc"]; ext = it["ext"]
    a_long = ext.index(max(ext)); a_thin = ext.index(min(ext))
    out = []
    if it["label"] == "A": return out
    if it["label"] in ("D", "E", "F"):
        n_ax, sgn = 2, 1
    else:
        n_ax = a_thin; sgn = 1 if loc[n_ax] > ctr[n_ax] else -1
    a_mid = 3 - a_long - n_ax if n_ax != a_long else a_thin
    for e in (-1, 1):
        for m in (-1, 1):
            p = loc.copy()
            p[a_long] += e * (ext[a_long] / 2 - 0.025)
            if a_mid != n_ax: p[a_mid] += m * ext[a_mid] * 0.25
            p[n_ax] += sgn * ext[n_ax] / 2
            nrm = Vector((0, 0, 0)); nrm[n_ax] = sgn
            out.append((p, nrm))
    return out


m_screw = mat_basic("screwhead", hexc("#B8BEC2"), 0.3, 0.9)
assembly_steps = [(data["steps"][si]["title"], data["steps"][si]["sub"]) for si in range(len(data["steps"]))]
for si in range(len(data["steps"])):
    s_start = f
    items = [it for it in info if it["step"] == si]
    for k, it in enumerate(items):
        sp = 1.0 if k == 0 else (0.6 if k == 1 else 0.45)
        fph = 5 if k == 0 else (4 if k == 1 else 3)
        ob = it["ob"]
        # hop to the pile, reach down, the part flips up onto Kerf's spines
        head_loc = lambda x: (x, KY, HEAD_TOP + it["ext"][2] / 2)
        if k < 2:    # walk over to the pile and pick it up
            px = max(-0.78, min(0.75, it["pile_loc"].x - 0.05))
            f = hop_to(px, f, yaw=-10, frames_per_hop=fph)
            arm(f, "L", aim_q("L", it["pile_loc"])); arm(f, "R", aim_q("R", it["pile_loc"]))
            key(ob, "location", f, tuple(it["pile_loc"])); key(ob, "rotation_euler", f, tuple(it["pile_rot"]))
            up = f + int(8 * sp) + 1
            key(ob, "location", (f + up) // 2, (px, KY - 0.15, HEAD_TOP + 0.25))
        else:        # by now he has a rhythm: a flick of the paw and the next part flips up onto his spines
            px = state["x"]
            arm(f, "L", aim_q("L", it["pile_loc"])); arm(f, "R", REST["R"])
            key(ob, "location", f, tuple(it["pile_loc"])); key(ob, "rotation_euler", f, tuple(it["pile_rot"]))
            up = f + 11
            key(ob, "location", (f + up) // 2, ((it["pile_loc"].x + px) / 2, KY - 0.1, HEAD_TOP + 0.45))
        key(ob, "location", up, head_loc(px)); key(ob, "rotation_euler", up, tuple(it["final_rot"]))
        arm(up, "L", UP["L"]); arm(up, "R", UP["R"])
        sounds.append((up, "pop"))
        f = up
        # carry it over to the build
        tx = OFF.x - 0.32
        f0 = f
        f = hop_to(tx, f, yaw=16, frames_per_hop=fph)
        for ff in range(f0, f + 1, 1):
            kx = K[(kerf, "location")].get(ff)
            if kx: key(ob, "location", ff, (kx[0], KY, kx[2] - KZ + HEAD_TOP + it["ext"][2] / 2))
        # set it in place
        arm(f, "L", aim_q("L", it["final_loc"])); arm(f, "R", aim_q("R", it["final_loc"]))
        down = f + int(10 * sp) + 2
        key(ob, "location", (f + down) // 2, (tx, (KY + it["final_loc"].y) / 2, HEAD_TOP + 0.12))
        key(ob, "location", down, tuple(it["final_loc"]))
        land_frames.append(down); sounds.append((down, "knock"))
        f = down
        arm(f + 3, "L", REST["L"])
        # drive the screws
        spots = screw_spots(it)
        if spots:
            tool(f + 1, "drill")
            for j, (p, nrm) in enumerate(spots):
                sc = cyl("kb_screw", 0.0065, 0.0025, p + nrm * 0.0012, m_screw, verts=16)
                sc.rotation_mode = "QUATERNION"; sc.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(nrm)
                tf = f + 2 + (j * 5 if k == 0 else (j // 2) * 4)
                key(sc, "scale", 1, (0.001,) * 3); key(sc, "scale", tf, (0.001,) * 3); key(sc, "scale", tf + 3, (1, 1, 1))
                tgt = p + nrm * 0.18
                arm(tf - 1, "R", aim_q("R", tgt)); arm(tf + 1, "R", aim_q("R", p + nrm * 0.16))
                sounds.append((tf, "drill"))
            f = tf + 5
            tool(f, None)
        arm(f, "R", REST["R"]); arm(f, "L", REST["L"])
        f += 2
    title, sub = assembly_steps[si]
    step_frames.append((title, sub, s_start, f))
BUILD_END = f

# soil + plants, Kerf steps back and admires it
SOIL_T = BUILD_END + 4
f = hop_to(OFF.x - 0.34, f, yaw=12)
soil.hide_render = True; key(soil, "hide_render", 1, True); key(soil, "hide_render", SOIL_T - 1, True); key(soil, "hide_render", SOIL_T, False)
key(soil, "scale", SOIL_T, (1, 1, 0.001)); key(soil, "scale", SOIL_T + 10, (1, 1, 1))
for k, em in enumerate(plants):
    key(em, "scale", 1, (0.001,) * 3); key(em, "scale", SOIL_T + 8 + k * 6, (0.001,) * 3); key(em, "scale", SOIL_T + 24 + k * 6, (1, 1, 1))
    sounds.append((SOIL_T + 14 + k * 6, "pop"))
sounds.append((BUILD_END + 6, "chime"))
END = SOIL_T + 24 + 12 + 84
# happy hop and a wave at the end
hh = END - 70
kpose(hh - 1); kpose(hh + 6, z=0.12); kpose(hh + 12, z=0.0)
arm(hh, "R", UP["R"]); arm(hh + 20, "R", REST["R"])
kpose(END)
for nm in ("L", "R"): arm(END, nm, arm_q[nm])

# ---------------------------------------------------------------- idle life: blinks, breathing (scale)
for ff in range(1, END + 1, 6):
    key(kerf, "scale", ff, (KS, KS, KS * (1 + 0.012 * math.sin(ff / FPS_ * 2 * math.pi * 0.7))))
for o in eyes:
    base = o.scale.copy()
    for bf in range(50, END, 71):
        for df, szz in ((0, 1.0), (2, 0.1), (4, 0.1), (6, 1.0)):
            key(o, "scale", bf + df, (base.x, base.y, base.z * szz))
# the printer keeps working in the background
for ff in range(1, END + 1, 12):
    key(head, "location", ff, (PB_X + 0.04 * math.sin(ff * 0.9), head.location.y, head.location.z))
key(printed, "scale", 1, (1, 1, 0.05)); key(printed, "scale", END, (1, 1, 1))
# ---------------------------------------------------------------- write keyframes
for (ob, ch), kv in K.items():
    for fr in sorted(kv):
        v = kv[fr]
        if ch == "hide_render":
            ob.hide_render = bool(v); ob.keyframe_insert("hide_render", frame=fr)
        else:
            setattr(ob, ch, v); ob.keyframe_insert(ch, frame=fr)

# ---------------------------------------------------------------- camera: follows Kerf, leaning toward the work
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 28; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36.0
cam = bpy.data.objects.new("cam", cam_d); link(cam); scene.camera = cam
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6
focus = bpy.data.objects.new("focus", None); link(focus); cam_d.dof.focus_object = focus
trk = cam.constraints.new("TRACK_TO"); trk.target = focus; trk.track_axis = "TRACK_NEGATIVE_Z"; trk.up_axis = "UP_Y"
kx = K[(kerf, "location")]; fr_sorted = sorted(kx)


def kerf_x_at(ff):
    prev = [q for q in fr_sorted if q <= ff]
    return kx[prev[-1]][0] if prev else -0.5


CUT_END = step_frames[0][3]
work_x = lambda ff: (-0.6 if ff < CUT_END else ctr.x - 0.1)
xs, azs = [], []
for ff in range(1, END + 1):
    xs.append(0.45 * kerf_x_at(ff) + 0.55 * work_x(ff))
    azs.append(-30.0 if INTRO <= ff < CUT_END else (-8.0 if ff < INTRO else 14.0))
W_ = 20


def smooth(v):
    out = []
    for i in range(len(v)):
        a, b = max(0, i - W_), min(len(v), i + W_ + 1); out.append(sum(v[a:b]) / (b - a))
    return out


sx_, saz = smooth(xs), smooth(azs)
for ff in range(1, END + 1, 3):
    x, az = sx_[ff - 1], math.radians(saz[ff - 1])
    intro_pull = max(0.0, 1 - ff / max(1, INTRO))
    d = 2.2 + 0.8 * intro_pull
    tgt = Vector((x, BENCH_Y - 0.05, 1.38))
    cam.location = tgt + Vector((math.sin(az) * d, -math.cos(az) * d, 0.22 + 0.15 * intro_pull))
    cam.keyframe_insert("location", frame=ff)
    focus.location = tgt; focus.keyframe_insert("location", frame=ff)
scene.frame_start, scene.frame_end = 1, END
timeline_extra = dict(sounds=sounds)
