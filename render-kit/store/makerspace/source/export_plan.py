"""Export a plan's 3D parts + assembly order to JSON for the Blender makerspace, and run a fit test.
Run with system python3:  python3 export_plan.py linden <out.json>
"""
import sys, os, json, importlib.util, itertools, tempfile
import numpy as np

STORE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN2M = 0.0254

def load(slug_dir):
    src = os.path.join(STORE, slug_dir, "source", "plan.py")
    sys.argv = ["plan.py", tempfile.mkdtemp()]
    spec = importlib.util.spec_from_file_location("plan_" + slug_dir.replace("-", "_"), src)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(STORE, "_lib"))
    spec.loader.exec_module(m)
    return m

def hexas(part):
    """Split a part's 6-face groups into solids (each tleg/box hexa is 6 faces)."""
    f = part.faces
    return [f[i:i + 6] for i in range(0, len(f), 6)]

def aabb(faces):
    v = np.vstack(faces); return v.min(0), v.max(0)

def linden():
    m = load("picket-planter")
    lg, wl, cl, sl = m.legs(), m.walls(), m.cleats(), m.slats()
    steps = [
        ("Legs", "Taper four 2x2 legs", [("A", k, lg[k]) for k in ("FL", "FR", "BL", "BR")]),
        ("Long walls", "Screw pickets to the legs", [("D", "CF", cl["CF"]), ("D", "CB", cl["CB"])] +
            [("B", f"{s}{r}", wl[f"{s}{r}"]) for r in range(m.ROWS) for s in ("EF", "EB")]),
        ("End walls", "Fit the short boards between", [("E", "EL", cl["EL"]), ("E", "ER", cl["ER"])] +
            [("C", f"{s}{r}", wl[f"{s}{r}"]) for r in range(m.ROWS) for s in ("FL", "FR")]),
        ("Floor", "Drop in four slats", [("F", k, sl[k]) for k in sorted(sl)]),
    ]
    cuts = {c[0]: (c[1], c[2], c[5]) for c in m.CUTS}
    meta = dict(name=m.NAME, size_in=[m.L, m.W, m.H], z_shift_in=m.LEG_BELOW,
                soil_top_in=m.BOX_H - 0.25, soil_rect_in=[m.PT, m.PT, m.L - m.PT, m.W - m.PT],
                qa=[(n, ok, str(d)) for n, ok, d in m.qa() + m.check_cuts()])
    return steps, cuts, meta

PLANS = {"linden": linden}

def fit_test(steps, cuts):
    """Simulated dry fit: overlaps, support, and cut-length agreement."""
    issues, notes = [], []
    solids = []  # (name, label, step, mn, mx)
    for si, (_, _, parts) in enumerate(steps):
        for lab, key, p in parts:
            for h in hexas(p):
                mn, mx = aabb(h); solids.append((key, lab, si, mn, mx))
    # overlaps: only check box-type solids (exact AABB); tapered leg solids are conservative so allow tiny tolerance
    tol = 1e-6
    for a, b in itertools.combinations(solids, 2):
        if a[0] == b[0]: continue
        o = np.minimum(a[4], b[4]) - np.maximum(a[3], b[3])
        if (o > tol).all():
            vol = float(np.prod(o))
            issues.append(f"overlap {a[0]}({a[1]}) x {b[0]}({b[1]}): {o.round(3).tolist()} in, {vol:.3f} cu in")
    # support: every part after the first step must touch something placed before or in the same step
    placed = []
    for si, (_, _, parts) in enumerate(steps):
        for lab, key, p in parts:
            mn, mx = aabb(p.faces)
            if si > 0:
                touch = any((np.minimum(mx, q[1]) - np.maximum(mn, q[0]) >= -1e-6).all() for q in placed)
                if not touch: issues.append(f"{key}({lab}) touches nothing when it goes in")
            placed.append((mn, mx))
    # cut lengths: the part's longest dimension should match the cut list
    counts = {}
    for _, _, parts in steps:
        for lab, key, p in parts:
            mn, mx = aabb(p.faces); ext = float((mx - mn).max())
            qty, name, ln = cuts[lab]; counts[lab] = counts.get(lab, 0) + 1
            if abs(ext - ln) > 1 / 32: issues.append(f"{key}({lab} {name}) model length {ext:.3f} vs cut list {ln:.3f}")
    for lab, (qty, name, ln) in cuts.items():
        if counts.get(lab, 0) != qty: issues.append(f"{lab} {name}: model has {counts.get(lab,0)}, cut list says {qty}")
        else: notes.append(f"{lab} {name}: {qty} pcs match, length {ln:.3f} in")
    return issues, notes

def main():
    slug, out = sys.argv[1], sys.argv[2]
    steps, cuts, meta = PLANS[slug]()
    issues, notes = fit_test(steps, cuts)
    z0 = meta["z_shift_in"]
    data = dict(meta=meta, fit_issues=issues, fit_notes=notes, steps=[])
    for title, sub, parts in steps:
        s = dict(title=title, sub=sub, parts=[])
        for lab, key, p in parts:
            s["parts"].append(dict(label=lab, key=key, cut_name=cuts[lab][1],
                solids=[[[[x * IN2M, y * IN2M, (z + z0) * IN2M] for x, y, z in face] for face in h] for h in hexas(p)]))
        data["steps"].append(s)
    json.dump(data, open(out, "w"), indent=1)
    print("fit issues:", len(issues)); [print("  ISSUE", i) for i in issues]
    [print("  ok", n) for n in notes]
    print("plan QA:", sum(1 for q in meta["qa"] if q[1]), "/", len(meta["qa"]), "pass")

if __name__ == "__main__":
    main()
