"""TaleBros #5: the 3D cave set (Blender bpy): a rocky domed chamber with a dark tunnel running off into
the black (+Y), stalactites, stalagmites, boulders, glowing crystals, puddles, dust motes, cold light spilling in
from the entrance behind (-Y). Rex, Theo and Jax stand near the origin; the rock wall used for the echo demo
is the chamber's +X side (x ~ WALL_X)."""
import math, random

import bpy
import bmesh
from mathutils import Vector, noise

WALL_X = 6.2


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


def mat(name, col, rough=0.8, emit=None, strength=0.0, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(emit)
        b.inputs["Emission Strength"].default_value = strength
    return m


def rock_mat(name, c1, c2, scale=1.4, rough=0.85, wet=False):
    """Procedural rock: two-tone noise colour + bumpy normal."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 8
    nz.inputs["Roughness"].default_value = 0.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexrgb(c1)
    ramp.color_ramp.elements[1].color = hexrgb(c2)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].position = 0.7
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale * 3
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    L = nt.links.new
    L(tc.outputs["Object"], nz.inputs["Vector"])
    L(tc.outputs["Object"], vor.inputs["Vector"])
    L(nz.outputs["Fac"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])
    L(vor.outputs["Distance"], bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.35 if wet else rough
    return m


def link(o):
    bpy.context.collection.objects.link(o)
    return o


def mesh_obj(name, verts, faces, material, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(material)
    return o


def fbm(p, oct_=4):
    return noise.fractal(Vector(p), 1.0, 2.0, oct_)


# ------------------------------------------------------------------ geometry
def floor(m):
    n, size = 90, 30.0
    verts, faces = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = -size / 2 + size * i / n, -12 + size * j / n
            r = math.hypot(x, y * 0.8)
            flat = min(1.0, max(0.0, (r - 3.2) / 3.0))     # flat where the bros stand
            z = (fbm((x * 0.35, y * 0.35, 0.3)) * 0.35 + fbm((x * 1.7, y * 1.7, 2.0)) * 0.06) * (0.25 + 0.75 * flat)
            z += flat * 0.15 * max(0, r - 5.5)              # rises toward the walls
            verts.append((x, y, z))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    return mesh_obj("floor", verts, faces, m)


def dome(m):
    """Chamber shell: displaced ellipsoid, open where the tunnel leaves (+Y) and behind the camera (-Y)."""
    nu, nv = 160, 64
    rx, ry, rz = WALL_X + 0.4, 8.5, 7.2
    verts, faces, keep = [], [], []
    for j in range(nv + 1):
        el = -0.12 + (math.pi / 2 + 0.12) * j / nv
        for i in range(nu):
            az = 2 * math.pi * i / nu
            d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
            p = Vector((d.x * rx, d.y * ry, d.z * rz))
            disp = fbm(p * 0.28, 5) * 1.1 + fbm(p * 1.1 + Vector((5, 1, 2)), 4) * 0.35 + abs(fbm(p * 3.0, 2)) * 0.12
            p -= d * (disp + 0.3)
            verts.append(tuple(p))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            c, d = b + nu, a + nu
            cx = sum(verts[k][0] for k in (a, b, c, d)) / 4
            cy = sum(verts[k][1] for k in (a, b, c, d)) / 4
            cz = sum(verts[k][2] for k in (a, b, c, d)) / 4
            if cy > 4.5 and abs(cx) < 2.4 and cz < 3.4:     # tunnel mouth
                continue
            faces.append((a, b, c, d))
    return mesh_obj("dome", verts, faces, m)


def tunnel(m):
    """Rocky tube from the chamber off into the dark (+Y), slowly curving left."""
    nu, nv = 40, 60
    verts, faces = [], []
    for j in range(nv + 1):
        y = 5.0 + j * 0.4
        cx = -0.02 * (y - 5) ** 1.6
        for i in range(nu):
            a = 2 * math.pi * i / nu
            r = 2.3 + 0.25 * j / nv
            d = Vector((math.cos(a), 0, math.sin(a)))
            p = Vector((cx + d.x * r * 1.05, y, 1.4 + d.z * r))
            p -= d * (fbm(p * 0.45, 4) * 0.7 + fbm(p * 1.6, 3) * 0.2 + 0.2)
            if p.z < 0.0:
                p.z = 0.0 + fbm(p * 0.8) * 0.08
            verts.append(tuple(p))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            faces.append((d_ := a + nu, b + nu, b, a)[::-1])
    return mesh_obj("tunnel", verts, faces, m)


def spike(name, base, length, radius, m, down=True, seed=0):
    """Stalactite (down) / stalagmite (up): noisy cone."""
    rnd = random.Random(seed)
    seg, rings = 9, 9
    verts, faces = [], []
    for j in range(rings + 1):
        u = j / rings
        r = radius * (1 - u) ** 1.3 + 0.01
        z = -length * u if down else length * u
        bend = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * 0.05 * u
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = r * (0.7 + 0.5 * rnd.random())
            verts.append((base[0] + math.cos(a) * rr + bend.x, base[1] + math.sin(a) * rr + bend.y, base[2] + z))
    for j in range(rings):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            f = (a, b, b + seg, a + seg)
            faces.append(f if not down else f[::-1])
    return mesh_obj(name, verts, faces, m)


def boulder(name, p, r, m, seed=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=p)
    o = bpy.context.active_object
    o.name = name
    for v in o.data.vertices:
        d = v.co.normalized()
        v.co += d * (fbm(v.co * 1.3 + Vector((seed, seed * 2, 0)), 4) * r * 0.45)
    o.scale = (1, 1, 0.7)
    for pl in o.data.polygons:
        pl.use_smooth = True
    o.data.materials.append(m)
    return o


def crystal(name, p, h, r, m, tilt, yaw):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=r * 0.55, depth=h, location=(0, 0, h / 2))
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=True)
    o.location = p
    o.rotation_euler = (tilt, 0, yaw)
    o.data.materials.append(m)
    return o


def build(seed=5):
    rnd = random.Random(seed)
    rock = rock_mat("rock", "#2b2733", "#6a5f6c", 0.9)
    rock_floor = rock_mat("rockfloor", "#2a2528", "#5a4f4b", 1.2, rough=0.75)
    rock_wet = rock_mat("rockwet", "#1e1b22", "#3b3542", 2.5, wet=True)
    floor(rock_floor)
    dome(rock)
    tunnel(rock)
    # puddles: glossy dark discs just above the floor
    water = mat("water", "#05080c", 0.04, coat=1.0)
    for i, (x, y, s) in enumerate(((-2.6, 1.8, 1.0), (2.9, -1.4, 0.8), (0.6, 3.4, 1.2))):
        bpy.ops.mesh.primitive_circle_add(vertices=24, radius=s, fill_type="NGON", location=(x, y, 0.035))
        o = bpy.context.active_object
        o.scale = (1.4, 0.8, 1)
        for v in o.data.vertices:
            v.co.x += fbm((v.co.x * 2, v.co.y * 2, i)) * 0.2
            v.co.y += fbm((v.co.y * 2, v.co.x * 2, i + 3)) * 0.2
        o.data.materials.append(water)
    # stalactites from the ceiling, stalagmites around the edges
    for i in range(46):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(1.5, 6.0)
        x, y = math.cos(a) * r * 0.95, math.sin(a) * r
        if abs(x) < 2.0 and -1.2 < y < 1.5:
            continue
        top = 6.0 * math.sqrt(max(0.05, 1 - (x / 6.6) ** 2 - (y / 8.8) ** 2)) - 0.6
        spike(f"stalac{i}", (x, y, top + 0.3), rnd.uniform(0.5, 1.8), rnd.uniform(0.12, 0.32), rock_wet, True, i)
    for i in range(30):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(4.0, 6.2)
        x, y = math.cos(a) * r, math.sin(a) * r * 1.1
        if y > 4.0 and abs(x) < 2.6:
            continue
        spike(f"stalag{i}", (x, y, 0.1), rnd.uniform(0.4, 1.5), rnd.uniform(0.15, 0.35), rock_wet, False, 100 + i)
    for i in range(12):  # stalagmites down the tunnel
        y = rnd.uniform(6, 22)
        x = rnd.choice((-1, 1)) * rnd.uniform(1.2, 1.9) - 0.02 * (y - 5) ** 1.6
        spike(f"tstalag{i}", (x, y, 0.05), rnd.uniform(0.3, 1.0), rnd.uniform(0.12, 0.25), rock_wet, False, 200 + i)
        spike(f"tstalac{i}", (x * 0.6, y + 0.7, 3.6), rnd.uniform(0.4, 1.1), rnd.uniform(0.1, 0.2), rock_wet, True, 300 + i)
    for i in range(16):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(3.6, 5.6)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > 4.0 and abs(x) < 2.6:
            continue
        boulder(f"boulder{i}", (x, y, 0.2), rnd.uniform(0.35, 0.9), rock, i)
    # glowing crystals (cyan + violet) with their own light
    cmat = [mat("crys_c", "#2fe6ff", 0.15, emit="#2fe6ff", strength=4.0, coat=1),
            mat("crys_v", "#b45cff", 0.15, emit="#b45cff", strength=4.0, coat=1)]
    clusters = [(-4.6, 2.6, 0.2, 0), (4.8, 3.2, 0.3, 1), (-3.4, -3.6, 0.2, 1), (1.6, 6.5, 0.0, 0), (-1.5, 9.5, 0.0, 1),
                (5.2, -1.8, 0.4, 0), (-5.6, -0.6, 0.6, 0), (0.8, 13.0, 0.0, 0)]
    for k, (x, y, z, ci) in enumerate(clusters):
        for j in range(5):
            crystal(f"crys{k}_{j}", (x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.3, 0.3), z), rnd.uniform(0.3, 0.9),
                    rnd.uniform(0.06, 0.13), cmat[ci], rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.3))
        lt = bpy.data.lights.new(f"crys_l{k}", "POINT")
        lt.energy = 160 if y < 9 else 90
        lt.color = (0.25, 0.85, 1.0) if ci == 0 else (0.7, 0.35, 1.0)
        lt.shadow_soft_size = 0.3
        lo = link(bpy.data.objects.new(f"crys_l{k}", lt))
        lo.location = (x, y, z + 0.7)
    # dust motes drifting in the light
    dust = mat("dust", "#ffffff", 0.5, emit="#fff1d0", strength=3.0)
    motes = []
    for i in range(60):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012,
                                              location=(rnd.uniform(-4, 4), rnd.uniform(-5, 6), rnd.uniform(0.3, 3.5)))
        o = bpy.context.active_object
        o.data.materials.append(dust)
        motes.append((o, rnd.uniform(0, 6.3), rnd.uniform(0.05, 0.15)))
    return motes


def lights(scene):
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.003, 0.005, 1)
    # cold daylight spilling in from the entrance behind the camera
    lt = bpy.data.lights.new("entrance", "AREA")
    lt.energy, lt.color, lt.size = 2600, (0.55, 0.72, 1.0), 2.0
    o = link(bpy.data.objects.new("entrance", lt))
    o.location = (1.5, -5.6, 4.6)
    o.rotation_euler = (math.radians(50), 0, math.radians(-12))
    # soft warm bounce so faces of the rock read
    lt = bpy.data.lights.new("bounce", "AREA")
    lt.energy, lt.color, lt.size = 300, (1.0, 0.78, 0.6), 6.0
    o = link(bpy.data.objects.new("bounce", lt))
    o.location = (-3.0, 2.0, 5.0)
    o.rotation_euler = (math.radians(20), math.radians(-20), 0)
    # Theo's lantern light (moved to his hand every frame)
    lt = bpy.data.lights.new("lantern", "POINT")
    lt.energy, lt.color, lt.shadow_soft_size = 160, (1.0, 0.62, 0.3), 0.08
    lan = link(bpy.data.objects.new("lantern", lt))
    lan.location = (-1.2, -0.2, 1.0)
    return lan
