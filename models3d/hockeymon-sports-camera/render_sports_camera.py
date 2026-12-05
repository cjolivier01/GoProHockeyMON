"""Render the enclosure closed and with the electronics exposed."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hockeymon_sports_camera_blender as model

SHELL = (0.79, 0.83, 0.85, 1)
BAND = (0.09, 0.115, 0.14, 1)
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
    for index in range(2):
        previous = set(bpy.context.scene.objects)
        pose = model.camera_transform(index)
        pcb = model.box(
            "B0273 camera PCB",
            -19,
            19,
            model.CAMERA_BOARD_Y,
            model.CAMERA_BOARD_Y + 1.6,
            9,
            47,
        )
        color(pcb, PCB).matrix_world = pose
        color(
            model.box(
                "Motor focus actuator", -11, 11, -17.4, model.CAMERA_BOARD_Y, 17, 39
            ),
            DARK,
        ).matrix_world = pose
        for name, radius, lo, hi, shade in (
            ("M12 focus barrel", 7.0, model.LENS_FACE_Y, -15.9, DARK),
            ("Front lens", 5.4, model.LENS_FACE_Y - 0.05, model.LENS_FACE_Y, GLASS),
        ):
            color(model.lens_cylinder(name, radius, lo, hi), shade).matrix_world = pose
        # Leave the center of the clear pane transparent in the assembly view.
        pane = model.lens_cylinder(
            "Window glass edge", model.GLASS_RADIUS, model.GLASS_FRONT, model.GLASS_BACK
        )
        model.cut(
            pane,
            model.lens_cylinder(
                "Clear optic", 12.05, model.GLASS_FRONT - 0.3, model.GLASS_BACK + 0.3
            ),
        )
        color(pane, GLASS).matrix_world = pose
        pane["window"] = True
        for x in (-17, 17):
            for z in (11, 45):
                head = model.cylinder("Camera screw head", (x, z), 1.85, 12.45, 12.48)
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
    color(model.box("P62-E1 power bank", *model.PACK), (0.34, 0.36, 0.39, 1))
    x0, x1, _, y1, _, z1 = model.PACK
    color(
        model.box(
            "Power bank display", x0 + 7, x0 + 26, y1 - 26, y1 - 5, z1, z1 + 0.03
        ),
        DARK,
    )
    for x in (x0 + 15, x0 + 35, x1 - 15):
        color(
            model.box("Power bank USB socket", x - 3.8, x + 3.8, y1, y1 + 0.03, 16, 19),
            DARK,
        )


def render(path, eye, focus, scale, annotate=None, *, clip_end=1000, background=0.14):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=eye)
    camera = bpy.context.object
    camera.rotation_euler = (
        (Vector(focus) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    camera.data.clip_end = clip_end
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.studiolight_rotate_z = 0.35
    shading.color_type = "OBJECT"
    shading.show_shadows = True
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


def render_spindle_section(parts, drive):
    x, y = model.PINION_XY
    visible = {
        parts["yaw_pinion"],
        parts["yaw_turntable"],
        drive["wheel"],
        drive["wheel_screw"],
        drive["idler_spindle"],
    }
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj not in visible
    for obj in (drive["wheel"], parts["yaw_pinion"]):
        model.cut(
            obj,
            model.box(
                "Cutaway toward viewer", x - 16, x + 16, y - 16, y - 0.02, -1, 40
            ),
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
        label("Section through the brass wheel and printed pinion", -51, 26.5, 1.8)
        for body, u, v, elbow, target in (
            ("4 mm steel spindle", -51, 17, -24, (x, y - 1, model.SPINDLE_TOP - 1)),
            ("30T brass wheel", -51, 3, -26, (x - 6, y, model.WORM_Z)),
            ("16T D-bore pinion", -51, -13, -27, (x - 6, y, model.STAGE_Z + 1.6)),
            (
                "Set screw on shaft flat",
                51,
                14,
                11,
                (x + 3.1, y - 0.9, model.WHEEL_SCREW_Z),
            ),
            ("Left cartridge sector", 51, -21, 24, (x + 13, y - 4, model.FOOT_BOTTOM)),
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


def main():
    parts = model.build_assembly()
    shades = {
        "base": SHELL,
        "lid": SHELL,
        "middle_band": BAND,
        "io_plate": BAND,
        "access_hatch": TEAL,
        "yaw_pinion": TEAL,
        "front_knob": TEAL,
        "idler_cap": DARK,
        "fixed_camera_carrier": DARK,
        "battery_bar": DARK,
        "fixed_lens_housing": DARK,
        "adjustable_lens_housing": DARK,
        "fixed_tpu_boot": (0.17, 0.21, 0.24, 1),
        "adjustable_tpu_boot": (0.17, 0.21, 0.24, 1),
        "adjustable_camera_carrier": DARK,
    }
    for name, obj in parts.items():
        color(obj, shades.get(name, ACCENT))
    parts["worm_shaft_reference"].hide_render = True
    drive = model.drive_hardware()
    for name, obj in drive.items():
        color(
            obj,
            (0.78, 0.55, 0.22, 1)
            if name in ("worm", "wheel")
            else DARK
            if name == "shaft_seal"
            else METAL,
        )
    show_hardware()
    model.GENERATED.mkdir(exist_ok=True)
    render(model.GENERATED / "assembly_closed.png", (95, -270, 127), (0, -8, 21), 274)
    render(model.GENERATED / "rear_io.png", (-40, 272, 82), (-8, 21, 23), 258)
    render(model.GENERATED / "bottom_intake.png", (-115, -240, -176), (-8, -7, 14), 264)
    parts["lid"].hide_render = True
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
            "yaw_pinion",
            "front_knob",
            "idler_cap",
        )
    }
    visible.update(drive.values())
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
        ):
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
        if selected:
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
    render_spindle_section(parts, drive)
    render_print_details(parts)


if __name__ == "__main__":
    main()
