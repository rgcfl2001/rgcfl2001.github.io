import math
import bpy
import bmesh


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, col=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.08
    obj.location = loc
    obj.rotation_euler = rot
    (col or bpy.context.scene.collection).objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def make_ellipsoid(name, radii=(0.1, 0.1, 0.1), loc=(0, 0, 0), rot=(0, 0, 0),
                   mat=None, parent=None, col=None, segs=22, rings=16):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=radii, verts=bm.verts)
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


def make_capsule_limb(name, radius=0.04, length=0.22, loc=(0, 0, 0), rot=(0, 0, 0),
                      mat=None, parent=None, col=None):
    """Smooth rounded limb extending from Z=0 to Z=-length (joint pivot at origin)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.x *= radius
            v.co.y *= radius
            v.co.z = v.co.z * radius
        else:
            v.co.x *= radius * 0.88
            v.co.y *= radius * 0.88
            v.co.z = v.co.z * radius - length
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


def make_torus(name, major_r=0.032, minor_r=0.003, loc=(0, 0, 0), rot=(0, 0, 0),
               mat=None, parent=None, col=None, arc=math.pi * 2):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    segs_maj = 28
    segs_min = 10
    rings = []
    max_i = segs_maj if arc >= math.pi * 1.99 else segs_maj + 1
    for i in range(max_i):
        a = (i / segs_maj) * arc
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(segs_min):
            b = (j / segs_min) * math.pi * 2
            r = major_r + math.cos(b) * minor_r
            z = math.sin(b) * minor_r
            ring.append(bm.verts.new((ca * r, sa * r, z)))
        rings.append(ring)
    for i in range(len(rings) - 1 if arc < math.pi * 1.99 else len(rings)):
        r1 = rings[i]
        r2 = rings[(i + 1) % len(rings)]
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            bm.faces.new((r1[j], r2[j], r2[jn], r1[jn]))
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


def build_qk_avatar(mats, col):
    """
    Build stylized 3D QK seated in the cream armchair (X=0.98, Y=-0.52, Z=0.45),
    angled in an open 3/4 view toward Pypy & the viewer so her smiling face, round glasses,
    flowing dark hair, and reaching hand are all clearly visible!
    """
    # Armchair faces (-cos 14°, -sin 14°) -> open 3/4 toward front-left rug!
    yaw = math.radians(112)  # Local +Y points toward (-0.93, -0.37) -> right toward Pypy & front-left!
    root = make_empty("QK_Root", loc=(0.98, -0.52, 0.44), rot=(0, 0, yaw), col=col)

    # Seated fuller hips & well-proportioned cozy trousers legs (natural balanced silhouette!)
    make_ellipsoid("QK_Hips", (0.168, 0.145, 0.112), (0, 0.03, 0.02), mat=mats["qk_pants"], parent=root, col=col)
    for sx, side in [(-0.080, "L"), (0.080, "R")]:
        make_capsule_limb(f"QK_Thigh_{side}", 0.076, 0.25, (sx, 0.04, 0.03), (math.radians(84), 0, 0), mats["qk_pants"], root, col)
        # Soft rounded knee + fuller relaxed-fit trouser calf + cozy cuff & slipper
        make_ellipsoid(f"QK_Knee_{side}", (0.068, 0.068, 0.066), (sx, 0.285, 0.002), mat=mats["qk_pants"], parent=root, col=col)
        make_capsule_limb(f"QK_Calf_{side}", 0.065, 0.255, (sx, 0.285, -0.005), (math.radians(10), 0, 0), mats["qk_pants"], root, col)
        make_ellipsoid(f"QK_Cuff_{side}", (0.064, 0.064, 0.024), (sx, 0.33, -0.255), mat=mats["qk_pants"], parent=root, col=col)
        make_ellipsoid(f"QK_Foot_{side}", (0.056, 0.096, 0.040), (sx, 0.375, -0.285), mat=mats["qk_sweater"], parent=root, col=col)

    # Articulated Torso (Cream turtleneck sweater from qk.jpeg!)
    torso = make_empty("QK_Torso", loc=(0, 0.02, 0.06), rot=(math.radians(-8), 0, 0), parent=root, col=col)
    make_ellipsoid("QK_SweaterBody", (0.142, 0.104, 0.195), (0, 0, 0.16), mat=mats["qk_sweater"], parent=torso, col=col)
    make_ellipsoid("QK_Turtleneck", (0.068, 0.065, 0.046), (0, 0.006, 0.345), mat=mats["qk_sweater"], parent=torso, col=col)

    # Articulated Head Group
    head_grp = make_empty("QK_Head", loc=(0, 0.015, 0.38), rot=(math.radians(-8), 0, math.radians(-12)), parent=torso, col=col)
    make_ellipsoid("QK_Face", (0.116, 0.106, 0.128), (0, 0, 0.11), mat=mats["qk_skin"], parent=head_grp, col=col, segs=28, rings=20)
    make_ellipsoid("QK_Nose", (0.013, 0.017, 0.015), (0, 0.106, 0.098), mat=mats["qk_skin"], parent=head_grp, col=col)
    for sx in (-0.062, 0.062):
        make_ellipsoid("QK_Blush", (0.024, 0.008, 0.014), (sx, 0.094, 0.084), mat=mats["qk_blush"], parent=head_grp, col=col)

    # Sweet warm smile
    make_torus("QK_Smile", major_r=0.025, minor_r=0.0042, loc=(0, 0.100, 0.072),
               rot=(math.radians(88), math.radians(180), math.radians(28)),
               mat=mats["qk_lip"], parent=head_grp, col=col, arc=math.radians(125))

    # Expressive dark eyes + white catchlights + eyebrows
    for sx, side in [(-0.043, "L"), (0.043, "R")]:
        make_ellipsoid(f"QK_Eye_{side}", (0.017, 0.011, 0.019), (sx, 0.099, 0.116), mat=mats["eye_dark"], parent=head_grp, col=col)
        make_ellipsoid(f"QK_Spark_{side}", (0.0055, 0.0045, 0.0055), (sx + 0.005, 0.109, 0.122), mat=mats["eye_spark"], parent=head_grp, col=col)
        brow_rot = (0, math.radians(-7 if sx < 0 else 7), 0)
        make_ellipsoid(f"QK_Brow_{side}", (0.024, 0.006, 0.005), (sx, 0.101, 0.146), rot=brow_rot, mat=mats["qk_hair"], parent=head_grp, col=col)

    # Signature Thin Dark Round Wire-Frame Glasses!
    for sx in (-0.044, 0.044):
        make_torus("QK_GlassRim", major_r=0.032, minor_r=0.0030, loc=(sx, 0.112, 0.115),
                   rot=(math.radians(90), 0, 0), mat=mats["qk_glasses"], parent=head_grp, col=col)
    make_ellipsoid("QK_GlassBridge", (0.013, 0.003, 0.003), (0, 0.113, 0.118), mat=mats["qk_glasses"], parent=head_grp, col=col)
    for sx in (-0.077, 0.077):
        make_ellipsoid("QK_GlassTemple", (0.003, 0.055, 0.003), (sx, 0.060, 0.118), mat=mats["qk_glasses"], parent=head_grp, col=col)

    # Sleek Parted Long Dark Flowing Hair (smooth natural silhouette without any top lump!)
    make_ellipsoid("QK_HairCrown", (0.126, 0.120, 0.132), (0, -0.015, 0.122), mat=mats["qk_hair"], parent=head_grp, col=col, segs=28, rings=20)
    make_ellipsoid("QK_HairBack", (0.134, 0.072, 0.24), (0, -0.062, -0.01), (math.radians(-6), 0, 0), mat=mats["qk_hair"], parent=head_grp, col=col)
    for sx, tilt in [(-0.096, 7), (0.096, -7)]:
        make_ellipsoid("QK_HairSideTop", (0.036, 0.060, 0.118), (sx, 0.010, 0.056),
                       (math.radians(8), math.radians(tilt), 0), mat=mats["qk_hair"], parent=head_grp, col=col)
        make_ellipsoid("QK_HairSideFlow", (0.036, 0.048, 0.155), (sx * 1.04, 0.024, -0.052),
                       (math.radians(12), math.radians(tilt * 0.5), 0), mat=mats["qk_hair"], parent=head_grp, col=col)

    # Articulated Right Arm (proportional cozy sweater sleeve reaching comfortably to Pypy!)
    r_arm = make_empty("QK_RightArm", loc=(0.148, 0.02, 0.30), rot=(math.radians(48), 0, math.radians(-8)), parent=torso, col=col)
    make_capsule_limb("QK_RightUpperArm", 0.047, 0.22, (0, 0, 0), (0, 0, 0), mats["qk_sweater"], r_arm, col)
    r_fore = make_empty("QK_RightForearm", loc=(0, 0, -0.22), rot=(math.radians(38), 0, math.radians(-14)), parent=r_arm, col=col)
    make_capsule_limb("QK_RightLowerArm", 0.042, 0.21, (0, 0, 0), (0, 0, 0), mats["qk_sweater"], r_fore, col)
    make_ellipsoid("QK_RightHand", (0.033, 0.042, 0.024), (0, 0.006, -0.225), mat=mats["qk_skin"], parent=r_fore, col=col)

    # Articulated Left Arm resting warmly near lap
    l_arm = make_empty("QK_LeftArm", loc=(-0.148, 0.01, 0.30), rot=(math.radians(30), 0, math.radians(10)), parent=torso, col=col)
    make_capsule_limb("QK_LeftUpperArm", 0.047, 0.21, (0, 0, 0), (0, 0, 0), mats["qk_sweater"], l_arm, col)
    l_fore = make_empty("QK_LeftForearm", loc=(0, 0, -0.21), rot=(math.radians(56), 0, math.radians(24)), parent=l_arm, col=col)
    make_capsule_limb("QK_LeftLowerArm", 0.042, 0.19, (0, 0, 0), (0, 0, 0), mats["qk_sweater"], l_fore, col)
    make_ellipsoid("QK_LeftHand", (0.032, 0.040, 0.024), (0, 0.008, -0.205), mat=mats["qk_skin"], parent=l_fore, col=col)

    return root


def build_pypy_avatar(mats, col):
    """
    Build stylized 3D Pypy (Shetland Sheepdog / Sheltie!) on the woven jute rug at (0.36, -0.74, 0.015),
    angled in an open V-composition toward QK so BOTH Pypy's adorable Sheltie face & QK's face
    shine clearly toward the viewer while interacting!
    """
    # Positioned 19cm out in front of QK's knees so Pypy's extended white paw & QK's palm physically touch mid-air!
    yaw = math.radians(-104)
    root = make_empty("Pypy_Root", loc=(0.31, -0.39, 0.015), rot=(0, 0, yaw), col=col)
    root.scale = (1.08, 1.08, 1.08)

    body_grp = make_empty("Pypy_Body", loc=(0, 0, 0), parent=root, col=col)

    # Seated golden-sable body & mahogany saddle
    make_ellipsoid("Pypy_Haunch", (0.122, 0.132, 0.112), (0, -0.05, 0.11), mat=mats["pypy_sable"], parent=body_grp, col=col)
    make_ellipsoid("Pypy_Torso", (0.115, 0.142, 0.155), (0, 0.02, 0.21), (math.radians(-22), 0, 0), mat=mats["pypy_sable"], parent=body_grp, col=col)
    make_ellipsoid("Pypy_Saddle", (0.106, 0.112, 0.115), (0, -0.032, 0.205), (math.radians(-20), 0, 0), mat=mats["pypy_mahogany"], parent=body_grp, col=col)

    # Fluffy White Sheltie Chest Ruff / Mane
    ruff = make_empty("Pypy_Ruff", loc=(0, 0.075, 0.265), parent=body_grp, col=col)
    make_ellipsoid("Pypy_RuffMain", (0.135, 0.110, 0.126), (0, 0.018, 0.0), (math.radians(14), 0, 0), mat=mats["pypy_white"], parent=ruff, col=col)
    for sx in (-0.088, 0.088):
        make_ellipsoid("Pypy_RuffSide", (0.068, 0.078, 0.096), (sx, -0.008, 0.018), mat=mats["pypy_white"], parent=ruff, col=col)
    make_ellipsoid("Pypy_RuffBib", (0.090, 0.068, 0.098), (0, 0.052, -0.065), (math.radians(-18), 0, 0), mat=mats["pypy_white"], parent=ruff, col=col)

    # Back tucked white paws
    for sx in (-0.096, 0.096):
        make_ellipsoid("Pypy_BackPaw", (0.036, 0.060, 0.028), (sx, 0.04, 0.026), mat=mats["pypy_white"], parent=body_grp, col=col)

    # Front Left & Right Paws (cleanly rooted near front chest so raised paw extends clearly out past the white ruff!)
    paw_l = make_empty("Pypy_PawL", loc=(-0.068, 0.115, 0.20), parent=body_grp, col=col)
    make_capsule_limb("Pypy_LegL", 0.030, 0.168, (0, 0, 0), (math.radians(6), 0, 0), mats["pypy_sable"], paw_l, col)
    make_ellipsoid("Pypy_FootL", (0.035, 0.052, 0.026), (0, 0.025, -0.178), mat=mats["pypy_white"], parent=paw_l, col=col)

    paw_r = make_empty("Pypy_PawR", loc=(0.068, 0.115, 0.20), parent=body_grp, col=col)
    make_capsule_limb("Pypy_LegR", 0.030, 0.168, (0, 0, 0), (math.radians(6), 0, 0), mats["pypy_sable"], paw_r, col)
    make_ellipsoid("Pypy_FootR", (0.036, 0.054, 0.027), (0, 0.025, -0.178), mat=mats["pypy_white"], parent=paw_r, col=col)

    # Smooth Integrated Plumed Sheltie Tail!
    tail = make_empty("Pypy_Tail", loc=(0, -0.145, 0.095), rot=(math.radians(-28), 0, 0), parent=body_grp, col=col)
    make_ellipsoid("Pypy_TailPlume", (0.048, 0.135, 0.050), (0, -0.10, 0.03), (math.radians(18), 0, 0), mat=mats["pypy_sable"], parent=tail, col=col)
    make_ellipsoid("Pypy_TailTip", (0.036, 0.075, 0.036), (0, -0.21, 0.062), (math.radians(22), 0, 0), mat=mats["pypy_white"], parent=tail, col=col)

    # Articulated Sheltie Head (looking affectionately toward QK & viewer!)
    head = make_empty("Pypy_Head", loc=(0, 0.085, 0.365), rot=(math.radians(-14), 0, math.radians(-14)), parent=body_grp, col=col)
    make_ellipsoid("Pypy_Skull", (0.094, 0.100, 0.086), (0, 0, 0.045), mat=mats["pypy_sable"], parent=head, col=col)

    # Soft feathered Sheltie cheek ruffs
    for sx, tilt in [(-0.082, -16), (0.082, 16)]:
        make_ellipsoid("Pypy_CheekFluff", (0.038, 0.058, 0.048), (sx, -0.008, 0.030),
                       (0, math.radians(tilt), 0), mat=mats["pypy_mahogany"], parent=head, col=col)
        make_ellipsoid("Pypy_CheekWhite", (0.036, 0.050, 0.044), (sx * 0.90, 0.015, 0.008),
                       (0, math.radians(tilt), 0), mat=mats["pypy_white"], parent=head, col=col)

    # Tapered Sheltie Muzzle + White Blaze
    make_ellipsoid("Pypy_Muzzle", (0.046, 0.086, 0.042), (0, 0.090, 0.026), (math.radians(8), 0, 0), mat=mats["pypy_sable"], parent=head, col=col)
    make_ellipsoid("Pypy_WhiteBlaze", (0.024, 0.090, 0.044), (0, 0.092, 0.030), (math.radians(8), 0, 0), mat=mats["pypy_white"], parent=head, col=col)
    make_ellipsoid("Pypy_ForeheadBlaze", (0.015, 0.045, 0.042), (0, 0.054, 0.068), (math.radians(-22), 0, 0), mat=mats["pypy_white"], parent=head, col=col)

    make_ellipsoid("Pypy_Nose", (0.020, 0.019, 0.016), (0, 0.174, 0.034), mat=mats["pypy_nose"], parent=head, col=col)
    make_ellipsoid("Pypy_LowerJaw", (0.032, 0.066, 0.021), (0, 0.080, 0.002), (math.radians(14), 0, 0), mat=mats["pypy_white"], parent=head, col=col)
    tongue = make_ellipsoid("Pypy_Tongue", (0.018, 0.036, 0.008), (0, 0.125, 0.005), (math.radians(20), 0, 0), mat=mats["pypy_tongue"], parent=head, col=col)
    tongue.name = "Pypy_Tongue"

    for sx, side in [(-0.043, "L"), (0.043, "R")]:
        make_ellipsoid(f"Pypy_Eye_{side}", (0.016, 0.016, 0.017), (sx, 0.077, 0.062), mat=mats["eye_dark"], parent=head, col=col)
        make_ellipsoid(f"Pypy_Spark_{side}", (0.0055, 0.0055, 0.0055), (sx + 0.004, 0.090, 0.068), mat=mats["eye_spark"], parent=head, col=col)

    # Perky Semi-Tipped Sheltie Ears spaced naturally at temples!
    for sx, side, roll in [(-0.064, "EarL", 22), (0.064, "EarR", -22)]:
        ear_piv = make_empty(f"Pypy_{side}", loc=(sx, -0.012, 0.102), rot=(math.radians(10), math.radians(roll), 0), parent=head, col=col)
        make_ellipsoid(f"Pypy_{side}_Base", (0.032, 0.020, 0.058), (0, 0, 0.040), mat=mats["pypy_mahogany"], parent=ear_piv, col=col)
        make_ellipsoid(f"Pypy_{side}_Inner", (0.020, 0.013, 0.042), (0, 0.009, 0.036), mat=mats["pypy_sable"], parent=ear_piv, col=col)
        make_ellipsoid(f"Pypy_{side}_Tip", (0.024, 0.026, 0.016), (0, 0.020, 0.090),
                       (math.radians(40), 0, 0), mat=mats["pypy_mahogany"], parent=ear_piv, col=col)

    return root


def make_rounded_rect_rim(name, half_w=0.032, half_h=0.020, corner_r=0.007, tube_r=0.0026,
                          loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, col=None):
    """Build a smooth closed rounded-rectangle frame in the local XZ plane (facing +Y)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    cr = min(corner_r, half_w * 0.48, half_h * 0.48)
    corners = [
        (half_w - cr, half_h - cr, 0.0, math.pi * 0.5),
        (-(half_w - cr), half_h - cr, math.pi * 0.5, math.pi),
        (-(half_w - cr), -(half_h - cr), math.pi, math.pi * 1.5),
        (half_w - cr, -(half_h - cr), math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    segs_corner = 6
    for cx, cz, a0, a1 in corners:
        for k in range(segs_corner):
            a = a0 + (a1 - a0) * (k / segs_corner)
            pts.append((cx + math.cos(a) * cr, 0.0, cz + math.sin(a) * cr))

    n_pts = len(pts)
    segs_min = 8
    rings = []
    for i in range(n_pts):
        p_prev = pts[(i - 1) % n_pts]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n_pts]
        tx = p_next[0] - p_prev[0]
        tz = p_next[2] - p_prev[2]
        tlen = math.hypot(tx, tz) or 1.0
        tx /= tlen
        tz /= tlen
        # Outward normal in XZ plane and perpendicular Y axis
        nx, nz = tz, -tx
        ring = []
        for j in range(segs_min):
            b = (j / segs_min) * math.pi * 2.0
            cb, sb = math.cos(b), math.sin(b)
            vx = p_curr[0] + nx * cb * tube_r
            vy = p_curr[1] + sb * tube_r
            vz = p_curr[2] + nz * cb * tube_r
            ring.append(bm.verts.new((vx, vy, vz)))
        rings.append(ring)

    for i in range(n_pts):
        r1 = rings[i]
        r2 = rings[(i + 1) % n_pts]
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            bm.faces.new((r1[j], r2[j], r2[jn], r1[jn]))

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


def build_husband_avatar(mats, col):
    """
    Build stylized 3D Husband seated cross-legged on the floor right in front of the wardrobe
    and beside QK & Pypy (X=0.92, Y=0.90, Z=0.0), angled in an open 3/4 view toward QK, Pypy,
    and the camera! Features his short neat side-parted black hair with clean forehead,
    thin rectangular metal glasses, gentle warm smile, and dark navy polo shirt with light collar trim.
    """
    # Local +Y points toward (-0.37, -0.93) -> warmly toward QK, Pypy & the viewer!
    yaw = math.radians(158)
    root = make_empty("Husband_Root", loc=(0.92, 0.90, 0.0), rot=(0, 0, yaw), col=col)

    # Cross-legged seated lower body resting directly on the floor (Z=0)
    make_ellipsoid("Husband_Hips", (0.176, 0.146, 0.098), (0, 0.0, 0.094), mat=mats["husband_pants"], parent=root, col=col)

    # Left leg (outer/front in cross-legged pose)
    make_capsule_limb("Husband_Thigh_L", 0.070, 0.250, (-0.088, 0.024, 0.080),
                      (math.radians(89), 0, math.radians(36)), mats["husband_pants"], root, col)
    make_ellipsoid("Husband_Knee_L", (0.066, 0.066, 0.062), (-0.235, 0.226, 0.075),
                   mat=mats["husband_pants"], parent=root, col=col)
    make_capsule_limb("Husband_Calf_L", 0.058, 0.260, (-0.235, 0.226, 0.071),
                      (math.radians(87), 0, math.radians(-84)), mats["husband_pants"], root, col)
    make_ellipsoid("Husband_Cuff_L", (0.054, 0.054, 0.022), (0.022, 0.252, 0.057),
                   (0, math.radians(90), math.radians(-84)), mat=mats["husband_pants"], parent=root, col=col)
    make_ellipsoid("Husband_Foot_L", (0.046, 0.084, 0.036), (0.062, 0.246, 0.045),
                   (0, 0, math.radians(-70)), mat=mats["husband_socks"], parent=root, col=col)

    # Right leg (tucked cleanly behind left calf with zero mesh intersection)
    make_capsule_limb("Husband_Thigh_R", 0.070, 0.250, (0.088, 0.024, 0.080),
                      (math.radians(89), 0, math.radians(-36)), mats["husband_pants"], root, col)
    make_ellipsoid("Husband_Knee_R", (0.066, 0.066, 0.062), (0.235, 0.226, 0.075),
                   mat=mats["husband_pants"], parent=root, col=col)
    make_capsule_limb("Husband_Calf_R", 0.058, 0.250, (0.235, 0.226, 0.063),
                      (math.radians(87), 0, math.radians(102)), mats["husband_pants"], root, col)
    make_ellipsoid("Husband_Cuff_R", (0.054, 0.054, 0.022), (-0.008, 0.174, 0.051),
                   (0, math.radians(90), math.radians(102)), mat=mats["husband_pants"], parent=root, col=col)
    make_ellipsoid("Husband_Foot_R", (0.046, 0.082, 0.035), (-0.050, 0.162, 0.043),
                   (0, 0, math.radians(78)), mat=mats["husband_socks"], parent=root, col=col)

    # Articulated Torso (Dark Navy Polo Shirt with smooth sloped shoulders, folded collar & light trim)
    torso = make_empty("Husband_Torso", loc=(0, -0.008, 0.122), rot=(math.radians(-4), 0, 0), parent=root, col=col)
    make_ellipsoid("Husband_ShirtBody", (0.162, 0.114, 0.198), (0, 0, 0.172),
                   mat=mats["husband_polo"], parent=torso, col=col)
    # Soft upper-shoulder yoke so sleeves blend naturally with zero boxy shoulder pads
    make_ellipsoid("Husband_Shoulders", (0.174, 0.088, 0.068), (0, 0.0, 0.292),
                   mat=mats["husband_polo"], parent=torso, col=col)
    make_ellipsoid("Husband_Neck", (0.048, 0.046, 0.048), (0, 0.008, 0.366),
                   mat=mats["husband_skin"], parent=torso, col=col)

    # Polo Collar (back wrap + angled left/right collar flaps with crisp light trim + front placket)
    make_torus("Husband_CollarBack", major_r=0.064, minor_r=0.013, loc=(0, -0.004, 0.352),
               rot=(math.radians(10), 0, math.radians(160)), mat=mats["husband_polo"],
               parent=torso, col=col, arc=math.radians(220))
    for sx, side, yaw_c, roll_c in [(-0.043, "L", 28, -22), (0.043, "R", -28, 22)]:
        make_ellipsoid(f"Husband_CollarFlap_{side}", (0.040, 0.017, 0.022), (sx, 0.060, 0.340),
                       (math.radians(22), math.radians(roll_c), math.radians(yaw_c)),
                       mat=mats["husband_polo"], parent=torso, col=col)
        make_ellipsoid(f"Husband_CollarTrim_{side}", (0.038, 0.007, 0.006), (sx, 0.072, 0.329),
                       (math.radians(22), math.radians(roll_c), math.radians(yaw_c)),
                       mat=mats["husband_collar_trim"], parent=torso, col=col)
    make_ellipsoid("Husband_Placket", (0.015, 0.011, 0.050), (0, 0.104, 0.290),
                   (math.radians(-12), 0, 0), mat=mats["husband_polo"], parent=torso, col=col)
    for bz in (0.306, 0.278):
        make_ellipsoid("Husband_Button", (0.0055, 0.0045, 0.0055), (0, 0.114, bz),
                       mat=mats["husband_collar_trim"], parent=torso, col=col)

    # Articulated Head Group (angled warmly toward QK, Pypy & viewer)
    head_grp = make_empty("Husband_Head", loc=(0, 0.014, 0.398), rot=(math.radians(2), 0, math.radians(6)), parent=torso, col=col)
    make_ellipsoid("Husband_Face", (0.123, 0.110, 0.128), (0, 0, 0.112),
                   mat=mats["husband_skin"], parent=head_grp, col=col, segs=28, rings=20)
    # Visible neat ears (exposed by short hair)
    for sx, side in [(-0.120, "L"), (0.120, "R")]:
        make_ellipsoid(f"Husband_Ear_{side}", (0.017, 0.021, 0.030), (sx, -0.004, 0.106),
                       mat=mats["husband_skin"], parent=head_grp, col=col)
    make_ellipsoid("Husband_Nose", (0.015, 0.018, 0.015), (0, 0.110, 0.097),
                   mat=mats["husband_skin"], parent=head_grp, col=col)
    for sx in (-0.066, 0.066):
        make_ellipsoid("Husband_Blush", (0.022, 0.007, 0.012), (sx, 0.098, 0.083),
                       mat=mats["husband_blush"], parent=head_grp, col=col)

    # Mathematically symmetric gentle warm closed-mouth smile (centered at bottom of XZ plane!)
    # For arc=110 deg, Rx(90) puts arc in XZ, Ry(90 + 55 = 145) centers midpoint straight down at (0, 0, -1).
    make_torus("Husband_Smile", major_r=0.025, minor_r=0.0038, loc=(0, 0.103, 0.087),
               rot=(math.radians(90), math.radians(145), 0),
               mat=mats["husband_lip"], parent=head_grp, col=col, arc=math.radians(110))

    # Friendly warm eyes + catchlights + fuller neat eyebrows
    for sx, side in [(-0.044, "L"), (0.044, "R")]:
        make_ellipsoid(f"Husband_Eye_{side}", (0.0155, 0.011, 0.0155), (sx, 0.103, 0.114),
                       mat=mats["eye_dark"], parent=head_grp, col=col)
        make_ellipsoid(f"Husband_Spark_{side}", (0.0052, 0.0042, 0.0052), (sx + 0.0045, 0.113, 0.119),
                       mat=mats["eye_spark"], parent=head_grp, col=col)
        brow_rot = (0, math.radians(-5 if sx < 0 else 5), 0)
        make_ellipsoid(f"Husband_Brow_{side}", (0.027, 0.006, 0.0062), (sx, 0.105, 0.144),
                       rot=brow_rot, mat=mats["husband_hair"], parent=head_grp, col=col)

    # Signature Thin Rectangular Metal Glasses!
    for sx, side in [(-0.046, "L"), (0.046, "R")]:
        make_rounded_rect_rim(f"Husband_GlassRim_{side}", half_w=0.033, half_h=0.020, corner_r=0.007, tube_r=0.0025,
                              loc=(sx, 0.117, 0.114), mat=mats["husband_glasses"], parent=head_grp, col=col)
    make_ellipsoid("Husband_GlassBridge", (0.013, 0.0028, 0.0028), (0, 0.118, 0.119),
                   mat=mats["husband_glasses"], parent=head_grp, col=col)
    for sx, side in [(-0.080, "L"), (0.080, "R")]:
        make_ellipsoid(f"Husband_GlassTemple_{side}", (0.0028, 0.060, 0.0028), (sx, 0.058, 0.118),
                       mat=mats["husband_glasses"], parent=head_grp, col=col)

    # Sleek Short Side-Parted Black Hair with clean open forehead (matching reference photo!)
    make_ellipsoid("Husband_HairCrown", (0.125, 0.116, 0.106), (0, -0.020, 0.156),
                   mat=mats["husband_hair"], parent=head_grp, col=col, segs=28, rings=20)
    make_ellipsoid("Husband_HairBack", (0.118, 0.064, 0.104), (0, -0.068, 0.102),
                   (math.radians(-6), 0, 0), mat=mats["husband_hair"], parent=head_grp, col=col)
    # Sleeker swept side-part volume (higher forehead hairline, parted at his right +X sweeping gently to -X)
    make_ellipsoid("Husband_HairTopSweep", (0.086, 0.076, 0.042), (-0.024, 0.022, 0.208),
                   (math.radians(10), math.radians(-10), math.radians(10)),
                   mat=mats["husband_hair"], parent=head_grp, col=col, segs=24, rings=16)
    make_ellipsoid("Husband_HairFringeL", (0.050, 0.044, 0.030), (-0.074, 0.052, 0.188),
                   (math.radians(16), math.radians(-22), math.radians(18)),
                   mat=mats["husband_hair"], parent=head_grp, col=col)
    # Neater right-side hair beside the part (+X) leaving a clean open forehead
    make_ellipsoid("Husband_HairPartRight", (0.052, 0.068, 0.038), (0.068, 0.010, 0.194),
                   (math.radians(10), math.radians(22), math.radians(-10)),
                   mat=mats["husband_hair"], parent=head_grp, col=col)
    # Clean tapered sides neatly above ears
    for sx, side, tilt in [(-0.113, "L", 8), (0.113, "R", -8)]:
        make_ellipsoid(f"Husband_HairSide_{side}", (0.024, 0.060, 0.060), (sx, -0.010, 0.146),
                       (math.radians(4), math.radians(tilt), 0),
                       mat=mats["husband_hair"], parent=head_grp, col=col)

    # Articulated Right Arm (natural relaxed shoulder slope + short navy sleeve + forearm resting on right thigh/knee)
    r_arm = make_empty("Husband_RightArm", loc=(0.146, 0.010, 0.278),
                       rot=(math.radians(22), math.radians(16), math.radians(-8)), parent=torso, col=col)
    make_capsule_limb("Husband_RightSleeve", 0.047, 0.125, (0, 0, 0), (0, 0, 0), mats["husband_polo"], r_arm, col)
    make_capsule_limb("Husband_RightUpperSkin", 0.040, 0.095, (0, 0, -0.108), (0, 0, 0), mats["husband_skin"], r_arm, col)
    r_fore = make_empty("Husband_RightForearm", loc=(0, 0, -0.198),
                        rot=(math.radians(46), math.radians(-14), math.radians(18)), parent=r_arm, col=col)
    make_capsule_limb("Husband_RightLowerArm", 0.037, 0.175, (0, 0, 0), (0, 0, 0), mats["husband_skin"], r_fore, col)
    make_ellipsoid("Husband_RightHand", (0.032, 0.042, 0.024), (0, 0.008, -0.186),
                   mat=mats["husband_skin"], parent=r_fore, col=col)

    # Articulated Left Arm (natural relaxed shoulder slope + short navy sleeve + forearm resting on left thigh/knee)
    l_arm = make_empty("Husband_LeftArm", loc=(-0.146, 0.010, 0.278),
                       rot=(math.radians(22), math.radians(-16), math.radians(8)), parent=torso, col=col)
    make_capsule_limb("Husband_LeftSleeve", 0.047, 0.125, (0, 0, 0), (0, 0, 0), mats["husband_polo"], l_arm, col)
    make_capsule_limb("Husband_LeftUpperSkin", 0.040, 0.095, (0, 0, -0.108), (0, 0, 0), mats["husband_skin"], l_arm, col)
    l_fore = make_empty("Husband_LeftForearm", loc=(0, 0, -0.198),
                        rot=(math.radians(46), math.radians(14), math.radians(-18)), parent=l_arm, col=col)
    make_capsule_limb("Husband_LeftLowerArm", 0.037, 0.175, (0, 0, 0), (0, 0, 0), mats["husband_skin"], l_fore, col)
    make_ellipsoid("Husband_LeftHand", (0.032, 0.042, 0.024), (0, 0.008, -0.186),
                   mat=mats["husband_skin"], parent=l_fore, col=col)

    return root

