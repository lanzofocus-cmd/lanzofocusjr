"""The 3D world for TaleBros #15 "The Explosion That Flattened a Forest" (Tunguska, Siberia, 1908): a taiga of ~8000 trees,
the epicentre at the origin, a blast zone of radius 330 m whose trees can be standing or lying radially (toggled per ring so a
shock wave can sweep through), a dawn sky, a meteor streak and an airburst. Metres, z up, terrain height = hgt(x, y).
Fog without volumes: every material mixes toward the fog colour by camera-ray length (density animated per shot)."""
import math, random

BLAST_R = 330.0
NRING = 11
CAMP = (-330.0, -40.0)
FOG = "#d6b497"
BURST = (0.0, 0.0, 190.0)
BURST3 = (130.0, 0.0, 150.0)          # the third (explanation) airburst, offset so it frames well from the ground
P0 = (900.0, 250.0, 650.0)   # meteor entry point; it flies on to BURST


def hgt(x, y):
    return 2.2 * math.sin(x * 0.012 + 1.0) * math.cos(y * 0.009) + 1.2 * math.sin(x * 0.031 + y * 0.027)


def _basis(ax):
    ln = math.sqrt(sum(a * a for a in ax)) or 1e-6
    ax = [a / ln for a in ax]
    ref = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
    u = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
    ul = math.sqrt(sum(a * a for a in u)) or 1e-6
    u = [a / ul for a in u]
    v = [ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0]]
    return ax, u, v


def rod(g, p0, p1, r, n=4):
    ax, u, v = _basis([p1[i] - p0[i] for i in range(3)])
    b = len(g[1])
    for p in (p0, p1):
        for k in range(n):
            a = 2 * math.pi * k / n
            g[1].append(tuple(p[i] + r * (math.cos(a) * u[i] + math.sin(a) * v[i]) for i in range(3)))
    for k in range(n):
        k2 = (k + 1) % n
        g[2].append((b + k, b + k2, b + n + k2, b + n + k))


def cone(g, base, apex, r, n=5):
    ax, u, v = _basis([apex[i] - base[i] for i in range(3)])
    b = len(g[1])
    for k in range(n):
        a = 2 * math.pi * k / n
        g[1].append(tuple(base[i] + r * (math.cos(a) * u[i] + math.sin(a) * v[i]) for i in range(3)))
    g[1].append(tuple(apex))
    for k in range(n):
        g[2].append((b + k, b + (k + 1) % n, b + n))


def build(seed=15):
    import bpy
    from bkit import NB, Kit, MB, hexc
    rnd = random.Random(seed)
    K = Kit(bpy.context.collection)
    D = {"rings": [], "fog_nodes": [], "bg": None}
    M = {}

    M["ground"] = K.noisy("ground", hexc("#47502d"), hexc("#756c3e"), 9.0, 0.95, 0.5, 0.3, 0.7)
    M["bark"] = K.noisy("bark", hexc("#2a1c12"), hexc("#4a3524"), 12.0, 0.9, 0.4)
    M["needle"] = K.noisy("needle", hexc("#16301c"), hexc("#27472a"), 6.0, 0.9, 0.3)
    M["needle_f"] = K.noisy("needle_f", hexc("#3e3a28"), hexc("#5e5434"), 6.0, 0.9, 0.3)
    M["bark_f"] = K.noisy("bark_f", hexc("#a08060"), hexc("#d0b088"), 12.0, 0.9, 0.4)
    M["canvas"] = K.noisy("canvas", hexc("#b9ae8a"), hexc("#d1c8a6"), 14.0, 0.95, 0.3)
    M["wood"] = K.noisy("wood", hexc("#6a4a2e"), hexc("#8d6a43"), 5.0, 0.55, 0.2, stretch=(1, 8, 1))
    M["iron"] = K.mat("iron", hexc("#17181a"), 0.5, 0.9)[0]
    M["red"] = K.mat("red", hexc("#a31d1a"), 0.7)[0]
    M["fire"], _e = K.emis("fire", (1.0, 0.45, 0.12), 6.0)
    M["fball"], D["fball_e"] = K.emis("fball", (1.0, 0.9, 0.7), 30.0)
    _nb = NB(M["fball"])
    _tc = _nb.node("ShaderNodeTexCoord")
    _nz = _nb.noise(_tc.outputs["Object"], 2.2, 5)
    _nb.L.new(_nb.ramp(_nz[0], [(0.35, (1.0, 0.32, 0.04)), (0.65, (1.0, 0.85, 0.45))]), D["fball_e"].inputs["Color"])
    M["ftrail"], D["ftrail_e"] = K.emis("ftrail", (1.0, 0.55, 0.2), 6.0)
    M["smoke"] = K.noisy("smoke", hexc("#3a3026"), hexc("#7a6a58"), 3.0, 1.0, 0.0)

    # ---------------------------------------------------------------- terrain
    n, ext = 121, 700.0
    verts, faces = [], []
    for j in range(n):
        for i in range(n):
            x, y = -ext + 2 * ext * i / (n - 1), -ext + 2 * ext * j / (n - 1)
            verts.append((x, y, hgt(x, y)))
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    K.obj("terrain", verts, faces, [M["ground"]], smooth=True)
    far = K.prim("plane", "far", (0, 0, -3.0), M["ground"], scale=(8000, 8000, 1), smooth=False)

    # ---------------------------------------------------------------- sky
    w = bpy.context.scene.world or bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    wn_ = NB(w)
    bgn = w.node_tree.nodes["Background"]
    tcw = wn_.node("ShaderNodeTexCoord")
    sw = wn_.sep(tcw.outputs["Generated"])
    zr = wn_.ramp(wn_.math("MULTIPLY", wn_.math("SUBTRACT", sw[2], 0.5), 2.2, clamp=True),
                  [(0.0, hexc(FOG)), (0.35, hexc("#9fa9b8")), (1.0, hexc("#3b5578"))])
    wn_.L.new(zr, bgn.inputs["Color"])
    bgn.inputs["Strength"].default_value = 0.9
    D["bg"] = bgn

    # ---------------------------------------------------------------- trees
    def tree_standing(gb, gl, x, y, h, r):
        z = hgt(x, y)
        rod(gb, (x, y, z), (x, y, z + h * 0.8), 0.4, 4)
        cone(gl, (x, y, z + h * 0.22), (x, y, z + h * 0.62), r, 5)
        cone(gl, (x, y, z + h * 0.45), (x, y, z + h * 0.84), r * 0.76, 5)
        cone(gl, (x, y, z + h * 0.66), (x, y, z + h), r * 0.52, 5)

    def tree_fallen(gb, gl, x, y, h, r, d):
        # lying radially away from the epicentre, canopy toward the tip; rotated a little for a natural scatter
        a = math.atan2(y, x) + rnd.uniform(-0.12, 0.12)
        dx, dy = math.cos(a), math.sin(a)
        z = hgt(x, y) + 0.35
        tip = (x + dx * h * 0.85, y + dy * h * 0.85, hgt(x + dx * h * 0.85, y + dy * h * 0.85) + 0.5)
        rod(gb, (x, y, z), tip, 0.5, 4)
        cone(gl, (x + dx * h * 0.25, y + dy * h * 0.25, z + 0.5), (tip[0] + dx * h * 0.12, tip[1] + dy * h * 0.12, tip[2] + 0.2), r * 0.28, 5)

    ring_w = BLAST_R / NRING
    stand = [[MB(K, f"st{k}"), None] for k in range(NRING)]
    fallen = [MB(K, f"fl{k}") for k in range(NRING)]
    outer = MB(K, "outer")
    counts = [0] * NRING

    def place(x, y, d):
        if -50.0 < x < -20.0 and -10.0 < y < 7.0:          # keep the ground-camera corridor clear
            return
        h = rnd.uniform(18, 26)
        r = rnd.uniform(2.2, 3.2)
        if d < BLAST_R:
            k = min(NRING - 1, int(d / ring_w))
            tree_standing(stand[k][0]._grp(M["bark"]), stand[k][0]._grp(M["needle"]), x, y, h, r)
            tree_fallen(fallen[k]._grp(M["bark_f"]), fallen[k]._grp(M["needle_f"]), x, y, h, r, d)
        else:
            tree_standing(outer._grp(M["bark"]), outer._grp(M["needle"]), x, y, h, r)

    # blast zone: dense; outer: sparser, with a clearing round the camp
    for i in range(3600):
        a, d = rnd.uniform(0, 2 * math.pi), BLAST_R * math.sqrt(rnd.uniform(0.0, 1.0))
        x, y = d * math.cos(a), d * math.sin(a)
        if math.hypot(x - CAMP[0], y - CAMP[1]) < 14:
            continue
        place(x, y, d)
    for i in range(320):                                    # dense fallen timber around the epicentre field (ground shots)
        a, d = rnd.uniform(0, 2 * math.pi), 75.0 * math.sqrt(rnd.uniform(0.02, 1.0))
        x, y = d * math.cos(a), d * math.sin(a)
        place(x, y, d)
    for i in range(5200):
        a, d = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.uniform(BLAST_R ** 2, 640 ** 2))
        x, y = d * math.cos(a), d * math.sin(a)
        if math.hypot(x - CAMP[0], y - CAMP[1]) < 14:
            continue
        place(x, y, d)
    for k in range(NRING):
        D["rings"].append((stand[k][0].build(), fallen[k].build()))
    outer.build()

    # ---------------------------------------------------------------- camp: tent, fire, boxes
    cx, cy = CAMP
    cz = hgt(cx, cy)
    tg = MB(K, "camp")
    tx, ty = cx - 7.0, cy + 6.0
    tz = hgt(tx, ty)
    g = tg._grp(M["canvas"])
    b = len(g[1])
    g[1] += [(tx - 1.6, ty - 1.8, tz), (tx + 1.6, ty - 1.8, tz), (tx, ty - 1.8, tz + 1.8), (tx - 1.6, ty + 1.8, tz), (tx + 1.6, ty + 1.8, tz), (tx, ty + 1.8, tz + 1.8)]
    g[2] += [(b, b + 2, b + 5, b + 3), (b + 1, b + 4, b + 5, b + 2), (b, b + 1, b + 2), (b + 3, b + 5, b + 4)]
    for dx_, dy_ in ((-1.2, -2.5), (1.3, 2.4)):
        bx, by = cx + dx_ + 3, cy + dy_
        tg.box(bx, bx + 0.9, by, by + 0.6, hgt(bx, by), hgt(bx, by) + 0.5, M["wood"])
    tg.build()
    K.prim("uv_sphere", "ember", (cx + 4.0, cy - 3.0, cz + 0.12), M["fire"], scale=(0.35, 0.35, 0.18), segments=10, ring_count=6)
    D["fire_l"] = K.light("firel", "POINT", (cx + 4.0, cy - 3.0, cz + 0.8), 60, (1.0, 0.55, 0.2), 0.3)
    for k in range(5):
        a = 2 * math.pi * k / 5
        rr = MB(K, f"log{k}")
        rod(rr._grp(M["wood"]), (cx + 4.0 + 0.7 * math.cos(a), cy - 3.0 + 0.7 * math.sin(a), cz + 0.1), (cx + 4.0, cy - 3.0, cz + 0.3), 0.06)
        rr.build()

    # ---------------------------------------------------------------- the clearing: instruments (scientists' scene)
    tp = MB(K, "tripod")
    g = tp._grp(M["wood"])
    for ang in (0, 2.1, 4.2):
        rod(g, (3.6, 1.0, hgt(3.6, 1.0) + 1.5), (3.6 + 0.8 * math.cos(ang), 1.0 + 0.8 * math.sin(ang), hgt(3.6, 1.0)), 0.04)
    tp.box(3.45, 3.75, 0.85, 1.15, hgt(3.6, 1.0) + 1.5, hgt(3.6, 1.0) + 1.8, M["iron"])
    for k, (bx, by) in enumerate(((-2.0, 3.2), (-1.0, 3.6), (5.5, -3.0))):
        tp.box(bx, bx + 0.9, by, by + 0.6, hgt(bx, by), hgt(bx, by) + 0.5, M["wood"])
    for k in range(6):                                                  # survey stakes with red tops
        sx, sy = -6 + 2.4 * k, -6 + 2.0 * math.sin(k * 1.3)
        tp.box(sx, sx + 0.07, sy, sy + 0.07, hgt(sx, sy), hgt(sx, sy) + 1.2, M["wood"])
        tp.box(sx, sx + 0.07, sy, sy + 0.07, hgt(sx, sy) + 1.2, hgt(sx, sy) + 1.35, M["red"])
    tp.build()

    # ---------------------------------------------------------------- meteor + airburst (animated by update)
    D["met"] = K.prim("uv_sphere", "met", (0, 0, -999), M["fball"], scale=(14, 14, 14), segments=12, ring_count=8)
    D["trail"] = K.prim("cone", "trail", (0, 0, -999), M["ftrail"], radius1=11.0, radius2=0.0, depth=500.0, vertices=12)
    D["ball"] = K.prim("uv_sphere", "ball", (0, 0, -999), M["fball"], scale=(1, 1, 1), segments=24, ring_count=14)
    D["frag"] = [K.prim("uv_sphere", f"frag{i}", (0, 0, -999), M["fball"], scale=(1, 1, 1), segments=10, ring_count=6) for i in range(7)]
    D["smoke_b"] = [K.prim("uv_sphere", f"smokeb{i}", (0, 0, -999), M["smoke"], scale=(1, 1, 1), segments=20, ring_count=12) for i in range(6)]
    # dust wall of the shock front
    wm = bpy.data.materials.new("wave")
    wm.use_nodes = True
    nt_ = wm.node_tree
    for n_ in list(nt_.nodes):
        if n_.type != "OUTPUT_MATERIAL":
            nt_.nodes.remove(n_)
    e_ = nt_.nodes.new("ShaderNodeEmission")
    e_.inputs["Color"].default_value = (0.85, 0.7, 0.52, 1)
    e_.inputs["Strength"].default_value = 1.6
    tr_ = nt_.nodes.new("ShaderNodeBsdfTransparent")
    mx_ = nt_.nodes.new("ShaderNodeMixShader")
    mx_.inputs[0].default_value = 0.5
    nt_.links.new(tr_.outputs[0], mx_.inputs[1])
    nt_.links.new(e_.outputs[0], mx_.inputs[2])
    nt_.links.new(mx_.outputs[0], nt_.nodes["Material Output"].inputs["Surface"])
    D["wave"] = K.prim("cylinder", "wave", (0, 0, -999), wm, scale=(1, 1, 1), smooth=False, vertices=96, depth=2.0, end_fill_type="NOTHING")

    # sun: low, warm, from the east-south-east behind the epicentre
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 9.0
    sun.color = (1.0, 0.7, 0.45)
    sun.angle = 0.1
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(78), math.radians(-8), math.radians(-70))
    bpy.context.collection.objects.link(so)
    D["flash_l"] = K.light("flashl", "POINT", (0, 0, 190), 0.0, (1.0, 0.9, 0.7), 20.0)

    apply_fog(D, 0.005)
    return D


def apply_fog(D, k):
    import bpy
    from bkit import hexc
    for m in list(bpy.data.materials):
        if m.name.startswith(("card_", "fball", "ftrail", "fire", "wave")) or not m.use_nodes:
            continue
        nt = m.node_tree
        outs = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"]
        if not outs or not outs[0].inputs["Surface"].links:
            continue
        out = outs[0]
        src = out.inputs["Surface"].links[0].from_socket
        lp = nt.nodes.new("ShaderNodeLightPath")
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = -k
        D["fog_nodes"].append(mul)
        nt.links.new(lp.outputs["Ray Length"], mul.inputs[0])
        ex = nt.nodes.new("ShaderNodeMath")
        ex.operation = "EXPONENT"
        nt.links.new(mul.outputs[0], ex.inputs[0])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(ex.outputs[0], inv.inputs[1])
        cam = nt.nodes.new("ShaderNodeMath")
        cam.operation = "MULTIPLY"
        nt.links.new(inv.outputs[0], cam.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], cam.inputs[1])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*hexc(FOG), 1)
        em.inputs["Strength"].default_value = 0.9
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
    new = tuple(val) if hasattr(val, "__len__") else val
    if old is not None and ((old == new) if isinstance(new, (bool, str)) else
                            (all(abs(a - b) <= tol for a, b in zip(old, new)) if isinstance(new, tuple) else abs(old - new) <= tol)):
        return
    cache[key] = new
    setattr(obj, attr, val)


def update(D, st):
    from mathutils import Vector
    t = st["t"]
    rf = st["fall_r"]
    for k, (sts, fls) in enumerate(D["rings"]):
        down = rf >= (k + 1) * (BLAST_R / NRING) - 1e-6
        mid = rf > k * (BLAST_R / NRING) and not down                          # the wave front inside this ring: show fallen
        down = down or mid
        for o in sts:
            _set(f"s{k}{o.name}", o, "hide_render", bool(down))
        for o in fls:
            _set(f"f{k}{o.name}", o, "hide_render", not down)
    for nd in D["fog_nodes"]:
        _set("fog" + nd.name + str(id(nd)), nd.inputs[1], "default_value", -st["fog"], 1e-6)
    _set("bg", D["bg"].inputs["Strength"], "default_value", 0.9 + st["flash"] * 6.0, 1e-3)
    # meteor streaks
    p, dirv, vis = st["met"]
    for o in (D["met"], D["trail"]):
        _set("v" + o.name, o, "hide_render", not vis)
    if vis:
        _set("mp", D["met"], "location", p, 1e-3)
        L_ = 500.0
        d = Vector(dirv).normalized()
        _set("tp", D["trail"], "location", (p[0] - d.x * L_ / 2, p[1] - d.y * L_ / 2, p[2] - d.z * L_ / 2), 1e-3)
        e = (-d).to_track_quat("Z", "Y").to_euler()
        _set("tr", D["trail"], "rotation_euler", (e.x, e.y, e.z), 1e-4)
    # airburst
    fb, ft, fs = st["ball"], st["frag"], st["smoke"]
    _set("vb", D["ball"], "hide_render", fb[0] <= 0)
    if fb[0] > 0:
        _set("bp", D["ball"], "location", st["burst"], 1e-3)
        _set("bs", D["ball"], "scale", (fb[0], fb[0], fb[0]), 1e-3)
        _set("be", D["fball_e"].inputs["Strength"], "default_value", fb[1], 1e-2)
    for i, o in enumerate(D["frag"]):
        vis = ft[i] is not None
        _set(f"vf{i}", o, "hide_render", not vis)
        if vis:
            _set(f"fp{i}", o, "location", ft[i][0], 1e-3)
            _set(f"fs{i}", o, "scale", (ft[i][1],) * 3, 1e-3)
    sr = fs[0]
    BL = [(0, 0, 0, 1.0), (0.5, 0.2, 0.45, 0.8), (-0.45, 0.3, 0.35, 0.75), (0.2, -0.5, 0.5, 0.7), (-0.2, -0.3, -0.15, 0.7), (0.0, 0.4, 0.75, 0.6)]
    for i, o in enumerate(D["smoke_b"]):
        _set(f"vs{i}", o, "hide_render", sr <= 0)
        if sr > 0:
            bx, by, bz, bk = BL[i]
            _set(f"sp{i}", o, "location", (BURST[0] + bx * sr * 0.7, BURST[1] + by * sr * 0.7, BURST[2] + 15 + bz * sr * 0.8), 1e-3)
            _set(f"ss{i}", o, "scale", (sr * 0.55 * bk,) * 3, 1e-3)
    wr = st["fall_r"]
    wv = 5.0 < wr < BLAST_R - 1.0
    _set("vwave", D["wave"], "hide_render", not wv)
    if wv:
        _set("wsc", D["wave"], "scale", (wr, wr, 20.0), 1e-3)
        _set("wlo", D["wave"], "location", (0, 0, 18.0), 1e-3)
    _set("fl", D["flash_l"].data, "energy", st["flash"] * 2.5e7, 1e3)
    _set("flp", D["flash_l"], "location", st["burst"], 1e-3)
