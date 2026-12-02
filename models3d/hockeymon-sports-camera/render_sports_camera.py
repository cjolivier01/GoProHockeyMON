"""Render the enclosure closed and with the electronics exposed."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hockeymon_sports_camera_blender as model

SHELL = (0.18, 0.25, 0.33, 1)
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
        pose = model.camera_transform(index)
        pcb = model.box(
            "B0249 camera PCB",
            -19,
            19,
            model.CAMERA_BOARD_Y,
            model.CAMERA_BOARD_Y + 1.6,
            9,
            47,
        )
        color(pcb, PCB).matrix_world = pose
        for name, radius, lo, hi, shade in (
            ("CS mount", 14, -12, model.CAMERA_BOARD_Y, DARK),
            ("CS lens barrel", 14.1, model.LENS_FACE_Y, -9.5, DARK),
            ("Focus ring", 15, model.LENS_FACE_Y, model.LENS_FACE_Y + 6, DARK),
            ("Aperture ring", 15, -25, -21, DARK),
            (
                "Front glass",
                10.3,
                model.LENS_FACE_Y - 0.04,
                model.LENS_FACE_Y + 0.2,
                GLASS,
            ),
        ):
            color(model.lens_cylinder(name, radius, lo, hi), shade).matrix_world = pose
        for y in (0, model.CLAMP_RADIUS):
            head = model.cylinder("M3 pan head", (0, y), 2.8, 11.8, 14.0)
            color(head, METAL).matrix_world = pose

    x0, x1, y0, y1 = model.BOARD_XY
    color(model.box("P3768 carrier board", x0, x1, y0, y1, model.BOARD_Z, 12.2), PCB)
    color(
        model.box("Orin NX heatsink", -69, -11, -13, 28, 14, model.SINK_TOP - 5), DARK
    )
    for x in range(-68, -12, 4):
        color(
            model.box(
                "Heatsink fin", x, x + 1.6, -13, 28, model.SINK_TOP - 5, model.SINK_TOP
            ),
            METAL,
        )
    color(
        model.cylinder(
            "Stock fan", model.FAN_XY, 18, model.SINK_TOP - 1, model.SINK_TOP + 0.2
        ),
        DARK,
    )
    for angle in range(0, 360, 45):
        blade = model.box("Fan blade", 4.5, 15, -0.6, 2.4, 40.15, 40.35)
        blade.matrix_world = Matrix.Translation((*model.FAN_XY, 0)) @ Matrix.Rotation(
            math.radians(angle), 4, "Z"
        )
        color(blade, METAL)
    color(model.cylinder("Fan hub", model.FAN_XY, 6, 40.25, 40.6), DARK)
    for x0, x1, height in (
        (-89, -79, 8),
        (-76, -61, 15),
        (-59, -45, 17),
        (-42, -28, 17),
        (-24, -7, 10),
        (-3, 6, 12),
    ):
        color(model.box("Rear I/O", x0, x1, 51, 65.6, 12.2, 12.2 + height), METAL)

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


def render(path, eye, focus, scale):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=eye)
    camera = bpy.context.object
    camera.rotation_euler = (
        (Vector(focus) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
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
    scene.world.color = (0.14, 0.14, 0.14)
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)


def main():
    parts = model.build_assembly()
    for name, obj in parts.items():
        color(obj, SHELL if name in ("base", "lid") else ACCENT)
    show_hardware()
    model.GENERATED.mkdir(exist_ok=True)
    render(model.GENERATED / "assembly_closed.png", (125, -265, 158), (0, -8, 22), 282)
    parts["lid"].hide_render = True
    render(model.GENERATED / "assembly_open.png", (125, 175, 285), (0, -8, 20), 315)


if __name__ == "__main__":
    main()
