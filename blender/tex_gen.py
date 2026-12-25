import os
import bpy
import numpy as np


def _save_rgba_png(path, arr_uint8):
    """Save an (H, W, 4) uint8 numpy array to PNG via Blender's native Image API."""
    h, w, _ = arr_uint8.shape
    img = bpy.data.images.new(name=os.path.basename(path), width=w, height=h, alpha=True)
    # Blender image pixels are bottom-to-top float RGBA [0..1]
    flipped = np.flipud(arr_uint8).astype(np.float32) / 255.0
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def generate_textures(tex_dir):
    os.makedirs(tex_dir, exist_ok=True)
    paths = {}

    # 1. Glossy warm cream floor tile (256x256)
    w = h = 256
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    grad = ((xx % 128) + (yy % 128)) / 256.0
    arr[..., 0] = np.clip(238 - grad * 10, 0, 255)
    arr[..., 1] = np.clip(226 - grad * 11, 0, 255)
    arr[..., 2] = np.clip(210 - grad * 12, 0, 255)
    arr[..., 3] = 255
    grout = (xx % 128 < 3) | (yy % 128 < 3)
    arr[grout] = [206, 193, 175, 255]
    p = os.path.join(tex_dir, "floor_tile.png")
    _save_rgba_png(p, arr)
    paths["floor"] = p

    # 2. Warm honey oak wood grain (256x256)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    wave = np.sin(yy * 0.22 + np.sin(xx * 0.04) * 2.2) * 14 + np.cos(yy * 0.07) * 7
    arr[..., 0] = np.clip(202 + wave, 0, 255)
    arr[..., 1] = np.clip(156 + wave * 0.8, 0, 255)
    arr[..., 2] = np.clip(106 + wave * 0.55, 0, 255)
    arr[..., 3] = 255
    p = os.path.join(tex_dir, "oak.png")
    _save_rgba_png(p, arr)
    paths["oak"] = p

    # 3. Woven jute rug (256x256)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    weave = ((xx // 8 + (yy // 6) % 2) % 2) * 14 - 7 + np.sin(xx * 0.7 + yy * 0.5) * 6
    arr[..., 0] = np.clip(185 + weave, 0, 255)
    arr[..., 1] = np.clip(147 + weave * 0.85, 0, 255)
    arr[..., 2] = np.clip(102 + weave * 0.65, 0, 255)
    arr[..., 3] = 255
    arr[yy % 6 == 5] = [132, 98, 62, 255]
    p = os.path.join(tex_dir, "jute.png")
    _save_rgba_png(p, arr)
    paths["jute"] = p

    # 4. Woven rattan basket (256x256)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    shift = ((yy // 10) % 2) * 10
    cell = ((xx + shift) % 20)
    arr[..., 0] = 196
    arr[..., 1] = 148
    arr[..., 2] = 93
    arr[..., 3] = 255
    arr[(yy % 10 >= 8) | (cell >= 17)] = [122, 84, 45, 255]
    p = os.path.join(tex_dir, "rattan.png")
    _save_rgba_png(p, arr)
    paths["rattan"] = p

    # 5. Skadis perforated pegboard (256x192)
    ph, pw = 192, 256
    pyy, pxx = np.mgrid[0:ph, 0:pw]
    arr = np.zeros((ph, pw, 4), dtype=np.uint8)
    arr[..., 0] = 201
    arr[..., 1] = 158
    arr[..., 2] = 109
    arr[..., 3] = 255
    for r in range(8):
        cy = 20 + r * 22
        stag = (r % 2) * 9
        for c in range(12):
            cx = 18 + c * 19 + stag
            if cx < pw - 14:
                mask = (np.abs(pxx - cx) <= 2) & (np.abs(pyy - cy) <= 5)
                arr[mask] = [72, 50, 32, 255]
    p = os.path.join(tex_dir, "pegboard.png")
    _save_rgba_png(p, arr)
    paths["pegboard"] = p

    # 6. Blue & gold botanical pillow (256x256)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[:] = [72, 94, 115, 255]
    pat = np.sin(xx * 0.09) * np.cos(yy * 0.09) + np.sin((xx + yy) * 0.06) * 0.5
    gold_mask = pat > 0.35
    cream_mask = pat > 0.68
    arr[gold_mask] = [214, 180, 128, 255]
    arr[cream_mask] = [238, 224, 198, 255]
    p = os.path.join(tex_dir, "pillow.png")
    _save_rgba_png(p, arr)
    paths["pillow"] = p

    # 7. Knitted oatmeal fabric (pouf & throw blanket)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    knit = np.sin(xx * 0.6) * np.cos(yy * 0.45) * 16
    arr[..., 0] = np.clip(208 + knit, 0, 255)
    arr[..., 1] = np.clip(186 + knit * 0.9, 0, 255)
    arr[..., 2] = np.clip(156 + knit * 0.8, 0, 255)
    arr[..., 3] = 255
    p = os.path.join(tex_dir, "knit.png")
    _save_rgba_png(p, arr)
    paths["knit"] = p

    # 8. 3-Tone Sunburst Bass texture (256x256) — rich warm golden center to cherry-amber burst
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    dx = (xx - 128.0) / 128.0
    dy = (yy - 128.0) / 128.0
    dist = np.sqrt(dx * dx + dy * dy)
    arr[..., 0] = np.clip(252 - dist * 165, 28, 250)
    arr[..., 1] = np.clip(190 - dist * 195, 16, 195)
    arr[..., 2] = np.clip(68 - dist * 80, 10, 72)
    arr[..., 3] = 255
    p = os.path.join(tex_dir, "sunburst.png")
    _save_rgba_png(p, arr)
    paths["sunburst"] = p

    # 9. MacBook Mountain Lake Wallpaper (256x160)
    lh, lw = 160, 256
    ly, lx = np.mgrid[0:lh, 0:lw]
    arr = np.zeros((lh, lw, 4), dtype=np.uint8)
    t = ly / float(lh)
    arr[..., 0] = np.clip(55 + t * 145, 0, 255)
    arr[..., 1] = np.clip(102 + t * 95, 0, 255)
    arr[..., 2] = np.clip(172 + t * 35, 0, 255)
    arr[..., 3] = 255
    ridge = 96 - (np.abs((lx - 145) * 0.42) + np.sin(lx * 0.06) * 14)
    mtn = (ly > 62) & (ly < ridge)
    arr[mtn] = [84, 110, 142, 255]
    lake = ly >= 98
    arr[lake] = [44, 88, 138, 255]
    p = os.path.join(tex_dir, "laptop_screen.png")
    _save_rgba_png(p, arr)
    paths["laptop_screen"] = p

    # 10. Shelf Mountain Valley Painting (256x192)
    arr = np.zeros((ph, pw, 4), dtype=np.uint8)
    arr[:] = [232, 219, 196, 255]
    m1 = pyy > (72 + np.sin(pxx * 0.03) * 26)
    m2 = pyy > (118 + np.cos(pxx * 0.025) * 18)
    arr[m1] = [112, 128, 134, 255]
    arr[m2] = [78, 102, 82, 255]
    p = os.path.join(tex_dir, "shelf_painting.png")
    _save_rgba_png(p, arr)
    paths["shelf_painting"] = p

    # 11. Open Sheet Music Score Texture (256x160) for the White Digital Piano!
    sh, sw = 160, 256
    syy, sxx = np.mgrid[0:sh, 0:sw]
    arr = np.zeros((sh, sw, 4), dtype=np.uint8)
    arr[:] = [250, 246, 236, 255]
    # Center book spine crease
    arr[:, 126:130] = [212, 202, 186, 255]
    # Musical staves & noteheads across both pages
    for page_x0, page_x1 in ((16, 114), (142, 240)):
        for staff_y in (28, 66, 104):
            for ln in range(5):
                y_line = staff_y + ln * 4
                arr[y_line, page_x0:page_x1] = [95, 88, 78, 255]
            for nx in range(page_x0 + 8, page_x1 - 6, 11):
                ny = staff_y + ((nx * 7 + staff_y) % 16)
                nmask = ((sxx - nx) ** 2 + (syy - ny) ** 2) <= 6
                arr[nmask] = [48, 44, 40, 255]
    p = os.path.join(tex_dir, "sheet_music.png")
    _save_rgba_png(p, arr)
    paths["sheet_music"] = p

    # 12. Studio Monitor DAW Waveform Screen Texture (512x288)
    dh, dw = 288, 512
    dyy, dxx = np.mgrid[0:dh, 0:dw]
    arr = np.zeros((dh, dw, 4), dtype=np.uint8)
    arr[:] = [24, 22, 20, 255]
    # Top DAW transport bar & bottom toolbar
    arr[0:32, :] = [34, 31, 28, 255]
    arr[dh - 34:dh, :] = [32, 29, 26, 255]
    # Selected trim region highlight (subtle deep pine glow)
    arr[44:dh - 46, 118:382] = [34, 56, 46, 255]
    # Center zero-crossing line
    arr[140:142, 24:dw - 24] = [74, 68, 60, 255]
    # Stylized warm amber audio waveform bars
    for x in range(28, dw - 28, 4):
        nx = x / float(dw)
        env = 0.28 + 0.62 * abs(np.sin(nx * 19.0) * np.cos(nx * 7.3 + 0.6))
        amp = int(env * 66)
        in_sel = 118 <= x <= 382
        col_bar = [242, 182, 92, 255] if in_sel else [124, 110, 96, 255]
        arr[141 - amp:141 + amp, x:x + 2] = col_bar
    # Trim handles & bright playhead line
    arr[44:dh - 46, 116:120] = [92, 214, 162, 255]
    arr[44:dh - 46, 380:384] = [92, 214, 162, 255]
    arr[38:dh - 40, 228:231] = [255, 244, 220, 255]
    p = os.path.join(tex_dir, "studio_screen.png")
    _save_rgba_png(p, arr)
    paths["studio_screen"] = p

    return paths


def make_mat(name, color=(0.8, 0.8, 0.8, 1.0), roughness=0.5, metallic=0.0,
             tex_path=None, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if tex_path and os.path.exists(tex_path):
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = bpy.data.images.load(tex_path, check_existing=True)
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        if emission_strength > 0 and emission is None:
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    return mat


def create_all_materials(site_dir, tex_paths):
    assets_dir = os.path.join(site_dir, "assets")
    return {
        "wall": make_mat("Wall", (0.945, 0.895, 0.825, 1.0), roughness=0.88),
        "ceiling": make_mat("Ceiling", (0.965, 0.932, 0.885, 1.0), roughness=0.92),
        "floor": make_mat("Floor", roughness=0.24, tex_path=tex_paths["floor"]),
        "oak": make_mat("Oak", roughness=0.55, tex_path=tex_paths["oak"]),
        "oak_dark": make_mat("OakDark", (0.52, 0.36, 0.22, 1.0), roughness=0.56),
        "white_matte": make_mat("WhiteMatte", (0.95, 0.935, 0.905, 1.0), roughness=0.52),
        "white_metal": make_mat("WhiteMetal", (0.90, 0.89, 0.86, 1.0), roughness=0.36, metallic=0.45),
        "black_metal": make_mat("BlackMetal", (0.12, 0.115, 0.11, 1.0), roughness=0.36, metallic=0.65),
        "chrome": make_mat("Chrome", (0.86, 0.88, 0.90, 1.0), roughness=0.18, metallic=0.90),
        "jute": make_mat("JuteRug", roughness=0.94, tex_path=tex_paths["jute"]),
        "rattan": make_mat("Rattan", roughness=0.84, tex_path=tex_paths["rattan"]),
        "linen_box": make_mat("LinenBox", (0.76, 0.71, 0.64, 1.0), roughness=0.92),
        "pegboard": make_mat("Pegboard", roughness=0.72, tex_path=tex_paths["pegboard"]),
        "cream_fabric": make_mat("CreamFabric", (0.92, 0.88, 0.80, 1.0), roughness=0.90),
        "knit": make_mat("KnitFabric", roughness=0.95, tex_path=tex_paths["knit"]),
        "pillow": make_mat("Pillow", roughness=0.85, tex_path=tex_paths["pillow"]),
        "sunburst": make_mat("Sunburst", roughness=0.24, metallic=0.05, tex_path=tex_paths["sunburst"], emission_strength=0.18),
        "amp_tolex": make_mat("AmpTolex", (0.09, 0.088, 0.088, 1.0), roughness=0.72),
        "amp_grille": make_mat("AmpGrille", (0.18, 0.18, 0.19, 1.0), roughness=0.82),
        "laptop_metal": make_mat("LaptopMetal", (0.76, 0.78, 0.81, 1.0), roughness=0.26, metallic=0.78),
        "laptop_screen": make_mat("LaptopScreen", roughness=0.20, tex_path=tex_paths["laptop_screen"], emission_strength=0.85),
        "shelf_led": make_mat("ShelfLED", (1.0, 0.85, 0.62, 1.0), roughness=0.3, emission=(1.0, 0.70, 0.34), emission_strength=4.0),
        "moon_lamp": make_mat("MoonLamp", (1.0, 0.94, 0.82, 1.0), roughness=0.35, emission=(1.0, 0.80, 0.48), emission_strength=3.2),
        "lamp_bulb": make_mat("LampBulb", (1.0, 0.95, 0.85, 1.0), roughness=0.2, emission=(1.0, 0.78, 0.45), emission_strength=5.0),
        "pot": make_mat("CeramicPot", (0.87, 0.85, 0.81, 1.0), roughness=0.74),
        "mug": make_mat("CeramicMug", (0.88, 0.84, 0.78, 1.0), roughness=0.38),
        "soil": make_mat("Soil", (0.22, 0.16, 0.11, 1.0), roughness=0.95),
        "leaf_dark": make_mat("LeafDark", (0.18, 0.36, 0.17, 1.0), roughness=0.56),
        "leaf_mid": make_mat("LeafMid", (0.28, 0.49, 0.22, 1.0), roughness=0.54),
        "leaf_light": make_mat("LeafLight", (0.39, 0.60, 0.27, 1.0), roughness=0.52),
        "gold_fig": make_mat("GoldFigurine", (0.84, 0.58, 0.24, 1.0), roughness=0.38, metallic=0.14),
        "window_glass": make_mat("WindowGlass", (0.84, 0.90, 0.95, 1.0), roughness=0.15, emission=(0.68, 0.78, 0.88), emission_strength=0.65),
        "aura_art": make_mat("AuraArt", roughness=0.45, tex_path=os.path.join(assets_dir, "aura.jpg")),
        "qk_pypy_art": make_mat("QkPypyArt", roughness=0.45, tex_path=os.path.join(assets_dir, "qk-pypy-art.jpg")),
        "shelf_painting": make_mat("ShelfPainting", roughness=0.52, tex_path=tex_paths["shelf_painting"]),
        "sheet_music": make_mat("SheetMusic", roughness=0.78, tex_path=tex_paths["sheet_music"]),
        "piano_white": make_mat("PianoWhite", (0.965, 0.958, 0.945, 1.0), roughness=0.34),
        "piano_felt": make_mat("PianoFelt", (0.28, 0.14, 0.14, 1.0), roughness=0.90),
        "frame_mat": make_mat("FrameMat", (0.97, 0.94, 0.89, 1.0), roughness=0.86),
        # Avatar materials (QK & Pypy!)
        "qk_skin": make_mat("QkSkin", (0.96, 0.80, 0.69, 1.0), roughness=0.62),
        "qk_blush": make_mat("QkBlush", (0.94, 0.62, 0.56, 1.0), roughness=0.70),
        "qk_hair": make_mat("QkHair", (0.045, 0.036, 0.032, 1.0), roughness=0.42),
        "qk_glasses": make_mat("QkGlasses", (0.15, 0.13, 0.12, 1.0), roughness=0.28, metallic=0.72),
        "qk_sweater": make_mat("QkSweater", (0.95, 0.91, 0.84, 1.0), roughness=0.88),
        "qk_pants": make_mat("QkPants", (0.28, 0.34, 0.40, 1.0), roughness=0.82),
        "qk_lip": make_mat("QkLip", (0.84, 0.52, 0.48, 1.0), roughness=0.48),
        "eye_dark": make_mat("EyeDark", (0.09, 0.07, 0.06, 1.0), roughness=0.12),
        "eye_spark": make_mat("EyeSpark", (1.0, 1.0, 1.0, 1.0), roughness=0.1, emission=(1.0, 1.0, 1.0), emission_strength=0.6),
        "pypy_sable": make_mat("PypySable", (0.79, 0.47, 0.20, 1.0), roughness=0.82),
        "pypy_mahogany": make_mat("PypyMahogany", (0.31, 0.17, 0.10, 1.0), roughness=0.84),
        "pypy_white": make_mat("PypyWhite", (0.97, 0.95, 0.90, 1.0), roughness=0.86),
        "pypy_nose": make_mat("PypyNose", (0.08, 0.07, 0.07, 1.0), roughness=0.24),
        "pypy_tongue": make_mat("PypyTongue", (0.92, 0.49, 0.52, 1.0), roughness=0.42),
        # Husband avatar materials (dark navy polo, rectangular metal glasses, casual stone-taupe pants)
        "husband_skin": make_mat("HusbandSkin", (0.93, 0.76, 0.64, 1.0), roughness=0.62),
        "husband_blush": make_mat("HusbandBlush", (0.90, 0.60, 0.54, 1.0), roughness=0.72),
        "husband_hair": make_mat("HusbandHair", (0.04, 0.035, 0.032, 1.0), roughness=0.44),
        "husband_glasses": make_mat("HusbandGlasses", (0.24, 0.25, 0.28, 1.0), roughness=0.22, metallic=0.82),
        "husband_polo": make_mat("HusbandPolo", (0.075, 0.105, 0.165, 1.0), roughness=0.82),
        "husband_collar_trim": make_mat("HusbandCollarTrim", (0.82, 0.84, 0.86, 1.0), roughness=0.72),
        "husband_pants": make_mat("HusbandPants", (0.56, 0.50, 0.43, 1.0), roughness=0.84),
        "husband_socks": make_mat("HusbandSocks", (0.34, 0.36, 0.40, 1.0), roughness=0.90),
        "husband_lip": make_mat("HusbandLip", (0.76, 0.50, 0.45, 1.0), roughness=0.52),
        # Upgraded Home Studio Audio Desk Gear materials
        "studio_screen": make_mat("StudioScreen", roughness=0.16, tex_path=tex_paths["studio_screen"], emission_strength=0.95),
        "speaker_body": make_mat("SpeakerBody", (0.11, 0.105, 0.10, 1.0), roughness=0.62),
        "speaker_cone": make_mat("SpeakerCone", (0.94, 0.92, 0.87, 1.0), roughness=0.48),
        "acoustic_foam": make_mat("AcousticFoam", (0.16, 0.155, 0.15, 1.0), roughness=0.95),
        "interface_body": make_mat("InterfaceBody", (0.46, 0.11, 0.13, 1.0), roughness=0.28, metallic=0.72),
        "desk_mat": make_mat("DeskMat", (0.28, 0.26, 0.24, 1.0), roughness=0.94),
        "keycap_ivory": make_mat("KeycapIvory", (0.94, 0.91, 0.85, 1.0), roughness=0.55),
        "keycap_pine": make_mat("KeycapPine", (0.15, 0.34, 0.26, 1.0), roughness=0.50),
        "mic_gold": make_mat("MicGold", (0.80, 0.64, 0.36, 1.0), roughness=0.30, metallic=0.78),
        "pop_mesh": make_mat("PopMesh", (0.14, 0.14, 0.15, 1.0), roughness=0.88),
        "led_green": make_mat("LedGreen", (0.20, 0.92, 0.52, 1.0), roughness=0.2, emission=(0.20, 0.96, 0.52), emission_strength=3.6),
        "led_amber": make_mat("LedAmber", (1.0, 0.72, 0.24, 1.0), roughness=0.2, emission=(1.0, 0.72, 0.24), emission_strength=3.2),
    }
