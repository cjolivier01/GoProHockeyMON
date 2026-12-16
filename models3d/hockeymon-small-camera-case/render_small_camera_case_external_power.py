"""Rebuild and render the validated external-power case and purchased fans."""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent


def main():
    source = HERE / "hockeymon_small_camera_case_blender.py"
    m = {"__name__": "external_power_render", "__file__": str(source)}
    exec(compile(source.read_bytes(), str(source), "exec"), m)
    m["EXPORT_STL"] = False
    m["EXPORT_3MF"] = False
    base, lid = m["build_hockeymon_small_camera_case"]()
    cameras, _ = m["resolve_camera_layout"]()
    fixed, moving = cameras
    tee, riser, bend = m["fixed_usb_path_objects"](fixed)
    bpy.data.objects.remove(riser, do_unlink=True)
    for obj in (tee, bend):
        m["assign_material"](obj, "Tee_Green", (0.05, 0.5, 0.24, 1))
        obj["reference_only"] = True
    # Show the wire in the slot instead of the solid collision envelope.
    # Turns are illustrative. The user specifies wire, OD and free length.
    bpy.data.objects["Compression_Spring_Envelope"].hide_render = True
    angle, origin, tangent = m["spring_station"](moving)
    travel, length, _ = m["spring_pose"](moving, m["ADJUSTABLE_CAMERA_PREVIEW_YAW_DEG"])
    wire = m["CAMERA_CARRIER_SPRING_WIRE_DIAMETER"]
    radius = (m["CAMERA_CARRIER_SPRING_OUTER_DIAMETER"] - wire)/2
    start = origin + travel + m["CAMERA_CARRIER_SPRING_PLUNGER_TAIL"]
    coil = bpy.data.curves.new("Compression Spring Reference", "CURVE")
    coil.dimensions = "3D"
    coil.bevel_depth = wire/2
    coil.bevel_resolution = 3
    helix = coil.splines.new("POLY")
    helix.points.add(512)
    for i, point in enumerate(helix.points):
        t = i/512
        a = 2*math.pi*16*t
        center = m["axis_point"](angle, start + wire/2 + t*(length-wire),
            tangent + radius*math.cos(a), m["CAMERA_CARRIER_SPRING_CENTER_Z"] + radius*math.sin(a))
        point.co = (*center, 1)
    spring = bpy.data.objects.new("Illustrative spring", coil)
    bpy.context.collection.objects.link(spring)
    coil.materials.append(bpy.data.materials["Retention_Steel"])
    spring["reference_only"] = True
    footprint = m["_RESOLVED_REAR_ENVELOPE"]["footprint"]
    for index, tangent in enumerate(m["rear_fan_center_tangents"](), 1):
        station = m["rear_fan_station_geometry"](footprint, tangent)
        angle, face = station["wall_angle_deg"], station["face_radius"]
        y, z = station["center_axis_tangent"], m["REAR_FAN_CENTER_Z"]
        depth, side = m["REAR_FAN_DEPTH"], m["REAR_FAN_FRAME_SIZE"]
        center = m["axis_point"](angle,face-m["installed_fan_gasket_thickness"]()-depth/2,y,z)
        fan = m["add_beveled_box"](f"Purchased_Fan_{index}_Reference_Not_For_Print",
            (depth,side,side),tuple(center),bevel=1.0)
        opening = m["cylinder_prism_axis"]("Fan_Reference_Opening",angle,face-m["installed_fan_gasket_thickness"]()-depth-1,face+1,
            m["REAR_FAN_AIR_OPENING_DIAMETER"]/2,y,z)
        m["boolean_difference"](fan,[opening])
        hub = m["cylinder_prism_axis"]("Fan_Reference_Hub",angle,face-m["installed_fan_gasket_thickness"]()-depth,face-m["installed_fan_gasket_thickness"](),
            m["REAR_FAN_HUB_DIAMETER"]/2,y,z)
        # A plain hub/frame marks the bought hardware envelope; no generated
        # fan component is added to the print project.
        for part in (fan,hub):
            m["assign_material"](part,"Purchased_Fan_Gray",(0.15,0.17,0.19,1))
    if m["REAR_FAN_INSERT_ENABLED"]:
        for tangent in m["rear_fan_center_tangents"]():
            for record in m["rear_fan_insert_records"](footprint,tangent):
                insert=m["cylinder_prism_axis"]("Fan_M3_Insert_Reference_Not_For_Print",
                    record["angle"],record["entry"]-5,record["entry"],2.3,
                    record["tangent"],record["z"])
                thread=m["cylinder_prism_axis"]("Fan_Insert_Thread_Reference",
                    record["angle"],record["entry"]-5.1,record["entry"]+0.1,1.5,
                    record["tangent"],record["z"])
                m["boolean_difference"](insert,[thread])
                m["assign_material"](insert,"Fan_Brass_Insert",(0.75,0.48,0.12,1))
                insert["reference_only"]=True
    # Purchased fasteners and short cable routes are assembly references only.
    # The print exporter ran before these objects were created.
    clamp_screws = []
    for index, record in enumerate(m["rear_cable_entry_records"](footprint), 1):
        path, _ = m["rear_cable_clamped_path"](record)
        cable = m["add_xz_polyline_tube"](f"USB_Cable_{index}_Reference_Not_For_Print",path,3,48)
        m["assign_material"](cable,"Cable_Black",(0.025,0.03,0.035,1))
        cable["reference_only"] = True
        top = record["clamp_z"]+m["REAR_CABLE_CLAMP_THICKNESS"]
        screws = []
        for side in (-1,1):
            x,y = record["clamp_x"],record["y"]+side*m["REAR_CABLE_CLAMP_SCREW_PITCH"]/2
            insert = m["add_cylinder_z"](f"Clamp_{index}_M3_Insert_Reference_Not_For_Print",
                2.3,record["ledge_top"]-5,record["ledge_top"],x,y)
            hole = m["add_cylinder_z"]("Insert_Thread_Reference",1.5,record["ledge_top"]-5.1,record["ledge_top"]+0.1,x,y)
            m["boolean_difference"](insert,[hole])
            m["assign_material"](insert,"Brass_Insert",(0.75,0.48,0.12,1))
            insert["reference_only"] = True
            shank = m["add_cylinder_z"](f"Clamp_{index}_M3_Screw_Reference_Not_For_Print",1.5,top-12,top-1.5,x,y)
            head = m["add_tapered_cylinder_z"](f"Clamp_{index}_M3_Head_Reference_Not_For_Print",1.5,3,top-1.5,top,x,y)
            for obj in (shank,head):
                m["assign_material"](obj,"Clamp_Screw_Steel",(0.26,0.29,0.32,1))
                obj["reference_only"] = True
                screws.append(obj)
        clamp_screws.append(screws)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.show_object_outline = True
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.82,0.86,0.90)
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    scene.camera = camera
    output = HERE / "docs/images"
    output.mkdir(parents=True,exist_ok=True)
    for label, direction, hide_lid in (
        ("lid", (210,0,600), False),
        ("open", (240,-220,580), True),
        ("rear", (480,-280,230), False),
        ("bottom", (80,-200,-600), False),
    ):
        lid.hide_render = hide_lid
        for obj in scene.objects:
            if "inlay_depth_mm" in obj:
                obj.hide_render = hide_lid
        target = Vector((-35,0,30))
        camera.location = target + Vector(direction)
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.view_layer.update()
        rotation = camera.rotation_euler.to_quaternion()
        right = rotation @ Vector((1,0,0))
        up = rotation @ Vector((0,1,0))
        points = [obj.matrix_world @ vertex.co for obj in scene.objects
                  if obj.type == "MESH" and not obj.hide_render for vertex in obj.data.vertices]
        xs, ys = [p.dot(right) for p in points], [p.dot(up) for p in points]
        camera.location += right*((min(xs)+max(xs))/2-target.dot(right))
        camera.location += up*((min(ys)+max(ys))/2-target.dot(up))
        camera.data.ortho_scale = 1.12*max(max(xs)-min(xs),(max(ys)-min(ys))*4/3)
        scene.render.filepath = str(output / f"external_power_{label}.png")
        bpy.ops.render.render(write_still=True)
    # Look forward over the open base, with the lenses facing away.
    visibility = [(obj, obj.hide_render) for obj in scene.objects if obj.type == "MESH"]
    for obj, _ in visibility:
        if obj is lid or "inlay_depth_mm" in obj or "Keepout_Mockup" in obj.name or (
                "Retaining_Bracket" in obj.name or "Stationary_Hold_Down" in obj.name):
            obj.hide_render = True
    target = Vector((-61, -19, 11))
    camera.location = target + Vector((32, 0, 150))
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 126
    scene.render.filepath = str(output / "external_power_retention.png")
    bpy.ops.render.render(write_still=True)
    for obj, hidden in visibility:
        obj.hide_render = hidden
    # Remove the near wall for a clear view of the vertical cable leg.
    target = Vector((-28, 98, 41))
    camera.location = target + Vector((55, 100, 45))
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 83
    lid.hide_render = True
    spring.hide_render = True
    for obj, _ in visibility:
        obj.hide_render = obj.name not in {
            "Camera_1_Keepout_Mockup", "MISSION1_Camera_Retaining_Bracket_1", tee.name, bend.name}
    scene.render.filepath = str(output / "external_power_usb.png")
    bpy.ops.render.render(write_still=True)
    for obj, hidden in visibility:
        obj.hide_render = hidden
    # Explode one clamp to show the insert pockets; restore before saving.
    lid.hide_render = True
    for obj in scene.objects:
        if "inlay_depth_mm" in obj:
            obj.hide_render = True
    lifted = [bpy.data.objects.get("Rear_Cable_Clamp_2"), *clamp_screws[1]] if clamp_screws else []
    for obj in lifted:
        obj.location.z += 12
    target = Vector((22,0,64))
    camera.location = target+Vector((-95,-70,135))
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale = 90
    scene.render.filepath = str(output / "external_power_cable_clamps.png")
    bpy.ops.render.render(write_still=True)
    for obj in lifted:
        obj.location.z -= 12
    lid.hide_render = False
    for obj in scene.objects:
        if "inlay_depth_mm" in obj:
            obj.hide_render = False
    # A cropped lower section makes the rim/post junction visible. This is a
    # documentation-only duplicate; restore the complete assembly before save.
    visibility = [(obj, obj.hide_render) for obj in scene.objects if obj.type == "MESH"]
    mount_x, mount_y = base["bottom_mount_position_xy"]
    detail = m["duplicate_object"](base, "Bottom_Mount_Lower_18mm_Section")
    crop = m["add_beveled_box"]("Mount_Detail_Crop", (70, 70, 18),
        (mount_x - 5, mount_y - 5, 9), bevel=0)
    m["apply_boolean"](detail, crop, "INTERSECT", "Mount_Detail_Section", solver="MANIFOLD")
    for obj, _ in visibility:
        obj.hide_render = True
    detail.hide_render = False
    target = Vector((mount_x - 6, mount_y - 7, 8))
    camera.location = target + Vector((15, -45, 100))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 85
    scene.render.filepath = str(output / "external_power_mount.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(detail, do_unlink=True)
    # Show the repaired exterior skin below the adjustable camera. This is
    # another documentation-only lower section, not an exported print part.
    detail = m["duplicate_object"](base, "Front_Wall_Lower_18mm_Section")
    crop = m["add_beveled_box"]("Front_Wall_Detail_Crop", (60, 96, 18),
        (-105, -20, 9), bevel=0)
    m["apply_boolean"](detail, crop, "INTERSECT", "Front_Wall_Detail_Section", solver="MANIFOLD")
    detail.hide_render = False
    target = Vector((-111, -24, 8))
    camera.location = target + Vector((-90, -60, 55))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 85
    scene.render.filepath = str(output / "external_power_front_wall.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(detail, do_unlink=True)
    for obj, hidden in visibility:
        obj.hide_render = hidden
    spring.hide_render = False
    # Save the closed overview camera rather than the assembly-detail crop.
    target = Vector((-35,0,30))
    camera.location = target+Vector((480,-280,230))
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale = 320
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "hockeymon_small_camera_case.blend"))


if __name__ == "__main__":
    main()
