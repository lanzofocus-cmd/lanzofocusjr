"""TaleBros #6: the 3D landscape for "The bridge that wasn't there".

Layout (metres, +Y = "forward" from the start, z up):
  * start plateau around y=0; the NEAR ROAD runs up a broad hill to a crest at y=16..18.5 (z=2.4) and just ends.
  * behind the crest the land drops into a deep VALLEY (z=-45, y=36..125) with a river.
  * across the valley a narrow mountain RIDGE carries the FAR ROAD (y=140..320) up to a summit at z=75 under clouds.
  * seen from the illusion eye E (the end of the first camera move) the crest hides the valley, and the far road
    starts exactly where the near road disappears, so the two read as one road climbing into the sky.
Pure-python height helpers (h, road_z) are shared with story.py; build() needs bpy.
"""
import math, random

import numpy as np

E = (0.0, -7.5, 3.4)                 # the illusion eye (end of shot C1, start of the reveal C8)
CREST_Y0, CREST_Y1, CREST_Z = 16.0, 18.5, 2.4
VALLEY_Z = -45.0
FAR_Y0, FAR_Y1, FAR_Z1 = 140.0, 320.0, 75.0
# the far road starts just under E's line of sight over the crest edge
FAR_Z0 = E[2] + (CREST_Z + 0.02 - E[2]) * (FAR_Y0 - E[1]) / (CREST_Y1 - E[1]) - 0.25
NEAR_W, FAR_W = 3.6, 18.0            # road widths (the far one is wider so it matches on screen)
ALT_ROAD = [(1.5, 6.0), (8, 7.5), (16, 6.0), (26, 1.0), (38, -3.0), (52, -2.0), (68, 4.0), (85, 12.0), (105, 18.0),
            (130, 21.0)]            # the "other road" (real): leaves the near road and winds off to +X


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def noise(x, y, scale=1.0, seed=0):
    rng = np.random.default_rng(seed)
    out = 0.0
    amp = 1.0
    for k in range(5):
        fx, fy = rng.uniform(0.7, 1.3, 2) * (2 ** k) / scale
        px, py, rot = rng.uniform(0, 6.28, 3)
        xr, yr = x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)
        out = out + amp * np.sin(xr * fx + px) * np.sin(yr * fy + py)
        amp *= 0.5
    return out


def road_z(y):
    """Height of the near road along its centre line."""
    y = np.asarray(y, float)
    return CREST_Z * smooth(3.0, CREST_Y0, y)


def far_road_z(y):
    return FAR_Z0 + (FAR_Z1 - FAR_Z0) * (np.asarray(y, float) - FAR_Y0) / (FAR_Y1 - FAR_Y0)


def alt_road_dist(x, y):
    """Distance (m) from the other road's centre line (polyline in xy)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    d = np.full(np.broadcast(x, y).shape, 1e9)
    for (ax, ay), (bx, by) in zip(ALT_ROAD, ALT_ROAD[1:]):
        vx, vy = bx - ax, by - ay
        u = np.clip(((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - u * vx, y - ay - u * vy))
    return d


def h(x, y):
    """Terrain height (vectorised)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    ax = np.abs(x)
    # near hill: rises along +Y to the crest, broad in x, then a steep drop into the valley
    side = np.exp(-np.maximum(0, ax - 10) ** 2 / 900.0)
    hill = road_z(y) * (0.55 + 0.45 * side) + 0.9 * (1 - side) * smooth(-10, 14, y)
    drop = (VALLEY_Z - CREST_Z) * smooth(CREST_Y1, 36.0, y + 0.08 * ax * 0)
    near = hill + drop
    da = alt_road_dist(x, y)
    near = near + 0.35 * noise(x, y, 9, 1) * smooth(3.5, 8, ax) * (1 - smooth(CREST_Y1 - 1, 30, y)) * smooth(2.5, 6, da)
    near = near + (6 * (1 - side) * smooth(-40, 40, y) * (1 - smooth(18, 40, y)))            # rolling side hills
    valley = VALLEY_Z + 1.2 * noise(x, y, 25, 2) + 0.012 * (ax ** 1.5) * smooth(36, 60, y)
    z = np.where(y < 36, near, np.maximum(near, valley))
    # far ridge with the road along its spine
    zr = np.where(y < FAR_Y0, FAR_Z0 - (FAR_Y0 - y) * 3.2,
                  np.where(y <= FAR_Y1, far_road_z(np.clip(y, FAR_Y0, FAR_Y1)), FAR_Z1 - (y - FAR_Y1) * 1.1))
    ridge = zr - 0.35 - 2.2 * np.maximum(0, ax - FAR_W / 2 - 1.5) + 2.0 * noise(x, y, 14, 3) * smooth(12, 24, ax)
    z = np.maximum(z, np.where(y > 100, ridge, -1e9))
    # side mountains framing the valley + a far range on the horizon
    for cx, cy, r, hh in ((-150, 120, 90, 38), (170, 90, 100, 44), (-260, 330, 130, 52), (240, 380, 140, 46),
                          (-90, 520, 120, 40), (120, 600, 150, 36)):
        z = np.maximum(z, VALLEY_Z + hh + 45 * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (r * r)) - 45
                       + 4 * noise(x, y, 40, 4))
    rng_far = VALLEY_Z + 70 + 28 * noise(x, y, 120, 5) + 18 * np.sin(x / 90.0)
    z = np.maximum(z, np.where(y > 700, rng_far * smooth(700, 900, y) + VALLEY_Z * (1 - smooth(700, 900, y)), -1e9))
    # carve the near road and the other road flat
    road = (ax < NEAR_W / 2 + 0.6) & (y < CREST_Y1) & (y > -40)
    z = np.where(road, road_z(y) - 0.02, z)
    return z


# ====================================================================== Blender
def build(seed=6):
    import bpy
    import bmesh
    from mathutils import Vector

    rnd = random.Random(seed)

    # ---------------------------------------------------------- materials
    def haze_wrap(m, shader_out, k=1.0):
        """Mix any shader toward the sky horizon colour with camera distance (aerial perspective)."""
        nt = m.node_tree
        cd = nt.nodes.new("ShaderNodeCameraData")
        mth = nt.nodes.new("ShaderNodeMath")
        mth.operation = "MULTIPLY"
        mth.inputs[1].default_value = -1.0 / 760.0 * k
        ex = nt.nodes.new("ShaderNodeMath")
        ex.operation = "EXPONENT"
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 0.85
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*HORIZON, 1)
        em.inputs["Strength"].default_value = SKY_STRENGTH
        mix = nt.nodes.new("ShaderNodeMixShader")
        L = nt.links.new
        L(cd.outputs["View Distance"], mth.inputs[0])
        L(mth.outputs[0], ex.inputs[0])
        L(ex.outputs[0], inv.inputs[1])
        clamp = nt.nodes.new("ShaderNodeClamp")
        L(inv.outputs[0], clamp.inputs["Value"])
        L(clamp.outputs[0], mix.inputs[0])
        L(shader_out, mix.inputs[1])
        L(em.outputs[0], mix.inputs[2])
        L(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])

    def mat(name, col, rough=0.9, col2=None, nscale=2.0, steep_col=None, haze=1.0, spec=0.3):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rough
        try:
            b.inputs["Specular IOR Level"].default_value = spec
        except KeyError:
            pass
        if col2 is None and steep_col is None:
            b.inputs["Base Color"].default_value = (*col, 1)
        else:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = nscale
            nz.inputs["Detail"].default_value = 6
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
            ramp.color_ramp.elements[0].color = (*col, 1)
            ramp.color_ramp.elements[1].color = (*(col2 or col), 1)
            nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
            out = ramp.outputs["Color"]
            if steep_col is not None:
                geo = nt.nodes.new("ShaderNodeNewGeometry")
                sep = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(geo.outputs["Normal"], sep.inputs[0])
                r2 = nt.nodes.new("ShaderNodeMapRange")
                r2.inputs["From Min"].default_value = 0.72
                r2.inputs["From Max"].default_value = 0.62
                nt.links.new(sep.outputs["Z"], r2.inputs["Value"])
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type = "RGBA"
                nt.links.new(r2.outputs[0], mx.inputs["Factor"])
                nt.links.new(out, mx.inputs[6])
                mx.inputs[7].default_value = (*steep_col, 1)
                out = mx.outputs[2]
            nt.links.new(out, b.inputs["Base Color"])
        if haze:
            haze_wrap(m, b.outputs[0], haze)
        return m

    grass = mat("grass", (0.16, 0.42, 0.10), 0.95, (0.30, 0.55, 0.14), 0.08, steep_col=(0.36, 0.31, 0.26))
    valley_m = mat("valley", (0.14, 0.38, 0.11), 0.95, (0.24, 0.46, 0.12), 0.03, steep_col=(0.26, 0.36, 0.15))
    asphalt = mat("asphalt", (0.075, 0.075, 0.085), 0.75, (0.11, 0.11, 0.12), 3.0, spec=0.4)
    paint = mat("paint", (0.85, 0.85, 0.80), 0.6)
    rail_m = mat("rail", (0.75, 0.77, 0.80), 0.35, spec=0.6)
    post_m = mat("post", (0.30, 0.22, 0.15), 0.8)
    bark = mat("bark", (0.26, 0.17, 0.10), 0.9)
    leaf = [mat(f"leaf{i}", c, 0.8, tuple(min(1, v * 1.25) for v in c), 0.9) for i, c in
            enumerate([(0.10, 0.33, 0.08), (0.17, 0.42, 0.09), (0.08, 0.27, 0.10)])]
    rock = mat("rock", (0.38, 0.35, 0.32), 0.85, (0.50, 0.47, 0.42), 1.2)
    water = bpy.data.materials.new("water")
    water.use_nodes = True
    wb = water.node_tree.nodes["Principled BSDF"]
    wb.inputs["Base Color"].default_value = (0.10, 0.30, 0.45, 1)
    wb.inputs["Roughness"].default_value = 0.08
    haze_wrap(water, wb.outputs[0])
    cloud_m = bpy.data.materials.new("cloud")
    cloud_m.use_nodes = True
    cb = cloud_m.node_tree.nodes["Principled BSDF"]
    cb.inputs["Base Color"].default_value = (1, 1, 1, 1)
    cb.inputs["Roughness"].default_value = 1.0
    try:
        cb.inputs["Emission Color"].default_value = (0.85, 0.9, 1.0, 1)
        cb.inputs["Emission Strength"].default_value = 0.55
    except KeyError:
        pass
    haze_wrap(cloud_m, cb.outputs[0], 0.5)

    # ---------------------------------------------------------- terrain patches
    def grid(name, xs, ys, m, lower=None):
        X, Y = np.meshgrid(xs, ys)
        Z = h(X, Y)
        if lower is not None:
            Z = Z - lower(X, Y)
        nx, ny = len(xs), len(ys)
        verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
        idx = np.arange(nx * ny).reshape(ny, nx)
        faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts.tolist(), [], faces.tolist())
        me.update()
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(m)
        return o

    def box_win(X, Y, x0, x1, y0, y1, margin):
        wx = smooth(x0 - margin, x0, X) * (1 - smooth(x1, x1 + margin, X))
        wy = smooth(y0 - margin, y0, Y) * (1 - smooth(y1, y1 + margin, Y))
        return wx * wy

    def spaced(a, b, step_near, step_far, focus, n_fine):
        """1D coordinates: fine near `focus`, coarser away (sinh spacing)."""
        u = np.linspace(-1, 1, n_fine)
        k = math.asinh(max(abs(a - focus), abs(b - focus)) / step_near) / 1.0
        xs = focus + step_near * np.sinh(u * k)
        return np.clip(xs, a, b)

    grid("near", np.linspace(-45, 45, 241), np.linspace(-35, 42, 231), grass)
    grid("ridge", np.linspace(-70, 70, 141), np.linspace(118, 350, 233), valley_m)
    xs = spaced(-900, 900, 2.0, 30, 0.0, 181)
    ys = np.concatenate([np.linspace(-300, -36, 30), np.linspace(-34, 700, 200), np.linspace(705, 1500, 50)])

    def lower(X, Y):
        return 1.2 * np.maximum(box_win(X, Y, -45, 45, -35, 42, 6), box_win(X, Y, -70, 70, 118, 350, 10))

    grid("land", xs, ys, valley_m, lower)

    # river along the valley floor
    bm = bmesh.new()
    pts = [(x, 80 + 14 * math.sin(x / 37.0) + 6 * math.sin(x / 13.0)) for x in np.linspace(-500, 500, 160)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        w = 5.5
        v = [bm.verts.new((x0, y0 - w, 0)), bm.verts.new((x1, y1 - w, 0)), bm.verts.new((x1, y1 + w, 0)),
             bm.verts.new((x0, y0 + w, 0))]
        bm.faces.new(v)
    me = bpy.data.meshes.new("river")
    bm.to_mesh(me)
    bm.free()
    for v in me.vertices:
        v.co.z = float(h(v.co.x, v.co.y)) + 0.6
    o = bpy.data.objects.new("river", me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(water)

    # ---------------------------------------------------------- roads
    def strip(name, centre, width, zfun, m, y0, y1, step, lift=0.03, u0=-0.5, u1=0.5):
        ys_ = np.arange(y0, y1 + 1e-6, step)
        verts, faces = [], []
        for i, y in enumerate(ys_):
            z = float(zfun(y)) + lift
            verts += [(centre + u0 * width, y, z), (centre + u1 * width, y, z)]
            if i:
                a = 2 * (i - 1)
                faces.append((a, a + 1, a + 3, a + 2))
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(m)
        return o

    def road(prefix, width, zfun, y0, y1, step, s):
        strip(prefix, 0, width, zfun, asphalt, y0, y1, step)
        for e in (-1, 1):  # edge lines
            strip(f"{prefix}_edge{e}", e * (width / 2 - 0.25 * s), 0.12 * s, zfun, paint, y0, y1, step, 0.045)
        y = y0 + 1.0 * s
        k = 0
        while y + 2.0 * s < y1:   # centre dashes
            strip(f"{prefix}_dash{k}", 0, 0.13 * s, zfun, paint, y, y + 2.0 * s, step, 0.045)
            y += 5.0 * s
            k += 1
        # guard rails: posts + a rail beam each side
        post = bpy.data.meshes.new(prefix + "_post")
        bmp = bmesh.new()
        bmesh.ops.create_cube(bmp, size=1.0)
        bmp.to_mesh(post)
        bmp.free()
        y = y0
        while y <= y1:
            for e in (-1, 1):
                o = bpy.data.objects.new(f"{prefix}_p", post)
                bpy.context.collection.objects.link(o)
                o.location = (e * (width / 2 + 0.35 * s), y, float(zfun(y)) + 0.35 * s)
                o.scale = (0.12 * s, 0.12 * s, 0.7 * s)
                o.data.materials.append(post_m) if not o.data.materials else None
            y += 2.5 * s
        for e in (-1, 1):
            r = strip(f"{prefix}_rail{e}", e * (width / 2 + 0.35 * s), 0.05 * s, zfun, rail_m, y0, y1, step, 0.62 * s)
            # give the rail some height: extrude a vertical band
            me = r.data
            bmr = bmesh.new()
            bmr.from_mesh(me)
            geom = bmesh.ops.extrude_face_region(bmr, geom=bmr.faces[:])
            vs = [g for g in geom["geom"] if isinstance(g, bmesh.types.BMVert)]
            bmesh.ops.translate(bmr, verts=vs, vec=(0, 0, -0.16 * s))
            bmr.to_mesh(me)
            bmr.free()

    road("nearroad", NEAR_W, road_z, -40, CREST_Y1, 0.25, 1.0)
    road("farroad", FAR_W, far_road_z, FAR_Y0, FAR_Y1, 1.0, FAR_W / NEAR_W * 0.9)

    # the other road (flat ribbon along a polyline)
    bm = bmesh.new()
    dense = []
    for (ax_, ay), (bx, by) in zip(ALT_ROAD, ALT_ROAD[1:]):
        n = max(2, int(math.hypot(bx - ax_, by - ay) / 1.0))
        dense += [(ax_ + (bx - ax_) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    dense.append(ALT_ROAD[-1])
    prev = None
    for i, (x, y) in enumerate(dense):
        j0, j1 = max(0, i - 1), min(len(dense) - 1, i + 1)
        tx, ty = dense[j1][0] - dense[j0][0], dense[j1][1] - dense[j0][1]
        L = math.hypot(tx, ty) or 1
        nx_, ny_ = -ty / L, tx / L
        z = float(h(x, y)) + 0.08
        a = bm.verts.new((x + nx_ * 1.5, y + ny_ * 1.5, z))
        b = bm.verts.new((x - nx_ * 1.5, y - ny_ * 1.5, z))
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    me = bpy.data.meshes.new("altroad")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("altroad", me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat("dirt", (0.42, 0.34, 0.24), 0.95, (0.5, 0.42, 0.3), 1.5))

    # ---------------------------------------------------------- trees, rocks, sign
    def blob_mesh(name, r, seed_, sub=2, squash=1.0):
        bmb = bmesh.new()
        bmesh.ops.create_icosphere(bmb, subdivisions=sub, radius=r)
        rr = random.Random(seed_)
        for v in bmb.verts:
            v.co *= 1 + rr.uniform(-0.12, 0.12)
            v.co.z *= squash
        me_ = bpy.data.meshes.new(name)
        bmb.to_mesh(me_)
        bmb.free()
        for p in me_.polygons:
            p.use_smooth = True
        return me_

    trunk = bpy.data.meshes.new("trunk")
    bmt = bmesh.new()
    bmesh.ops.create_cone(bmt, cap_ends=True, segments=7, radius1=0.16, radius2=0.1, depth=1.6)
    bmesh.ops.translate(bmt, verts=bmt.verts[:], vec=(0, 0, 0.8))
    bmt.to_mesh(trunk)
    bmt.free()
    trunk.materials.append(bark)
    crowns = []
    for i in range(3):
        me_ = blob_mesh(f"crown{i}", 1.0, i, 2, 1.0)
        me_.materials.append(leaf[i])
        crowns.append(me_)
    pine = bpy.data.meshes.new("pine")
    bmp_ = bmesh.new()
    for k, (rad, zz) in enumerate(((1.3, 1.2), (1.0, 2.2), (0.65, 3.1))):
        g = bmesh.ops.create_cone(bmp_, cap_ends=True, segments=9, radius1=rad, radius2=0.0, depth=1.6)
        bmesh.ops.translate(bmp_, verts=g["verts"], vec=(0, 0, zz))
    bmp_.to_mesh(pine)
    bmp_.free()
    pine.materials.append(leaf[2])

    def tree(x, y, s):
        z = float(h(x, y))
        o = bpy.data.objects.new("trunk", trunk)
        bpy.context.collection.objects.link(o)
        o.location, o.scale = (x, y, z - 0.1), (s, s, s)
        if rnd.random() < 0.4:
            c = bpy.data.objects.new("pine", pine)
            bpy.context.collection.objects.link(c)
            c.location, c.scale = (x, y, z), (s, s, s * 1.1)
        else:
            for k in range(rnd.choice((1, 2, 2, 3))):
                c = bpy.data.objects.new("crown", rnd.choice(crowns))
                bpy.context.collection.objects.link(c)
                c.location = (x + rnd.uniform(-0.4, 0.4) * s, y + rnd.uniform(-0.4, 0.4) * s, z + (1.9 + 0.5 * k) * s)
                c.scale = (s * rnd.uniform(0.8, 1.2),) * 3
                c.rotation_euler = (0, 0, rnd.uniform(0, 6.3))

    def ok_tree(x, y):
        if abs(x) < 5.5 and y < CREST_Y1 + 3:
            return False
        if float(alt_road_dist(x, y)) < 4.0:
            return False
        if 100 < y < 360 and abs(x) < FAR_W / 2 + 4:
            return False
        return True

    placed = 0
    while placed < 170:   # near: plateau + hill flanks
        x, y = rnd.uniform(-45, 45), rnd.uniform(-35, 30)
        if ok_tree(x, y) and float(h(x, y)) > -2:
            tree(x, y, rnd.uniform(0.9, 1.5))
            placed += 1
    placed = 0
    while placed < 420:   # valley floor + ridge flanks (small at distance, gives scale)
        x, y = rnd.uniform(-260, 260), rnd.uniform(36, 400)
        if ok_tree(x, y) and float(h(x, y)) < 30:
            tree(x, y, rnd.uniform(1.4, 2.4))
            placed += 1
    for i in range(40):
        x, y = rnd.uniform(-40, 40), rnd.uniform(-30, 30)
        if ok_tree(x, y):
            me_ = blob_mesh(f"rock{i}", rnd.uniform(0.2, 0.7), 100 + i, 1, 0.6)
            me_.materials.append(rock)
            o = bpy.data.objects.new("rock", me_)
            bpy.context.collection.objects.link(o)
            o.location = (x, y, float(h(x, y)))

    # viewpoint sign at the crest (wood post + board)
    for nm, loc, sc in (("signpost", (3.2, CREST_Y1 - 0.6, CREST_Z + 0.7), (0.07, 0.07, 0.7)),
                        ("signboard", (3.2, CREST_Y1 - 0.62, CREST_Z + 1.35), (0.55, 0.04, 0.25))):
        bpy.ops.mesh.primitive_cube_add(size=2, location=loc)
        o = bpy.context.active_object
        o.name, o.scale = nm, sc
        o.data.materials.append(post_m)

    # ---------------------------------------------------------- clouds
    cmeshes = []
    for i in range(4):
        bmc = bmesh.new()
        rr = random.Random(50 + i)
        for k in range(9):
            g = bmesh.ops.create_icosphere(bmc, subdivisions=2, radius=rr.uniform(0.5, 1.0))
            bmesh.ops.translate(bmc, verts=g["verts"],
                                vec=(rr.uniform(-1.6, 1.6), rr.uniform(-0.6, 0.6), rr.uniform(-0.1, 0.5)))
        me_ = bpy.data.meshes.new(f"cloud{i}")
        bmc.to_mesh(me_)
        bmc.free()
        for p in me_.polygons:
            p.use_smooth = True
        me_.materials.append(cloud_m)
        cmeshes.append(me_)
    clouds = []

    def cloud(x, y, z, s):
        o = bpy.data.objects.new("cloud", rnd.choice(cmeshes))
        bpy.context.collection.objects.link(o)
        o.location, o.scale = (x, y, z), (s, s * rnd.uniform(0.7, 1.1), s * rnd.uniform(0.45, 0.65))
        o.rotation_euler = (0, 0, rnd.uniform(-0.3, 0.3))
        o.visible_shadow = False
        clouds.append(o)

    # the cloud bank the far road disappears into
    for k in range(7):
        cloud(rnd.uniform(-38, 38), FAR_Y1 + rnd.uniform(-6, 30), FAR_Z1 + rnd.uniform(3, 14), rnd.uniform(14, 22))
    for k in range(26):   # sky clouds
        cloud(rnd.uniform(-700, 700), rnd.uniform(380, 1300), rnd.uniform(110, 260), rnd.uniform(35, 80))
    return clouds


HORIZON = (0.80, 0.88, 1.0)
ZENITH = (0.22, 0.47, 0.92)
SKY_STRENGTH = 1.0


def lights(scene):
    import bpy
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*HORIZON, 1)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (*ZENITH, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = SKY_STRENGTH
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.95, 0.86)
    o = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(50), 0, math.radians(-35))
    return o
