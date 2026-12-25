import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from tex_gen import generate_textures, create_all_materials
from build_avatars import build_qk_avatar, build_pypy_avatar, build_husband_avatar, make_ellipsoid, make_torus


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    world = bpy.data.worlds.new("StudyWorld")
    if not world.node_tree:
        world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.24, 0.19, 0.14, 1.0)
        bg.inputs["Strength"].default_value = 0.55
    return scene


def make_col(name, parent_col=None):
    c = bpy.data.collections.new(name)
    (parent_col or bpy.context.scene.collection).children.link(c)
    return c


def add_box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.008, parent=None, col=None, uv_scale=(1.0, 1.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    sx, sy, sz = size
    for f in bm.faces:
        n = f.normal
        for loop in f.loops:
            co = loop.vert.co
            if abs(n.z) > 0.7:
                u, v = (co.x / max(sx, 0.01) + 0.5), (co.y / max(sy, 0.01) + 0.5)
            elif abs(n.x) > 0.7:
                raw_u = co.y / max(sy, 0.01) + 0.5
                u = (1.0 - raw_u) if n.x < 0 else raw_u
                v = co.z / max(sz, 0.01) + 0.5
            else:
                u, v = (co.x / max(sx, 0.01) + 0.5), (co.z / max(sz, 0.01) + 0.5)
            loop[uv_layer].uv = (u * uv_scale[0], v * uv_scale[1])
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [bevel > 0] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_cyl(name, r1, r2, depth, loc, mat, rot=(0, 0, 0), segs=20, parent=None, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_plant(name, loc, mats, col, pot_r=0.08, pot_h=0.12, leaves=16, trails=(), with_saucer=False):
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    col.objects.link(grp)
    base_z = 0.0
    if with_saucer:
        add_cyl(f"{name}_Saucer", pot_r * 0.92, pot_r * 1.04, 0.010, (0, 0, 0.005), mats["oak_dark"], parent=grp, col=col)
        base_z = 0.011
    # Pot body stops 8mm below full height while a torus rim crowns pot_h, and dark soil sits 4mm above pot body (ZERO coplanar Z-fighting!)
    body_h = pot_h - 0.008
    add_cyl(f"{name}_Pot", pot_r * 0.76, pot_r * 0.97, body_h, (0, 0, base_z + body_h * 0.5), mats["pot"], parent=grp, col=col)
    make_torus(f"{name}_Rim", pot_r * 0.94, 0.006, (0, 0, base_z + pot_h - 0.004), (0, 0, 0), mats["pot"], parent=grp, col=col)
    add_cyl(f"{name}_Soil", pot_r * 0.88, pot_r * 0.88, 0.008, (0, 0, base_z + body_h + 0.005), mats["soil"], parent=grp, col=col)
    leaf_mats = [mats["leaf_dark"], mats["leaf_mid"], mats["leaf_light"]]
    for i in range(leaves):
        ang = (i / leaves) * math.pi * 2 + (i % 3) * 0.28
        rad = pot_r * (0.24 + (i % 3) * 0.23)
        lx, ly = math.cos(ang) * rad, math.sin(ang) * rad
        # Stagger every single leaf height slightly so zero leaf faces share a plane
        lz = base_z + pot_h + 0.016 + (i % 4) * 0.014 + i * 0.0018
        make_ellipsoid(f"{name}_L{i}", (0.025, 0.041, 0.007), (lx, ly, lz),
                       (math.radians(22 + (i % 4) * 11), math.radians((i % 2) * 8 - 4), ang - math.pi / 2),
                       mat=leaf_mats[i % 3], parent=grp, col=col, segs=10, rings=8)
    for ti, (dx, dy, length, count) in enumerate(trails):
        for k in range(1, count + 1):
            t = k / float(count)
            out = pot_r * 0.88 + math.sin(t * math.pi * 0.7) * 0.12
            px = dx * out + math.sin(t * 5 + ti) * 0.022
            py = dy * out + math.cos(t * 5 + ti) * 0.022
            pz = base_z + pot_h - t * length
            make_ellipsoid(f"{name}_T{ti}_{k}", (0.024, 0.038, 0.006), (px, py, pz),
                           (math.radians(64), math.radians((k % 2) * 24 - 12), math.atan2(dy, dx)),
                           mat=leaf_mats[(k + ti) % 3], parent=grp, col=col, segs=10, rings=8)
    return grp


def add_books(col, mats, start_y, count, shelf_z, seed=1):
    palette = [
        (0.18, 0.26, 0.36, 1), (0.86, 0.81, 0.73, 1), (0.56, 0.28, 0.20, 1),
        (0.22, 0.35, 0.28, 1), (0.91, 0.87, 0.81, 1), (0.37, 0.32, 0.27, 1),
        (0.78, 0.58, 0.32, 1), (0.45, 0.28, 0.22, 1), (0.27, 0.38, 0.45, 1)
    ]
    b_mats = []
    for idx, rgba in enumerate(palette):
        m = bpy.data.materials.get(f"BookMat_{idx}")
        if not m:
            m = bpy.data.materials.new(f"BookMat_{idx}")
            if not m.node_tree:
                m.use_nodes = True
            bsdf = m.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = 0.78
        b_mats.append(m)

    cy = start_y
    for i in range(count):
        hv = abs(math.sin((i + 1) * 12.989 + seed * 43.12))
        thick = 0.022 + ((hv * 17) % 1.0) * 0.022
        bh = 0.175 + ((hv * 31) % 1.0) * 0.082
        bd = 0.15 + ((hv * 13) % 1.0) * 0.04
        add_box(f"Book_{seed}_{i}", (bd, thick - 0.002, bh),
                (-1.75 + 0.08 + bd * 0.5, cy + thick * 0.5, shelf_z + 0.013 + bh * 0.5),
                b_mats[(i + seed * 2) % len(b_mats)], bevel=0.002, col=col)
        cy += thick


def build_sculpted_bass(col, mats):
    # Positioned in the Back-Left Music Corner beside the White Digital Piano & Fender Amp!
    grp = bpy.data.objects.new("Zone_Music_Bass", None)
    grp.location = (-1.47, 1.66, 0.0)
    grp.rotation_euler = (0, 0, math.radians(48))
    col.objects.link(grp)

    # A-frame metal guitar stand
    add_box("BassStandL", (0.02, 0.02, 0.44), (-0.13, -0.02, 0.21), mats["black_metal"], (0, math.radians(13), 0), parent=grp, col=col)
    add_box("BassStandR", (0.02, 0.02, 0.44), (0.13, -0.02, 0.21), mats["black_metal"], (0, math.radians(-13), 0), parent=grp, col=col)
    add_box("BassStandBack", (0.02, 0.02, 0.40), (0, 0.14, 0.19), mats["black_metal"], (math.radians(20), 0, 0), parent=grp, col=col)
    add_box("BassStandBar", (0.30, 0.022, 0.022), (0, -0.11, 0.09), mats["black_metal"], parent=grp, col=col)

    bass = bpy.data.objects.new("BassBodyRig", None)
    bass.location = (0, -0.03, 0.12)
    bass.rotation_euler = (math.radians(9), 0, 0)
    bass.parent = grp
    col.objects.link(bass)

    # Sculpted contoured Fender offset bass body using smooth ellipsoids + bevels
    make_ellipsoid("BassLowerBout", (0.165, 0.024, 0.185), (0, 0, 0.19), mat=mats["sunburst"], parent=bass, col=col, segs=26, rings=18)
    make_ellipsoid("BassUpperHorn", (0.068, 0.022, 0.135), (-0.088, 0, 0.34), (0, math.radians(-12), 0), mat=mats["sunburst"], parent=bass, col=col)
    make_ellipsoid("BassLowerHorn", (0.058, 0.022, 0.105), (0.088, 0, 0.31), (0, math.radians(14), 0), mat=mats["sunburst"], parent=bass, col=col)
    # Black pickguard + pickups + chrome bridge
    make_ellipsoid("BassPickguard", (0.095, 0.006, 0.115), (0.03, -0.023, 0.22), mat=mats["black_metal"], parent=bass, col=col)
    add_box("BassPickup1", (0.085, 0.012, 0.022), (0, -0.026, 0.26), mats["black_metal"], bevel=0.002, parent=bass, col=col)
    add_box("BassPickup2", (0.088, 0.012, 0.022), (0, -0.026, 0.18), mats["black_metal"], bevel=0.002, parent=bass, col=col)
    add_box("BassBridge", (0.082, 0.012, 0.044), (0, -0.025, 0.10), mats["chrome"], bevel=0.002, parent=bass, col=col)
    # Maple neck + rosewood fingerboard + 4 chrome strings + headstock
    add_box("BassNeck", (0.046, 0.020, 0.62), (0, 0.002, 0.68), mats["oak"], bevel=0.004, parent=bass, col=col)
    add_box("BassFretboard", (0.043, 0.008, 0.58), (0, -0.012, 0.67), mats["oak_dark"], bevel=0.002, parent=bass, col=col)
    for s in range(4):
        sx = -0.0135 + s * 0.009
        add_cyl(f"BassStr_{s}", 0.0013, 0.0013, 0.88, (sx, -0.022, 0.54), mats["chrome"], segs=6, parent=bass, col=col)
    add_box("BassHeadstock", (0.074, 0.018, 0.165), (0.01, 0.002, 1.05), mats["oak"], (0, math.radians(5), 0), bevel=0.005, parent=bass, col=col)
    for p in range(4):
        add_cyl(f"BassPeg_{p}", 0.011, 0.011, 0.018, (-0.042, 0, 1.00 + p * 0.034), mats["chrome"], (0, math.radians(90), 0), segs=10, parent=bass, col=col)


def build_white_digital_piano(col, mats, px=-0.94, py=2.12):
    """
    Sleek Modern White 88-Key Home Digital Piano + Sheet Music Stand & Matching White Bench
    positioned in the Back-Left Music Corner (X: -1.50..-0.38, Y: 1.94..2.30, facing -Y into room).
    All surfaces cleanly separated to guarantee zero Z-fighting!
    """
    piano = bpy.data.objects.new("DigitalPiano_White", None)
    piano.location = (px, py, 0.0)
    col.objects.link(piano)

    p_width = 1.12
    p_depth = 0.35

    # 1. Left & Right Matte-White Side Leg Panels + Stabilizer Feet
    for sx in (-p_width * 0.5 + 0.018, p_width * 0.5 - 0.018):
        add_box("PianoLegSide", (0.036, p_depth - 0.02, 0.70), (sx, 0, 0.36), mats["piano_white"], bevel=0.004, parent=piano, col=col)
        add_box("PianoFoot", (0.044, p_depth + 0.05, 0.024), (sx, -0.01, 0.012), mats["piano_white"], bevel=0.004, parent=piano, col=col)

    # 2. Rear Modesty Panel + Bottom Pedal Crossbar + 3 Chrome Pedals
    add_box("PianoBackPanel", (p_width - 0.08, 0.022, 0.44), (0, 0.09, 0.44), mats["piano_white"], bevel=0.003, parent=piano, col=col)
    add_box("PianoPedalBar", (p_width - 0.08, 0.046, 0.044), (0, 0.04, 0.032), mats["piano_white"], bevel=0.004, parent=piano, col=col)
    for pdx in (-0.075, 0.0, 0.075):
        add_box("PianoPedal", (0.022, 0.085, 0.014), (pdx, -0.025, 0.034), mats["chrome"], (math.radians(8), 0, 0), bevel=0.003, parent=piano, col=col)

    # 3. Main White Keybed Base + Cheek Blocks + Rear Speaker/Control Top Deck
    add_box("PianoKeybedBase", (p_width, p_depth, 0.034), (0, 0, 0.718), mats["piano_white"], bevel=0.005, parent=piano, col=col)
    # Rear top speaker hood (Z: 0.735..0.805)
    add_box("PianoTopDeck", (p_width, 0.145, 0.068), (0, p_depth * 0.5 - 0.0725, 0.770), mats["piano_white"], bevel=0.006, parent=piano, col=col)
    # Subtle warm grey speaker grille strip across top deck
    add_box("PianoSpeakerGrille", (p_width - 0.16, 0.075, 0.008), (0, p_depth * 0.5 - 0.072, 0.808), mats["linen_box"], bevel=0.002, parent=piano, col=col)
    # Left & Right cheek blocks flanking the keys
    for sx in (-p_width * 0.5 + 0.028, p_width * 0.5 - 0.028):
        add_box("PianoCheek", (0.056, p_depth - 0.145, 0.052), (sx, -0.0725, 0.761), mats["piano_white"], bevel=0.004, parent=piano, col=col)

    # Red-burgundy piano keybed felt rail behind keys
    kb_span = p_width - 0.125
    add_box("PianoFeltStrip", (kb_span, 0.014, 0.010), (0, 0.020, 0.742), mats["piano_felt"], bevel=0.001, parent=piano, col=col)

    # 4. Sculpted Individual White Keys & Grouped 2-3 Ebony Black Keys!
    num_white = 35  # 5 crisp octaves sized cleanly for real-time WebGL clarity
    step_w = kb_span / num_white
    start_x = -kb_span * 0.5 + step_w * 0.5
    for k in range(num_white):
        kx = start_x + k * step_w
        add_box(f"PianoKeyW_{k}", (step_w - 0.0024, 0.175, 0.018), (kx, -0.076, 0.746), mats["white_matte"], bevel=0.002, parent=piano, col=col)
        # Black sharp/flat keys in authentic 2-3 octave pattern (skip after E=2 and B=6)
        note_in_oct = k % 7
        if note_in_oct not in (2, 6) and k < num_white - 1:
            bx = kx + step_w * 0.5
            add_box(f"PianoKeyB_{k}", (step_w * 0.58, 0.108, 0.018), (bx, -0.044, 0.762), mats["black_metal"], bevel=0.002, parent=piano, col=col)

    # 5. Slanted White Music Rest + Open Sheet Music Score Book
    tilt = math.radians(-16)
    add_box("PianoMusicStand", (0.50, 0.012, 0.19), (0, 0.072, 0.895), mats["piano_white"], (tilt, 0, 0), bevel=0.003, parent=piano, col=col)
    add_box("PianoMusicLedge", (0.52, 0.036, 0.012), (0, 0.045, 0.808), mats["piano_white"], bevel=0.002, parent=piano, col=col)
    add_box("PianoSheetMusic", (0.38, 0.008, 0.165), (0, 0.056, 0.898), mats["sheet_music"], (tilt, 0, 0), bevel=0.001, parent=piano, col=col)

    # 6. Matching White Cushioned Piano Bench in front of Piano
    bench_y = -0.47
    add_box("PianoBenchSeat", (0.54, 0.28, 0.054), (0, bench_y, 0.465), mats["piano_white"], bevel=0.014, parent=piano, col=col)
    add_box("PianoBenchFrame", (0.49, 0.23, 0.042), (0, bench_y, 0.422), mats["white_matte"], bevel=0.004, parent=piano, col=col)
    for lx in (-0.22, 0.22):
        for ly in (bench_y - 0.095, bench_y + 0.095):
            add_box("PianoBenchLeg", (0.030, 0.030, 0.41), (lx, ly, 0.205), mats["piano_white"], bevel=0.003, parent=piano, col=col)

    return piano


def build_wardrobe(col, mats):
    """
    Wider, detailed Nordic/Muji Double-Door Corner Wardrobe (0.94m W x 0.58m D x 2.24m H)
    with warm oak toe-kick plinth, oak top crown trim, recessed shadow-seam carcass,
    twin Shaker paneled upper doors with sleek oak/black handles, and two lower storage drawers!
    """
    wx, wy = 1.25, 2.04  # Spans X: 0.78..1.72, Y: 1.75..2.33
    w_width = 0.94
    w_depth = 0.58

    # 1. Recessed warm oak toe-kick plinth (H: 0.08m)
    add_box("WardrobePlinth", (w_width - 0.04, w_depth - 0.04, 0.08), (wx, wy + 0.01, 0.04), mats["oak"], bevel=0.004, col=col)

    # 2. Main cabinet carcass (dark inner reveal backing so door & drawer gaps have crisp shadow lines!)
    add_box("WardrobeShadowBack", (w_width - 0.03, w_depth - 0.02, 2.12), (wx, wy + 0.01, 1.14), mats["oak_dark"], bevel=0.004, col=col)
    # Outer white side panels & center divider shelf
    add_box("WardrobeSideL", (0.026, w_depth, 2.13), (wx - w_width * 0.5 + 0.013, wy, 1.145), mats["white_matte"], bevel=0.004, col=col)
    add_box("WardrobeSideR", (0.026, w_depth, 2.13), (wx + w_width * 0.5 - 0.013, wy, 1.145), mats["white_matte"], bevel=0.004, col=col)
    add_box("WardrobeBackBox", (w_width - 0.052, w_depth - 0.03, 2.13), (wx, wy + 0.015, 1.145), mats["white_matte"], bevel=0.004, col=col)

    # 3. Warm oak top crown cornice board (Z: 2.21..2.24)
    add_box("WardrobeCrown", (w_width + 0.016, w_depth + 0.02, 0.030), (wx, wy - 0.005, 2.225), mats["oak"], bevel=0.005, col=col, uv_scale=(2.0, 1.0))

    # Front face of carcass is at Y = wy - w_depth/2 = 2.04 - 0.29 = 1.750.
    # Place doors & drawer fronts proudly at Y = 1.734 (thickness 0.022 -> 1.723..1.745, cleanly separated!)
    front_y = 1.734

    # 4. Lower Twin Wide Drawers (Z: 0.09..0.33 and 0.345..0.585)
    drawer_w = w_width - 0.064
    for d_idx, dz in enumerate((0.21, 0.465)):
        add_box(f"WardrobeDrawer_{d_idx}", (drawer_w, 0.022, 0.232), (wx, front_y, dz), mats["white_matte"], bevel=0.005, col=col)
        # Subtle recessed Shaker groove border on drawer
        add_box(f"WardrobeDrawerTrim_{d_idx}", (drawer_w - 0.08, 0.008, 0.155), (wx, front_y - 0.013, dz), mats["cream_fabric"], bevel=0.003, col=col)
        # Sleek horizontal oak + black metal pull handle
        add_box(f"WardrobeDrawerPull_{d_idx}", (0.18, 0.018, 0.016), (wx, front_y - 0.026, dz + 0.02), mats["oak_dark"], bevel=0.003, col=col)

    # 5. Upper Twin Full-Height Shaker Doors (Z: 0.605..2.195, height 1.59m)
    door_w = (w_width - 0.074) * 0.5
    door_h = 1.585
    door_z = 1.40
    for s_idx, sx in enumerate((-door_w * 0.5 - 0.006, door_w * 0.5 + 0.006)):
        dx = wx + sx
        add_box(f"WardrobeDoor_{s_idx}", (door_w, 0.022, door_h), (dx, front_y, door_z), mats["white_matte"], bevel=0.005, col=col)
        # Upper & lower Shaker inset accent panels on each door (proud by 1.2cm for clean shadow relief, zero Z-fighting!)
        add_box(f"WardrobePanelTop_{s_idx}", (door_w - 0.09, 0.008, 0.88), (dx, front_y - 0.013, door_z + 0.28), mats["cream_fabric"], bevel=0.003, col=col)
        add_box(f"WardrobePanelBot_{s_idx}", (door_w - 0.09, 0.008, 0.48), (dx, front_y - 0.013, door_z - 0.46), mats["cream_fabric"], bevel=0.003, col=col)
        # Vertical sleek matte-black & oak bar handles near center seam
        hx = wx + (-0.036 if s_idx == 0 else 0.036)
        add_box(f"WardrobeHandle_{s_idx}", (0.014, 0.024, 0.22), (hx, front_y - 0.026, 1.18), mats["black_metal"], bevel=0.003, col=col)

    # 6. Top Styling on Wider Wardrobe: Lush Cascading Pothos on Left + Woven Rattan Basket on Right!
    add_plant("CabinetIvy", (0.98, 1.88, 2.242), mats, col, 0.115, 0.17, 24,
              trails=((-0.85, -0.55, 0.92, 12), (-0.35, -0.92, 0.80, 10), (0.25, -0.95, 0.68, 9)))
    add_box("WardrobeTopBasket", (0.36, 0.42, 0.20), (1.42, 1.98, 2.342), mats["rattan"], bevel=0.012, col=col, uv_scale=(1.5, 1.0))


def build_armchair(col, mats):
    chair = bpy.data.objects.new("Armchair_Group", None)
    chair.location = (1.06, -0.52, 0.0)
    # Local -Y is the open front of the chair; -72 deg aims the seat front toward front-left rug & Pypy, with backrest against +X right wall!
    chair.rotation_euler = (0, 0, math.radians(-72))
    col.objects.link(chair)

    for lx, ly in [(-0.31, -0.28), (0.31, -0.28), (-0.31, 0.28), (0.31, 0.28)]:
        add_cyl("ChairLeg", 0.015, 0.024, 0.15, (lx, ly, 0.075), mats["black_metal"], parent=chair, col=col)
    add_box("ChairBase", (0.78, 0.74, 0.16), (0, 0, 0.22), mats["cream_fabric"], bevel=0.035, parent=chair, col=col)
    add_box("ChairCushion", (0.60, 0.66, 0.15), (0, -0.03, 0.35), mats["cream_fabric"], bevel=0.045, parent=chair, col=col)
    add_box("ChairBack", (0.76, 0.19, 0.58), (0, 0.29, 0.60), mats["cream_fabric"], (math.radians(9), 0, 0), bevel=0.055, parent=chair, col=col)
    for ax in (-0.35, 0.35):
        add_box("ChairArm", (0.15, 0.74, 0.38), (ax, -0.01, 0.44), mats["cream_fabric"], bevel=0.055, parent=chair, col=col)
    # Sculpted botanical throw pillow
    make_ellipsoid("ChairPillow", (0.17, 0.068, 0.16), (0.15, 0.14, 0.55),
                   (math.radians(14), math.radians(-8), math.radians(20)), mat=mats["pillow"], parent=chair, col=col)
    # Soft draped knitted throw blanket over front armrest
    add_box("ThrowTop", (0.20, 0.44, 0.05), (-0.35, -0.06, 0.64), mats["knit"], (0, math.radians(-6), 0), bevel=0.022, parent=chair, col=col)
    add_box("ThrowSide", (0.05, 0.42, 0.46), (-0.43, -0.06, 0.42), mats["knit"], (0, math.radians(4), 0), bevel=0.022, parent=chair, col=col)


def aim_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    scene = clear_scene()
    tex_paths = generate_textures(os.path.join(SCRIPT_DIR, "textures"))
    mats = create_all_materials(SITE_DIR, tex_paths)

    col_env = make_col("Environment")
    col_props = make_col("FurnitureAndProps")
    col_avatars = make_col("Avatars")
    col_lights = make_col("LightingAndCamera")

    # 1. Room Architectural Shell (3.50m W x 5.90m D x 2.88m H — extended back so wide overview camera pulls far back!)
    add_box("Floor", (3.56, 6.00, 0.04), (0, -0.60, -0.02), mats["floor"], bevel=0.0, col=col_env, uv_scale=(5.0, 7.5))
    add_box("Ceiling", (3.56, 6.00, 0.04), (0, -0.60, 2.90), mats["ceiling"], bevel=0.0, col=col_env)
    add_box("BackWall", (3.56, 0.08, 2.92), (0, 2.39, 1.44), mats["wall"], bevel=0.0, col=col_env)
    add_box("LeftWall", (0.08, 6.00, 2.92), (-1.79, -0.60, 1.44), mats["wall"], bevel=0.0, col=col_env)
    add_box("RightWall", (0.08, 6.00, 2.92), (1.79, -0.60, 1.44), mats["wall"], bevel=0.0, col=col_env)
    add_box("FrontWall", (3.56, 0.08, 2.92), (0, -3.59, 1.44), mats["wall"], bevel=0.0, col=col_env)
    # Back ceiling soffit beam + baseboards (offset cleanly from walls to avoid coplanar overlap)
    add_box("SoffitBeam", (3.48, 0.32, 0.34), (0, 2.18, 2.70), mats["wall"], bevel=0.008, col=col_env)
    add_box("BaseboardBack", (3.48, 0.020, 0.08), (0, 2.338, 0.042), mats["white_matte"], bevel=0.003, col=col_env)
    add_box("BaseboardLeft", (0.020, 5.88, 0.08), (-1.738, -0.60, 0.042), mats["white_matte"], bevel=0.003, col=col_env)
    add_box("BaseboardRight", (0.020, 5.88, 0.08), (1.738, -0.60, 0.042), mats["white_matte"], bevel=0.003, col=col_env)

    # 2. Left Wall Shelving System + Warm Under-Shelf LEDs (shifted 24cm forward so Back-Left Corner opens up for the Music Zone!)
    sy_off = -0.24
    for ty in (-1.10 + sy_off, -0.26 + sy_off, 0.58 + sy_off, 1.42 + sy_off):
        add_box("ShelfTrack", (0.022, 0.032, 2.38), (-1.738, ty, 1.28), mats["white_metal"], bevel=0.003, col=col_props)

    for sz in (2.20, 1.78, 1.36, 0.94):
        add_box(f"OakShelf_{sz:.2f}", (0.34, 2.66, 0.026), (-1.58, 0.15 + sy_off, sz), mats["oak"], bevel=0.005, col=col_props, uv_scale=(1.0, 3.0))
        add_box(f"ShelfLED_{sz:.2f}", (0.016, 2.58, 0.008), (-1.45, 0.15 + sy_off, sz - 0.016), mats["shelf_led"], bevel=0.002, col=col_props)

    # Top Shelf (Z=2.20): 4 White Storage Boxes + Cascading Pothos
    for i in range(4):
        by = 1.16 - i * 0.62 + sy_off
        add_box(f"TopBox_{i}", (0.30, 0.54, 0.25), (-1.58, by, 2.338), mats["white_matte"], bevel=0.015, col=col_props)
        add_box(f"TopBoxHandle_{i}", (0.012, 0.11, 0.032), (-1.428, by, 2.40), mats["linen_box"], bevel=0.005, col=col_props)
    add_plant("TopIvy", (-1.56, -1.06 + sy_off, 2.213), mats, col_props, 0.09, 0.14, 20,
              trails=((1, -0.3, 0.92, 12), (0.85, 0.4, 0.62, 8), (1, -0.1, 1.10, 14)))

    # Shelf 2 (Z=1.78): Trailing plants + Book row
    add_plant("S2PlantL", (-1.56, -0.82 + sy_off, 1.793), mats, col_props, 0.078, 0.12, 14, trails=((1, -0.1, 0.52, 8),))
    add_books(col_props, mats, -0.52 + sy_off, 22, 1.78, seed=2)
    add_plant("S2PlantR", (-1.56, 1.24 + sy_off, 1.793), mats, col_props, 0.075, 0.11, 14, trails=((1, 0.2, 0.44, 7),))

    # Shelf 3 (Z=1.36): Potted plant + Glowing Moon Orb Lamp + Golden Dog Figurine + Books
    add_plant("S3Plant", (-1.56, -0.92 + sy_off, 1.373), mats, col_props, 0.075, 0.12, 16)
    add_cyl("MoonBase", 0.046, 0.040, 0.022, (-1.54, -0.44 + sy_off, 1.384), mats["oak"], col=col_props)
    make_ellipsoid("MoonOrbLamp", (0.068, 0.068, 0.068), (-1.54, -0.44 + sy_off, 1.455), mat=mats["moon_lamp"], col=col_props)
    make_ellipsoid("DogFigBody", (0.026, 0.032, 0.048), (-1.54, -0.22 + sy_off, 1.425), mat=mats["gold_fig"], col=col_props)
    make_ellipsoid("DogFigHead", (0.024, 0.028, 0.026), (-1.53, -0.22 + sy_off, 1.482), mat=mats["gold_fig"], col=col_props)
    add_books(col_props, mats, -0.04 + sy_off, 24, 1.36, seed=5)

    # Shelf 4 (Z=0.94): Plant + Mountain Painting + QK & Pypy Framed Illustration + Books + Plant
    add_plant("S4PlantL", (-1.55, -0.96 + sy_off, 0.953), mats, col_props, 0.082, 0.13, 18)
    add_box("ShelfMtnFrame", (0.022, 0.36, 0.28), (-1.60, -0.50 + sy_off, 1.10), mats["oak"], (0, math.radians(-8), 0), bevel=0.004, col=col_props)
    add_box("ShelfMtnArt", (0.008, 0.30, 0.22), (-1.580, -0.50 + sy_off, 1.10), mats["shelf_painting"], (0, math.radians(-8), 0), bevel=0.0, col=col_props)
    add_box("ShelfQkFrame", (0.018, 0.17, 0.19), (-1.56, -0.16 + sy_off, 1.055), mats["oak_dark"], (0, math.radians(-8), math.radians(-12)), bevel=0.003, col=col_props)
    add_box("ShelfQkArt", (0.008, 0.135, 0.155), (-1.542, -0.16 + sy_off, 1.055), mats["qk_pypy_art"], (0, math.radians(-8), math.radians(-12)), bevel=0.0, col=col_props)
    add_plant("S4PlantMid", (-1.55, 0.14 + sy_off, 0.953), mats, col_props, 0.065, 0.11, 14)
    add_books(col_props, mats, 0.38 + sy_off, 14, 0.94, seed=9)
    add_plant("S4PlantR", (-1.55, 1.26 + sy_off, 0.953), mats, col_props, 0.074, 0.12, 15)

    # Lower Tiers (Z=0.62 & Z=0.34): Woven Rattan Baskets + Bottom Linen Boxes + Fender Bass Amp!
    for r_idx, bz_lvl in enumerate((0.62, 0.34)):
        rw = 2.38 if r_idx == 0 else 1.88
        rcy = (0.02 if r_idx == 0 else -0.22) + sy_off
        add_box(f"BasketShelf_{r_idx}", (0.34, rw, 0.022), (-1.58, rcy, bz_lvl), mats["oak"], bevel=0.004, col=col_props)
        nb = 4 if r_idx == 0 else 3
        for b in range(nb):
            add_box(f"RattanBasket_{r_idx}_{b}", (0.32, 0.50, 0.21), (-1.56, -0.88 + b * 0.56 + sy_off, bz_lvl + 0.116),
                    mats["rattan"], bevel=0.012, col=col_props, uv_scale=(1.5, 1.0))

    for i in range(3):
        add_box(f"FloorLinenBox_{i}", (0.32, 0.50, 0.26), (-1.56, -0.86 + i * 0.55 + sy_off, 0.13), mats["linen_box"], bevel=0.01, col=col_props)

    # Black Fender Bass Amplifier right next to the Back-Left Music Corner!
    add_box("FenderAmpBox", (0.29, 0.44, 0.54), (-1.48, 1.12, 0.27), mats["amp_tolex"], bevel=0.018, col=col_props)
    add_box("FenderAmpGrille", (0.014, 0.38, 0.40), (-1.324, 1.12, 0.24), mats["amp_grille"], bevel=0.002, col=col_props)
    add_box("FenderAmpPanel", (0.014, 0.38, 0.052), (-1.324, 1.12, 0.485), mats["chrome"], bevel=0.002, col=col_props)

    # 3. Back Wall:
    # - Left Corner (X: -1.68..-0.38): Music Corner (White Digital Piano + Bench + Sunburst Bass + Fender Amp)
    # - Center-Right (X: -0.31..+0.73): Study Desk & Skadis Pegboard moved right next to Wardrobe + AC Window above
    # - Far-Right Corner (X: +0.78..+1.72): Wide Detailed Double-Door Wardrobe
    win_x = 0.16
    add_box("WindowGlass", (0.76, 0.012, 0.52), (win_x, 2.326, 2.02), mats["window_glass"], bevel=0.0, col=col_props)
    add_box("WinFrameTop", (0.88, 0.045, 0.055), (win_x, 2.318, 2.305), mats["white_matte"], bevel=0.005, col=col_props)
    add_box("WinFrameBot", (0.88, 0.045, 0.055), (win_x, 2.318, 1.735), mats["white_matte"], bevel=0.005, col=col_props)
    add_box("WinFrameL", (0.055, 0.045, 0.52), (win_x - 0.412, 2.318, 2.02), mats["white_matte"], bevel=0.005, col=col_props)
    add_box("WinFrameR", (0.055, 0.045, 0.52), (win_x + 0.412, 2.318, 2.02), mats["white_matte"], bevel=0.005, col=col_props)
    add_box("WindowAC", (0.52, 0.17, 0.37), (win_x + 0.09, 2.215, 1.955), mats["white_matte"], bevel=0.012, col=col_props)
    add_box("WindowACGrille", (0.31, 0.014, 0.28), (win_x, 2.120, 1.955), mats["linen_box"], bevel=0.002, col=col_props)
    for sl in range(5):
        add_box(f"ACLouver_{sl}", (0.29, 0.010, 0.016), (win_x, 2.108, 1.855 + sl * 0.05), mats["oak_dark"], bevel=0.001, col=col_props)
    add_box("WindowACPanel", (0.11, 0.014, 0.28), (win_x + 0.26, 2.120, 1.955), mats["linen_box"], bevel=0.002, col=col_props)

    # Skadis Pegboard framed cleanly above the upgraded 27-inch Studio Monitor (Z: 1.24..1.68, below AC Window at 1.71!)
    peg_x = 0.21
    add_box("SkadisPegboard", (0.86, 0.022, 0.44), (peg_x, 2.322, 1.46), mats["pegboard"], bevel=0.005, col=col_props)
    make_torus("HeadphoneBand", 0.088, 0.012, (peg_x + 0.22, 2.280, 1.50), (math.radians(90), 0, 0), mats["black_metal"], col=col_props, arc=math.pi)
    for hx in (peg_x + 0.132, peg_x + 0.308):
        add_cyl("HeadphoneCup", 0.044, 0.044, 0.036, (hx, 2.280, 1.46), mats["black_metal"], (0, math.radians(90), 0), col=col_props)
    for ex in (peg_x - 0.24, peg_x - 0.08):
        make_torus("EarbudLoop", 0.046, 0.008, (ex, 2.290, 1.48), (math.radians(90), 0, 0), mats["black_metal"], col=col_props)
    for cx in (peg_x + 0.17, peg_x + 0.27):
        add_cyl("PegCup", 0.032, 0.036, 0.085, (cx, 2.280, 1.32), mats["white_matte"], col=col_props)

    # Upgraded Home Studio Audio Editing Desk (X = 0.21, width 1.04m -> -0.31..+0.73, top surface Z = 0.759)
    desk_x = 0.21
    desk_top_z = 0.759
    add_box("DeskTop", (1.04, 0.56, 0.038), (desk_x, 1.96, 0.74), mats["oak"], bevel=0.006, col=col_props, uv_scale=(2.0, 1.0))
    add_box("DeskDrawer", (0.56, 0.40, 0.045), (desk_x, 1.94, 0.70), mats["oak_dark"], bevel=0.004, col=col_props)
    for lx in (desk_x - 0.49, desk_x + 0.49):
        for ly in (1.71, 2.21):
            add_box("DeskLeg", (0.032, 0.032, 0.72), (lx, ly, 0.36), mats["black_metal"], bevel=0.003, col=col_props)
        add_box("DeskBar", (0.024, 0.50, 0.024), (lx, 1.96, 0.18), mats["black_metal"], bevel=0.002, col=col_props)

    # 1. Warm Oak Monitor Riser Shelf (leaves tidy cubby underneath for audio interface & closed MacBook)
    add_box("DeskRiserTop", (0.62, 0.21, 0.020), (desk_x, 2.11, desk_top_z + 0.076), mats["oak"], bevel=0.004, col=col_props, uv_scale=(1.6, 1.0))
    for rx in (desk_x - 0.285, desk_x + 0.285):
        add_box("DeskRiserLeg", (0.022, 0.19, 0.066), (rx, 2.11, desk_top_z + 0.033), mats["black_metal"], bevel=0.002, col=col_props)

    # 2. 27-inch Thin-Bezel Studio Monitor on Riser (front screen faces -Y squarely for first-person editing POV!)
    riser_top_z = desk_top_z + 0.086
    mon_grp = bpy.data.objects.new("StudioMonitor_Group", None)
    mon_grp.location = (desk_x, 2.115, riser_top_z)
    col_props.objects.link(mon_grp)
    add_box("StudioMonitorBase", (0.17, 0.13, 0.010), (0, 0.015, 0.005), mats["black_metal"], bevel=0.003, parent=mon_grp, col=col_props)
    add_box("StudioMonitorStand", (0.036, 0.024, 0.165), (0, 0.036, 0.088), mats["black_metal"], bevel=0.003, parent=mon_grp, col=col_props)
    add_box("StudioMonitorBody", (0.58, 0.020, 0.335), (0, 0.0, 0.208), mats["black_metal"], bevel=0.005, parent=mon_grp, col=col_props)
    add_box("StudioMonitorChin", (0.58, 0.006, 0.014), (0, -0.011, 0.047), mats["black_metal"], bevel=0.002, parent=mon_grp, col=col_props)
    add_box("StudioMonitorScreen", (0.556, 0.004, 0.312), (0, -0.014, 0.212), mats["studio_screen"], bevel=0.0, parent=mon_grp, col=col_props)
    add_box("StudioMonitorLED", (0.010, 0.004, 0.003), (0.24, -0.015, 0.047), mats["led_amber"], bevel=0.0, parent=mon_grp, col=col_props)

    # 3. Pair of Iconic White-Cone Studio Monitor Speakers (angled inward toward the seated listener!)
    for side, sx, yaw_deg in (("L", desk_x - 0.415, 14), ("R", desk_x + 0.415, -14)):
        spk = bpy.data.objects.new(f"StudioSpeaker_{side}", None)
        spk.location = (sx, 2.09, desk_top_z)
        spk.rotation_euler = (0, 0, math.radians(yaw_deg))
        col_props.objects.link(spk)
        add_box(f"SpeakerPad_{side}", (0.144, 0.164, 0.022), (0, 0, 0.011), mats["acoustic_foam"], bevel=0.003, parent=spk, col=col_props)
        add_box(f"SpeakerCab_{side}", (0.136, 0.154, 0.215), (0, 0, 0.129), mats["speaker_body"], bevel=0.006, parent=spk, col=col_props)
        # Iconic crisp warm-white 5" woofer cone + black dust cap + tweeter dome
        add_cyl(f"SpeakerWooferRing_{side}", 0.050, 0.050, 0.008, (0, -0.079, 0.095), mats["black_metal"], (math.radians(90), 0, 0), segs=24, parent=spk, col=col_props)
        add_cyl(f"SpeakerWoofer_{side}", 0.044, 0.036, 0.010, (0, -0.082, 0.095), mats["speaker_cone"], (math.radians(90), 0, 0), segs=24, parent=spk, col=col_props)
        make_ellipsoid(f"SpeakerDustCap_{side}", (0.014, 0.007, 0.014), (0, -0.086, 0.095), mat=mats["black_metal"], parent=spk, col=col_props, segs=16, rings=10)
        add_cyl(f"SpeakerTweeterRing_{side}", 0.024, 0.024, 0.006, (0, -0.079, 0.186), mats["black_metal"], (math.radians(90), 0, 0), segs=20, parent=spk, col=col_props)
        make_ellipsoid(f"SpeakerTweeter_{side}", (0.013, 0.007, 0.013), (0, -0.083, 0.186), mat=mats["speaker_body"], parent=spk, col=col_props, segs=16, rings=10)
        add_box(f"SpeakerLED_{side}", (0.008, 0.004, 0.004), (0.044 if side == "L" else -0.044, -0.079, 0.214), mats["led_amber"], bevel=0.0, parent=spk, col=col_props)

    # 4. USB Audio Interface (Focusrite-inspired anodized ruby-metal unit with glowing gain halos tucked under riser!)
    iface = bpy.data.objects.new("AudioInterface_Group", None)
    iface.location = (desk_x + 0.13, 2.04, desk_top_z)
    col_props.objects.link(iface)
    add_box("AudioInterfaceBody", (0.175, 0.105, 0.044), (0, 0, 0.022), mats["interface_body"], bevel=0.006, parent=iface, col=col_props)
    add_box("AudioInterfaceFace", (0.165, 0.006, 0.036), (0, -0.054, 0.022), mats["black_metal"], bevel=0.002, parent=iface, col=col_props)
    for jx, idx in ((-0.058, 1), (-0.024, 2)):
        add_cyl(f"InterfaceJack_{idx}", 0.009, 0.009, 0.006, (jx, -0.058, 0.022), mats["chrome"], (math.radians(90), 0, 0), segs=14, parent=iface, col=col_props)
        add_cyl(f"InterfaceKnob_{idx}", 0.007, 0.007, 0.012, (jx + 0.044, -0.060, 0.028), mats["chrome"], (math.radians(90), 0, 0), segs=14, parent=iface, col=col_props)
        make_torus(f"InterfaceLED_{idx}", 0.009, 0.0018, (jx + 0.044, -0.058, 0.028), (math.radians(90), 0, 0), mats["led_green"], parent=iface, col=col_props)
    add_cyl("InterfaceMonitorKnob", 0.011, 0.011, 0.014, (0.056, -0.061, 0.022), mats["chrome"], (math.radians(90), 0, 0), segs=16, parent=iface, col=col_props)
    add_box("Interface48VLED", (0.006, 0.004, 0.004), (0.036, -0.058, 0.012), mats["led_amber"], bevel=0.0, parent=iface, col=col_props)

    # 5. Sleek Closed Aluminum MacBook docked neatly under left side of riser
    add_box("DockedLaptop", (0.26, 0.18, 0.015), (desk_x - 0.13, 2.07, desk_top_z + 0.008), mats["laptop_metal"], bevel=0.004, col=col_props)

    # 6. Studio Condenser Microphone + Desk Stand + Acoustic Pop Filter (left-front corner of desk!)
    mic = bpy.data.objects.new("StudioMic_Group", None)
    mic.location = (desk_x - 0.39, 1.83, desk_top_z)
    mic.rotation_euler = (0, 0, math.radians(-26))
    col_props.objects.link(mic)
    add_cyl("MicBase", 0.056, 0.052, 0.016, (0, 0, 0.008), mats["black_metal"], segs=24, parent=mic, col=col_props)
    add_cyl("MicStem", 0.007, 0.007, 0.145, (0, 0, 0.088), mats["black_metal"], segs=12, parent=mic, col=col_props)
    make_torus("MicShockMount", 0.030, 0.0035, (0, 0, 0.178), (math.radians(12), 0, 0), mats["black_metal"], parent=mic, col=col_props)
    add_cyl("MicBody", 0.019, 0.019, 0.088, (0, 0, 0.195), mats["black_metal"], (math.radians(12), 0, 0), segs=20, parent=mic, col=col_props)
    make_ellipsoid("MicCapsule", (0.021, 0.021, 0.034), (0, -0.010, 0.254), (math.radians(12), 0, 0), mat=mats["mic_gold"], parent=mic, col=col_props, segs=20, rings=14)
    # Round mesh pop filter + gooseneck arm
    add_cyl("PopFilterArm", 0.003, 0.003, 0.095, (0.028, -0.026, 0.190), mats["black_metal"], (math.radians(32), math.radians(-24), 0), segs=8, parent=mic, col=col_props)
    make_torus("PopFilterRing", 0.044, 0.004, (0.012, -0.068, 0.244), (math.radians(82), 0, math.radians(-12)), mats["black_metal"], parent=mic, col=col_props)
    add_cyl("PopFilterMesh", 0.042, 0.042, 0.003, (0.012, -0.068, 0.244), mats["pop_mesh"], (math.radians(82), 0, math.radians(-12)), segs=24, parent=mic, col=col_props)

    # 7. Wool Felt Desk Mat + 75% Mechanical Keyboard + Wireless Mouse + Cozy Mug & Mini Plant
    add_box("DeskFeltMat", (0.52, 0.23, 0.004), (desk_x - 0.02, 1.83, desk_top_z + 0.002), mats["desk_mat"], bevel=0.002, col=col_props)
    add_box("KeyboardCase", (0.31, 0.118, 0.016), (desk_x - 0.06, 1.84, desk_top_z + 0.012), mats["black_metal"], (math.radians(4), 0, 0), bevel=0.004, col=col_props)
    add_box("KeyboardKeyBed", (0.288, 0.096, 0.008), (desk_x - 0.06, 1.84, desk_top_z + 0.022), mats["keycap_ivory"], (math.radians(4), 0, 0), bevel=0.002, col=col_props)
    add_box("KeyboardEscKey", (0.020, 0.018, 0.009), (desk_x - 0.194, 1.878, desk_top_z + 0.026), mats["keycap_pine"], (math.radians(4), 0, 0), bevel=0.002, col=col_props)
    add_box("KeyboardEnterKey", (0.036, 0.018, 0.009), (desk_x + 0.056, 1.835, desk_top_z + 0.025), mats["keycap_pine"], (math.radians(4), 0, 0), bevel=0.002, col=col_props)
    make_ellipsoid("WirelessMouse", (0.029, 0.049, 0.015), (desk_x + 0.17, 1.83, desk_top_z + 0.014), mat=mats["black_metal"], col=col_props, segs=18, rings=12)

    add_cyl("DeskMugR", 0.030, 0.034, 0.075, (desk_x + 0.34, 1.81, desk_top_z + 0.038), mats["mug"], col=col_props)
    add_plant("DeskMiniPlant", (desk_x + 0.44, 1.87, desk_top_z + 0.002), mats, col_props, 0.042, 0.070, 11, with_saucer=True)

    # Back-Left Music Corner: White 88-Key Digital Piano + Bench + Sunburst Bass + Detailed Wide Corner Wardrobe on Right!
    build_white_digital_piano(col_props, mats, px=-0.94, py=2.12)
    build_sculpted_bass(col_props, mats)
    build_wardrobe(col_props, mats)

    # 4. Right Wall Gallery (`aura.jpg`), Plush Armchair, Arched Floor Lamp, Side Table (clean non-overlapping layers)
    add_box("GalleryFrame", (0.028, 1.18, 0.78), (1.732, -0.96, 1.62), mats["oak"], bevel=0.006, col=col_props)
    add_box("GalleryMat", (0.010, 1.10, 0.70), (1.710, -0.96, 1.62), mats["frame_mat"], bevel=0.0, col=col_props)
    add_box("GalleryAuraArt", (0.008, 0.98, 0.60), (1.698, -0.96, 1.62), mats["aura_art"], bevel=0.0, col=col_props)

    build_armchair(col_props, mats)

    # Curved Matte-Black Floor Lamp
    add_cyl("LampBase", 0.15, 0.14, 0.024, (1.48, -0.08, 0.012), mats["black_metal"], col=col_props)
    add_cyl("LampStem", 0.012, 0.012, 1.54, (1.48, -0.08, 0.78), mats["black_metal"], col=col_props)
    add_cyl("LampArch", 0.012, 0.012, 0.36, (1.34, -0.18, 1.58), mats["black_metal"], (math.radians(24), math.radians(-58), 0), col=col_props)
    make_ellipsoid("LampShade", (0.155, 0.155, 0.115), (1.18, -0.28, 1.48), mat=mats["black_metal"], col=col_props)
    make_ellipsoid("LampBulb", (0.052, 0.052, 0.042), (1.18, -0.28, 1.44), mat=mats["lamp_bulb"], col=col_props)

    # Round Wooden Side Table + Coaster + Mug + Hardcover Notebook
    add_cyl("SideTableTop", 0.24, 0.24, 0.028, (1.22, -1.32, 0.46), mats["oak"], col=col_props)
    for i in range(3):
        a = (i / 3.0) * math.pi * 2 + 0.4
        add_cyl(f"SideLeg_{i}", 0.012, 0.017, 0.46, (1.22 + math.cos(a) * 0.13, -1.32 + math.sin(a) * 0.13, 0.23),
                mats["oak"], (math.sin(a) * 0.14, -math.cos(a) * 0.14, 0), col=col_props)
    add_cyl("SideCoaster", 0.054, 0.054, 0.008, (1.15, -1.28, 0.478), mats["oak_dark"], col=col_props)
    add_cyl("SideMug", 0.036, 0.040, 0.086, (1.15, -1.28, 0.525), mats["mug"], col=col_props)
    add_box("SideNotebook", (0.14, 0.19, 0.024), (1.28, -1.38, 0.486), mats["black_metal"], (0, 0, 0.22), bevel=0.003, col=col_props)

    # 5. Center Woven Jute Rug & Foreground Knitted Pouf
    add_box("JuteRug", (1.56, 2.56, 0.016), (-0.10, -0.58, 0.010), mats["jute"], bevel=0.005, col=col_props, uv_scale=(3.0, 4.0))
    make_ellipsoid("KnittedPouf", (0.34, 0.34, 0.20), (-1.18, -1.62, 0.19), mat=mats["knit"], col=col_props, segs=24, rings=16)

    # 6. Build QK, Pypy & Husband Stylized 3D Avatars!
    build_qk_avatar(mats, col_avatars)
    build_pypy_avatar(mats, col_avatars)
    build_husband_avatar(mats, col_avatars)

    # 7. Warm Cycles Interior Lighting + Hero Camera (for Blender Render Verification!)
    def add_pt_light(name, loc, energy, color, radius=0.18):
        ld = bpy.data.lights.new(name=name, type="POINT")
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col_lights.objects.link(lo)

    add_pt_light("FloorLampLight", (1.14, -0.30, 1.34), 85.0, (1.0, 0.74, 0.42), 0.16)
    add_pt_light("ShelfWarmGlow1", (-1.30, -0.55, 1.65), 62.0, (1.0, 0.68, 0.34), 0.32)
    add_pt_light("ShelfWarmGlow2", (-1.30, 0.65, 1.35), 56.0, (1.0, 0.68, 0.34), 0.32)
    add_pt_light("CeilingWarmFill", (0.0, -0.25, 2.62), 34.0, (1.0, 0.86, 0.70), 0.85)
    add_pt_light("WindowDayFill", (0.28, 1.95, 2.02), 20.0, (0.85, 0.92, 1.0), 0.40)

    cam_data = bpy.data.cameras.new("StudyHeroCam")
    cam_data.lens = 24.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("StudyHeroCam", cam_data)
    cam_obj.location = (-0.30, -2.26, 1.44)
    aim_at(cam_obj, (0.06, 0.35, 1.06))
    col_lights.objects.link(cam_obj)
    scene.camera = cam_obj

    # Secondary close-up camera on QK & Pypy interacting!
    cam2_data = bpy.data.cameras.new("AvatarsCloseCam")
    cam2_data.lens = 34.0
    cam2_obj = bpy.data.objects.new("AvatarsCloseCam", cam2_data)
    cam2_obj.location = (-0.38, -1.78, 1.08)
    aim_at(cam2_obj, (0.64, -0.58, 0.64))
    col_lights.objects.link(cam2_obj)

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    # Pack images & save portable .blend
    bpy.ops.file.pack_all()
    blend_path = os.path.join(SCRIPT_DIR, "qk_pypy_study.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("Saved .blend:", blend_path)

    # Export clean GLB (meshes + materials + articulated avatar hierarchy, excluding Blender lights/cameras)
    glb_path = os.path.join(SITE_DIR, "assets", "models", "study_space.glb")
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        export_image_format="JPEG",
        export_jpeg_quality=92,
    )
    print("Exported GLB:", glb_path, "size:", os.path.getsize(glb_path))


if __name__ == "__main__":
    main()
