"""The 3D worlds for TaleBros #16 "The Ancient Computer Hidden Underwater" (Antikythera, 1901): three sets far apart on one
scene, shown one at a time (per-shot mode): SEA = the wreck on the seabed with the corroded lump; LAB = a stone workshop with the
cleaned bronze mechanism turning; COAST = a Greek headland at dusk where an eclipse plays out. Metres, z up.
Fog without volumes: every material mixes toward the set's fog colour by camera-ray length."""
import math, os, random

LAB = (500.0, 0.0)
COAST = (-1000.0, 0.0)
MODES = ("sea", "lab", "coast")
SUN_DIR_COAST = (0.82, 0.0, 0.57)          # unit vector toward the sun from the coast (el ~35 deg)
SUN_R = 1400.0
FOGC = {"sea": "#1d6a86", "lab": "#2a1b10", "coast": "#c98a6a"}
EXCL = ("card_", "sunmat", "moonmat", "corona", "shaft", "bubble", "glowm", "plank_glow", "dust")


def hsea(x, y):
    return 0.30 * math.sin(x * 0.45 + 0.6) + 0.22 * math.sin(y * 0.8 + 1.0) + 0.12 * math.sin((x + y) * 1.7) \
        - 0.55 * math.exp(-((x - 3.0) ** 2 + (y + 1.2) ** 2) / 18.0) * 0.0


def hcoast(x, y):
    xx, yy = x - COAST[0], y - COAST[1]
    return 0.5 * math.sin(xx * 0.05 + 1.0) * math.cos(yy * 0.04) - max(0.0, xx - 20) * 0.04 * 0.0


def gear_mesh(r, teeth, thick, hole=0.0):
    """toothed disc with its axis along Y (front face at y = -thick/2) -> (verts, faces)."""
    verts, faces = [], []
    p = 2 * math.pi / teeth
    rr, rt = r * 0.88, r
    ring = []
    for k in range(teeth):
        a0 = k * p
        for da, rad in ((0.0, rr), (0.2, rt), (0.46, rt), (0.66, rr)):
            ring.append((rad, a0 + da * p))
    n = len(ring)
    for y in (-thick / 2, thick / 2):
        for rad, a in ring:
            verts.append((rad * math.cos(a), y, rad * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    faces.append(tuple(range(n - 1, -1, -1)))                      # front cap (n-gon)
    faces.append(tuple(range(n, 2 * n)))                           # back cap
    return verts, faces


def build(seed=16):
    import bpy
    from bkit import NB, Kit, MB, hexc, TEX
    from PIL import Image, ImageDraw, ImageFont
    rnd = random.Random(seed)
    K = Kit(bpy.context.collection)
    D = {"sets": {m: [] for m in MODES}, "fog_nodes": [], "fog_em": [], "gears": [], "bubbles": [], "dust": []}
    M = {}

    def tag(mode, objs):
        for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
            D["sets"][mode].append(o)
        return objs

    # ---------------------------------------------------------------- materials
    M["sand"] = K.noisy("sand", hexc("#6f6a52"), hexc("#958a66"), 7.0, 0.95, 0.5, 0.3, 0.7)
    _nt = M["sand"].node_tree
    _vo = _nt.nodes.new("ShaderNodeTexVoronoi")
    _vo.voronoi_dimensions = "4D"
    _vo.feature = "DISTANCE_TO_EDGE"
    _vo.inputs["Scale"].default_value = 1.1
    _tcs = _nt.nodes.new("ShaderNodeTexCoord")
    _nt.links.new(_tcs.outputs["Object"], _vo.inputs["Vector"])
    D["caus_w"] = _vo.inputs["W"]
    _pw = _nt.nodes.new("ShaderNodeMath"); _pw.operation = "POWER"; _pw.inputs[1].default_value = 3.0
    _inv = _nt.nodes.new("ShaderNodeMath"); _inv.operation = "SUBTRACT"; _inv.inputs[0].default_value = 1.0; _inv.use_clamp = True
    _nt.links.new(_vo.outputs["Distance"], _inv.inputs[1])
    _nt.links.new(_inv.outputs[0], _pw.inputs[0])
    _bs = _nt.nodes["Principled BSDF"]
    _mu = _nt.nodes.new("ShaderNodeMath"); _mu.operation = "MULTIPLY"; _mu.inputs[1].default_value = 0.55
    _nt.links.new(_pw.outputs[0], _mu.inputs[0])
    _bs.inputs["Emission Color"].default_value = (0.55, 0.95, 1.0, 1)
    _nt.links.new(_mu.outputs[0], _bs.inputs["Emission Strength"])
    M["fish"] = K.mat("fish", hexc("#c9d6dc"), 0.3, 0.5)[0]
    M["fish2"] = K.mat("fish2", hexc("#d98d3c"), 0.35, 0.2)[0]
    M["wood"] = K.noisy("wood", hexc("#2f2218"), hexc("#5a4330"), 10.0, 0.85, 0.5, stretch=(1, 7, 1))
    M["woodl"] = K.noisy("woodl", hexc("#6b5236"), hexc("#9a7b52"), 6.0, 0.7, 0.3, stretch=(1, 6, 1))
    M["clay"] = K.noisy("clay", hexc("#9c5a33"), hexc("#c98655"), 8.0, 0.8, 0.4)
    M["clay2"] = K.noisy("clay2", hexc("#7a4a30"), hexc("#a8764f"), 8.0, 0.85, 0.4)
    M["rock"] = K.noisy("rock", hexc("#4b5359"), hexc("#7a8288"), 3.0, 0.95, 0.7)
    M["weed"] = K.noisy("weed", hexc("#2e6b3a"), hexc("#5d9a50"), 4.0, 0.8, 0.0)
    M["lump"] = K.noisy("lump", hexc("#2f2a22"), hexc("#7b5e2c"), 9.0, 0.9, 1.0, 0.35, 0.7)
    M["gearc"] = K.noisy("gearc", hexc("#5a4524"), hexc("#b98a3c"), 14.0, 0.85, 0.7, 0.3, 0.7, metal=0.4)
    M["bronze"] = K.noisy("bronze", hexc("#8a5a1d"), hexc("#d49a3a"), 10.0, 0.38, 0.1, 0.3, 0.7, metal=1.0)
    M["bronzed"] = K.noisy("bronzed", hexc("#4a2f10"), hexc("#7a5320"), 10.0, 0.5, 0.2, 0.3, 0.7, metal=1.0)
    M["stone"] = K.noisy("stone", hexc("#7d6f5e"), hexc("#a99a84"), 5.0, 0.9, 0.5)
    M["marble"] = K.noisy("marble", hexc("#d8d1c2"), hexc("#f0ebe0"), 3.0, 0.6, 0.15)
    M["floor"] = K.noisy("floor", hexc("#3a2a1c"), hexc("#5e4630"), 6.0, 0.75, 0.3, stretch=(1, 9, 1))
    M["wall"] = K.noisy("wall", hexc("#5b4a39"), hexc("#7d6a52"), 4.0, 0.95, 0.5)
    M["jar"] = K.noisy("jar", hexc("#6a3d25"), hexc("#b0794d"), 9.0, 0.7, 0.2)
    M["glass"] = K.mat("glass", hexc("#9fc4d0"), 0.05)[0]
    M["grass"] = K.noisy("grass", hexc("#6b7344"), hexc("#a19a5a"), 5.0, 0.95, 0.4)
    M["olive"] = K.noisy("olive", hexc("#4d5a37"), hexc("#7b8a52"), 6.0, 0.9, 0.2)
    M["bark"] = K.noisy("bark", hexc("#3b2e22"), hexc("#6a5540"), 12.0, 0.9, 0.5)
    M["sea"] = K.mat("seam", hexc("#1b5f86"), 0.12)[0]

    # dial face texture (concentric scales, spiral, tick marks, Greek-like glyphs)
    S_ = 1024
    im = Image.new("RGB", (S_, S_), (92, 63, 26))
    d = ImageDraw.Draw(im)
    c0 = S_ // 2
    for r, w in ((492, 10), (470, 4), (400, 4), (330, 4), (250, 4), (170, 4)):
        d.ellipse([c0 - r, c0 - r, c0 + r, c0 + r], outline=(236, 190, 96), width=w)
    for i in range(360):
        a = math.radians(i)
        r1 = 470 if i % 5 else 440
        d.line([c0 + 492 * math.cos(a), c0 + 492 * math.sin(a), c0 + r1 * math.cos(a), c0 + r1 * math.sin(a)], fill=(236, 190, 96), width=3 if i % 5 else 6)
    for i in range(12):
        a = math.radians(i * 30 + 15)
        for rr, ch in ((420, "ΑΒΓΔΕΖΗΘΙΚΛΜ"[i]), (355, "ΝΞΟΠΡΣΤΥΦΧΨΩ"[i])):
            f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 48)
            d.text((c0 + rr * math.cos(a) - 18, c0 + rr * math.sin(a) - 26), ch, font=f, fill=(244, 210, 120))
    pts = [(c0 + (20 + 11 * t) * math.cos(t * 0.5), c0 + (20 + 11 * t) * math.sin(t * 0.5)) for t in range(0, 40)]
    d.line(pts, fill=(236, 190, 96), width=5)
    d.ellipse([c0 - 30, c0 - 30, c0 + 30, c0 + 30], fill=(236, 190, 96))
    dial_path = os.path.join(TEX, "dial.png")
    _tmp = dial_path + f".{os.getpid()}.tmp.png"
    im.save(_tmp)
    os.replace(_tmp, dial_path)
    M["dial"] = K.image_mat("dial", dial_path, emit=0.0, rough=0.4)[0]
    M["dial"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.7
    _nt = M["dial"].node_tree
    _tex = [n_ for n_ in _nt.nodes if n_.type == "TEX_IMAGE"][0]
    _tc = _nt.nodes.new("ShaderNodeTexCoord")
    _mp = _nt.nodes.new("ShaderNodeMapping")
    _mp.inputs["Scale"].default_value = (0.5, 0.5, 1.0)
    _mp.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    _nt.links.new(_tc.outputs["Object"], _mp.inputs["Vector"])
    _nt.links.new(_mp.outputs["Vector"], _tex.inputs["Vector"])
    # emissive things
    M["sunmat"], D["sun_e"] = K.emis("sunmat", (1.0, 0.86, 0.6), 60.0)
    M["moonmat"] = K.mat("moonmat", (0.0, 0.0, 0.0), 1.0)[0]
    M["lampg"], _ = K.emis("lampg", (1.0, 0.62, 0.25), 18.0)
    for k_ in ("sunmat", "moonmat", "lampg"):
        pass
    # corona: a camera-facing plane with a radial falloff alpha
    cm = bpy.data.materials.new("corona")
    cm.use_nodes = True
    nt = cm.node_tree
    for n_ in list(nt.nodes):
        if n_.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n_)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Generated"], sub.inputs[0]); nt.links.new(sub.outputs[0], ln.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = 2.0
    nt.links.new(ln.outputs["Value"], m1.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "SUBTRACT"; m2.inputs[0].default_value = 1.0; m2.use_clamp = True
    nt.links.new(m1.outputs[0], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "POWER"; m3.inputs[1].default_value = 5.0
    nt.links.new(m2.outputs[0], m3.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.82, 0.55, 1); em.inputs["Strength"].default_value = 6.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    D["corona_e"] = em
    M["corona"] = cm
    # light shafts / bubbles / dust
    sm = bpy.data.materials.new("shaft")
    sm.use_nodes = True
    nt = sm.node_tree
    for n_ in list(nt.nodes):
        if n_.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n_)
    e2 = nt.nodes.new("ShaderNodeEmission"); e2.inputs["Color"].default_value = (0.55, 0.9, 1.0, 1); e2.inputs["Strength"].default_value = 0.9
    t2 = nt.nodes.new("ShaderNodeBsdfTransparent")
    m_ = nt.nodes.new("ShaderNodeMixShader"); m_.inputs[0].default_value = 0.05
    nt.links.new(t2.outputs[0], m_.inputs[1]); nt.links.new(e2.outputs[0], m_.inputs[2])
    nt.links.new(m_.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    M["shaft"] = sm
    M["bubble"], _ = K.emis("bubble", (0.85, 0.97, 1.0), 2.0)
    M["dust"], _ = K.emis("dust", (0.8, 0.95, 1.0), 1.2)

    # ================================================================ SEA set
    n, ext = 71, 40.0
    verts, faces = [], []
    for j in range(n):
        for i in range(n):
            x, y = -ext + 2 * ext * i / (n - 1), -ext + 2 * ext * j / (n - 1)
            verts.append((x, y, hsea(x, y)))
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    tag("sea", K.obj("seabed", verts, faces, [M["sand"]], smooth=True))
    tag("sea", K.prim("plane", "seafar", (0, 0, -0.6), M["sand"], scale=(400, 400, 1), smooth=False))
    # the wreck: ribs, keel, planking
    wm = MB(K, "wreck")
    gw = wm._grp(M["wood"])
    for i in range(9):
        x = -6.0 + i * 1.15
        pts = []
        for s_ in range(13):
            a = math.pi * (0.15 + 0.7 * s_ / 12)
            pts.append((x, -3.0 * math.cos(a) * 1.15 + 6.0, 1.6 * math.sin(a) - 0.15))
        if i in (0, 8):
            pts = pts[:7]
        for p0, p1 in zip(pts, pts[1:]):
            v = len(gw[1])
            dx_ = 0.13
            gw[1] += [(p0[0] - dx_, p0[1], p0[2]), (p0[0] + dx_, p0[1], p0[2]), (p1[0] + dx_, p1[1], p1[2]), (p1[0] - dx_, p1[1], p1[2])]
            gw[1] += [(p0[0] - dx_, p0[1], p0[2] + 0.13), (p0[0] + dx_, p0[1], p0[2] + 0.13), (p1[0] + dx_, p1[1], p1[2] + 0.13), (p1[0] - dx_, p1[1], p1[2] + 0.13)]
            gw[2] += [(v, v + 1, v + 2, v + 3), (v + 4, v + 7, v + 6, v + 5), (v, v + 4, v + 5, v + 1), (v + 1, v + 5, v + 6, v + 2), (v + 2, v + 6, v + 7, v + 3), (v + 3, v + 7, v + 4, v)]
    wm.box(-6.4, 6.4, 2.85, 3.15, -0.2, 0.1, M["wood"])                        # keel
    for k in range(7):                                                          # fallen planks
        px, py = rnd.uniform(-5, 5), rnd.uniform(0.0, 4.5)
        wm.box(px, px + rnd.uniform(1.4, 2.6), py, py + 0.28, 0.0, 0.1, M["woodl"])
    tag("sea", wm.build())
    # amphorae (lathe profile), lying or standing
    prof = [(0.0, 0.0), (0.06, 0.0), (0.12, 0.08), (0.2, 0.3), (0.22, 0.5), (0.16, 0.72), (0.09, 0.88), (0.1, 0.98), (0.13, 1.02), (0.0, 1.02)]

    def amphora(mb, mat, x, y, z, sc, tilt, yaw):
        g = mb._grp(mat)
        n_ = 10
        base = len(g[1])
        ct, st_ = math.cos(tilt), math.sin(tilt)
        cy, sy = math.cos(yaw), math.sin(yaw)
        for r, h in prof:
            for k in range(n_):
                a = 2 * math.pi * k / n_
                px, py, pz = r * math.cos(a) * sc, r * math.sin(a) * sc, h * sc
                qx, qz = px * ct + pz * st_, -px * st_ + pz * ct
                g[1].append((x + qx * cy - py * sy, y + qx * sy + py * cy, z + qz))
        for i in range(len(prof) - 1):
            for k in range(n_):
                a, b = base + i * n_ + k, base + i * n_ + (k + 1) % n_
                g[2].append((a, b, b + n_, a + n_))

    am = MB(K, "amph")
    for i in range(18):
        ax, ay = rnd.uniform(-9, 9), rnd.uniform(-6, 7)
        if abs(ax - 3.0) < 1.6 and abs(ay + 1.2) < 1.6:
            continue
        amphora(am, M["clay"] if i % 2 else M["clay2"], ax, ay, hsea(ax, ay) - 0.05, rnd.uniform(0.9, 1.6), rnd.choice([0.0, 0.15, 1.2, 1.4]), rnd.uniform(0, 6.28))
    tag("sea", am.build(smooth=False))
    for i in range(16):                                                                         # rocks and weed
        rx, ry = rnd.uniform(-18, 18), rnd.uniform(-14, 16)
        if abs(rx - 3.0) < 2 and abs(ry + 1.2) < 2:
            continue
        s_ = rnd.uniform(0.3, 1.1)
        tag("sea", K.prim("ico_sphere", f"rock{i}", (rx, ry, hsea(rx, ry) + s_ * 0.2), M["rock"], scale=(s_, s_ * rnd.uniform(0.7, 1.2), s_ * 0.6), subdivisions=2, smooth=False))
    for i in range(40):
        wx, wy = rnd.uniform(-16, 16), rnd.uniform(-12, 14)
        h_ = rnd.uniform(0.6, 1.8)
        tag("sea", K.prim("cone", f"weed{i}", (wx, wy, hsea(wx, wy) + h_ / 2), M["weed"], scale=(0.12, 0.05, h_ / 2), vertices=5, radius1=1.0, radius2=0.1, depth=2.0))
    # the lump: corroded blob + half-exposed gear
    lx, ly = 3.0, -1.2
    D["lump"] = K.prim("ico_sphere", "lump", (lx, ly, hsea(lx, ly) + 0.12), M["lump"], scale=(0.5, 0.38, 0.33), subdivisions=3, smooth=True)
    gv, gf = gear_mesh(0.46, 26, 0.06)
    D["lumpgear"] = K.obj("lumpgear", gv, gf, [M["gearc"]])
    D["lumpgear"].location = (lx - 0.05, ly - 0.40, hsea(lx, ly) + 0.42)
    D["lumpgear"].rotation_euler = (math.radians(20), 0, math.radians(8))
    D["lump_light"] = K.light("lumpl", "POINT", (lx + 0.3, ly - 1.2, 1.2), 140, (1.0, 0.82, 0.5), 0.4)
    tag("sea", [D["lump"], D["lumpgear"], D["lump_light"]])
    # fish schools (animated)
    D["fish"] = []
    for i in range(26):
        mt = M["fish"] if i < 18 else M["fish2"]
        fb = K.prim("ico_sphere", f"fish{i}", (0, 0, -99), mt, scale=(0.3, 0.07, 0.1), subdivisions=2, smooth=True)
        ft = K.prim("cone", f"ftail{i}", (0, 0, -99), mt, scale=(0.08, 0.02, 0.1), vertices=4, radius1=1.0, radius2=0.1, depth=1.2, smooth=False)
        D["fish"].append((fb, ft, rnd.uniform(0, 6.28), rnd.uniform(2.5, 6.5), rnd.uniform(-5, 6), rnd.uniform(-6, 2), rnd.uniform(1.4, 4.2), rnd.uniform(0.25, 0.5) * (1 if i % 2 else -1)))
        tag("sea", [fb, ft])
    # light shafts
    for i in range(7):
        sx, sy = rnd.uniform(-9, 9), rnd.uniform(-7, 9)
        tag("sea", K.prim("cone", f"shaft{i}", (sx, sy, 9.0), M["shaft"], rot=(0, math.radians(14), 0), scale=(1.0, 1.0, 1.0), vertices=14, radius1=0.3, radius2=1.5, depth=20.0, smooth=True))
    for i in range(36):                                                                         # bubbles
        o = K.prim("uv_sphere", f"bub{i}", (0, 0, -99), M["bubble"], scale=(0.05, 0.05, 0.05), segments=8, ring_count=5)
        D["bubbles"].append((o, rnd.uniform(-4, 8), rnd.uniform(-4, 4), rnd.uniform(0.3, 0.9), rnd.uniform(0, 6.28)))
        tag("sea", o)
    for i in range(70):                                                                         # drifting plankton
        o = K.prim("uv_sphere", f"dust{i}", (0, 0, -99), M["dust"], scale=(0.02, 0.02, 0.02), segments=6, ring_count=4)
        D["dust"].append((o, rnd.uniform(-8, 12), rnd.uniform(-6, 8), rnd.uniform(0.2, 4.0), rnd.uniform(0, 6.28)))
        tag("sea", o)

    # ================================================================ the mechanism (lab + coast copies)
    def mechanism(name, ox, oy, oz, mode, rotz=0.0):
        mine = []
        mb = MB(K, name)
        mb.box(-0.32, 0.32, 0.0, 0.05, 0.0, 0.46, M["bronzed"])                                # back plate
        mb.box(-0.34, 0.34, -0.01, 0.02, 0.0, 0.02, M["bronze"])
        mb.box(-0.34, 0.34, -0.01, 0.02, 0.44, 0.46, M["bronze"])
        mb.box(-0.34, -0.31, -0.01, 0.02, 0.0, 0.46, M["bronze"])
        mb.box(0.31, 0.34, -0.01, 0.02, 0.0, 0.46, M["bronze"])
        _b = mb.build()
        mine += _b
        tag(mode, _b)
        # dial
        dd = K.prim("cylinder", name + "_dial", (ox + 0.14, oy - 0.045, oz + 0.29), M["dial"], rot=(math.radians(90), 0, 0), scale=(0.15, 0.15, 0.012), vertices=48, radius=1.0, depth=2.0, smooth=False)
        d2 = K.prim("cylinder", name + "_dial2", (ox + 0.17, oy - 0.045, oz + 0.10), M["dial"], rot=(math.radians(90), 0, 0), scale=(0.085, 0.085, 0.012), vertices=36, radius=1.0, depth=2.0, smooth=False)
        tag(mode, [dd, d2])
        mine += [dd, d2]
        spec = [(-0.2, 0.33, 0.115, 30, 1), (-0.085, 0.215, 0.085, 22, -1), (-0.19, 0.115, 0.075, 18, 1), (0.015, 0.1, 0.065, 15, -1), (0.0, 0.325, 0.07, 16, -1),
                (-0.02, 0.2, 0.05, 12, 1)]
        for i, (gx, gz, gr, gt, dirn) in enumerate(spec):
            gvv, gff = gear_mesh(gr, gt, 0.018)
            go = K.obj(f"{name}_g{i}", gvv, gff, [M["bronze"]])
            go.location = (ox + gx, oy - 0.03 - 0.02 * (i % 2), oz + gz)
            hub = gear_mesh(gr * 0.28, 8, 0.03)
            ho = K.obj(f"{name}_h{i}", hub[0], hub[1], [M["bronzed"]])
            ho.parent = go
            tag(mode, [go, ho])
            mine.append(go)
            D["gears"].append((go, gt, dirn, i))
        if rotz:
            em_ = bpy.data.objects.new(name + "_pivot", None)
            bpy.context.collection.objects.link(em_)
            em_.location = (ox, oy, oz)
            bpy.context.view_layer.update()
            inv = em_.matrix_world.inverted()
            for o_ in mine:
                o_.parent = em_
                o_.matrix_parent_inverse = inv
            em_.rotation_euler = (0, 0, rotz)
            tag(mode, em_)
        return mb

    mechanism("mechL", LAB[0], LAB[1], 1.22, "lab")
    mechanism("mechC", COAST[0] + 2.0, COAST[1], hcoast(COAST[0] + 2.0, COAST[1]) + 1.12, "coast", rotz=math.radians(-90))

    # ================================================================ LAB set (a stone workshop, 14 x 10 x 5.5)
    lx0, lx1, ly0, ly1 = LAB[0] - 7, LAB[0] + 7, LAB[1] - 5, LAB[1] + 5
    lb = MB(K, "lab")
    lb.box(lx0 - 0.5, lx1 + 0.5, ly0 - 0.5, ly1 + 0.5, -0.5, 0.0, M["floor"])
    lb.box(lx0 - 0.5, lx1 + 0.5, ly1, ly1 + 0.5, 0.0, 5.5, M["wall"])
    lb.box(lx0 - 0.5, lx0, ly0, ly1, 0.0, 5.5, M["wall"])
    lb.box(lx1, lx1 + 0.5, ly0, ly1, 0.0, 5.5, M["wall"])
    lb.box(lx0 - 0.5, lx1 + 0.5, ly0 - 0.5, ly0, 0.0, 5.5, M["wall"])
    lb.box(lx0 - 0.5, lx1 + 0.5, ly0, ly1, 5.5, 6.0, M["wall"])
    for k in range(5):                                                                          # ceiling beams
        lb.box(lx0, lx1, ly0 + 1.0 + k * 2.1, ly0 + 1.35 + k * 2.1, 5.1, 5.5, M["wood"])
    # table
    lb.box(LAB[0] - 1.1, LAB[0] + 1.1, LAB[1] - 0.6, LAB[1] + 0.6, 1.0, 1.1, M["woodl"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            lb.box(LAB[0] + sx * 1.0 - 0.07, LAB[0] + sx * 1.0 + 0.07, LAB[1] + sy * 0.5 - 0.07, LAB[1] + sy * 0.5 + 0.07, 0.0, 1.0, M["woodl"])
    lb.box(LAB[0] - 0.4, LAB[0] + 0.4, LAB[1] - 0.12, LAB[1] + 0.12, 1.1, 1.22, M["stone"])      # stand
    # shelves with jars along the back wall and the left wall
    for lvl in (1.1, 2.2, 3.3):
        lb.box(lx0 + 0.4, lx1 - 0.4, ly1 - 0.7, ly1 - 0.05, lvl, lvl + 0.06, M["woodl"])
        for k in range(14):
            jx = lx0 + 0.9 + k * 0.92 + rnd.uniform(-0.1, 0.1)
            amphora(lb, M["jar"], jx, ly1 - 0.4, lvl + 0.06, rnd.uniform(0.3, 0.45), 0.0, rnd.uniform(0, 6.28))
    # a few crates and a workbench
    lb.box(lx1 - 3.2, lx1 - 0.6, LAB[1] - 3.5, LAB[1] - 2.5, 0.0, 0.9, M["woodl"])
    lb.box(lx0 + 0.6, lx0 + 2.2, LAB[1] - 3.2, LAB[1] - 2.2, 0.0, 0.7, M["woodl"])
    lb.box(lx0 + 0.9, lx0 + 1.9, LAB[1] - 2.95, LAB[1] - 2.45, 0.7, 1.2, M["clay"])
    tag("lab", lb.build())
    # lamps
    D["lab_key"] = K.light("labkey", "AREA", (LAB[0] + 0.5, LAB[1] - 1.6, 3.6), 900, (1.0, 0.72, 0.4), 1.8, rot=(math.radians(25), 0, math.radians(12)))
    D["lab_fill"] = K.light("labfill", "POINT", (LAB[0] - 3.5, LAB[1] - 2.5, 3.2), 380, (1.0, 0.6, 0.3), 0.4)
    D["lab_back"] = K.light("labback", "POINT", (LAB[0], LAB[1] + 3.0, 3.6), 520, (1.0, 0.55, 0.25), 0.5)
    D["lab_glow"] = K.light("labglow", "POINT", (LAB[0], LAB[1] - 0.6, 1.5), 60, (1.0, 0.7, 0.3), 0.1)
    for L_ in (D["lab_key"], D["lab_fill"], D["lab_back"], D["lab_glow"]):
        tag("lab", L_)
    for xl in (-4, 3.5):
        tag("lab", K.prim("uv_sphere", f"lampb{xl}", (LAB[0] + xl, LAB[1] + 4.0, 2.6), M["lampg"], scale=(0.14, 0.14, 0.2), segments=10, ring_count=6))

    # ================================================================ COAST set (Greek headland at dusk, ruins, a table)
    cn, cext = 61, 70.0
    verts, faces = [], []
    for j in range(cn):
        for i in range(cn):
            x, y = -cext + 2 * cext * i / (cn - 1), -cext + 2 * cext * j / (cn - 1)
            verts.append((COAST[0] + x, COAST[1] + y, hcoast(COAST[0] + x, COAST[1] + y)))
    for j in range(cn - 1):
        for i in range(cn - 1):
            a = j * cn + i
            faces.append((a, a + 1, a + cn + 1, a + cn))
    tag("coast", K.obj("coastg", verts, faces, [M["grass"]], smooth=True))
    tag("coast", K.prim("plane", "coastsea", (COAST[0], COAST[1] - 400.0, -2.0), M["sea"], scale=(2500, 330, 1), smooth=False))
    tag("coast", K.prim("plane", "coastfar", (COAST[0] + 2000, COAST[1], -4.0), M["grass"], scale=(1800, 3000, 1), smooth=False))
    cb = MB(K, "ruins")
    cz = hcoast(COAST[0], COAST[1])
    cb.box(COAST[0] + 0.7, COAST[0] + 3.3, COAST[1] - 0.7, COAST[1] + 0.7, cz + 1.0, cz + 1.1, M["marble"])                 # table top
    for sx in (-1, 1):
        for sy in (-1, 1):
            cb.box(COAST[0] + 2.0 + sx * 1.1 - 0.08, COAST[0] + 2.0 + sx * 1.1 + 0.08, COAST[1] + sy * 0.5 - 0.08, COAST[1] + sy * 0.5 + 0.08, cz, cz + 1.0, M["marble"])
    cb.box(COAST[0] + 1.6, COAST[0] + 2.4, COAST[1] - 0.15, COAST[1] + 0.15, cz + 1.1, cz + 1.12, M["stone"])
    for i, (cx_, cy_, ch) in enumerate(((10, 6, 6.0), (13, 6, 6.0), (16, 6, 3.4), (10, -7, 6.0), (13, -7, 4.2), (19, -2, 5.0))):
        gx, gy = COAST[0] + cx_, COAST[1] + cy_
        gz = hcoast(gx, gy)
        cb.box(gx - 0.8, gx + 0.8, gy - 0.8, gy + 0.8, gz, gz + 0.3, M["marble"])
        for s_ in range(8):                                                                    # column drum (octagon-ish: two crossed boxes)
            pass
        tag("coast", K.prim("cylinder", f"col{i}", (gx, gy, gz + 0.3 + (ch - 0.3) / 2), M["marble"], scale=(0.55, 0.55, (ch - 0.3) / 2), vertices=16, radius=1.0, depth=2.0, smooth=True))
        for fl_ in range(8):
            fa = fl_ * math.pi / 4
            cb.box(gx + 0.5 * math.cos(fa) - 0.03, gx + 0.5 * math.cos(fa) + 0.03, gy + 0.5 * math.sin(fa) - 0.03, gy + 0.5 * math.sin(fa) + 0.03, gz + 0.3, gz + ch, M["marble"])
        cb.box(gx - 0.7, gx + 0.7, gy - 0.7, gy + 0.7, gz + ch, gz + ch + 0.25, M["marble"])
    cb.box(COAST[0] + 9.2, COAST[0] + 17.0, COAST[1] + 5.4, COAST[1] + 6.6, hcoast(COAST[0] + 13, COAST[1] + 6) + 6.3, hcoast(COAST[0] + 13, COAST[1] + 6) + 6.9, M["marble"])
    for i in range(26):                                                                         # low wall + rubble
        rx, ry = rnd.uniform(-30, 30), rnd.uniform(-25, 25)
        if abs(rx - 2) < 6 and abs(ry) < 5:
            continue
        s_ = rnd.uniform(0.3, 1.0)
        cb.box(COAST[0] + rx, COAST[0] + rx + s_, COAST[1] + ry, COAST[1] + ry + s_ * 0.8, hcoast(COAST[0] + rx, COAST[1] + ry) - 0.1, hcoast(COAST[0] + rx, COAST[1] + ry) + s_ * 0.5, M["stone"])
    tag("coast", cb.build())
    for i in range(22):                                                                         # olive trees
        tx, ty = rnd.uniform(-45, 45), rnd.uniform(-40, 30)
        if abs(tx - 2) < 9 and abs(ty) < 8:
            continue
        gz = hcoast(COAST[0] + tx, COAST[1] + ty)
        tag("coast", K.prim("cylinder", f"otr{i}", (COAST[0] + tx, COAST[1] + ty, gz + 1.0), M["bark"], scale=(0.16, 0.16, 1.0), vertices=6, radius=1.0, depth=2.0))
        tag("coast", K.prim("ico_sphere", f"ocr{i}", (COAST[0] + tx, COAST[1] + ty, gz + 2.4), M["olive"], scale=(1.5, 1.4, 1.0), subdivisions=2, smooth=False))
    # sun, moon, corona (animated)
    D["sun"] = K.prim("uv_sphere", "sun", (0, 0, -99), M["sunmat"], scale=(1, 1, 1), segments=24, ring_count=14)
    D["moon"] = K.prim("uv_sphere", "moon", (0, 0, -99), M["moonmat"], scale=(1, 1, 1), segments=32, ring_count=18)
    D["cor"] = K.prim("plane", "cor", (0, 0, -99), M["corona"], scale=(1, 1, 1), smooth=False)
    tag("coast", [D["sun"], D["moon"], D["cor"]])
    sl = bpy.data.lights.new("sunl", "SUN")
    sl.energy = 4.0
    sl.angle = 0.02
    D["sunl"] = bpy.data.objects.new("sunl", sl)
    bpy.context.collection.objects.link(D["sunl"])
    # sea sun (above the water, bluish, from the front-top)
    ss = bpy.data.lights.new("seasun", "SUN")
    ss.energy = 5.0
    ss.color = (0.6, 0.9, 1.0)
    ss.angle = 0.2
    D["seasun"] = bpy.data.objects.new("seasun", ss)
    D["seasun"].rotation_euler = (math.radians(32), math.radians(-12), math.radians(20))
    bpy.context.collection.objects.link(D["seasun"])
    D["table_glow"] = K.light("tglow", "POINT", (COAST[0] + 2.0, COAST[1] - 0.7, cz + 1.7), 0.0, (1.0, 0.75, 0.35), 0.2)
    tag("coast", D["table_glow"])

    # ================================================================ world + fog
    w = bpy.context.scene.world or bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    wn_ = NB(w)
    bgn = w.node_tree.nodes["Background"]
    tcw = wn_.node("ShaderNodeTexCoord")
    sw = wn_.sep(tcw.outputs["Generated"])
    zv = wn_.math("MULTIPLY", wn_.math("SUBTRACT", sw[2], 0.5), 2.0, clamp=True)
    rn = wn_.node("ShaderNodeValToRGB")
    rn.inputs[0].default_value = 0.0
    wn_.L.new(zv, rn.inputs[0])
    wn_.L.new(rn.outputs[0], bgn.inputs["Color"])
    D["bg"], D["bg_ramp"] = bgn, rn
    apply_fog(D)
    return D


def apply_fog(D, k=0.02):
    import bpy
    from bkit import hexc
    for m in list(bpy.data.materials):
        if m.name.startswith(EXCL) or not m.use_nodes:
            continue
        nt = m.node_tree
        outs = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"]
        if not outs or not outs[0].inputs["Surface"].links:
            continue
        out = outs[0]
        src = out.inputs["Surface"].links[0].from_socket
        lp = nt.nodes.new("ShaderNodeLightPath")
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = -k
        D["fog_nodes"].append(mul)
        nt.links.new(lp.outputs["Ray Length"], mul.inputs[0])
        ex = nt.nodes.new("ShaderNodeMath"); ex.operation = "EXPONENT"
        nt.links.new(mul.outputs[0], ex.inputs[0])
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        nt.links.new(ex.outputs[0], inv.inputs[1])
        cam = nt.nodes.new("ShaderNodeMath"); cam.operation = "MULTIPLY"
        nt.links.new(inv.outputs[0], cam.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], cam.inputs[1])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*hexc(FOGC["sea"]), 1)
        em.inputs["Strength"].default_value = 0.9
        D["fog_em"].append(em)
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(cam.outputs[0], mx.inputs[0])
        nt.links.new(src, mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])


def lights(scene, D):
    pass


def _set(key, obj, attr, val, tol=1e-5):
    cache = _set.__dict__.setdefault("c", {})
    old = cache.get(key)
    new = tuple(val) if hasattr(val, "__len__") and not isinstance(val, str) else val
    if old is not None and ((old == new) if isinstance(new, (bool, str)) else
                            (all(abs(a - b) <= tol for a, b in zip(old, new)) if isinstance(new, tuple) else abs(old - new) <= tol)):
        return
    cache[key] = new
    setattr(obj, attr, val)


WORLD = {   # sky ramp stops (position, colour) per mode; the ramp reads (z - 0.5) * 2: 0 at/below the horizon, 1 straight up
    "sea": [(0.0, "#2a8aa8"), (0.5, "#1b6f8c"), (1.0, "#0e4966")],
    "lab": [(0.0, "#1a1109"), (0.5, "#1a1109"), (1.0, "#1a1109")],
    "coast": [(0.0, "#ffb06a"), (0.45, "#c98a8a"), (1.0, "#2b3f78")],
}


def update(D, st):
    from mathutils import Vector
    from bkit import hexc
    mode = st["mode"]
    t = st["t"]
    for m_, objs in D["sets"].items():
        for o in objs:
            _set("vis" + o.name, o, "hide_render", m_ != mode)
    for nd in D["fog_nodes"]:
        _set("fog" + str(id(nd)), nd.inputs[1], "default_value", -st["fog"], 1e-6)
    fc = hexc(FOGC[mode])
    for e in D["fog_em"]:
        _set("fc" + str(id(e)), e.inputs["Color"], "default_value", (*fc, 1), 1e-4)
        _set("fs" + str(id(e)), e.inputs["Strength"], "default_value", st["fog_strength"], 1e-3)
    ramp = D["bg_ramp"].color_ramp
    for el, (p, col) in zip(ramp.elements, WORLD[mode]):
        _set(f"wp{id(el)}", el, "position", p, 1e-4)
        c3 = tuple(min(1.0, c * st["sky_k"]) for c in hexc(col))
        _set(f"wc{id(el)}", el, "color", (*c3, 1), 1e-3)
    _set("bgs", D["bg"].inputs["Strength"], "default_value", st["bg_strength"], 1e-3)
    # lights per mode
    _set("seasun", D["seasun"].data, "energy", 6.0 if mode == "sea" else 0.0, 1e-3)
    _set("sunl", D["sunl"].data, "energy", st["sun_light"] if mode == "coast" else 0.0, 1e-3)
    _set("sunlc", D["sunl"].data, "color", st["sun_col"], 1e-3)
    sd = Vector(SUN_DIR_COAST)
    e = (-sd).to_track_quat("-Z", "Y").to_euler()
    _set("sunlr", D["sunl"], "rotation_euler", (e.x, e.y, e.z), 1e-4)
    for k_ in ("lab_key", "lab_fill", "lab_back", "lab_glow"):
        base = {"lab_key": 900, "lab_fill": 380, "lab_back": 520, "lab_glow": 60}[k_]
        _set("L" + k_, D[k_].data, "energy", (base * st["lab_k"]) if mode == "lab" else 0.0, 1e-2)
    _set("tg", D["table_glow"].data, "energy", st["table_glow"] if mode == "coast" else 0.0, 1e-2)
    # gears spin
    for go, gt, dirn, i in D["gears"]:
        _set("gr" + go.name, go, "rotation_euler", (0.0, dirn * st["gear_a"] * 30.0 / gt, 0.0), 1e-4)
    # lump
    p_ = st["lump"]                                   # 0 on the seabed ... 1 carried at Rex's chest
    h0, h1 = hsea(3.0, -1.2) + 0.12, hsea(3.8, -0.9) + 0.45
    lp = (3.0 + 0.55 * p_, -1.2 - 0.15 * p_, h0 + (h1 - h0) * p_ + 0.35 * math.sin(math.pi * min(1.0, p_)))
    _set("lumpz", D["lump"], "location", lp, 1e-4)
    _set("lumpgz", D["lumpgear"], "location", (lp[0] - 0.05, lp[1] - 0.40, lp[2] + 0.30 - 0.18 * p_), 1e-4)
    _set("lumpgr", D["lumpgear"], "rotation_euler", (math.radians(20 - 20 * p_), 0, math.radians(8) * (1 - p_)), 1e-4)
    # bubbles and plankton
    for o, bx, by, sp, ph in D["bubbles"]:
        z = (t * sp + ph) % 9.0
        _set("b" + o.name, o, "location", (bx + 0.25 * math.sin(t * 1.3 + ph), by + 0.2 * math.cos(t * 1.1 + ph), hsea(bx, by) + z), 1e-3)
    for o, bx, by, bz, ph in D["dust"]:
        _set("d" + o.name, o, "location", (bx + 0.6 * math.sin(t * 0.3 + ph) + t * 0.05 % 2, by + 0.4 * math.cos(t * 0.25 + ph), bz + 0.2 * math.sin(t * 0.5 + ph)), 1e-3)
    _set("caus", D["caus_w"], "default_value", t * 0.35, 1e-3)
    for fb, ft, ph, rad, cx_, cy_, cz_, sp_ in D["fish"]:
        a = t * sp_ + ph
        px, py, pz = cx_ + rad * math.cos(a), cy_ + rad * 0.7 * math.sin(a), cz_ + 0.3 * math.sin(a * 2.3 + ph)
        yaw = a + (math.pi / 2 if sp_ > 0 else -math.pi / 2)
        _set("fbl" + fb.name, fb, "location", (px, py, pz), 1e-3)
        _set("fbr" + fb.name, fb, "rotation_euler", (0, 0, yaw), 1e-3)
        sw = 0.35 * math.sin(t * 9 + ph)
        tx_, ty_ = px - math.cos(yaw) * 0.38, py - math.sin(yaw) * 0.38
        _set("ftl" + ft.name, ft, "location", (tx_, ty_, pz), 1e-3)
        _set("ftr" + ft.name, ft, "rotation_euler", (0, math.pi / 2, yaw + sw), 1e-3)
    # eclipse: sun, moon, corona
    ec = st["eclipse"]
    sp = Vector((COAST[0] + SUN_DIR_COAST[0] * SUN_R, COAST[1] + SUN_DIR_COAST[1] * SUN_R, SUN_DIR_COAST[2] * SUN_R))
    sr = 110.0
    _set("sunp", D["sun"], "location", tuple(sp), 1e-2)
    _set("suns", D["sun"], "scale", (sr, sr, sr), 1e-2)
    _set("sune", D["sun_e"].inputs["Strength"], "default_value", 60.0 * (1.0 - 0.9 * ec), 1e-2)
    cp = Vector(st["cam"])
    los = (sp - cp)
    dist = los.length
    uvec = los.normalized()
    # the moon sits on the line of sight (so it can cover the sun exactly), offset sideways/up while the eclipse builds
    side = Vector((0.0, 1.0, 0.0))
    up = side.cross(uvec).normalized()
    side = uvec.cross(up).normalized()
    sep = (1.0 - ec) * sr * 2.6
    mp = cp + uvec * (dist * 0.97) + side * sep * 0.9 + up * sep * 0.4
    _set("moonp", D["moon"], "location", tuple(mp), 1e-2)
    ms = sr * 0.97 * 1.03
    _set("moons", D["moon"], "scale", (ms, ms, ms), 1e-2)
    cpos = cp + uvec * (dist * 0.995)
    _set("corp", D["cor"], "location", tuple(cpos), 1e-2)
    ce = (cp - cpos).to_track_quat("Z", "Y").to_euler()
    _set("corr", D["cor"], "rotation_euler", (ce.x, ce.y, ce.z), 1e-3)
    _set("cors", D["cor"], "scale", (sr * 5.2, sr * 5.2, 1.0), 1e-2)
    _set("core", D["corona_e"].inputs["Strength"], "default_value", 0.5 + 4.0 * ec * ec, 1e-2)
