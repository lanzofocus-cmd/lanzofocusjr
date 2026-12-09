"""The 3D world for TaleBros #14 "The Ship Without Its Crew" (Mary Celeste, Atlantic, 1872): a brigantine drifting in
fog (hull, deck, masts, sails, rigging, deckhouse with a swinging door, saloon and captain's cabin), the grey sea, a
rowing boat. Layout (metres, z up): ship along X (stern -15, bow +15), deck at z=2.0, waterline z=0, port side = -Y.
Boat parts are parented to an empty that update() moves; everything else is static (Cycles persistent data)."""
import math, random

DECK_Z = 2.0
HL = 15.0                  # half length
BEAM = 3.7                 # half breadth
BUL = 3.1                  # bulwark top
DH_X0, DH_X1, DH_Y, DH_TOP = -12.6, -4.6, 2.5, 4.4     # deckhouse
PART_X = -9.4              # partition between cabin (aft) and saloon (fore)
DOOR_Y = -0.5              # door hinge y (door in the front wall x=DH_X1)
FOG = "#9fb0b8"


def breadth(x):
    u = (x + HL) / (2 * HL)
    if u < 0.30:
        w = 0.62 + 0.38 * math.sin(u / 0.30 * math.pi / 2)
    elif u < 0.68:
        w = 1.0
    else:
        w = math.cos((u - 0.68) / 0.32 * math.pi / 2) ** 0.85
    return BEAM * max(w, 0.0)


def rod(mb, p0, p1, r, m):
    """4-sided prism between two points (rigging, rails, oars...)."""
    g = mb._grp(m)
    ax = [p1[i] - p0[i] for i in range(3)]
    ln = math.sqrt(sum(a * a for a in ax)) or 1e-6
    ax = [a / ln for a in ax]
    ref = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
    u = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
    ul = math.sqrt(sum(a * a for a in u)) or 1e-6
    u = [a / ul for a in u]
    v = [ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0]]
    b = len(g[1])
    for p in (p0, p1):
        for s, t in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            g[1].append(tuple(p[i] + r * (s * u[i] + t * v[i]) for i in range(3)))
    for k in range(4):
        k2 = (k + 1) % 4
        g[2].append((b + k, b + k2, b + 4 + k2, b + 4 + k))


def build(seed=7):
    import bpy
    from bkit import NB, Kit, MB, hexc, sign_png

    rnd = random.Random(seed)
    K = Kit(bpy.context.collection)
    D = {"boat": None, "door": None, "swing": None, "sea_map": None}
    M = {}

    # ================================================================== materials
    M["hull"] = K.noisy("hull", hexc("#15110f"), hexc("#2a211b"), 6.0, 0.55, 0.25, stretch=(1, 1, 5))
    M["hullw"] = K.noisy("hullw", hexc("#b9b4a2"), hexc("#d4cfbc"), 4.0, 0.7, 0.2)
    M["deck"] = K.noisy("deck", hexc("#6b5a46"), hexc("#8a785f"), 3.0, 0.85, 0.35, 0.3, 0.7, stretch=(0.12, 7.0, 1.0))
    M["deckpale"] = K.noisy("deckpale", hexc("#a08c6c"), hexc("#b8a483"), 3.0, 0.85, 0.35, 0.3, 0.7, stretch=(0.12, 7.0, 1.0))
    M["wood"] = K.noisy("wood", hexc("#6a4a2e"), hexc("#8d6a43"), 5.0, 0.55, 0.2, stretch=(1, 8, 1))
    M["woodd"] = K.noisy("woodd", hexc("#2c1c11"), hexc("#43291a"), 6.0, 0.5, 0.2, stretch=(1, 6, 1))
    M["paint"] = K.noisy("paint", hexc("#cfc9b5"), hexc("#e3ddc8"), 4.0, 0.75, 0.15)
    M["panel"] = K.noisy("panel", hexc("#a98255"), hexc("#c19a66"), 6.0, 0.6, 0.15, stretch=(1, 1, 9))
    M["rope"] = K.noisy("rope", hexc("#7e6a48"), hexc("#a08a5f"), 30.0, 0.9, 0.5)
    M["ropedark"] = K.mat("ropedark", hexc("#2a2118"), 0.9)[0]
    M["cloth"] = K.noisy("cloth", hexc("#c8c2ac"), hexc("#e0dac2"), 10.0, 0.95, 0.25, 0.3, 0.7, stretch=(1, 1, 1))
    M["tarp"] = K.noisy("tarp", hexc("#272a20"), hexc("#3a3d2e"), 14.0, 0.95, 0.4)
    M["iron"] = K.mat("iron", hexc("#17181a"), 0.5, 0.9)[0]
    M["brass"] = K.mat("brass", hexc("#c9a24a"), 0.28, 1.0)[0]
    M["china"] = K.mat("china", hexc("#e9e6dc"), 0.2)[0]
    M["bread"] = K.mat("bread", hexc("#a8793f"), 0.85)[0]
    M["tea"] = K.mat("tea", hexc("#2a160b"), 0.2)[0]
    M["cloth_r"] = K.mat("cloth_r", hexc("#7a1f1b"), 0.9)[0]
    M["cloth_b"] = K.mat("cloth_b", hexc("#27406b"), 0.9)[0]
    M["leather"] = K.mat("leather", hexc("#3a2616"), 0.6)[0]
    M["glass_d"] = K.mat("glass_d", (0.02, 0.03, 0.035), 0.06)[0]
    M["paper"] = K.mat("paper", hexc("#d9ceb0"), 0.8)[0]
    M["lamp"], _e = K.emis("lamp", (1.0, 0.7, 0.35), 14.0)
    M["toy"] = K.mat("toy", hexc("#c43a2a"), 0.5)[0]
    sign = sign_png("mc", "", 1024, 256, (22, 40, 44), (236, 226, 190), lines=["MARY CELESTE"], border=(236, 226, 190), size=130)
    M["s_name"], _ = K.image_mat("s_name", sign, emit=0.0, rough=0.6)

    # ================================================================== sea + fog + sky
    sea = K.prim("plane", "sea", (0, 0, 0), None, scale=(900, 900, 1), smooth=False)
    m, nb, b = K.mat("sea", hexc("#1b2b30"), 0.07)
    tc = nb.node("ShaderNodeTexCoord")
    mp = nb.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 2.2, 1.0)
    nb.L.new(tc.outputs["Object"], mp.inputs["Vector"])
    D["sea_map"] = mp
    n1 = nb.noise(mp.outputs[0], 0.22, 5, 0.55)
    n2 = nb.noise(mp.outputs[0], 1.6, 4, 0.5)
    h = nb.math("ADD", n1[0], nb.math("MULTIPLY", n2[0], 0.35))
    bp = nb.node("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.55
    bp.inputs["Distance"].default_value = 0.6
    nb.L.new(h, bp.inputs["Height"])
    nb.L.new(bp.outputs["Normal"], b.inputs["Normal"])
    nb.L.new(nb.ramp(n1[0], [(0.3, hexc("#10201f")), (0.7, hexc("#2c4448"))]), b.inputs["Base Color"])
    sea.data.materials.append(m)

    w = bpy.context.scene.world or bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (*hexc(FOG), 1)
    bg.inputs["Strength"].default_value = 0.9

    # ================================================================== hull (lofted), deck, bulwarks
    xs = [-HL + 2 * HL * i / 24 for i in range(25)]

    def ring(x, inner=0.0):
        wd = breadth(x) - inner
        kz = -1.5 + 1.2 * (abs(x) / HL) ** 3
        right = [(0.0, kz), (0.55 * wd, kz + 0.3), (0.9 * wd, kz + 1.1), (wd, 0.8), (wd, DECK_Z), (wd, BUL)]
        left = [(-y, z) for y, z in reversed(right)]
        return left + right[1:]

    verts, faces, ridx = [], [], []
    for x in xs:
        r = ring(x)
        ridx.append(list(range(len(verts), len(verts) + len(r))))
        verts += [(x, y, z) for y, z in r]
    for a, b_ in zip(ridx, ridx[1:]):
        for k in range(len(a) - 1):
            faces.append((a[k], a[k + 1], b_[k + 1], b_[k]))
    faces.append(tuple(ridx[0]))                                         # transom
    hull = K.obj("hull", verts, faces, [M["hull"]], smooth=False)
    mb = MB(K, "deckp")
    for x0, x1 in zip(xs, xs[1:]):
        wa, wb = breadth(x0) - 0.14, breadth(x1) - 0.14
        mb.quad((x0, -wa, DECK_Z), (x0, wa, DECK_Z), (x1, wb, DECK_Z), (x1, -wb, DECK_Z), M["deck"])
    mb.build()
    mb = MB(K, "bul")
    for x0, x1 in zip(xs, xs[1:]):
        wa, wb = breadth(x0), breadth(x1)
        for s in (-1, 1):
            mb.quad((x0, s * (wa - 0.14), DECK_Z), (x1, s * (wb - 0.14), DECK_Z), (x1, s * (wb - 0.14), BUL), (x0, s * (wa - 0.14), BUL), M["paint"])
            mb.quad((x0, s * (wa - 0.14), BUL), (x1, s * (wb - 0.14), BUL), (x1, s * wb, BUL), (x0, s * wa, BUL), M["wood"])
        mb.quad((x0, -wa, 1.7), (x1, -wb, 1.7), (x1, -wb, 1.85), (x0, -wa, 1.85), M["hullw"])        # pale strake
        mb.quad((x0, wa, 1.7), (x1, wb, 1.7), (x1, wb, 1.85), (x0, wa, 1.85), M["hullw"])
    # stern: bulwark inner + name board on the transom
    wsn = breadth(-HL) - 0.14
    mb.quad((-HL + 0.14, wsn, DECK_Z), (-HL + 0.14, -wsn, DECK_Z), (-HL + 0.14, -wsn, BUL), (-HL + 0.14, wsn, BUL), M["paint"])
    mb.build()
    nm = MB(K, "name")
    nm.quad((-HL - 0.03, 2.0, 1.55), (-HL - 0.03, -2.0, 1.55), (-HL - 0.03, -2.0, 2.55), (-HL - 0.03, 2.0, 2.55), M["s_name"])
    nm.build()
    for o in (hull,):
        o.data.update()

    # rail caps, belaying pins, hatch, barrels, capstan, windlass, bowsprit, ladder
    dk = MB(K, "deckprops")
    dk.box(4.0, 7.2, -1.2, 1.2, DECK_Z, DECK_Z + 0.45, M["wood"])                   # fore hatch
    dk.box(3.9, 7.3, -1.3, 1.3, DECK_Z + 0.45, DECK_Z + 0.52, M["tarp"])
    dk.box(-1.3, 2.5, -1.15, 1.15, DECK_Z, DECK_Z + 0.015, M["deckpale"])             # the pale patch where the boat stood
    for xx in (-0.7, 1.9):                                                          # empty chocks
        dk.box(xx, xx + 0.28, -1.05, 1.05, DECK_Z, DECK_Z + 0.34, M["wood"])
    for yy, xx in ((-0.9, -1.2), (0.9, -1.2), (-0.8, 2.4), (0.7, 2.4)):             # cut lashings hanging off the chocks
        rod(dk, (xx, yy, DECK_Z + 0.2), (xx + 0.15 * (1 if yy > 0 else -1), yy * 1.2, DECK_Z + 0.02), 0.022, M["rope"])
    for k in range(6):                                                              # barrels lashed on deck forward
        dk.box(9.4 + 0.65 * (k % 3), 9.95 + 0.65 * (k % 3), -2.3 + 0.7 * (k // 3), -1.85 + 0.7 * (k // 3), DECK_Z, DECK_Z + 0.7, M["wood"])
    dk.box(9.6, 12.4, -0.6, 0.6, DECK_Z, DECK_Z + 0.55, M["woodd"])                 # windlass
    dk.box(-HL + 0.2, -HL + 1.4, -0.9, 0.9, DECK_Z, DECK_Z + 0.9, M["woodd"])        # helm box
    for sgn in (-1, 1):
        rod(dk, (-4.6, sgn * 2.2, BUL + 0.02), (-HL + 0.3, sgn * 2.0, BUL + 0.02), 0.05, M["wood"])
    # rope ladder over the port side amidships
    for xx in (-0.75, -0.15):
        rod(dk, (xx, -3.78, BUL + 0.25), (xx, -3.9, 0.1), 0.02, M["rope"])
    for k in range(9):
        zz = 0.4 + 0.33 * k
        dk.box(-0.8, -0.1, -3.96, -3.84, zz, zz + 0.05, M["wood"])
    dk.build()
    cap = K.prim("cylinder", "capstan", (7.8, 0.0, DECK_Z + 0.5), M["woodd"], scale=(0.35, 0.35, 0.5), vertices=14)
    K.prim("cylinder", "bowsprit", (19.0, 0, 3.5), M["wood"], rot=(0, math.radians(90 - 12), 0), scale=(0.17, 0.17, 4.6), vertices=10)
    for k in range(3):                                                              # coiled rope
        K.prim("torus", f"coil{k}", (-3.2 + 0.0, 2.2 - 0.1 * k, DECK_Z + 0.05 + 0.07 * k), M["rope"], major_radius=0.38 - 0.03 * k, minor_radius=0.05)

    # ================================================================== masts, yards, sails, rigging
    FM, MM = 8.0, -2.0
    K.prim("cylinder", "foremast", (FM, 0, 13.0), M["wood"], scale=(0.3, 0.3, 11.0), vertices=12)
    K.prim("cylinder", "mainmast", (MM, 0, 12.2), M["wood"], scale=(0.3, 0.3, 10.2), vertices=12)
    K.prim("cylinder", "boom", (-7.6, 0, 5.6), M["wood"], rot=(0, math.radians(90), 0), scale=(0.15, 0.15, 5.4), vertices=8)
    K.prim("cylinder", "furled", (-7.4, 0, 5.85), M["cloth"], rot=(0, math.radians(90), 0), scale=(0.24, 0.24, 4.6), vertices=12)
    sp = MB(K, "spars")
    for z_, hw in ((8.4, 5.6), (13.4, 4.9), (18.2, 4.0)):
        rod(sp, (FM + 0.1, -hw, z_), (FM + 0.1, hw, z_), 0.13, M["wood"])
    for sgn in (-1, 1):
        for z0, z1, off in ((2.6, 8.4, 0.0), (9.0, 13.0, 0.0)):
            pass
        for k, dx in enumerate((-1.2, 0.0, 1.2)):                                   # shrouds
            rod(sp, (FM, sgn * 0.2, 13.0), (FM + dx, sgn * (breadth(FM + dx) - 0.3), BUL), 0.025, M["ropedark"])
            rod(sp, (MM, sgn * 0.2, 12.2), (MM + dx, sgn * (breadth(MM + dx) - 0.3), BUL), 0.025, M["ropedark"])
    rod(sp, (FM, 0, 22.5), (19.8, 0, 5.3), 0.03, M["ropedark"])                      # fore stay
    rod(sp, (MM, 0, 21.0), (FM, 0, 14.0), 0.03, M["ropedark"])                       # main stay
    rod(sp, (FM, 0, 18.0), (MM, 0, 18.5), 0.025, M["ropedark"])
    rod(sp, (MM, 0, 20.5), (-HL + 0.6, 0, BUL), 0.03, M["ropedark"])                 # backstay
    rod(sp, (-3.0, 0, 5.4), (-HL + 2.5, 0, 5.0), 0.02, M["ropedark"])
    for yy, xx in ((-1.5, 6.4), (1.2, 6.9), (-0.4, 8.6)):                            # loose lines trailing
        rod(sp, (FM + 0.6, yy * 1.4, 12.5), (xx, yy, 7.4), 0.015, M["rope"])
    sp.build()

    def sail(name, bl, br, tr, tl, bulge, nu=8, nv=8, mat=None):
        vs_, fs_ = [], []
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                p = [(1 - u) * (1 - v) * bl[k] + u * (1 - v) * br[k] + u * v * tr[k] + (1 - u) * v * tl[k] for k in range(3)]
                s = math.sin(math.pi * u) * math.sin(math.pi * v)
                vs_.append(tuple(p[k] + bulge[k] * s for k in range(3)))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                fs_.append((a, a + 1, a + nu + 2, a + nu + 1))
        return K.obj(name, vs_, fs_, [mat or M["cloth"]], smooth=True)

    sail("topsail", (FM + 0.35, -3.8, 13.6), (FM + 0.35, 3.8, 13.6), (FM + 0.4, 3.2, 18.0), (FM + 0.4, -3.2, 18.0), (1.0, 0, 0))
    sail("lowtop", (FM + 0.35, -4.4, 8.6), (FM + 0.35, 4.4, 8.6), (FM + 0.35, 3.8, 13.2), (FM + 0.35, -3.8, 13.2), (-0.5, 0.2, 0))
    sail("jib", (19.6, 0, 5.4), (10.6, 0, 4.6), (FM + 0.5, 0, 20.5), (FM + 0.5, 0, 20.5), (0, 0.9, 0))
    sail("stays", (14.2, 0, 3.4), (9.6, 0, 3.4), (FM + 0.9, 0, 14.5), (FM + 0.9, 0, 14.5), (0, -0.7, 0))

    # ================================================================== deckhouse (saloon fore, cabin aft) with a hinged door
    dh = MB(K, "deckhouse")
    t = 0.12
    # outer walls (white paint outside, pale panelling inside)
    for sgn in (-1, 1):
        for (xa, xb) in ((DH_X0, -11.0), (-9.6, -8.2), (-6.8, DH_X1)):                      # side walls with two window gaps
            dh.box(xa, xb, sgn * DH_Y - (t if sgn < 0 else 0), sgn * DH_Y + (0 if sgn < 0 else t), DECK_Z, DH_TOP, M["paint"])
        for (xa, xb) in ((-11.0, -9.6), (-8.2, -6.8)):
            dh.box(xa, xb, sgn * DH_Y - (t if sgn < 0 else 0), sgn * DH_Y + (0 if sgn < 0 else t), DECK_Z, DECK_Z + 0.85, M["paint"])
            dh.box(xa, xb, sgn * DH_Y - (t if sgn < 0 else 0), sgn * DH_Y + (0 if sgn < 0 else t), 3.75, DH_TOP, M["paint"])
    dh.box(DH_X0, DH_X0 + t, -DH_Y, DH_Y, DECK_Z, DH_TOP, M["paint"])                       # aft wall
    dh.box(DH_X1 - t, DH_X1, -DH_Y, DOOR_Y, DECK_Z, DH_TOP, M["paint"])                     # front wall, door opening y -0.5..0.5
    dh.box(DH_X1 - t, DH_X1, 0.5, DH_Y, DECK_Z, DH_TOP, M["paint"])
    dh.box(DH_X1 - t, DH_X1, DOOR_Y, 0.5, 3.95, DH_TOP, M["paint"])
    dh.box(DH_X0, DH_X1, -DH_Y - 0.15, DH_Y + 0.15, DH_TOP, DH_TOP + 0.14, M["woodd"])     # roof
    dh.box(-9.2, -7.0, -0.6, 0.6, DH_TOP + 0.14, DH_TOP + 0.5, M["woodd"])                  # skylight box
    dh.box(DH_X0, DH_X1, -DH_Y, DH_Y, DECK_Z, DECK_Z + 0.02, M["deckpale"])                 # interior floor
    # partition between cabin and saloon with a doorway (y -0.6..0.6)
    dh.box(PART_X, PART_X + t, -DH_Y, -1.2, DECK_Z, DH_TOP, M["panel"])
    dh.box(PART_X, PART_X + t, 1.2, DH_Y, DECK_Z, DH_TOP, M["panel"])
    dh.box(PART_X, PART_X + t, -1.2, 1.2, 3.95, DH_TOP, M["panel"])
    # inner panelling lining the walls
    dh.box(DH_X0 + t, DH_X0 + t + 0.05, -DH_Y + t, DH_Y - t, DECK_Z, DH_TOP, M["panel"])
    dh.box(DH_X0 + t, DH_X1 - t, -DH_Y + t, -DH_Y + t + 0.05, DECK_Z, DH_TOP, M["panel"])
    dh.box(DH_X0 + t, DH_X1 - t, DH_Y - t - 0.05, DH_Y - t, DECK_Z, DH_TOP, M["panel"])
    dh.box(DH_X0 + t, DH_X1 - t, -DH_Y + t, DH_Y - t, DH_TOP - 0.05, DH_TOP, M["panel"])      # ceiling
    dh.build()
    # the door: a thin leaf, hinged at (DH_X1, DOOR_Y), swings outward in the wind (update() sets rotation z)
    door = K.obj("door", [(0, 0, 0), (0.06, 0, 0), (0.06, 1.0, 0), (0, 1.0, 0), (0, 0, 1.9), (0.06, 0, 1.9), (0.06, 1.0, 1.9), (0, 1.0, 1.9)], [], [M["woodd"]])
    me = door.data
    me.clear_geometry()
    vv = [(-0.06, 0, 0), (0, 0, 0), (0, 1.0, 0), (-0.06, 1.0, 0), (-0.06, 0, 1.9), (0, 0, 1.9), (0, 1.0, 1.9), (-0.06, 1.0, 1.9)]
    ff = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(vv, [], ff)
    me.update()
    door.location = (DH_X1, DOOR_Y, DECK_Z)
    D["door"] = door
    kn = K.prim("uv_sphere", "knob", (-0.12, 0.85, 0.95), M["brass"], scale=(0.05, 0.05, 0.05), segments=8, ring_count=6)
    kn.parent = door

    # ---------------------------------------------------------------- interior: saloon (table set for a meal) and cabin
    it = MB(K, "interior")
    tz = DECK_Z + 0.75                                                                  # table top
    it.box(-8.8, -6.6, -0.75, 0.75, tz, tz + 0.06, M["wood"])
    for xx, yy in ((-8.7, -0.65), (-8.7, 0.6), (-6.75, -0.65), (-6.75, 0.6)):
        it.box(xx, xx + 0.08, yy, yy + 0.08, DECK_Z, tz, M["woodd"])
    for yy in (-1.15, 1.15):                                                            # benches
        it.box(-8.7, -6.7, yy - 0.2, yy + 0.2, DECK_Z + 0.35, DECK_Z + 0.42, M["woodd"])
        it.box(-8.7, -6.7, yy - 0.2, yy + 0.2, DECK_Z, DECK_Z + 0.35, M["woodd"])
    for xx in (-8.4, -7.7, -7.0):                                                       # plates, bread, cups, teapot
        for yy in (-0.45, 0.45):
            K.prim("cylinder", "plate", (xx, yy, tz + 0.075), M["china"], scale=(0.13, 0.13, 0.015), vertices=14)
            K.prim("cylinder", "cup", (xx + 0.16, yy * 1.4, tz + 0.1), M["china"], scale=(0.045, 0.045, 0.045), vertices=10)
    it.box(-7.9, -7.5, -0.1, 0.1, tz + 0.06, tz + 0.14, M["bread"])
    K.prim("uv_sphere", "teapot", (-8.3, 0.55, tz + 0.16), M["china"], scale=(0.13, 0.1, 0.11), segments=12, ring_count=8)
    it.box(-6.62, -6.55, -1.0, -0.2, DECK_Z + 1.4, DECK_Z + 1.9, M["woodd"])            # shelf units on the partition side
    for k in range(7):
        it.box(-6.9, -6.78, 2.2 - 0.0, 2.34, DECK_Z + 0.3 + k * 0.05, DECK_Z + 0.34 + k * 0.05, M["leather"])
    for k in range(5):                                                                  # books on a shelf (saloon, port wall)
        it.box(-8.6 + k * 0.2, -8.46 + k * 0.2, -2.25, -1.95, DECK_Z + 1.45, DECK_Z + 1.85, (M["cloth_r"], M["cloth_b"], M["leather"])[k % 3])
    it.box(-8.9, -6.5, -2.3, -1.9, DECK_Z + 1.4, DECK_Z + 1.45, M["woodd"])
    for k in range(3):                                                                  # coats on pegs by the door
        it.box(-5.2, -5.05, 1.2 + 0.28 * k, 1.4 + 0.28 * k, DECK_Z + 0.9, DECK_Z + 1.75, M["cloth_b" if k % 2 else "leather"])
    # captain's cabin: bunk with blanket, cot with a toy, desk, sewing machine, sea chest
    it.box(-12.4, -10.2, 1.0, 2.35, DECK_Z + 0.35, DECK_Z + 0.75, M["woodd"])           # bunk frame
    it.box(-12.35, -10.25, 1.05, 2.3, DECK_Z + 0.75, DECK_Z + 0.9, M["cloth_r"])        # blanket
    it.box(-12.35, -11.9, 1.05, 2.3, DECK_Z + 0.9, DECK_Z + 1.0, M["china"])            # pillow
    it.box(-12.4, -11.6, -2.35, -1.5, DECK_Z + 0.2, DECK_Z + 0.6, M["woodd"])           # child's cot
    it.box(-12.35, -11.65, -2.3, -1.55, DECK_Z + 0.6, DECK_Z + 0.7, M["cloth_b"])
    K.prim("uv_sphere", "toy", (-11.9, -1.9, DECK_Z + 0.82), M["toy"], scale=(0.14, 0.1, 0.1), segments=10, ring_count=6)
    it.box(-10.9, -9.8, -2.3, -1.4, DECK_Z, DECK_Z + 0.78, M["wood"])                   # desk
    it.box(-10.7, -10.3, -2.1, -1.7, DECK_Z + 0.78, DECK_Z + 0.9, M["paper"])           # ledger
    it.box(-12.3, -11.5, -0.6, 0.6, DECK_Z, DECK_Z + 0.55, M["wood"])                   # sea chest
    it.box(-12.0, -11.7, -0.15, 0.15, DECK_Z + 0.55, DECK_Z + 0.85, M["iron"])          # sewing machine body
    it.box(-12.1, -11.6, -0.12, 0.12, DECK_Z + 0.85, DECK_Z + 0.95, M["iron"])
    K.prim("cylinder", "wheelm", (-11.55, 0.0, DECK_Z + 0.8), M["iron"], rot=(math.pi / 2, 0, 0), scale=(0.16, 0.16, 0.03), vertices=14)
    it.build()
    # lamp that swings from the saloon ceiling
    D["swing"] = K.empty("swing", (-7.8, 0.0, DH_TOP - 0.05))
    chain = K.prim("cylinder", "chain", (-7.8, 0.0, DH_TOP - 0.3), M["iron"], scale=(0.012, 0.012, 0.25), vertices=6)
    ball = K.prim("uv_sphere", "lampg", (-7.8, 0.0, DH_TOP - 0.62), M["lamp"], scale=(0.13, 0.13, 0.17), segments=12, ring_count=8)
    L0 = K.light("lamp_l", "POINT", (-7.8, 0.0, DH_TOP - 0.75), 260, (1.0, 0.72, 0.4), 0.2)
    for o in (chain, ball, L0):
        o.parent = D["swing"]
    K.light("cab_l", "POINT", (-11.0, 0.0, DH_TOP - 0.5), 200, (1.0, 0.74, 0.45), 0.2)
    K.light("sal_fill", "POINT", (-5.6, 0.0, DH_TOP - 0.6), 130, (0.85, 0.9, 1.0), 0.3)
    for sgn in (-1, 1):                                                                 # grey daylight coming through the windows
        K.light(f"win{sgn}", "AREA", (-10.3, sgn * (DH_Y + 0.4), 3.4), 160, (0.7, 0.8, 0.9), 1.2, rot=(-sgn * math.pi / 2, 0, 0))

    # ================================================================== the rowing boat (boarding party), parented to an empty
    BR = K.empty("boat", (-60.0, -8.0, 0.0))
    D["boat"] = BR
    bx = [-2.2 + 4.4 * i / 8 for i in range(9)]
    bv, bf, bidx = [], [], []
    for x in bx:
        wd = 0.78 * math.sqrt(max(0.0, 1 - (x / 2.25) ** 2)) ** 0.8 + 0.03
        top = 0.62 + 0.18 * (abs(x) / 2.2) ** 2
        r = [(-wd, top), (-wd * 0.92, 0.1), (-wd * 0.5, -0.13), (0.0, -0.2), (wd * 0.5, -0.13), (wd * 0.92, 0.1), (wd, top)]
        bidx.append(list(range(len(bv), len(bv) + len(r))))
        bv += [(x, y, z) for y, z in r]
    for a, b_ in zip(bidx, bidx[1:]):
        for k in range(len(a) - 1):
            bf.append((a[k], a[k + 1], b_[k + 1], b_[k]))
    boat = K.obj("boathull", bv, bf, [M["wood"]], smooth=False)
    bd = MB(K, "boatin")
    for xx in (-1.2, 0.0, 1.1):
        bd.box(xx, xx + 0.28, -0.7, 0.7, 0.38, 0.45, M["woodd"])
    bd.box(-2.0, 2.0, -0.4, 0.4, 0.05, 0.1, M["woodd"])                                  # floor boards
    bo = bd.build()
    ob = []
    for sgn in (-1, 1):
        o_ = MB(K, f"oar{sgn}")
        rod(o_, (0.2, sgn * 0.5, 0.75), (0.1 + 0.2, sgn * 2.5, 0.55), 0.035, M["wood"])
        ob += o_.build()
    for o in [boat] + bo + ob:
        o.parent = BR

    apply_fog(float(__import__("os").environ.get("FOGD", "0.034")))
    return D


def apply_fog(k):
    """distance fog without a volume: every material mixes toward the fog colour with the camera-ray length."""
    import bpy
    from bkit import hexc
    for m in list(bpy.data.materials):
        if m.name.startswith("card_") or not m.use_nodes:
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
    import bpy
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 2.6
    sun.color = (0.9, 0.95, 1.0)
    sun.angle = 0.35
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(55), math.radians(15), math.radians(-60))
    bpy.context.collection.objects.link(so)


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
    t = st["t"]
    _set("sea", D["sea_map"].inputs["Location"], "default_value", (0.35 * t, 0.12 * t, 0.0), 1e-4)
    bx, by, bz, roll, pitch = st["boat"]
    _set("bl", D["boat"], "location", (bx, by, bz), 1e-4)
    _set("br", D["boat"], "rotation_euler", (roll, pitch, st["boat_yaw"]), 1e-4)
    _set("door", D["door"], "rotation_euler", (0, 0, -st["door"]), 1e-4)
    _set("swing", D["swing"], "rotation_euler", (0.09 * math.sin(t * 1.5), 0.06 * math.sin(t * 1.1 + 1.0), 0), 1e-4)
