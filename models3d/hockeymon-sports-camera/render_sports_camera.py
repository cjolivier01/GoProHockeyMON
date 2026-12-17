"""Render the enclosure closed and with the electronics exposed."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hockeymon_sports_camera_blender as model

SHELL = (0.48, 0.24, 0.72, 1)
BAND = (0.035, 0.035, 0.035, 1)
TEAL = (0.055, 0.47, 0.52, 1)
ACCENT = (0.89, 0.31, 0.09, 1)
PCB = (0.06, 0.32, 0.24, 1)
METAL = (0.52, 0.58, 0.63, 1)
DARK = (0.06, 0.07, 0.09, 1)
GLASS = (0.14, 0.38, 0.55, 1)


def color(obj, rgba):
    obj.color = rgba
    return obj


def show_hardware():
    for obj in pivot_hardware():
        obj.matrix_world = model.camera_transform(1)
        obj["yaw_hardware"] = True
    for index in range(2):
        previous = set(bpy.context.scene.objects)
        pose = model.camera_transform(index)
        # Leave the center of the clear pane transparent in the assembly view.
        pane = model.lens_cylinder(
            "Window glass edge", model.GLASS_RADIUS, model.GLASS_FRONT, model.GLASS_BACK
        )
        model.cut(
            pane,
            model.lens_cylinder(
                "Clear optic", model.GLASS_RADIUS - 0.45, model.GLASS_FRONT - 0.3, model.GLASS_BACK + 0.3
            ),
        )
        color(pane, GLASS).matrix_world = pose
        pane["window"] = True
        for x in (-17, 17):
            for z in (11, 45):
                head = model.cylinder("Camera screw head", (x, z), 1.85, 12.45, 12.48)
                head.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
                color(head, METAL).matrix_world = pose
        for x, dz in model.PCB_HOLES:
            z = model.CAMERA_Z + dz
            head = model.cylinder("B0251 M2 x 8 countersunk head", (x, z), 1.9,
                                  -model.CAMERA_MOUNT_BACK - 0.01, -model.CAMERA_MOUNT_BACK + 0.01)
            head.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            color(head, METAL).matrix_world = pose
        mounts = ((-10, 1), (10, 1)) if index else ((0, 0), (0, model.CLAMP_RADIUS))
        for x, y in mounts:
            head = model.cylinder("Carrier screw head", (x, y), 2.5, 11.8, 13.7)
            color(head, METAL).matrix_world = pose
        for obj in set(bpy.context.scene.objects) - previous:
            obj["camera_station"] = index

    x0, x1, y0, y1 = model.BOARD_XY
    color(
        model.box("Inverted P3768", x0, x1, y0, y1, model.STAND_TOP, model.BOARD_Z), PCB
    )
    for x, y in model.BOARD_HOLES:
        color(
            model.cylinder(
                "M2.5 board screw", (x, y), 2.6, model.BOARD_Z, model.BOARD_Z + 1.65
            ),
            METAL,
        )
    # The M.2 side faces the removable lid. The active cooler faces the inlet.
    color(
        model.box(
            "M.2 connector",
            x0 + 17,
            x0 + 24,
            y0 + 21,
            y0 + 46,
            model.BOARD_Z,
            model.BOARD_Z + 4.6,
        ),
        DARK,
    )
    fx, fy = model.FAN_XY
    low = model.COOLER_BOTTOM
    color(
        model.box(
            "Heat sink",
            fx - 29,
            fx + 29,
            fy - 19.5,
            fy + 19.5,
            low + 6,
            model.BOARD_Z - 12,
        ),
        DARK,
    )
    for i in range(15):
        x = fx - 28 + i * 4
        color(model.box("Fin", x, x + 1.6, fy - 19.5, fy + 19.5, low, low + 6), METAL)
    color(model.cylinder("Fan", model.FAN_XY, 17.25, low + 0.1, low + 1.3), DARK)
    for angle in range(0, 360, 45):
        blade = model.box("Fan blade", 4.5, 15, -0.65, 2.4, low + 0.02, low + 0.15)
        blade.matrix_world = Matrix.Translation((fx, fy, 0)) @ Matrix.Rotation(
            math.radians(angle), 4, "Z"
        )
        color(blade, METAL)
    color(model.cylinder("Fan hub", model.FAN_XY, 5.7, low, low + 0.15), DARK)
    for xy in model.FEET:
        color(model.cylinder("8 mm rubber foot", xy, 7, -7.65, 0.35), DARK)
    for name, depth, points in model.PORT_PROFILES:
        loop = model.port_profile(points)
        face = model.BOARD_REAR + depth
        color(model.cross_section(name, loop, model.BOARD_REAR - 10, face), METAL)
        inset = model.inset(loop, 0.48)
        color(model.cross_section(name + " socket", inset, face, face + 0.035), DARK)
        xmin, xmax = min(x for x, z in loop), max(x for x, z in loop)
        zmin, zmax = min(z for x, z in loop), max(z for x, z in loop)
        if name == "DC":
            xc = (xmin + xmax) / 2
            zc = (zmin + zmax) / 2
            for radius, shade, offset in (
                (3.2, METAL, 0.06),
                (2.8, DARK, 0.11),
                (1.1, METAL, 0.15),
            ):
                ring = [
                    (
                        xc + radius * math.cos(i * math.tau / 48),
                        zc + radius * math.sin(i * math.tau / 48),
                    )
                    for i in range(48)
                ]
                color(
                    model.cross_section(
                        "Barrel input", ring, face + 0.035, face + offset
                    ),
                    shade,
                )
        if name.startswith("USB-A"):
            for frac in (0.27, 0.74):
                z = zmin + (zmax - zmin) * frac
                color(
                    model.box(
                        "USB tongue",
                        xmin + 1.0,
                        xmax - 1,
                        face + 0.035,
                        face + 0.06,
                        z - 0.6,
                        z + 0.6,
                    ),
                    GLASS,
                )


def pivot_hardware():
    """Purchased pivot hardware, in the camera's local coordinates."""
    seat = model.PIVOT_RETAINER_TOP + model.PIVOT_WASHER_THICKNESS
    screw = model.cylinder("M3 x 8 pivot screw", (0, 0), 1.5, seat - 8, seat + 0.1)
    model.fuse(screw, model.cylinder("Socket head", (0, 0), 2.75, seat, seat + 3))
    model.cut(screw, model.cylinder("Hex key socket", (0, 0), 1.44, seat + 1.3,
                                   seat + 3.2, sides=6))
    washer = model.cylinder("M3 flat washer", (0, 0), model.PIVOT_WASHER_RADIUS,
                            model.PIVOT_RETAINER_TOP, seat)
    model.cut(washer, model.cylinder("Washer bore", (0, 0), model.PIVOT_WASHER_BORE / 2,
                                    model.PIVOT_RETAINER_TOP - 0.1, seat + 0.1))
    insert = model.cylinder("5 mm heat-set insert", (0, 0), 2.0,
                            model.PIVOT_POST_TOP - 5, model.PIVOT_POST_TOP)
    model.cut(insert, model.cylinder("Insert thread", (0, 0), 1.5,
                                    model.PIVOT_POST_TOP - 5.1, model.PIVOT_POST_TOP + 0.1))
    color(screw, METAL)
    color(washer, METAL)
    color(insert, (0.78, 0.55, 0.22, 1))
    return screw, washer, insert


def render_yaw_retention(parts):
    """Cut the exported geometry through the pivot to show the load path."""
    for obj in bpy.context.scene.objects:
        obj.hide_render = True
    selected = []
    inverse = model.camera_transform(1).inverted()
    for name, shade in (("base", SHELL), ("yaw_turntable", ACCENT), ("yaw_retainer", TEAL)):
        source = parts[name]
        obj = bpy.data.objects.new(name + " section", source.data.copy())
        bpy.context.collection.objects.link(obj)
        obj.data.transform(inverse @ source.matrix_world)
        color(obj, shade)
        selected.append(obj)
    selected.extend(pivot_hardware())
    for obj in selected:
        tool = model.box("Pivot section boundary", -8, 8, 0, 7, -0.1, 17)
        model.apply_boolean(obj, tool, "INTERSECT", "Pivot section", solver="EXACT")

    def labels(camera):
        ink = (0.93, 0.96, 1.0, 1)
        def text(body, x, y, size):
            font = bpy.data.curves.new(body, "FONT")
            font.body, font.size = body, size
            obj = bpy.data.objects.new(body, font)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world @ Matrix.Translation((x, y, -20))
            color(obj, ink)
        text("YAW TURNTABLE HOLD-DOWN", -30, 20, 2.2)
        text("Section through the actual parts; camera carrier omitted", -30, 17.5, 1.1)
        for body, x, y, target in (
            ("M3 x 8 screw", 11, 12, (0, 0, 12)),
            ("Normal M3 washer", 11, 8, (2.4, 0, 9.85)),
            ("Stepped retaining cap", 11, 4, (4.8, 0, 8.0)),
            ("Rotating turntable", -30, -3, (-6.5, 0, 5.7)),
            ("5 mm M3 insert", -30, -7, (-1.8, 0, 4.5)),
            ("Fixed tray / pivot post", 11, -9, (3.0, 0, 3.0)),
        ):
            text(body, x, y, 1.2)
            tip = camera.matrix_world.inverted() @ Vector(target)
            line = bpy.data.curves.new(body + " leader", "CURVE")
            line.dimensions, line.bevel_depth = "3D", 0.055
            spline = line.splines.new("POLY")
            spline.points.add(2)
            elbow = -11 if x < 0 else 9
            for point, (u, v) in zip(spline.points, ((x, y - 0.35), (elbow, y - 0.35), tip.xy)):
                point.co = (u, v, -20, 1)
            obj = bpy.data.objects.new(line.name, line)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world.copy()
            color(obj, ink)
        text("Cap seats on fixed post. Lip overlaps turntable with 0.10 mm running gap.",
             -30, -17, 1.15)
        text("Tighten the screw against the cap; do not leave it loose to permit rotation.",
             -30, -19, 1.15)
    render(model.GENERATED / "yaw_retention.png", (15, -75, 25), (0, 0, 7), 64, labels)


def render_shell_channels(parts):
    """Actual mating faces, laid out so the perimeter channels are visible."""
    for obj in bpy.context.scene.objects:
        obj.hide_render = True
    for name, x, shade in (("base", -225, SHELL), ("middle_band", 0, TEAL), ("lid", 225, SHELL)):
        source = parts[name]
        obj = bpy.data.objects.new(name + " mating face", source.data.copy())
        bpy.context.collection.objects.link(obj)
        obj.matrix_world = Matrix.Translation((x, 0, 0)) @ source.matrix_world
        if name == "lid":
            obj.matrix_world = Matrix.Translation((x, 0, model.TOP)) @ Matrix.Rotation(math.pi, 4, "X") @ source.matrix_world
        color(obj, shade)

    def labels(camera):
        def text(body, x, y, size):
            font = bpy.data.curves.new(body, "FONT")
            font.body, font.size, font.align_x = body, size, "CENTER"
            obj = bpy.data.objects.new(body, font)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world @ Matrix.Translation((x, y, -20))
            color(obj, (0.93, 0.96, 1.0, 1))
        text("CONCEALED PERIMETER CHANNELS", 0, 165, 17)
        for x, title, detail in ((-225, "BASE", "Recessed channel behind outer rim"),
                                  (0, "MIDDLE SLEEVE", "Tapered tongues on both edges"),
                                  (225, "LID - UNDERSIDE", "Matching recessed channel")):
            text(title, x, 125, 12)
            text(detail, x, -130, 8)
        text("Actual printable geometry / no exposed locating ridges / original case envelope", 0, -170, 9)
    render(model.GENERATED / "shell_channels.png", (0, -480, 820), (0, 0, 18), 690, labels)


def render_shaft_base_joint(parts):
    """Show the actual raised joint and the groove with the sleeve lifted off."""
    hidden = {obj: obj.hide_render for obj in bpy.context.scene.objects}
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj not in (parts['base'], parts['middle_band'])
    x = model.WORM_X
    render(model.GENERATED / 'shaft_base_joint.png',
           (x + 12, -220, 65), (x, -96, 20), 84)
    parts['middle_band'].hide_render = True
    render(model.GENERATED / 'shaft_base_groove.png',
           (x + 42, -200, 105), (x, -96, 19), 80)
    for obj, value in hidden.items():
        obj.hide_render = value


def render(path, eye, focus, scale, annotate=None, *, clip_end=1000, background=0.14):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=eye)
    camera = bpy.context.object
    camera.rotation_euler = (
        (Vector(focus) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    if path.name == "lid_branding.png":
        camera.rotation_euler = (0, 0, math.pi)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    camera.data.clip_end = clip_end
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.studiolight_rotate_z = 0.35
    shading.color_type = "OBJECT"
    shading.show_shadows = not path.name.startswith("camera_")
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.15
    shading.curvature_valley_factor = 0.8
    shading.show_specular_highlight = True
    shading.show_object_outline = False
    shading.background_type = "WORLD"
    scene.world.color = (background,) * 3
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(path)
    if annotate:
        shading.background_type = "VIEWPORT"
        shading.background_color = (0.025, 0.036, 0.044)
        bpy.context.view_layer.update()
        annotate(camera)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)


def render_drive_mesh(parts, drive):
    """Unobstructed installed pose of both mating gear pairs."""
    visible = {parts["yaw_turntable"], drive["worm"], drive["wheel"]}
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj not in visible
    x, y = model.IDLER_XY

    def labels(camera):
        ink = (0.93, 0.96, 1.0, 1)

        def text(body, u, v, size, align="LEFT"):
            font = bpy.data.curves.new(body, "FONT")
            font.body, font.size, font.align_x = body, size, align
            obj = bpy.data.objects.new(body, font)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world @ Matrix.Translation((u, v, -20))
            color(obj, ink)

        text("PURCHASED WORM / WHEEL / PRINTED SECTOR", -44, 29, 2.3)
        text("Installed positions; housing and shafts hidden to show both meshes", -44, 25.5, 1.4)
        text("Sector tips +0.30 mm / nominal radial engagement 0.90 mm", -44, 22.5, 1.4)
        for body, u, v, target in (
            ("Single-start worm / 10 x 20 mm", -44, 15,
             (model.WORM_X, model.WORM_Y - 4, model.WORM_Z + 4)),
            ("30-tooth wheel / 16 x 12 mm", -44, -17,
             (x - 3, y, model.WHEEL_Z + 8)),
            ("Turntable sector", 44, 15,
             (x + 10, y + 3, model.SECTOR_TOP)),
        ):
            text(body, u, v, 1.6, "LEFT" if u < 0 else "RIGHT")
            tip = camera.matrix_world.inverted() @ Vector(target)
            line = bpy.data.curves.new(body + " leader", "CURVE")
            line.dimensions, line.bevel_depth = "3D", 0.07
            spline = line.splines.new("POLY")
            spline.points.add(2)
            elbow = -19 if u < 0 else 24
            for p, (px, py) in zip(spline.points, ((u, v - 0.5), (elbow, v - 0.5), tip.xy)):
                p.co = (px, py, -20, 1)
            obj = bpy.data.objects.new(line.name, line)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world.copy()
            color(obj, ink)
        text("1 knob turn = 12 deg wheel = 3.27 deg camera yaw", -44, -25, 1.7)
        text("Nominal fit references: verify the purchased tooth form on the actual metal pair.",
             -44, -29, 1.35)

    focus = Vector((x + 9, y, 12))
    render(model.GENERATED / "drive_mesh.png", focus + Vector((-40, -95, 130)),
           focus, 94, labels)


def render_spindle_section(parts, drive):
    x, y = model.IDLER_XY
    visible = {
        parts["yaw_turntable"],
        drive["wheel"],
        drive["wheel_screw"],
        drive["idler_spindle"],
    }
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj not in visible
    model.cut(
        drive["wheel"],
        model.box("Cutaway toward viewer", x - 16, x + 16, y - 16, y - 0.02, -1, 40),
    )

    def labels(camera):
        # Place the labels and leaders in the image plane. Targets come
        # from the actual assembly so the leaders end on the named parts.
        ink = (0.93, 0.96, 1.0, 1)

        def label(body, u, v, size, align="LEFT"):
            font = bpy.data.curves.new(body, "FONT")
            font.body, font.size, font.align_x = body, size, align
            obj = bpy.data.objects.new(body, font)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world @ Matrix.Translation((u, v, -20))
            color(obj, ink)

        label("LEFT CAMERA DRIVE", -51, 30, 3.1)
        label("Section through the brass wheel on its spindle", -51, 26.5, 1.8)
        for body, u, v, elbow, target in (
            ("PETG-HF pinion shaft", -51, 17, -24, (x, y - 1, model.SPINDLE_TOP - 1)),
            ("30T brass wheel", -51, 3, -26, (x - 6, y, model.WORM_Z)),
            (
                "Set screw on shaft flat",
                51,
                14,
                11,
                (x + 3.1, y - 0.9, model.WHEEL_SCREW_Z),
            ),
            ("Left cartridge sector", 51, -21, 24, (x + 13, y - 4, model.WHEEL_Z + 2)),
        ):
            left = u < 0
            label(body, u, v, 2.2, "LEFT" if left else "RIGHT")
            tip = camera.matrix_world.inverted() @ Vector(target)
            line = bpy.data.curves.new(body + " leader", "CURVE")
            line.dimensions, line.bevel_depth = "3D", 0.095
            spline = line.splines.new("POLY")
            spline.points.add(2)
            for p, (px, py) in zip(
                spline.points, ((u, v - 0.7), (elbow, v - 0.7), tip.xy)
            ):
                p.co = (px, py, -20, 1)
            leader = bpy.data.objects.new(line.name, line)
            bpy.context.collection.objects.link(leader)
            leader.matrix_world = camera.matrix_world.copy()
            color(leader, ink)

    focus = Vector((x + 14, y, 15.0))
    render(
        model.GENERATED / "drive_spindle.png",
        focus + Vector((32, -145, 53)),
        focus,
        110,
        labels,
    )


def render_print_details(parts):
    band = parts["middle_band"]
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj != band
    color(band, SHELL)
    # Clip beyond the near wall so the opposite wall cannot hide the holes.
    render(
        model.GENERATED / "band_vents.png",
        (-245, 20, 37),
        (-100, 24.5, 24),
        84,
        clip_end=160,
        background=0.025,
    )

    # Rear view of the bare prints, looking along the camera screw paths.
    band.hide_render = True
    for name, x in (("fixed_camera_carrier", 28), ("adjustable_camera_carrier", -28)):
        carrier = parts[name]
        carrier.hide_render = False
        carrier.matrix_world = Matrix.Translation((x, 0, 0))
        color(carrier, SHELL)
    render(
        model.GENERATED / "carrier_access.png",
        (22, 160, 57),
        (0, 0, 23),
        110,
        background=0.025,
    )


def render_camera_assembly(parts):
    """Show the real board, lens swap, fastening sequence and upward FFC."""
    for obj in bpy.context.scene.objects:
        obj.hide_render = True
    references = model.scene_camera_modules()
    # Work on independent copies; later drive renders retain installed poses.
    copies = []
    for role in ("pcb", "mount", "sensor", "electronics", "connector", "barrel", "glass", "ribbon"):
        src = references[0, role]
        obj = bpy.data.objects.new("Assembly guide " + role, src.data.copy())
        bpy.context.collection.objects.link(obj)
        color(obj, src.color)
        obj.location.y = -18
        copies.append(obj)
    for name, shift in (("fixed_camera_carrier", 0), ("fixed_lens_housing", -40),
                        ("fixed_tpu_boot", -64)):
        src = parts[name]
        obj = bpy.data.objects.new("Assembly guide " + name, src.data.copy())
        bpy.context.collection.objects.link(obj)
        color(obj, src.color if name.endswith("tpu_boot") else (0.35, 0.38, 0.42, 1))
        obj.location.y = shift
        copies.append(obj)
    pane = model.lens_cylinder("30 x 2 mm optical window", model.GLASS_RADIUS,
                                model.GLASS_FRONT - 84, model.GLASS_BACK - 84)
    color(pane, GLASS)
    copies.append(pane)

    def labels(camera):
        def text(body, x, y, size):
            font = bpy.data.curves.new(body, "FONT")
            font.body, font.size = body, size
            obj = bpy.data.objects.new(body, font)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world @ Matrix.Translation((x, y, -20))
            color(obj, (0.93, 0.96, 1, 1))
        text("B0251 + LN056 CAMERA CARTRIDGE", -86, 60, 4.4)
        text("Assembly references only: purchase the camera, lens and optical window.", -86, 53, 2.2)
        text("1  Replace stock 75-degree lens with LN056. Focus before closing.", -86, -44, 2.6)
        text("2  FFC exits UP. Seat PCB on four rear pads; use rear M2 x 8 flat heads / front nuts.", -86, -49, 2.6)
        text("3  Fit printed housing using four M2 x 12 flat-head screws + nuts.", -86, -54, 2.6)
        text("4  Stretch boot cuff over housing. Seat 30 x 2 mm window under front lip.", -86, -59, 2.6)
    render(model.GENERATED / "camera_assembly.png", (155, -122, 110), (0, -57, 26), 182, labels)
    for obj in bpy.context.scene.objects:
        obj.hide_render = True
    # Installed rear view makes the PCB holes, bridge, FFC and nuts legible.
    src = parts["fixed_camera_carrier"]
    carrier = bpy.data.objects.new("B0251 carrier rear guide", src.data.copy())
    bpy.context.collection.objects.link(carrier)
    color(carrier, (0.35, 0.38, 0.42, 1))
    for role in ("pcb", "mount", "sensor", "electronics", "connector", "barrel", "glass", "ribbon"):
        src = references[0, role]
        obj = bpy.data.objects.new("Rear guide " + role, src.data.copy())
        bpy.context.collection.objects.link(obj)
        color(obj, src.color)
    for x, dz in model.PCB_HOLES:
        z = model.CAMERA_Z + dz
        nut = model.cylinder("M2 rear flat head", (x, z), 1.9,
                             -model.CAMERA_MOUNT_BACK - 0.01, -model.CAMERA_MOUNT_BACK + 0.01)
        nut.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        color(nut, METAL)
    def rear_labels(camera):
        for body, y, size in (
            ("B0251 REAR / FFC UP", 31, 2.6),
            ("Rear M2 x 8 flat heads / front nuts / 21 x 12.5 mm pattern", -30, 1.6),
            ("Keep ribbon bend above PCB; leave slack for yaw and removal.", -33, 1.6),
        ):
            font = bpy.data.curves.new(body, "FONT")
            font.body, font.size, font.align_x = body, size, "CENTER"
            obj = bpy.data.objects.new(body, font)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = camera.matrix_world @ Matrix.Translation((0, y, -20))
            color(obj, (0.93, 0.96, 1, 1))
    render(model.GENERATED / "camera_rear.png", (36, 150, 64), (0, -6, 27), 100, rear_labels)


def main():
    parts = model.build_assembly()
    # The assembly uses the same per-part colors as the print project.
    drive = model.scene_drive_hardware()
    for name, obj in drive.items():
        color(
            obj,
            (0.78, 0.55, 0.22, 1)
            if name in ("worm", "wheel")
            else DARK
            if name == "shaft_seal"
            else TEAL
            if name == "idler_spindle"
            else METAL,
        )
    show_hardware()
    model.GENERATED.mkdir(exist_ok=True)
    render_shaft_base_joint(parts)
    render(model.GENERATED / "assembly_closed.png", (95, -270, 127), (0, -8, 21), 274)
    render(model.GENERATED / "lid_branding.png", (0, -5, 340), (0, -5, 20), 300)
    render(model.GENERATED / "rear_io.png", (-40, 272, 82), (-8, 21, 23), 258)
    render(model.GENERATED / "bottom_intake.png", (-115, -240, -176), (-8, -7, 14), 264)
    parts["lid"].hide_render = True
    parts["lid_logo_inlay"].hide_render = True
    parts["access_hatch"].hide_render = True
    render(model.GENERATED / "assembly_open.png", (0, 72, 316), (0, -8, 20), 268)
    # Exploded service view. Keep the assembled module on its removable foot.
    visible = {
        parts[key]
        for key in (
            "adjustable_camera_carrier",
            "adjustable_lens_housing",
            "adjustable_tpu_boot",
            "yaw_turntable",
            "yaw_retainer",
            "front_knob",
            "idler_cap",
        )
    }
    visible.update(drive.values())
    visible.update(obj for obj in bpy.context.scene.objects if obj.get("yaw_hardware"))
    parts["idler_cap"].location.z += 7
    for obj in bpy.context.scene.objects:
        camera = obj.get("camera_station") == 1
        obj.hide_render = obj not in visible and not camera
        if (
            obj
            in {
                parts[k]
                for k in (
                    "adjustable_camera_carrier",
                    "adjustable_lens_housing",
                    "adjustable_tpu_boot",
                )
            }
            or camera
        ) and obj.parent is None:
            obj.location.z += 16
    render(model.GENERATED / "left_cartridge.png", (-90, -204, 113), (19, -76, 33), 148)
    # Pull the boot forward off the rigid housing and show its window pocket.
    pose = model.camera_transform(1)
    for obj in bpy.context.scene.objects:
        selected = obj.get("camera_station") == 1 or obj in {
            parts[key]
            for key in (
                "adjustable_lens_housing",
                "adjustable_tpu_boot",
                "adjustable_camera_carrier",
            )
        }
        obj.hide_render = not selected
        if selected and obj.parent is None:
            obj.location.z -= 16
            distance = (
                20
                if obj == parts["adjustable_tpu_boot"]
                else 38
                if obj.get("window")
                else 0
            )
            obj.location += pose.to_3x3() @ Vector((0, -distance, 0))
    pane = model.lens_cylinder(
        "Optical glass", model.GLASS_RADIUS, model.GLASS_FRONT, model.GLASS_BACK
    )
    color(pane, (0.39, 0.67, 0.73, 1)).matrix_world = pose @ Matrix.Translation(
        (0, -38, 0)
    )
    color(parts["adjustable_tpu_boot"], (0.20, 0.37, 0.40, 1))
    focus = pose @ Vector((0, -33, 27))
    eye = focus + pose.to_3x3() @ Vector((120, -61, 66))
    render(model.GENERATED / "lens_boot.png", eye, focus, 114)
    render_camera_assembly(parts)
    render_drive_mesh(parts, drive)
    render_spindle_section(parts, drive)
    render_print_details(parts)
    render_yaw_retention(parts)
    render_shell_channels(parts)


if __name__ == "__main__":
    main()
