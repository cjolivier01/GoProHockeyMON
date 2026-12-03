"""Render the revised hinge and packing from the production STL exports.

    blender -b -P models3d/mission1-field-case/render_mission1_supported_case.py
"""
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mission1_field_case_blender as case
from mission1_dual_fan_loadout import create_stored_fan


def main():
    case.clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 920, 580
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 1.3
    scene.display.render_aa = "32"
    scene.view_settings.view_transform = "Standard"
    camera = bpy.data.objects.new("Review_Camera", bpy.data.cameras.new("Review_Camera"))
    bpy.context.collection.objects.link(camera)
    camera.data.type, camera.data.clip_end = "ORTHO", 3000
    scene.camera = camera
    shell, lid_color = (.20, .37, .46, 1), (.89, .51, .18, 1)
    insert_color, remote_color = (.40, .52, .54, 1), (.13, .32, .48, 1)
    battery_color, door_color = (.94, .56, .13, 1), (.80, .22, .15, 1)
    directory = HERE / "renderings"
    directory.mkdir(exist_ok=True)

    def mesh(filename, color):
        bpy.ops.wm.stl_import(filepath=str(HERE / filename))
        obj = bpy.context.selected_objects[0]
        obj.color = color
        return obj

    def view(objects, direction, path, focus=None, width=None):
        for obj in scene.objects:
            if obj.type == "MESH":
                obj.hide_render = obj not in objects
        bpy.context.view_layer.update()
        camera.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
        axes = camera.rotation_euler.to_matrix()
        points = [axes.transposed() @ (obj.matrix_world @ v.co) for obj in objects for v in obj.data.vertices]
        minimum = Vector([min(p[i] for p in points) for i in range(3)])
        maximum = Vector([max(p[i] for p in points) for i in range(3)])
        center = Vector(focus) if focus else axes @ ((minimum + maximum) * .5)
        camera.location = center + Vector(direction).normalized() * 1000
        camera.data.ortho_scale = width or 1.10 * max(maximum.x - minimum.x,
            (maximum.y - minimum.y) * scene.render.resolution_x / scene.render.resolution_y)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        with Image.open(path) as source:
            panel = Image.new("RGB", source.size, "#edf1f1")
            panel.paste(source, mask=source.convert("RGBA").getchannel("A"))
        return panel

    def sheet(filename, columns, panels):
        width, height = scene.render.resolution_x, scene.render.resolution_y
        rows = math.ceil(len(panels) / columns)
        page = Image.new("RGB", (columns * width, rows * (height + 92)), "#ffffff")
        draw = ImageDraw.Draw(page)
        font = ImageFont.truetype("DejaVuSans.ttf", 25)
        title = ImageFont.truetype("DejaVuSans-Bold.ttf", 33)
        for i, (panel, heading, detail) in enumerate(panels):
            x, y = (i % columns) * width, (i // columns) * (height + 92)
            page.paste(panel, (x, y))
            draw.text((x + 24, y + height + 6), heading, font=title, fill="#122e38")
            draw.text((x + 24, y + height + 51), detail, font=font, fill="#35505a")
        page.save(directory / filename, optimize=True)

    def render_dual_trays(image):
        lower = mesh(case.FAN_CRADLE_STL_NAME, (.23, .43, .48, 1))
        upper = mesh(case.EQUIPMENT_TRAY_STL_NAME, (.75, .45, .22, 1))
        organizer = mesh(case.ACCESSORY_ORGANIZER_STL_NAME, (.42, .52, .57, 1))
        lower.location.z = case.FAN_CRADLE_INSTALLED_Z
        upper.location.z = case.DUAL_FAN_TRAY_INSTALLED_Z
        organizer.location.z = case.ACCESSORY_ORGANIZER_BOTTOM_Z
        floor_view = view([lower], (.34, -.85, .94), image)
        tray_view = view([upper], (.24, -.78, 1.15), image)
        holder, adapter, mount, screw, fans, _clearance = create_stored_fan(case)
        fan = [holder, adapter, mount, screw, *fans]
        for obj in fan:
            obj.color = (.26, .31, .35, 1)
        for obj in fans:
            obj.color = (.48, .51, .52, 1)
        fan_view = view([lower, *fan], (.15, -.66, .98), image)
        cameras = [case.build_placed_camera(f"Stored_Camera_{i}", placement)
                   for i, placement in enumerate(case.DUAL_FAN_CAMERA_PLACEMENTS, 1)]
        for obj in cameras:
            case.translate_object(obj, (0, 0, case.DUAL_FAN_TRAY_INSTALLED_Z))
            obj.color = (.21, .26, .29, 1)
        camera_view = view([upper, *cameras], (.24, -.78, 1.15), image)
        layers = [lower, *fan, upper, *cameras, organizer]
        seated = view(layers, (.43, -.95, .34), image)
        upper.location.z += 44
        organizer.location.z += 88
        for obj in cameras:
            obj.location.z += 44
        exploded = view(layers, (.38, -.96, .42), image)
        sheet("mission1_dual_fan_integral_trays.png", 2, [
            (floor_view, "Fan cradle", "Three bearing lands and a center locator, all one PETG print"),
            (tray_view, "Camera and cord tray", "Four raised lands carry the organizer above the cameras"),
            (fan_view, "Bolted fan in its cradle", "The center key and front stops locate the fan frames"),
            (camera_view, "Cameras seated", "Both side wells remain accessible for cords"),
            (seated, "Installed stack", "Each upper tray bears directly on the tray below"),
            (exploded, "Lift-out order", "Organizer first, then camera tray, bolted fan, and cradle")])

    with tempfile.TemporaryDirectory() as tmp:
        render_dual_trays(Path(tmp) / "integral-tray-view.png")
    if "--dual-trays" in sys.argv:
        return

    base = mesh(case.BASE_STL_NAME, shell)
    lid = mesh(case.LID_STL_NAME, lid_color)

    pin = case.add_cylinder_x("Stainless_Dowel", case.HINGE_ROD_DIAMETER / 2,
        case.HINGE_ROD_X1 - case.HINGE_ROD_X0, (0, case.HINGE_AXIS_Y, case.BASE_HEIGHT))
    pin.color = (.47, .49, .49, 1)

    def pose(angle):
        location, rotation = case.installed_lid_pose(angle)
        _, (pin_y, pin_z) = case.hinge_seating_offsets(angle)
        pin.location.y = case.HINGE_AXIS_Y + pin_y
        pin.location.z = case.BASE_HEIGHT + pin_z
        lid.matrix_world = (Matrix.Translation(location) @ Euler(rotation).to_matrix().to_4x4()
                            @ Matrix.Translation((0, 0, -case.LID_DOME_RISE)))
        bpy.context.view_layer.update()

    with tempfile.TemporaryDirectory() as temp:
        image = Path(temp) / "view.png"
        pose(0)
        closed = view([base, lid], (.3, 1, .44), image, (0, 103, 154), 215)
        pose(case.HINGE_OPEN_SWEEP_MAX_ANGLE_DEGREES)
        opened = view([base, lid], (1, -.35, .18), image)
        def hinge_section(parts, x):
            # Work on copies so subsequent views use the intact production meshes.
            section = []
            for obj in parts:
                cut = obj.copy()
                cut.data = obj.data.copy()
                bpy.context.collection.objects.link(cut)
                case.boolean_apply(cut, case.add_rounded_box("Hinge_Section",
                    (4, 560, 540), (x, 0, 180), bevel=0), "INTERSECT")
                section.append(cut)
            return section

        last_bank = case.lid_hinge_bank_bounds()[-1]
        x = sum(last_bank) / 2
        stop = view(hinge_section([base, lid, pin], x), (1, .09, .035),
                    image, (x, 96, 151), 56)
        snap = mesh(case.TPU_SNAP_LID_STL_NAME, (.60, .38, .27, 1))
        snap.matrix_world = lid.matrix_world.copy()
        snap_detail = view([snap, pin], (-.25, .93, -.20), image,
                           (0, case.HINGE_AXIS_Y, case.BASE_HEIGHT + 1), 185)
        slots = view([base], (.25, 1, .80), image, (0, 94, 152), 183)
        clip_x = sum(case.tpu_hinge_bank_segments(*last_bank)[-1]) / 2
        clip = view(hinge_section([snap, pin], clip_x), (1, .05, .02), image,
                    (clip_x, case.HINGE_AXIS_Y, case.BASE_HEIGHT - 2), 40)
        sheet("mission1_supported_hinge.png", 2, [
            (opened, "Lid resting at 102°", "Side view of the rigid lid and matching base"),
            (closed, "Four supported hinge banks", "Rear view with the rigid lid closed"),
            (slots, "Blind slots in the base", "The rear wall continues behind each slot"),
            (stop, "Heel seated in the rear slot", "Cut through the pin, heel, stop and solid inner wall"),
            (snap_detail, "TPU snap-lid bearings", "Four banks share the original 151 × 3.8 mm dowel"),
            (clip, "Section through one snap clip", "Both jaws retain at least 4.6 mm beside the mouth")])

        organizer = mesh(case.ACCESSORY_ORGANIZER_STL_NAME, insert_color)
        empty = view([organizer], (.15, -.58, 1.2), image)
        contents = case.organizer_contents("Battery_", "Cover_")
        for obj in contents:
            obj.color = battery_color if obj.name.startswith("Battery") else door_color
        refs = case.create_accessory_reference_mockups(case.make_material("Contents", (.5,.5,.5)))
        remotes = [obj for obj in refs if "remote_slot" in obj]
        for obj in remotes:
            obj.color = remote_color
        for obj in (*contents, *remotes):
            obj.location.z -= case.ACCESSORY_ORGANIZER_BOTTOM_Z
        loaded = view([organizer, *contents, *remotes], (.18, -.52, 1.4), image)
        # Section the seated production pad, pocket and payload at mid-span.
        # Keep the real nominal 0.7 mm closing clearance visible.
        pad = mesh(case.FAN_CASE_PAIR_LID_PAD_STL_NAME, (.24, .42, .54, 1))
        location, rotation = case.installed_flat_lid_pad_pose(0)
        pad.location = Vector(location) - Vector((0, 0, case.ACCESSORY_ORGANIZER_BOTTOM_Z))
        pad.rotation_euler = rotation
        def well_section(item, pose, width):
            x, y, angle = pose
            a = math.radians(angle)
            section = []
            for source in (organizer, item, pad):
                part = source.copy()
                part.data = source.data.copy()
                bpy.context.collection.objects.link(part)
                window = case.add_rounded_box("Well_Section", (5, width, 54),
                                              (x, y, 30), bevel=0)
                window.rotation_euler.z = a
                case.boolean_apply(part, window, "INTERSECT")
                section.append(part)
            return view(section, (math.cos(a), math.sin(a), .03), image, (x, y, 32), 81)
        battery_section = well_section(contents[0], case.ORGANIZER_BATTERY_POSES[0], 32)
        cover_section = well_section(contents[2], case.ORGANIZER_DOOR_POSES[0], 32)
        dual = mesh(case.EQUIPMENT_TRAY_STL_NAME, insert_color)
        fan = mesh(case.FAN_CASE_PAIR_INSERT_STL_NAME, insert_color)
        sheet("mission1_repacked_trays.png", 2, [
            (empty, "Shared organizer", "Two battery wells and two individual cover wells"),
            (loaded, "Organizer loaded", "Two gold batteries, two red covers and five blue remotes"),
            (battery_section, "Battery seated flush", "Section through the battery, well and closed roof pad"),
            (cover_section, "Cover seated flush", "Each cover has a raised seat and a finger notch"),
            (view([dual], (.2, -.55, 1.1), image), "Dual-fan camera tray",
             "Two 47 × 143 mm cord wells flank the cameras"),
            (view([fan], (.25, -.85, 1.1), image), "Straight-fan camera insert",
             "Connected leads share the open front cable well")])

        back = mesh("../fan-case/gopro_fan_case_back.stl", shell)
        sheet("mission1_straight_fan_back.png", 2, [
            (view([back], (.30, -1, .25), image), "GoPro fan-case back", "Straight rear mounting face"),
            (view([back], (1, -.25, .20), image), "Rear pad in profile", "0° horizontal and vertical rotation")])


if __name__ == "__main__":
    main()
