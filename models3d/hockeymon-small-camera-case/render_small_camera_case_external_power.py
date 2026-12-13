"""Rebuild and render the validated external-power case and purchased fans."""
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent


def main():
    source = HERE / "hockeymon_small_camera_case_blender.py"
    m = {"__name__": "external_power_render", "__file__": str(source)}
    exec(compile(source.read_bytes(), str(source), "exec"), m)
    m["EXPORT_STL"] = False
    base, lid = m["build_hockeymon_small_camera_case"]()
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
    lid.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "hockeymon_small_camera_case.blend"))


if __name__ == "__main__":
    main()
