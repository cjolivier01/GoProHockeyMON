"""Dual-fan inserts for the unchanged expanded Mission 1 shell.

The upper cable/five-remote organizer is shared with the fan-case loadout.
The two-prong mount mates with the arm's three-prong adapter and extends in
the fork direction toward the front wall. Dimensions come from the parent
generator; this module never changes its shell or companion configuration.
"""

import math
from types import SimpleNamespace

import bpy
from mathutils import Matrix, Vector


# Installed XY bounds of the integral PETG bearing lands (mm). The front pair
# straddles the bolted mount and the rear lands clear the stored fan and cameras.
CRADLE_LANDS = ((-84, -36, -74, -60), (36, 84, -74, -60), (-85, 85, 77.5, 83))
CAMERA_TRAY_LANDS = ((-75, -36, -83, -69.5), (36, 75, -83, -69.5),
                     (-76, -53, 76.75, 83), (53, 76, 76.75, 83))


def add_bearing_lands(f, tray, footprints, rim_z, support_z):
    for index, (left, right, front, rear) in enumerate(footprints, 1):
        land = f.add_rounded_prism(
            f"{tray.name}_Bearing_{index}", right - left, rear - front,
            rim_z - 1.0, support_z, 2.5, ((left + right) / 2, (front + rear) / 2),
        )
        f.union_into(tray, land)


def build_loadout(namespace, parts, tray_material, *, camera_material, battery_material,
                  fan_material, hardware_material, metal_material):
    f = SimpleNamespace(**namespace)
    lift, shift = f.DUAL_FAN_STORAGE_LIFT, f.DUAL_FAN_STORAGE_Y_SHIFT
    tray_z = f.DUAL_FAN_TRAY_INSTALLED_Z
    floor_z = f.FAN_CRADLE_FLOOR_THICKNESS + lift
    height = f.FAN_CRADLE_HEIGHT + lift
    profile = f.printable_insert_profile()
    for (z0, inset0), (z1, inset1) in f.pairwise(profile):
        if z0 <= height <= z1:
            inset = inset0 + (inset1 - inset0) * (height - z0) / (z1 - z0)
            break
    cradle = f.rounded_profile_prism("Field_Case_Expanded_Dual_Fan_Cradle",
        (*((z, inset) for z, inset in profile if z < height), (height, inset)))
    x0, x1, y0, y1 = f.DUAL_FAN_STORAGE["cavity_bounds"]
    pocket = f.add_rounded_prism("Dual_Fan_Rear_Contact_Pocket",
        x1 - x0, y1 - y0, floor_z, height + .2, 3.0,
        ((x0 + x1) / 2, (y0 + y1) / 2 + shift))
    f.difference_from(cradle, pocket)
    # The rails leave no space for full-height outside lips at the widest
    # part of the fan frames. Locate the pair between the frames and at their
    # front faces. All keys grow directly out of the pocket floor.
    px, py = f.DUAL_FAN_STORAGE["placement"]
    fans = f.DUAL_FAN_STORAGE["fan_specs"]
    left, right = sorted(fans, key=lambda fan: px - fan["center_x"])
    left_edge = px - left["center_x"] + left["frame_size"] / 2
    right_edge = px - right["center_x"] - right["frame_size"] / 2
    gap = right_edge - left_edge
    f.union_into(cradle, f.add_rounded_prism("Dual_Fan_Center_Key",
        gap - 1.7, 32, floor_z - 1, height, 2, ((left_edge + right_edge) / 2, py + shift)))
    for fan in fans:
        front = py + shift - fan["frame_size"] / 2
        f.union_into(cradle, f.add_rounded_prism("Dual_Fan_Front_Stop",
            28, 8, floor_z - 1, height, 2, (px - fan["center_x"], front - 5)))
    # A rigid cradle must pass between the fixed side rails on the way out.
    rail_opening = f.CASE_WIDTH - 2 * (f.WALL_THICKNESS + f.EQUIPMENT_TRAY_LEDGE_SUPPORT_WIDTH)
    cradle_width = rail_opening - 2 * f.EQUIPMENT_TRAY_SIDE_CLEARANCE
    lift_envelope = f.add_rounded_box("Dual_Fan_Cradle_Rail_Clearance",
        (cradle_width, f.CASE_DEPTH, height + 2), (0, 0, height / 2), bevel=0)
    f.boolean_apply(cradle, lift_envelope, "INTERSECT")
    f.translate_object(cradle, (0, 0, f.FAN_CRADLE_INSTALLED_Z))
    add_bearing_lands(f, cradle, CRADLE_LANDS, f.FAN_CRADLE_INSTALLED_Z + height, tray_z)

    # Keep the camera molds and extend both cord pockets through the former
    # accessory rows. The two batteries and covers travel in the organizer.
    changes = {
        "CAMERA_PLACEMENTS": f.DUAL_FAN_CAMERA_PLACEMENTS,
        "BATTERY_CENTERS": (),
        "BATTERY_DOOR_SLOT_CENTERS": (),
        # Merge the freed battery and door rows into the existing cord wells.
        "SIDE_STORAGE_POCKET_CENTERS": f.DUAL_FAN_CORD_WELL_CENTERS,
        "SIDE_STORAGE_POCKET_SIZE": f.DUAL_FAN_CORD_WELL_SIZE,
        # Open through the front edge so a bolted mount passes during lifting.
        # The 30 mm thumb head ends 7.6 mm left of the pivot. Include
        # its entire outside face, with 2 mm clearance during extraction.
        "FAN_ARM_PASSAGE_BOUNDS": (
            min(-8.0, f.DUAL_FAN_STORAGE["placement"][0] - 7.6 - 30.0 - 2.0),
            31.5, -86.0, -19.0 + shift),
    }
    old = {key: namespace[key] for key in changes}
    namespace.update(changes)
    try:
        refs = []
        camera_cutters = []
        for index, placement in enumerate(changes["CAMERA_PLACEMENTS"], 1):
            obj = f.build_placed_camera(f"REFERENCE_ONLY_MISSION1_{index}", placement)
            minimum, _ = f.object_world_bounds(obj)
            # One bed-parallel floor and a vertical envelope for the entire
            # camera, including the side controls, in the rigid tray.
            silhouette = f.fan_case_assembly_extraction_profile((obj,), clearance=.5)
            camera_cutters.append(f.extrude_planar_region("Camera_Upward_Extraction_Relief",
                silhouette, minimum.z, f.TRAY_HEIGHT + .4))
            f.translate_object(obj, (0, 0, tray_z))
            f.assign_material(obj, camera_material)
            refs.append(obj)
        tray = f.create_equipment_tray(tray_material, camera_cutters=camera_cutters)
        tray.name = "Field_Case_Dual_Fan_Camera_And_Cord_Tray"
        f.translate_object(tray, (0, 0, tray_z))
        contents = f.organizer_contents("REFERENCE_ONLY_Enduro2_", "REFERENCE_ONLY_MISSION1_Battery_Cage_Door_")
        for obj in contents:
            f.assign_material(obj, battery_material)
        refs.extend(contents)
    finally:
        namespace.update(old)

    add_bearing_lands(f, tray, CAMERA_TRAY_LANDS, tray_z + f.TRAY_HEIGHT,
                      f.ACCESSORY_ORGANIZER_BOTTOM_Z)
    added = {"fan_cradle": cradle, "equipment_tray": tray}
    for key, origin in (("fan_cradle", f.FAN_CRADLE_INSTALLED_Z), ("equipment_tray", tray_z)):
        added[key]["print_origin_z"] = origin
        f.assign_material(added[key], tray_material)

    holder, adapter, mate, screw, fan_refs, extension = create_stored_fan(f)
    refs.extend((holder, adapter, mate, screw, *fan_refs))
    for obj in (holder, *fan_refs, extension):
        f.assign_material(obj, fan_material)
    for obj in (adapter, mate):
        f.assign_material(obj, hardware_material)
    f.assign_material(screw, metal_material)
    parts.update(added)
    validate_loadout(f, parts, refs, extension, holder, adapter, mate, fan_refs)
    refs.append(extension)
    return added, refs


def create_stored_fan(f):
    """Place the production fan holder, bolted mount and hardware envelopes."""
    dual = f.dual_fan
    saved = {key: getattr(dual, key) for key in
             ("CLEAR_SCENE", "EXPORT_STL", "GOPRO_ADAPTER_PRONG_COUNTS", "GOPRO_ADAPTER_PRONG_COUNT")}
    try:
        dual.CLEAR_SCENE = False
        dual.EXPORT_STL = False
        dual.GOPRO_ADAPTER_PRONG_COUNTS = (3,)
        dual.GOPRO_ADAPTER_PRONG_COUNT = None
        before = {o.as_pointer() for o in bpy.data.objects}
        holder = dual.build_dual_fan()
        adapter = next(o for o in bpy.data.objects if o.as_pointer() not in before
                       and o.name.startswith("Detachable_GoPro_Adapter_3_Prong"))
        mate = dual.create_gopro_adapter(2)
    finally:
        for key, value in saved.items():
            setattr(dual, key, value)
    px, py = f.DUAL_FAN_STORAGE["placement"]
    py += f.DUAL_FAN_STORAGE_Y_SHIFT
    translation_z = f.FAN_STORAGE_TRANSLATION_Z + f.DUAL_FAN_STORAGE_LIFT
    mating_y = dual.mount_stalk_center_y() - dual.MOUNT_BLOCK_DEPTH_Y / 2 - dual.GOPRO_ADAPTER_MATING_GAP
    joint = Vector((px, py + mating_y - dual.GOPRO_PIVOT_FROM_MATING_FACE_Y,
                    translation_z - dual.mount_block_center_z() + dual.GOPRO_PIVOT_BELOW_MOUNT_HOLES_Z))
    for label, obj in (("Holder", holder), ("Three_Prong_Adapter", adapter), ("Attached_Two_Prong_Mount", mate)):
        f.select_only(obj)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        obj.rotation_euler.y = math.pi
        obj.location = (px, py, translation_z)
        bpy.context.view_layer.update()
        if obj == mate:
            # Keep the fork planes parallel and interleave the two fingers
            # between the three. The plate continues outward along -Y.
            obj.matrix_world = (Matrix.Translation(joint) @ Matrix.Rotation(math.pi, 4, "Z")
                                @ Matrix.Translation(-joint) @ obj.matrix_world)
        obj.name = "REFERENCE_ONLY_Stored_Dual_Fan_" + label
    # The stored nut boss is on +X after the storage rotation, so the screw
    # enters from -X. Reserve a 20 mm diameter, 30 mm long thumb head there.
    screw = f.add_cylinder_x("REFERENCE_ONLY_Stored_Dual_Fan_Mount_Screw",
        2.45, 20.0, (joint.x + 1.15, joint.y, joint.z))
    head = f.add_cylinder_x("GoPro_Thumb_Head_Clearance", 10.0, 30.0,
        (joint.x - 22.6, joint.y, joint.z))
    # Head ends at joint.x - 7.6, just outside the leftmost fork face.
    f.union_into(screw, head)
    fan_refs = []
    for fan in f.DUAL_FAN_STORAGE["fan_specs"]:
        installed_depth = fan["depth"] + f.FAN_STORAGE_PAD_ALLOWANCE_MM
        obj = f.add_rounded_box(f"REFERENCE_ONLY_Installed_80mm_Fan_{fan['index']}",
            (80, 80, installed_depth),
            (-fan["center_x"] + px, py,
             translation_z - (dual.fan_grill_z_bounds()[0] - installed_depth / 2)), bevel=2)
        fan_refs.append(obj)
    extension = f.add_rounded_prism("REFERENCE_ONLY_Stored_Dual_Fan_Mount_Clearance",
        f.DUAL_FAN_MOUNT_CLEARANCE_WIDTH, f.DUAL_FAN_MOUNT_REACH,
        joint.z - f.DUAL_FAN_MOUNT_CLEARANCE_HEIGHT / 2,
        joint.z + f.DUAL_FAN_MOUNT_CLEARANCE_HEIGHT / 2, 1.0,
        (joint.x, joint.y - f.DUAL_FAN_MOUNT_REACH / 2))
    return holder, adapter, mate, screw, fan_refs, extension


def validate_loadout(f, parts, refs, extension, holder, adapter, mate, fan_refs):
    """Check physical packing, bearings, shared cord/remote tray and both roofs."""
    if (f.CASE_WIDTH, f.CASE_DEPTH, f.BASE_HEIGHT) != (234.0, 180.0, 160.0):
        raise ValueError("Dual-fan inserts changed the shared shell dimensions")
    if f.dual_fan.MATERIAL_MODE != "TPU":
        raise ValueError("The dual-fan holder must default to TPU")
    if not 0 < f.DUAL_FAN_MOUNT_REACH <= 50.8:
        raise ValueError("Sideways mount reach must be positive and no more than two inches")

    def volume(a, b, shift=0):
        return f.exact_transformed_intersection(a, b,
            first_location=a.location.copy(), first_rotation=a.rotation_euler.copy(),
            second_location=b.location + Vector((0, 0, shift)),
            second_rotation=b.rotation_euler.copy())[1]

    keys = ("fan_cradle", "equipment_tray", "accessory_organizer")
    for key in ("fan_cradle", "equipment_tray"):
        f.validate_built_part(key, parts[key])
        f.validate_print_layer_connectivity(parts[key])
    for index, key in enumerate(keys):
        obj = parts[key]
        if volume(parts["base"], obj, shift=.001) > 1e-5:
            raise ValueError("Dual-fan insert intersects shared shell: " + key)
        for other_key in keys[index + 1:]:
            if volume(obj, parts[other_key], shift=.001) > 1e-5:
                raise ValueError(f"Dual-fan inserts overlap: {key}/{other_key}")
        for reference in (*refs, extension):
            overlap = volume(obj, reference, shift=.001)
            # Exact subtraction of the true camera leaves coincident sloped
            # faces; float32 Boolean noise is under 0.01 cubic millimeters.
            tolerance = .01 if reference.name.startswith("REFERENCE_ONLY_MISSION1_") else 1e-5
            if overlap > tolerance:
                raise ValueError(f"Dual-fan loadout intersects {key}: {reference.name} volume={overlap}")
    for obj in (*refs, extension):
        if volume(parts["base"], obj) > 1e-5:
            raise ValueError("Stored dual-fan equipment intersects case: " + obj.name)
        for lid_key in ("lid", "tpu_snap_lid"):
            overlap = f.exact_transformed_intersection(parts[lid_key], obj,
                first_location=f.installed_lid_pose(0)[0],
                first_rotation=f.installed_lid_pose(0)[1],
                second_location=obj.location.copy(), second_rotation=obj.rotation_euler.copy())[1]
            if overlap > 1e-5:
                raise ValueError("Stored dual-fan equipment intersects closed lid: " + obj.name)
    # The mount clearance overlaps its own adapter; all other equipment must
    # remain outside it. Forks themselves must mate without mesh interference.
    screws = [obj for obj in refs if obj.name.startswith("REFERENCE_ONLY_Stored_Dual_Fan_Mount_Screw")]
    assembly_refs = (holder, adapter, mate, *screws)
    for obj in refs:
        if obj not in assembly_refs and volume(extension, obj) > 1e-5:
            raise ValueError("Attached mount clearance blocked by stored equipment: " + obj.name)
    if volume(adapter, mate) > 1e-5:
        raise ValueError("Two-prong and three-prong adapter fingers do not interleave")
    for screw in screws:
        for obj in (holder, adapter, mate):
            if volume(obj, screw) > 1e-5:
                raise ValueError("GoPro mount screw/head clearance blocked: " + obj.name)
    equipment = [r for r in refs if r not in (*assembly_refs, *fan_refs)]
    for index, obj in enumerate(equipment):
        for other in (*equipment[index + 1:], *assembly_refs, *fan_refs):
            if volume(obj, other) > 1e-5:
                raise ValueError(f"Stored dual-fan equipment overlaps: {obj.name}/{other.name}")
    for support, supported, minimum_area in (
        ("base", "fan_cradle", 1000), ("fan_cradle", "equipment_tray", 2000),
        ("equipment_tray", "accessory_organizer", 950),
    ):
        if volume(parts[support], parts[supported], shift=-.05) < .05 * minimum_area:
            raise ValueError("Dual-fan stack lacks a bearing: " + supported)
    # Every land bears independently. A missing corner could pass a total-area
    # check but leave the organizer or loaded camera tray free to rock.
    for support, supported, bounds, level in (
        ("fan_cradle", "equipment_tray", CRADLE_LANDS, f.DUAL_FAN_TRAY_INSTALLED_Z),
        ("equipment_tray", "accessory_organizer", CAMERA_TRAY_LANDS, f.ACCESSORY_ORGANIZER_BOTTOM_Z),
    ):
        for x0, x1, y0, y1 in bounds:
            probe = f.add_rounded_box("Dual_Fan_Stack_Bearing_Probe",
                (x1-x0-6, y1-y0-2, .4), ((x0+x1)/2, (y0+y1)/2, level), bevel=0)
            try:
                expected = (x1-x0-6) * (y1-y0-2) * .19
                if any(volume(parts[key], probe) < expected for key in (support, supported)):
                    raise ValueError("Incomplete integral bearing land: " + supported)
            finally:
                bpy.data.objects.remove(probe, do_unlink=True)
    if sum(volume(parts["fan_cradle"], obj, shift=-.05) for obj in (holder, *fan_refs)) < 1.0:
        raise ValueError("Dual-fan assembly does not seat on its cradle")
    for dx, dy in ((-1.8, 0), (1.8, 0), (0, -1.8), (0, 1.8)):
        _, intrusion = f.exact_transformed_intersection(parts["fan_cradle"], holder,
            first_location=parts["fan_cradle"].location.copy(),
            first_rotation=parts["fan_cradle"].rotation_euler.copy(),
            second_location=holder.location + Vector((dx, dy, 0)),
            second_rotation=holder.rotation_euler.copy())
        if intrusion < 1:
            raise ValueError(f"Dual-fan pocket lacks a locator in direction {(dx, dy)}")
    cameras = [obj for obj in refs if obj.name.removeprefix("REFERENCE_ONLY_MISSION1_").split(".")[0].isdigit()]
    if len(cameras) != len(f.DUAL_FAN_CAMERA_PLACEMENTS):
        raise ValueError("Missing dual-fan camera reference")
    for camera in cameras:
        if volume(parts["equipment_tray"], camera, shift=-.05) < .05 * 500:
            raise ValueError("Camera does not bear on its pocket floor: " + camera.name)
    validate_extraction_paths(f, parts, cameras, extension, assembly_refs, fan_refs)
    print("FIELD_CASE_EXPANDED_DUAL_FAN_VALID shell=234x180x160 batteries=2 "
          f"shared_cable_remote_organizer=yes mount_reach={f.DUAL_FAN_MOUNT_REACH:.1f}mm "
          "forks=parallel_and_interleaved lid=shared_retaining_pad", flush=True)


def validate_extraction_paths(f, parts, cameras, extension, assembly_refs, fan_refs):
    """Sample upward removal at 1 mm intervals after removing the upper layers.

    Remove the organizer and loaded camera tray before lifting
    the assembled fan. Keep the bolted mount, thumb screw and reserved longer
    continuation attached throughout. Bounds reject unrelated pairs cheaply.
    """
    def sweep(label, moving, obstacles, tolerance=1e-5):
        low, high = f.object_world_bounds(moving)
        bounds = [(obj, *f.object_world_bounds(obj)) for obj in obstacles]
        limit = max((b.z - low.z for _obj, _a, b in bounds), default=0)
        for lift in (.1, *range(1, math.ceil(limit) + 2)):
            for obstacle, obstacle_low, obstacle_high in bounds:
                if (high.x <= obstacle_low.x or low.x >= obstacle_high.x
                        or high.y <= obstacle_low.y or low.y >= obstacle_high.y
                        or high.z + lift <= obstacle_low.z or low.z + lift >= obstacle_high.z):
                    continue
                overlap = f.exact_transformed_intersection(moving, obstacle,
                    first_location=moving.location + Vector((0, 0, lift)),
                    first_rotation=moving.rotation_euler.copy(),
                    second_location=obstacle.location.copy(),
                    second_rotation=obstacle.rotation_euler.copy())[1]
                if overlap > tolerance:
                    raise ValueError(f"Dual-fan {label} extraction blocked by {obstacle.name} "
                                     f"at lift={lift}mm volume={overlap}")

    stationary = (*assembly_refs, *fan_refs, extension)
    sweep("organizer", parts["accessory_organizer"], (parts["base"],))
    sweep("equipment_tray", parts["equipment_tray"], (parts["base"], *stationary))
    for obj in stationary:
        sweep("assembled fan", obj, (parts["base"], parts["fan_cradle"]))
    sweep("fan_cradle", parts["fan_cradle"], (parts["base"],))
    for camera in cameras:
        sweep("loaded camera", camera, (parts["base"], *stationary))
        sweep("camera", camera, (parts["equipment_tray"],), tolerance=.01)
    print("FIELD_CASE_DUAL_FAN_EXTRACTION_VALID step=1mm layers=organizer,loaded_tray,fan,cradle", flush=True)
