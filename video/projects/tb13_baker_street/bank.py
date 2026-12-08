"""TaleBros #13 "The Bank Robbery Through a Tunnel": the 3D world (night, Baker Street, London, 1971).

Layout (metres, z up). A street runs along X: road y in [-14, 0], pavement y in [0, 3] (top z=0.15), building
facades at y=3. From west to east: SHOP (x -22..-14, "LE SAC"), RESTAURANT (-14..-2), BANK (-2..10; heavy front
door at x=4). UNDERGROUND (x -24..12, a dollhouse cut-away open toward the street at y=0): the shop's BASEMENT
(x -21.4..-15.4) with a coal-hole shaft up to the pavement, the TUNNEL (x -15..2.4) and the bank VAULT
(x 2.8..9.8, 26x9 safe-deposit boxes on its back wall, a round vault door on the east wall). Nothing here shows how
to dig or break anything: the tunnel simply exists. The RADIO ROOM is a small flat far away at x=RX.
build() needs bpy.
"""
import math, os, random

PAV_Z = 0.15
RX = 300.0                                  # the radio room's x offset
ROOF = {"shop": 12.4, "rest": 11.0, "bank": 13.5}
CAV_Z0, CAV_Z1 = -3.3, -0.3                 # cavity floor / ceiling
TUN_Z1 = -1.3
BASE_X = (-21.4, -15.4)
TUN_X = (-15.0, 2.4)
VAULT_X = (2.8, 9.8)
SHAFT = (-18.0, 1.0)                        # coal-hole in the pavement
NCOL, NROW = 26, 9
BOX_W = (VAULT_X[1] - VAULT_X[0] - 0.4) / NCOL
OPEN_T0, OPEN_DT = 15.6, 0.1                # vault boxes open one column after another


def sm(a, b, v):
    u = max(0.0, min(1.0, (v - a) / (b - a)))
    return u * u * (3 - 2 * u)


def build(seed=5):
    import bpy
    from mathutils import Vector
    from bkit import NB, Kit, MB, hexc, sign_png

    rnd = random.Random(seed)
    coll = bpy.context.collection
    K = Kit(coll)
    D = {"vcols": [], "lanterns": [], "reels": [], "hide_road": [], "covers": []}

    # ================================================================== materials
    def facade_mat(name, nx, ny, c1, c2, lit=0.55, glow=3.0, brick=True, sd=1.0, bscale=55.0):
        m, nb, b = K.mat(name, c1, 0.85)
        tc = nb.node("ShaderNodeTexCoord")
        sx = nb.node("ShaderNodeSeparateXYZ")
        nb.L.new(tc.outputs["UV"], sx.inputs[0])
        cx = nb.math("MULTIPLY", sx.outputs[0], float(nx))
        cy = nb.math("MULTIPLY", sx.outputs[1], float(ny))
        fx, fy = nb.math("FRACT", cx), nb.math("FRACT", cy)
        mask = nb.math("MULTIPLY",
                       nb.math("MULTIPLY", nb.math("GREATER_THAN", fx, 0.2), nb.math("LESS_THAN", fx, 0.8)),
                       nb.math("MULTIPLY", nb.math("GREATER_THAN", fy, 0.16), nb.math("LESS_THAN", fy, 0.8)))
        cb = nb.node("ShaderNodeCombineXYZ")
        nb.L.new(nb.math("FLOOR", cx), cb.inputs[0])
        nb.L.new(nb.math("FLOOR", cy), cb.inputs[1])
        cb.inputs[2].default_value = sd
        wn = nb.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        nb.L.new(cb.outputs[0], wn.inputs["Vector"])
        lit_m = nb.math("GREATER_THAN", wn.outputs["Value"], 1.0 - lit)
        cb2 = nb.node("ShaderNodeCombineXYZ")
        nb.L.new(nb.math("FLOOR", cx), cb2.inputs[0])
        nb.L.new(nb.math("FLOOR", cy), cb2.inputs[1])
        cb2.inputs[2].default_value = sd + 7.0
        wn2 = nb.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        nb.L.new(cb2.outputs[0], wn2.inputs["Vector"])
        tv = nb.math("GREATER_THAN", wn2.outputs["Value"], 0.86)
        ecol = nb.mix(tv, (1.0, 0.62, 0.28), (0.45, 0.65, 1.0))
        if brick:
            br = nb.node("ShaderNodeTexBrick")
            br.inputs["Color1"].default_value = (*c1, 1)
            br.inputs["Color2"].default_value = (*c2, 1)
            br.inputs["Mortar"].default_value = (0.08, 0.075, 0.07, 1)
            br.inputs["Scale"].default_value = bscale
            br.inputs["Mortar Size"].default_value = 0.02
            br.inputs["Brick Width"].default_value = 0.5
            br.inputs["Row Height"].default_value = 0.2
            nb.L.new(tc.outputs["UV"], br.inputs["Vector"])
            wall = br.outputs["Color"]
        else:
            nz = nb.noise(tc.outputs["UV"], 40.0, 6)
            wall = nb.ramp(nz[0], [(0.35, c1), (0.7, c2)])
        glass = nb.mix(lit_m, (0.012, 0.016, 0.03), (0.2, 0.12, 0.05))
        nb.L.new(nb.mix(mask, wall, glass), b.inputs["Base Color"])
        nb.L.new(ecol, b.inputs["Emission Color"])
        nb.L.new(nb.math("MULTIPLY", nb.math("MULTIPLY", mask, lit_m), glow), b.inputs["Emission Strength"])
        nb.L.new(nb.math("ADD", nb.math("MULTIPLY", mask, -0.75), 0.88), b.inputs["Roughness"])
        bp = nb.node("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.6
        bp.inputs["Distance"].default_value = 0.05
        nb.L.new(mask, bp.inputs["Height"])
        nb.L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m

    M = {}
    M["asphalt"] = K.noisy("asphalt", (0.022, 0.022, 0.026), (0.05, 0.05, 0.055), 3.0, 0.3, 0.1, 0.4, 0.6, "Object")
    M["pave"] = K.noisy("pave", (0.1, 0.1, 0.105), (0.17, 0.165, 0.16), 1.2, 0.5, 0.25, 0.35, 0.65, "Object")
    M["curb"] = K.noisy("curb", (0.2, 0.2, 0.2), (0.3, 0.29, 0.28), 4.0, 0.6, 0.2)
    M["stone"] = K.noisy("stone", hexc("#b9b2a3"), hexc("#d3ccbb"), 2.0, 0.8, 0.25, 0.3, 0.7)
    M["stone_d"] = K.noisy("stone_d", hexc("#6f6a60"), hexc("#8d877a"), 3.0, 0.85, 0.25)
    M["brick_d"] = K.noisy("brick_d", hexc("#4a2b25"), hexc("#5f3a30"), 20.0, 0.9, 0.3)
    M["roof"] = K.noisy("roof", (0.015, 0.015, 0.017), (0.035, 0.034, 0.036), 3.0, 0.9, 0.1)
    M["wood_d"] = K.noisy("wood_d", hexc("#2a1a10"), hexc("#3d2616"), 6.0, 0.5, 0.2, stretch=(1, 6, 1))
    M["wood"] = K.noisy("wood", hexc("#7a5330"), hexc("#a07446"), 5.0, 0.55, 0.2, stretch=(1, 8, 1))
    M["green"] = K.mat("green", hexc("#173d2b"), 0.35)[0]
    M["brass"] = K.mat("brass", hexc("#c9a24a"), 0.28, 1.0)[0]
    M["steel"] = K.noisy("steel", hexc("#6a707a"), hexc("#8a909a"), 8.0, 0.35, 0.1, metal=0.9)
    M["steel_d"] = K.noisy("steel_d", hexc("#3b3f46"), hexc("#50555e"), 8.0, 0.4, 0.1, metal=0.9)
    M["iron"] = K.mat("iron", hexc("#17181a"), 0.45, 0.9)[0]
    M["red"] = K.mat("red", hexc("#a31d1a"), 0.35)[0]
    M["rubber"] = K.mat("rubber", (0.01, 0.01, 0.012), 0.8)[0]
    M["glass_d"] = K.mat("glass_d", (0.01, 0.015, 0.03), 0.08)[0]
    M["soil"] = K.noisy("soil", hexc("#3a2a1d"), hexc("#5c4430"), 4.0, 0.95, 0.5, 0.35, 0.65, stretch=(1, 1, 3))
    M["soil_f"] = K.noisy("soil_f", hexc("#5a4a3c"), hexc("#8a7660"), 5.0, 0.95, 0.6, 0.3, 0.7, stretch=(1, 1, 4))
    M["plaster"] = K.noisy("plaster", hexc("#8d8576"), hexc("#a49c8a"), 3.0, 0.9, 0.2)
    M["canvas"] = K.noisy("canvas", hexc("#8a7a55"), hexc("#a89868"), 12.0, 0.95, 0.4)
    M["concrete"] = K.noisy("concrete", hexc("#4a4a48"), hexc("#615f5a"), 2.5, 0.9, 0.3)
    M["dark"] = K.mat("dark", (0.002, 0.002, 0.003), 0.9)[0]
    M["paper"] = K.mat("paper", hexc("#d9ceb0"), 0.8)[0]
    M["warmglow"], _e = K.emis("warmglow", (1.0, 0.62, 0.27), 8.0)
    M["sodium"], _e = K.emis("sodium", (1.0, 0.6, 0.22), 40.0)
    M["bluelamp"], D["blue_e"] = K.emis("bluelamp", (0.25, 0.5, 1.0), 0.0)
    M["lantern"], D["lant_e"] = K.emis("lantern", (1.0, 0.68, 0.32), 20.0)
    M["shopglow"], _e = K.emis("shopglow", (1.0, 0.7, 0.4), 1.1)
    M["restglow"], _e = K.emis("restglow", (1.0, 0.55, 0.25), 1.6)
    M["cityglow"], _e = K.emis("cityglow", (1.0, 0.75, 0.45), 4.0)
    M["busglow"], _e = K.emis("busglow", (1.0, 0.85, 0.55), 4.0)
    M["tapeglow"], _e = K.emis("dial", (1.0, 0.55, 0.15), 6.0)
    M["lampshade"], _e = K.emis("lampshade", (1.0, 0.75, 0.4), 12.0)

    sign_bank = sign_png("bank", "BANK", 1024, 192, (30, 28, 25), (212, 175, 90), size=150, border=(212, 175, 90))
    sign_shop = sign_png("lesac", "", 1024, 256, (22, 58, 40), (240, 226, 180), lines=["LE SAC", "LEATHER GOODS"], border=(212, 175, 90),
                         size=118)
    sign_rest = sign_png("rest", "RESTAURANT", 768, 160, (40, 12, 14), (255, 190, 90), border=(255, 190, 90), size=96,
                         font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    sign_bs = sign_png("bakerst", "", 512, 128, (240, 240, 232), (20, 20, 20), lines=["BAKER STREET NW1"], border=(20, 20, 20),
                       font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size=48)
    M["s_bank"], _ = K.image_mat("s_bank", sign_bank, emit=0.35, rough=0.4)
    M["s_shop"], _ = K.image_mat("s_shop", sign_shop, emit=0.5, rough=0.4)
    M["s_rest"], _ = K.image_mat("s_rest", sign_rest, emit=3.0, rough=0.4)
    M["s_bs"], _ = K.image_mat("s_bs", sign_bs, emit=0.3, rough=0.4)

    # ================================================================== ground
    mb = MB(K, "ground")
    mb.box(-140, 140, -14.0, 0.0, -0.06, 0.0, M["asphalt"])
    mb.box(-140, 140, 0.0, 3.0, -0.4, PAV_Z, M["pave"])
    mb.box(-140, 140, -0.04, 0.0, -0.4, PAV_Z, M["curb"])
    mb.box(-140, 140, -17.0, -14.0, -0.4, PAV_Z, M["pave"])
    mb.box(-140, 140, -14.04, -14.0, -0.4, PAV_Z, M["curb"])
    for o in mb.build():
        D["hide_road"].append(o) if "asphalt" in o.name else None
    # road markings: double yellow lines at the kerbs, white dashes in the middle
    ym, _e = K.emis("yellow", (0.8, 0.6, 0.1), 0.12)
    wm, _e = K.emis("whiteline", (0.7, 0.7, 0.7), 0.12)
    mk = MB(K, "marks")
    for yy in (-0.35, -0.55):
        mk.box(-140, 140, yy - 0.04, yy + 0.04, 0.0, 0.012, ym)
    for k in range(-30, 31):
        mk.box(k * 4.0, k * 4.0 + 2.0, -7.05, -6.95, 0.0, 0.012, wm)
    mk.build()

    # ================================================================== buildings (street side)
    BLD = [  # x0, x1, height, style
        (-58, -46, 13.0, "r1"), (-46, -34, 14.0, "r2"), (-34, -22, 12.0, "c1"),
        (-22, -14, ROOF["shop"], "shop"), (-14, -2, ROOF["rest"], "rest"), (-2, 10, ROOF["bank"], "bank"),
        (10, 22, 12.8, "r3"), (22, 34, 14.5, "c2"), (34, 46, 11.0, "r1"), (46, 58, 13.5, "r2"),
    ]
    FM = {
        "r1": facade_mat("f_r1", 4, 4, hexc("#6b3d2e"), hexc("#7d4b38"), 0.5, 1.2, True, 1.0),
        "r2": facade_mat("f_r2", 4, 4, hexc("#5c3a33"), hexc("#704840"), 0.45, 1.2, True, 2.0),
        "r3": facade_mat("f_r3", 4, 4, hexc("#6e4a35"), hexc("#835a40"), 0.55, 1.2, True, 3.0),
        "c1": facade_mat("f_c1", 4, 4, hexc("#8d8573"), hexc("#a39a85"), 0.5, 1.28, False, 4.0),
        "c2": facade_mat("f_c2", 4, 5, hexc("#7e776a"), hexc("#948c7b"), 0.5, 1.28, False, 5.0),
        "shop": facade_mat("f_shop", 3, 2, hexc("#5a3328"), hexc("#6d3f31"), 0.55, 1.2, True, 6.0),
        "rest": facade_mat("f_rest", 4, 2, hexc("#8f866f"), hexc("#a49a82"), 0.6, 1.28, False, 7.0),
        "bank": facade_mat("f_bank", 4, 2, hexc("#9d9684"), hexc("#b5ae9b"), 0.45, 0.96, False, 8.0),
    }
    GF = {"shop": 4.6, "rest": 4.4, "bank": 6.4}            # ground-floor height (own geometry)
    fb = MB(K, "facades")
    body = MB(K, "bodies")
    trim = MB(K, "trim")
    roofm = MB(K, "roofs")
    for (x0, x1, h, st) in BLD:
        g0 = GF.get(st, 0.0)
        nf = FM[st]
        z0 = g0 if g0 else 0.15
        fb.quad((x0, 3.0, z0), (x1, 3.0, z0), (x1, 3.0, h), (x0, 3.0, h), nf)
        body.box(x0, x1, 3.02, 17.0, 0.0, h, M["brick_d"])
        roofm.box(x0, x1, 3.0, 17.0, h, h + 0.12, M["roof"])
        # cornice + storey bands + pilasters
        trim.box(x0 - 0.05, x1 + 0.05, 2.78, 3.1, h - 0.45, h + 0.1, M["stone"] if st in ("bank", "rest", "c1", "c2") else M["stone_d"])
        trim.box(x0, x0 + 0.35, 2.9, 3.1, 0.15, h, M["stone_d"])
        trim.box(x1 - 0.35, x1, 2.9, 3.1, 0.15, h, M["stone_d"])
        band = g0 if g0 else 3.7
        zz = band
        while zz < h - 1.0:
            trim.box(x0, x1, 2.92, 3.08, zz - 0.12, zz + 0.12, M["stone_d"])
            zz += (h - band) / (3 if st in ("shop", "rest", "bank") else 3)
        # parapet
        roofm.box(x0, x1, 3.0, 3.3, h, h + 0.9, M["stone_d"])
        roofm.box(x0, x1, 16.7, 17.0, h, h + 0.6, M["brick_d"])
        # chimney stacks
        for cxp in (x0 + (x1 - x0) * 0.3, x0 + (x1 - x0) * 0.7):
            roofm.box(cxp - 0.6, cxp + 0.6, 12.0, 13.0, h, h + 2.2, M["brick_d"])
            for k in range(3):
                K.prim("cylinder", "pot", (cxp - 0.35 + 0.35 * k, 12.5, h + 2.55), M["red"], scale=(0.14, 0.14, 0.35), vertices=10)
    fb.build()
    body.build()
    trim.build()
    roofm.build()

    # ---------------------------------------------------------------- hero ground floors
    g = MB(K, "hero")
    # ---- SHOP (LE SAC): plinth, display window, door, sign
    g.box(-22.0, -14.0, 2.86, 3.1, 0.15, 0.7, M["stone_d"])
    g.box(-22.0, -21.5, 2.86, 3.1, 0.15, GF["shop"], M["stone_d"])
    g.box(-14.5, -14.0, 2.86, 3.1, 0.15, GF["shop"], M["stone_d"])
    g.box(-22.0, -14.0, 2.86, 3.1, 3.5, 3.6, M["stone_d"])
    g.box(-21.5, -16.7, 3.0, 3.06, 0.7, 3.5, M["shopglow"])                 # lit window (display behind glass)
    for k in range(5):
        xx = -21.5 + k * 1.2
        g.box(xx, xx + 0.08, 2.96, 3.1, 0.7, 3.5, M["wood_d"])
    g.box(-21.5, -16.7, 2.96, 3.1, 0.64, 0.74, M["wood_d"])
    g.box(-21.5, -16.7, 2.96, 3.1, 3.42, 3.52, M["wood_d"])
    g.box(-16.7, -14.5, 3.0, 3.1, 0.15, 3.5, M["wood_d"])                  # door
    g.box(-16.4, -14.8, 3.04, 3.12, 0.5, 3.3, M["shopglow"])
    g.box(-15.0, -14.9, 3.1, 3.2, 1.5, 1.7, M["brass"])
    g.quad((-21.8, 2.80, 3.65), (-14.2, 2.80, 3.65), (-14.2, 2.80, 4.55), (-21.8, 2.80, 4.55), M["s_shop"])
    # display bags in the window
    for k in range(6):
        xx = -21.0 + k * 0.85 + rnd.uniform(-0.1, 0.1)
        g.box(xx, xx + 0.5, 3.3, 3.8, 0.7, 0.7 + rnd.uniform(0.4, 0.9), M["wood"])
    # ---- RESTAURANT: windows, awning, sign
    g.box(-14.0, -2.0, 2.86, 3.1, 0.15, 0.6, M["stone_d"])
    g.box(-13.4, -2.6, 3.0, 3.06, 0.6, 3.3, M["restglow"])
    for k in range(7):
        xx = -13.4 + k * 1.8
        g.box(xx, xx + 0.1, 2.96, 3.1, 0.6, 3.3, M["wood_d"])
    g.box(-13.4, -2.6, 2.96, 3.1, 0.55, 0.65, M["wood_d"])
    g.box(-13.4, -2.6, 2.96, 3.1, 3.25, 3.35, M["wood_d"])
    stripes = K.noisy("awning", hexc("#c0332a"), hexc("#efe6d6"), 1.0, 0.8, 0.0)
    nb = NB(stripes)
    nb.N.remove([n for n in nb.N if n.type == "TEX_NOISE"][0])
    tcs = nb.node("ShaderNodeTexCoord")
    sxs = nb.sep(tcs.outputs["Object"])
    stripe = nb.math("GREATER_THAN", nb.math("FRACT", nb.math("MULTIPLY", sxs[0], 1.3)), 0.5)
    nb.L.new(nb.mix(stripe, hexc("#b72f27"), hexc("#efe6d6")), nb.bsdf().inputs["Base Color"])
    g.build()
    # awning: slanted quad strip + valance
    a0, a1 = (-13.8, 2.9, 3.9), (-2.2, 2.9, 3.9)
    a2, a3 = (-2.2, 1.2, 3.1), (-13.8, 1.2, 3.1)
    aw = MB(K, "awning")
    aw.quad(a0, a1, a2, a3, stripes)
    aw.build()
    aw2 = MB(K, "awningf")
    aw2.box(-13.8, -2.2, 1.12, 1.2, 2.7, 3.1, stripes)
    aw2.build()
    rs = MB(K, "restsign")
    rs.quad((-9.4, 2.78, 4.05), (-6.6, 2.78, 4.05), (-6.6, 2.78, 4.4), (-9.4, 2.78, 4.4), M["s_rest"])
    rs.build()
    # ---- BANK: columns, door + gate, steps, windows, sign
    g = MB(K, "bank_hero")
    g.box(-2.0, 10.0, 2.7, 3.1, 0.15, 0.8, M["stone"])
    g.box(-2.0, 10.0, 2.7, 3.1, 5.9, 6.4, M["stone"])
    g.box(2.0, 6.0, 2.82, 3.1, 4.2, 6.4, M["stone"])
    g.quad((2.2, 2.78, 5.0), (5.8, 2.78, 5.0), (5.8, 2.78, 5.8), (2.2, 2.78, 5.8), M["s_bank"])
    g.box(2.9, 5.1, 3.0, 3.2, 0.45, 4.0, M["green"])                       # oak doors
    g.box(3.95, 4.05, 2.96, 3.2, 0.45, 4.0, M["brass"])
    for xx in (3.5, 4.5):
        g.box(xx - 0.07, xx + 0.07, 2.9, 3.0, 1.7, 2.1, M["brass"])
    g.box(2.0, 3.0, 3.0, 3.2, 0.45, 4.2, M["stone"])
    g.box(5.0, 6.0, 3.0, 3.2, 0.45, 4.2, M["stone"])
    g.box(2.8, 5.2, 3.0, 3.22, 3.95, 4.3, M["stone"])
    for k in range(14):                                                      # iron gate: closed, locked
        xx = 2.9 + k * 0.17
        g.box(xx, xx + 0.04, 2.7, 2.74, 0.45, 3.9, M["iron"])
    g.box(2.9, 5.2, 2.69, 2.75, 0.45, 0.55, M["iron"])
    g.box(2.9, 5.2, 2.69, 2.75, 3.85, 3.95, M["iron"])
    g.box(2.9, 5.2, 2.69, 2.75, 2.1, 2.2, M["iron"])
    g.box(4.7, 4.9, 2.62, 2.75, 2.0, 2.3, M["brass"])                       # padlock
    for k, (zz, wd) in enumerate(((0.15, 0.4), (0.15, 0.4))):               # steps
        pass
    g.box(2.2, 5.8, 2.2, 3.0, 0.15, 0.3, M["stone"])
    g.box(2.4, 5.6, 2.45, 3.0, 0.3, 0.45, M["stone"])
    for xx in (2.0, 6.0):                                                   # columns
        K.prim("cylinder", "col", (xx, 2.95, 3.2), M["stone"], scale=(0.34, 0.34, 3.05), vertices=24)
        g.box(xx - 0.5, xx + 0.5, 2.45, 3.45, 6.2, 6.4, M["stone"])
    for (wx0, wx1) in ((-1.0, 1.2), (6.9, 9.1)):                            # barred windows
        g.box(wx0 - 0.15, wx1 + 0.15, 2.9, 3.1, 1.3, 1.5, M["stone"])
        g.box(wx0, wx1, 3.0, 3.06, 1.5, 4.6, M["glass_d"])
        g.box(wx0, wx1, 3.0, 3.06, 1.5, 4.6, M["shopglow"]) if False else None
        for k in range(8):
            xx = wx0 + 0.1 + k * (wx1 - wx0 - 0.2) / 7
            g.box(xx, xx + 0.05, 2.85, 2.9, 1.5, 4.6, M["iron"])
        g.box(wx0, wx1, 2.84, 2.92, 3.0, 3.06, M["iron"])
    g.build()
    # lanterns beside the door
    for xx in (2.45, 5.55):
        K.prim("cylinder", "lpost", (xx, 2.5, 1.0), M["iron"], scale=(0.07, 0.07, 1.0), vertices=10)
        K.prim("uv_sphere", "lant", (xx, 2.5, 2.2), M["warmglow"], scale=(0.2, 0.2, 0.28), segments=14, ring_count=8)
        K.light("lantl", "POINT", (xx, 2.3, 2.1), 90, (1.0, 0.65, 0.3), 0.15)

    # ================================================================== street furniture
    def lamp(x, y, flip=1):
        K.prim("cylinder", "lamp_pole", (x, y, 3.3), M["iron"], scale=(0.09, 0.09, 3.3), vertices=10)
        K.prim("cylinder", "lamp_arm", (x, y - flip * 0.6, 6.5), M["iron"], rot=(math.pi / 2, 0, 0), scale=(0.05, 0.05, 0.7), vertices=8)
        K.prim("uv_sphere", "lamp_head", (x, y - flip * 1.2, 6.45), M["sodium"], scale=(0.45, 0.3, 0.14), segments=12, ring_count=6)
        K.light("lamp_l", "POINT", (x, y - flip * 1.2, 6.2), 5500, (1.0, 0.6, 0.26), 0.3)
    for x in (-52, -36, -20, -4, 12, 28, 44):
        lamp(x, 0.45, 1)
    for x in (-44, -28, -12, 4, 20, 36, 52):
        lamp(x, -14.45, -1)

    # phone box + post box
    pb = MB(K, "phonebox")
    pb.box(13.0, 14.0, 0.7, 1.7, 0.15, 2.6, M["red"])
    pb.box(13.08, 13.92, 0.62, 0.72, 0.5, 2.4, M["shopglow"])
    pb.box(12.95, 14.05, 0.65, 1.75, 2.6, 2.75, M["red"])
    pb.build()
    K.prim("cylinder", "postbox", (-26.0, 0.9, 0.75), M["red"], scale=(0.28, 0.28, 0.6), vertices=16)
    # street sign on the bank corner
    ss = MB(K, "streetsign")
    ss.quad((10.3, 2.5, 3.2), (11.3, 2.5, 3.2), (11.3, 2.5, 3.5), (10.3, 2.5, 3.5), M["s_bs"])
    ss.build()

    def car(x, y, col, yaw=0.0):
        cm = K.mat("car%d" % int(x * 10 + y), hexc(col), 0.25, 0.3)[0]
        o = K.prim("cube", "car", (x, y, 0.55), cm, scale=(1.9, 0.82, 0.4), smooth=False)
        c2 = K.prim("cube", "cabin", (x - 0.2, y, 1.05), cm, scale=(1.0, 0.72, 0.28), smooth=False)
        gl = K.prim("cube", "cabin_g", (x - 0.2, y, 1.07), M["glass_d"], scale=(1.03, 0.74, 0.2), smooth=False)
        for dx in (-1.25, 1.25):
            for dy in (-0.82, 0.82):
                K.prim("cylinder", "wheel", (x + dx, y + dy, 0.3), M["rubber"], rot=(math.pi / 2, 0, 0), scale=(0.3, 0.3, 0.1), vertices=14)
        return o
    car(-9.0, -2.3, "#2e4a63")
    car(17.0, -2.1, "#6b2b2b")
    car(-29.0, -2.4, "#3d5a44")
    car(32.0, -2.2, "#8a8574")
    # double-decker bus (animated along x)
    bus_root = K.empty("bus", (-200, -9.0, 0))
    bm = K.mat("bus_red", hexc("#b3201b"), 0.3, 0.2)[0]
    for (nm, loc, sc, mt) in (("b_low", (0, 0, 1.0), (4.6, 1.25, 0.9), bm), ("b_up", (0, 0, 2.55), (4.6, 1.25, 0.62), bm)):
        o = K.prim("cube", nm, loc, mt, scale=sc, smooth=False)
        o.parent = bus_root
    for (zz, hh) in ((1.15, 0.28), (2.6, 0.3)):
        o = K.prim("cube", "b_win", (0, -1.27, zz), M["busglow"], scale=(4.3, 0.02, hh), smooth=False)
        o.parent = bus_root
        o2 = K.prim("cube", "b_win2", (0, 1.27, zz), M["busglow"], scale=(4.3, 0.02, hh), smooth=False)
        o2.parent = bus_root
    for dx in (-3.0, 3.0):
        for dy in (-1.1, 1.1):
            o = K.prim("cylinder", "b_wh", (dx, dy, 0.5), M["rubber"], rot=(math.pi / 2, 0, 0), scale=(0.5, 0.5, 0.15), vertices=14)
            o.parent = bus_root
    D["bus"] = bus_root
    # police car (animated)
    pol = K.empty("polcar", (-200, -4.0, 0))
    pm = K.mat("pol_body", hexc("#1b2230"), 0.25, 0.3)[0]
    pw = K.mat("pol_white", hexc("#d8d8d2"), 0.3, 0.2)[0]
    for (nm, loc, sc, mt) in (("p1", (0, 0, 0.62), (2.2, 0.9, 0.4), pm), ("p2", (-0.2, 0, 1.12), (1.2, 0.8, 0.3), pm),
                              ("p3", (0, 0, 0.62), (2.22, 0.92, 0.15), pw)):
        o = K.prim("cube", nm, loc, mt, scale=sc, smooth=False)
        o.parent = pol
    for dx in (-1.4, 1.4):
        for dy in (-0.9, 0.9):
            o = K.prim("cylinder", "pw", (dx, dy, 0.32), M["rubber"], rot=(math.pi / 2, 0, 0), scale=(0.32, 0.32, 0.1), vertices=14)
            o.parent = pol
    lamp_o = K.prim("uv_sphere", "polamp", (-0.2, 0, 1.55), M["bluelamp"], scale=(0.18, 0.4, 0.1), segments=10, ring_count=6)
    lamp_o.parent = pol
    pl = K.light("polblue", "POINT", (-0.2, 0, 1.8), 0, (0.2, 0.45, 1.0), 0.2)
    pl.parent = pol
    D["pol"], D["pol_l"] = pol, pl

    # ================================================================== distant city + sky
    city = MB(K, "city")
    cmat = facade_mat("f_city", 10, 14, hexc("#3a3030"), hexc("#4a3c38"), 0.45, 2.6, False, 9.0)
    for k in range(120):
        ang = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(110, 520)
        cx_, cy_ = r * math.cos(ang), r * math.sin(ang)
        if abs(cy_) < 30 and abs(cx_) < 110:
            continue
        w, d_, hh = rnd.uniform(14, 40), rnd.uniform(14, 40), rnd.uniform(14, 60)
        city.box(cx_ - w / 2, cx_ + w / 2, cy_ - d_ / 2, cy_ + d_ / 2, -0.1, hh, cmat)
    city.build()
    # opposite side of the street (lower, mostly silhouette + lit windows)
    opp = MB(K, "opp")
    ofm = facade_mat("f_opp", 5, 4, hexc("#4d3a33"), hexc("#5d463d"), 0.5, 1.2, True, 10.0)
    ofb = MB(K, "oppf")
    for (x0, x1, h) in ((-70, -52, 12), (-52, -34, 10), (-34, -16, 13), (-16, 4, 11), (4, 22, 14), (22, 40, 10), (40, 58, 12), (58, 76, 13)):
        ofb.quad((x1, -17.0, 0.15), (x0, -17.0, 0.15), (x0, -17.0, h), (x1, -17.0, h), ofm)
        opp.box(x0, x1, -34.0, -16.98, 0.0, h, M["brick_d"])
        opp.box(x0, x1, -34.0, -16.0, h, h + 0.1, M["roof"])
    opp.build()
    ofb.build()
    ground = K.prim("plane", "city_ground", (0, 0, -0.5), M["asphalt"], scale=(1200, 1200, 1), smooth=False)
    D["hide_road"].append(ground)
    D["secfill"] = K.light("secfill", "AREA", (-4.0, -7.0, -1.0), 0, (0.62, 0.72, 1.0), 26.0, rot=(math.pi / 2, 0, 0))

    # sky: dark blue with an orange city glow on the horizon
    w = bpy.context.scene.world or bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    wn_ = NB(w)
    bgn = w.node_tree.nodes["Background"]
    tcw = wn_.node("ShaderNodeTexCoord")
    sw = wn_.sep(tcw.outputs["Generated"])
    zr = wn_.ramp(wn_.math("MULTIPLY", wn_.math("ADD", sw[2], -0.5), 2.0, clamp=True), [(0.0, (0.1, 0.06, 0.045)), (0.5, (0.015, 0.02, 0.05)), (1.0, (0.004, 0.007, 0.02))])
    wn_.L.new(zr, bgn.inputs["Color"])
    bgn.inputs["Strength"].default_value = 1.0

    build_underground(K, M, D, rnd, NB, MB)
    build_radio(K, M, D, rnd, NB, MB)
    return D


# ======================================================================================= underground
def build_underground(K, M, D, rnd, NB, MB):
    import bpy
    # ---- section face (y=0): soil everywhere except the cavity mouths
    cav = [  # x0, x1, z0, z1, depth
        (BASE_X[0], BASE_X[1], CAV_Z0, CAV_Z1, 8.0),
        (TUN_X[0], TUN_X[1], CAV_Z0, TUN_Z1, 2.8),
        (VAULT_X[0], VAULT_X[1], CAV_Z0, CAV_Z1, 7.0),
        (SHAFT[0] - 0.5, SHAFT[0] + 0.5, CAV_Z1, 0.15, 1.5),
    ]
    XS = sorted({-30.0, 20.0} | {c[0] for c in cav} | {c[1] for c in cav})
    ZS = sorted({-6.0, 0.15} | {c[2] for c in cav} | {c[3] for c in cav})
    face = MB(K, "section")
    for i in range(len(XS) - 1):
        for j in range(len(ZS) - 1):
            xa, xb, za, zb = XS[i], XS[i + 1], ZS[j], ZS[j + 1]
            xm, zm = (xa + xb) / 2, (za + zb) / 2
            if any(c[0] < xm < c[1] and c[2] < zm < c[3] for c in cav):
                continue
            face.box(xa, xb, -0.0, 0.5, za, zb, M["soil_f"])
    face.build()
    # soil mass behind/around everything (so the section looks solid from above too): back + sides + bottom
    # ---- cavity shells (walls inside the soil; the front stays open)
    sh = MB(K, "shells")
    t = 0.25
    # basement
    x0, x1 = BASE_X
    sh.box(x0, x1, 0.0, 8.0, CAV_Z0 - t, CAV_Z0, M["concrete"])
    sh.box(x0, x1, 0.0, 8.0, CAV_Z1, CAV_Z1 + t, M["wood_d"])
    sh.box(x0, x1, 8.0, 8.0 + t, CAV_Z0, CAV_Z1, M["plaster"])
    sh.box(x0 - t, x0, 0.0, 8.0, CAV_Z0, CAV_Z1, M["plaster"])
    # wall between basement and tunnel with a doorway (z up to -1.3)
    sh.box(BASE_X[1], TUN_X[0], 0.0, 2.8, TUN_Z1, CAV_Z1, M["plaster"])
    sh.box(BASE_X[1], TUN_X[0], 2.8, 8.0, CAV_Z0, CAV_Z1, M["plaster"])
    sh.box(BASE_X[1], TUN_X[0], 0.0, 2.8, CAV_Z0, CAV_Z0 + 0.05, M["concrete"])
    # tunnel
    x0, x1 = TUN_X
    sh.box(x0, x1, 0.0, 2.8, CAV_Z0 - t, CAV_Z0, M["soil"])
    sh.box(x0, x1, 0.0, 2.8, TUN_Z1, TUN_Z1 + t, M["wood_d"])
    sh.box(x0, x1, 2.8, 2.8 + t, CAV_Z0, TUN_Z1, M["wood_d"])
    sh.box(BASE_X[1], x1 + 0.4, 0.0, 2.8, CAV_Z0, CAV_Z0 + 0.06, M["wood"])        # floor boards
    # timber props every 2.2 m (posts + beams) -- plain supports, nothing technical
    for k in range(8):
        xx = TUN_X[0] + 1.0 + k * 2.1
        sh.box(xx, xx + 0.14, 0.15, 0.3, CAV_Z0, TUN_Z1, M["wood"])
        sh.box(xx, xx + 0.14, 2.5, 2.65, CAV_Z0, TUN_Z1, M["wood"])
        sh.box(xx, xx + 0.14, 0.15, 2.65, TUN_Z1 - 0.14, TUN_Z1, M["wood"])
    # vault: steel lining, floor, ceiling, back wall with boxes, left wall with a rough opening, right wall + round door
    v0, v1 = VAULT_X
    sh.box(v0 - 0.4, v1 + 0.3, 0.0, 7.0, CAV_Z0 - t, CAV_Z0, M["steel_d"])
    sh.box(v0 - 0.4, v1 + 0.3, 0.0, 7.0, CAV_Z1, CAV_Z1 + t, M["steel_d"])
    sh.box(v0 - 0.4, v1 + 0.3, 7.0, 7.3, CAV_Z0, CAV_Z1, M["steel"])
    sh.box(v1, v1 + 0.3, 0.0, 7.0, CAV_Z0, CAV_Z1, M["steel"])
    wl0, wl1 = v0 - 0.4, v0                                                   # left wall (opening z -2.9..-1.2, y 0.4..2.4)
    sh.box(wl0, wl1, 0.0, 7.0, CAV_Z0, -2.9, M["steel"])
    sh.box(wl0, wl1, 0.0, 7.0, -1.2, CAV_Z1, M["steel"])
    sh.box(wl0, wl1, 0.0, 0.4, -2.9, -1.2, M["steel"])
    sh.box(wl0, wl1, 2.4, 7.0, -2.9, -1.2, M["steel"])
    for k in range(9):                                                        # rubble around the opening
        sh.box(wl0 - 0.5 + rnd.uniform(0, 0.9), wl0 - 0.2 + rnd.uniform(0, 1.0), 0.5 + rnd.uniform(0, 1.8), 0.9 + rnd.uniform(0, 1.6),
               CAV_Z0, CAV_Z0 + rnd.uniform(0.1, 0.3), M["concrete"])
    # round vault door on the right wall (closed): disc + wheel
    vd = K.prim("cylinder", "vaultdoor", (v1 - 0.1, 3.5, -1.8), M["steel"], rot=(0, math.pi / 2, 0), scale=(1.15, 1.15, 0.22), vertices=40)
    K.prim("torus", "vd_ring", (v1 - 0.3, 3.5, -1.8), M["brass"], rot=(0, math.pi / 2, 0), major_radius=1.0, minor_radius=0.06)
    K.prim("torus", "vd_wheel", (v1 - 0.45, 3.5, -1.8), M["brass"], rot=(0, math.pi / 2, 0), major_radius=0.35, minor_radius=0.04)
    sh.build()
    # ---- safe deposit boxes on the vault back wall
    ym = 6.95
    fr = MB(K, "boxframes")
    x_start = v0 + 0.2
    z_start = -3.0
    bh = 0.26
    for c in range(NCOL):
        for r in range(NROW):
            fr.box(x_start + c * BOX_W, x_start + (c + 1) * BOX_W, ym - 0.04, ym + 0.02, z_start + r * bh, z_start + (r + 1) * bh, M["dark"])
    fr.box(x_start - 0.05, x_start + NCOL * BOX_W + 0.05, ym - 0.05, ym - 0.02, z_start + NROW * bh, z_start + NROW * bh + 0.06, M["steel"])
    fr.box(x_start - 0.05, x_start + NCOL * BOX_W + 0.05, ym - 0.05, ym - 0.02, z_start - 0.06, z_start, M["steel"])
    fr.build()
    for c in range(NCOL):
        cl, op = MB(K, f"vc{c}"), MB(K, f"vo{c}")
        for r in range(NROW):
            xa = x_start + c * BOX_W
            za = z_start + r * bh
            cl.box(xa + 0.015, xa + BOX_W - 0.015, ym - 0.07, ym - 0.04, za + 0.015, za + bh - 0.015, M["brass"])
            cl.box(xa + BOX_W / 2 - 0.02, xa + BOX_W / 2 + 0.02, ym - 0.09, ym - 0.07, za + bh / 2 - 0.02, za + bh / 2 + 0.02, M["steel"])
            # open: the little door swings toward the camera, hinged on its left edge
            op.box(xa + 0.015, xa + 0.035, ym - 0.3, ym - 0.04, za + 0.015, za + bh - 0.015, M["brass"])
        D["vcols"].append((cl.build()[0], op.build()[0]))
    # ---- props: lanterns, crates, sacks
    for k, (xx, zz, y_) in enumerate([(-19.0, CAV_Z1 - 0.35, 3.0), (-11.0, TUN_Z1 - 0.3, 1.4), (-5.0, TUN_Z1 - 0.3, 1.4),
                                      (0.5, TUN_Z1 - 0.3, 1.4), (4.2, CAV_Z1 - 0.4, 3.0), (8.0, CAV_Z1 - 0.4, 3.0)]):
        K.prim("uv_sphere", "lant", (xx, y_, zz), M["lantern"], scale=(0.12, 0.12, 0.16), segments=12, ring_count=6)
        L_ = K.light("lantl", "POINT", (xx, y_ - 0.2, zz), 160, (1.0, 0.68, 0.34), 0.12)
        D["lanterns"].append((L_, rnd.uniform(0, 6.28)))
    # fill lights so the section reads: soft warm area facing into each cavity from the front
    for (xx, zz) in ((-18.4, -1.8), (-6.0, -2.4), (6.3, -1.8)):
        K.light("fill", "AREA", (xx, -0.6, zz), 400, (1.0, 0.72, 0.45), 4.0, rot=(math.pi / 2, 0, 0))
    K.light("vaultl", "AREA", (6.3, 3.5, -0.6), 900, (1.0, 0.86, 0.62), 5.0)
    K.light("vaultb", "AREA", (6.3, 4.5, -1.8), 500, (1.0, 0.8, 0.55), 4.0, rot=(-math.pi / 2, 0, 0))
    mb = MB(K, "crates")
    for k in range(7):
        xx = BASE_X[0] + 0.5 + rnd.uniform(0, 5)
        yy = 4.0 + rnd.uniform(0, 3.5)
        mb.box(xx, xx + 0.7, yy, yy + 0.6, CAV_Z0, CAV_Z0 + rnd.uniform(0.5, 0.9), M["wood"])
    for k in range(5):
        xx = TUN_X[0] + 1.2 + rnd.uniform(0, 15)
        mb.box(xx, xx + 0.5, 2.0, 2.5, CAV_Z0, CAV_Z0 + 0.45, M["canvas"])
    mb.build()
    # tunnel front covers (for in-tunnel shots): shown only when the camera is inside
    cv = MB(K, "covers")
    cv.box(TUN_X[0], TUN_X[1], -0.05, 0.0, CAV_Z0, TUN_Z1, M["soil_f"])
    cv.box(BASE_X[0], BASE_X[1], -0.05, 0.0, CAV_Z0, CAV_Z1, M["plaster"])
    cv.box(VAULT_X[0] - 0.4, VAULT_X[1] + 0.3, -0.05, 0.0, CAV_Z0, CAV_Z1, M["steel"])
    D["covers"] = cv.build()
    # shop interior (above the basement): floor, back wall, counter, shelves, empty -- the street seen through the window
    si = MB(K, "shop_in")
    si.box(-22.0, -14.0, 3.1, 10.0, 0.0, 0.15, M["wood"])
    si.box(-22.0, -14.0, 10.0, 10.2, 0.15, 4.6, M["plaster"])
    si.box(-22.0, -21.8, 3.1, 10.0, 0.15, 4.6, M["plaster"])
    si.box(-14.2, -14.0, 3.1, 10.0, 0.15, 4.6, M["plaster"])
    si.box(-22.0, -14.0, 3.1, 10.0, 4.6, 4.8, M["plaster"])
    si.box(-21.8, -21.0, 7.5, 9.9, 0.15, 3.2, M["wood_d"])                 # shelves
    for k in range(4):
        si.box(-21.8, -21.0, 7.5, 9.9, 0.15 + k * 0.8, 0.22 + k * 0.8, M["wood"])
    si.box(-17.5, -15.0, 7.6, 8.4, 0.15, 1.0, M["wood_d"])                 # counter
    si.build()
    K.light("shoplamp", "POINT", (-18.0, 6.5, 3.9), 200, (1.0, 0.75, 0.45), 0.4)


# ======================================================================================= radio room
def build_radio(K, M, D, rnd, NB, MB):
    import bpy
    r = MB(K, "radio_room")
    x0, x1, y0, y1, h = RX, RX + 4.4, 0.0, 3.8, 2.7
    wp = K.noisy("wallpaper", (0.2, 0.12, 0.07), (0.28, 0.17, 0.1), 40.0, 0.9, 0.2, stretch=(1, 0.05, 0.3))
    r.box(x0, x1, y0, y1, -0.1, 0.0, M["wood_d"])
    r.box(x0, x1, y0, y1, h, h + 0.1, M["plaster"])
    r.box(x0 - 0.1, x0, y0, y1, 0.0, h, wp)
    r.box(x1, x1 + 0.1, y0, y1, 0.0, h, wp)
    r.box(x0, x1, y0 - 0.1, y0, 0.0, h, wp)
    # back wall with window x 1.1..3.3 (z 0.9..2.2)
    r.box(x0, x0 + 1.1, y1, y1 + 0.1, 0.0, h, wp)
    r.box(x0 + 3.3, x1, y1, y1 + 0.1, 0.0, h, wp)
    r.box(x0 + 1.1, x0 + 3.3, y1, y1 + 0.1, 0.0, 0.9, wp)
    r.box(x0 + 1.1, x0 + 3.3, y1, y1 + 0.1, 2.2, h, wp)
    r.box(x0 + 1.05, x0 + 3.35, y1 - 0.06, y1, 0.86, 0.94, M["wood_d"])
    r.box(x0 + 2.18, x0 + 2.22, y1 - 0.06, y1, 0.9, 2.2, M["wood_d"])
    # desk, radio rig, lamp, phone, recorder
    r.box(x0 + 0.7, x0 + 3.7, y1 - 0.9, y1 - 0.1, 0.0, 0.06, M["wood_d"])
    r.box(x0 + 0.7, x0 + 3.7, y1 - 0.9, y1 - 0.1, 0.72, 0.78, M["wood"])
    for xx in (0.75, 3.6):
        r.box(x0 + xx, x0 + xx + 0.1, y1 - 0.85, y1 - 0.15, 0.0, 0.72, M["wood_d"])
    r.box(x0 + 1.0, x0 + 2.1, y1 - 0.75, y1 - 0.3, 0.78, 1.18, M["steel_d"])            # the radio set
    r.box(x0 + 1.1, x0 + 2.0, y1 - 0.77, y1 - 0.75, 0.9, 1.1, M["tapeglow"])           # glowing dial window
    for k in range(4):
        K.prim("cylinder", "knob", (x0 + 1.2 + k * 0.22, y1 - 0.77, 0.84), M["brass"], rot=(math.pi / 2, 0, 0), scale=(0.04, 0.04, 0.02), vertices=10)
    r.box(x0 + 2.4, x0 + 3.3, y1 - 0.8, y1 - 0.3, 0.78, 1.0, M["steel"])                 # tape recorder
    r.box(x0 + 3.45, x0 + 3.55, y1 - 0.6, y1 - 0.5, 0.78, 1.15, M["iron"])
    r.box(x0 + 3.3, x0 + 3.7, y1 - 0.62, y1 - 0.48, 1.12, 1.18, M["iron"])
    r.box(x0 + 0.8, x0 + 1.0, y1 - 0.6, y1 - 0.4, 0.78, 0.86, M["dark"])                   # phone base
    r.build()
    for k, xx in enumerate((x0 + 2.58, x0 + 3.08)):                                       # tape reels
        reel = K.prim("cylinder", "reel", (xx, y1 - 0.8, 0.92), M["brass"], rot=(math.pi / 2, 0, 0), scale=(0.12, 0.12, 0.015), vertices=20)
        sp = K.prim("cube", "spoke", (xx, y1 - 0.815, 0.92), M["dark"], scale=(0.1, 0.01, 0.014), smooth=False)
        sp.parent = reel
        sp.location = (0, -0.0, -1.0)
        D["reels"].append(reel)
    K.prim("uv_sphere", "ph", (x0 + 0.9, y1 - 0.5, 0.9), M["dark"], scale=(0.09, 0.09, 0.05), segments=10, ring_count=6)
    K.prim("cone", "shade", (x0 + 3.55, y1 - 0.5, 1.4), M["lampshade"], scale=(0.2, 0.2, 0.16), vertices=16, radius1=1.0, radius2=0.5, depth=1.0)
    K.light("desklamp", "POINT", (x0 + 3.5, y1 - 0.62, 1.35), 40, (1.0, 0.7, 0.38), 0.1)
    K.light("dialglow", "POINT", (x0 + 1.55, y1 - 0.9, 1.0), 14, (1.0, 0.55, 0.2), 0.1)
    K.light("moonwin", "AREA", (x0 + 2.2, y1 + 0.2, 1.5), 55, (0.45, 0.6, 1.0), 2.0, rot=(-math.pi / 2, 0, 0))
    # night city beyond the window
    cw = MB(K, "radio_city")
    for k in range(48):
        w = rnd.uniform(4, 9)
        xx = x0 - 15 + rnd.uniform(0, 36)
        cw.box(xx, xx + w, y1 + 14, y1 + 22, 0.0, rnd.uniform(4, 16), M["roof"])
    for k in range(160):
        cw.box(x0 - 14 + rnd.uniform(0, 34), 0, 0, 0, 0, 0, M["cityglow"]) if False else None
    cw.build()
    dots = MB(K, "radio_dots")
    for k in range(220):
        xx = x0 - 14 + rnd.uniform(0, 34)
        zz = rnd.uniform(0.5, 14)
        dots.box(xx, xx + 0.12, y1 + 13.9, y1 + 14.0, zz, zz + 0.12, M["cityglow"])
    dots.build()
    # armchair + shelves
    c = MB(K, "radio_misc")
    c.box(x0 + 0.2, x0 + 0.5, y1 - 2.2, y1 - 0.6, 0.0, 1.8, M["wood_d"])
    for k in range(4):
        c.box(x0 + 0.2, x0 + 0.5, y1 - 2.2, y1 - 0.6, 0.4 + k * 0.45, 0.45 + k * 0.45, M["wood"])
    c.build()


# ======================================================================================= per-frame
def _set(key, obj, attr, val, tol=1e-5):
    """set an attribute only when it changed (keeps Cycles' persistent data)."""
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
    _set("bus", D["bus"], "location", (st["bus_x"], -9.0, 0.0), 1e-3)
    _set("pol", D["pol"], "location", (st["pol_x"], st["pol_y"], 0.0), 1e-3)
    _set("polrot", D["pol"], "rotation_euler", (0, 0, st["pol_yaw"]), 1e-3)
    on = (math.sin(t * 22.0) > 0)
    _set("blue_s", D["blue_e"].inputs["Strength"], "default_value", 60.0 if (on and st["pol_on"]) else 0.0)
    _set("blue_l", D["pol_l"].data, "energy", 900.0 if (on and st["pol_on"]) else 0.0)
    # hide the road in the cut-away shots, show the tunnel front covers for in-tunnel shots
    for o in D["hide_road"]:
        _set("road" + o.name, o, "hide_render", bool(st["section"]))
    _set("secfill", D["secfill"].data, "energy", 2600.0 if st["section"] else 0.0, 1.0)
    for o in D["covers"]:
        _set("cover" + o.name, o, "hide_render", not st["cover"])
    # lantern flicker
    for i, (L_, ph) in enumerate(D["lanterns"]):
        _set(f"fl{i}", L_.data, "energy", 160.0 * (0.9 + 0.1 * math.sin(t * 9.0 + ph) + 0.05 * math.sin(t * 23.0 + ph * 2)), 0.5)
    # vault boxes
    for i, (cl, op) in enumerate(D["vcols"]):
        is_open = t > OPEN_T0 + i * OPEN_DT
        _set(f"vc{i}", cl, "hide_render", is_open)
        _set(f"vo{i}", op, "hide_render", not is_open)
    for k, r in enumerate(D["reels"]):
        _set(f"reel{k}", r, "rotation_euler", (math.pi / 2, t * (6.0 if k == 0 else 4.5), 0), 1e-3)


def lights(scene, D):
    import bpy
    sun = bpy.data.lights.new("moon", "SUN")
    sun.energy = 0.9
    sun.color = (0.55, 0.65, 1.0)
    sun.angle = 0.02
    so = bpy.data.objects.new("moon", sun)
    so.rotation_euler = (-0.96, 0, 0.3)
    bpy.context.collection.objects.link(so)
