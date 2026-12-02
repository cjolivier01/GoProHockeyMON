"""Check the assembled hardware envelopes, yaw travel and generated 3MF."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hockeymon_sports_camera_blender as model
from print_3mf import validate_print_project


def tree(obj, offset=(0, 0, 0)):
    points = [obj.matrix_world @ v.co + Vector(offset) for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    return BVHTree.FromPolygons(
        points, [tri.vertices[:] for tri in obj.data.loop_triangles], all_triangles=True
    )


def empty_envelope(name, bounds, case):
    obj = model.box(name, *bounds)
    hit = tree(obj).overlap(case)
    bpy.data.objects.remove(obj, do_unlink=True)
    if hit:
        raise ValueError(f"Interference at {name}")


def check_camera_sweep(parts, base, lid):
    fixed = parts["fixed_camera_carrier"]
    adjustable = parts["adjustable_camera_carrier"]
    carrier_center = adjustable.matrix_world.copy()
    camera_pcb = model.box(
        "IMX477 PCB with edge tolerance",
        -19.1,
        19.1,
        model.CAMERA_BOARD_Y,
        model.CAMERA_BOARD_Y + 1.8,
        8.9,
        47.1,
    )
    lens = model.lens_cylinder(
        "Lens and adjustment screw keepout",
        model.LENS_KEEP_OUT_RADIUS,
        model.LENS_FACE_Y - 3,
        model.CAMERA_BOARD_Y,
    )
    # Start the protected volume at the rear PCB edge. The actual flat cable
    # uses this low slack loop to turn aft before going toward the P3768.
    csi = model.box("CSI slack at camera", -6.5, 6.5, -3.6, 8, 15.5, 24)
    screw = model.cylinder(
        "Clamp screw",
        (0, model.CLAMP_RADIUS),
        1.50,
        model.FOOT_BOTTOM + 0.1,
        model.FOOT_BOTTOM + 4.7,
        sides=64,
    )
    screw.matrix_world = carrier_center
    bolt = tree(screw)

    for index, carrier, angles in (
        (0, fixed, [0]),
        (1, adjustable, range(-model.YAW_TRAVEL, model.YAW_TRAVEL + 1)),
    ):
        for angle in angles:
            pose = model.camera_transform(index, angle)
            carrier.matrix_world = pose
            # Add a small vertical tolerance to exclude the intended seating contact.
            if tree(carrier, (0, 0, 0.025)).overlap(base) or tree(carrier).overlap(lid):
                raise ValueError(
                    f"Carrier hits enclosure at camera {index}, {angle} degrees"
                )
            if index and tree(carrier).overlap(bolt):
                raise ValueError(f"Clamp screw binds at {angle} degrees")
            for obj in (camera_pcb, lens, csi):
                obj.matrix_world = pose
                envelope = tree(obj)
                if envelope.overlap(base) or envelope.overlap(lid):
                    raise ValueError(
                        f"{obj.name} hits enclosure at camera {index}, {angle} degrees"
                    )
            if tree(lens).overlap(tree(carrier)):
                raise ValueError(f"Lens cannot pass through carrier {index}")
            if tree(csi).overlap(tree(carrier)):
                raise ValueError(f"CSI slack intersects carrier {index}")
            # Check optical rays from the glass, including an allowance for
            # a smaller focus-dependent working distance to the lens face.
            origin = pose @ Vector((0, model.LENS_FACE_Y + 3, model.CAMERA_Z))
            for h in (-37.5, 0, 37.5):
                for v in (-28.1, 0, 28.1):
                    direction = pose.to_3x3() @ Vector(
                        (math.tan(math.radians(h)), -1, math.tan(math.radians(v)))
                    )
                    if any(
                        bvh.ray_cast(origin, direction.normalized(), 110)[0] is not None
                        for bvh in (base, lid)
                    ):
                        raise ValueError(
                            f"Lens field of view blocked at camera {index}, {angle} degrees"
                        )

    for angle in (-model.YAW_TRAVEL - 1, model.YAW_TRAVEL + 1):
        adjustable.matrix_world = model.camera_transform(1, angle)
        if not tree(adjustable).overlap(bolt):
            raise ValueError(f"Yaw hard stop is absent at {angle} degrees")
    adjustable.matrix_world = carrier_center

    # Top-load each populated carrier before threading its lens through the eye.
    for index, carrier in enumerate((fixed, adjustable)):
        camera_pcb.matrix_world = model.camera_transform(index)
        for distance in range(1, 51):
            if any(
                tree(obj, (0, 0, distance)).overlap(base)
                for obj in (carrier, camera_pcb)
            ):
                raise ValueError(f"Top-load path is obstructed at camera {index}")

    # The lens can be threaded through the eye after top-loading the board.
    for index, carrier in enumerate((fixed, adjustable)):
        pose = model.camera_transform(index)
        lens.matrix_world = pose
        for distance in range(0, 46, 2):
            lens.matrix_world = pose @ Matrix.Translation((0, -distance, 0))
            if tree(lens).overlap(base) or tree(lens).overlap(tree(carrier)):
                raise ValueError(
                    f"Stock lens installation is obstructed at camera {index}"
                )


def main():
    paths = [model.GENERATED / f"{part}.stl" for part in model.PARTS]
    validate_print_project(model.GENERATED / "hockeymon_sports_camera.3mf", paths)
    parts = model.build_assembly()
    base, lid = tree(parts["base"]), tree(parts["lid"])
    check_camera_sweep(parts, base, lid)

    # Verify the board body and cooler at the documented mounting height.
    x0, x1, y0, y1 = model.BOARD_XY
    empty_envelope(
        "P3768 PCB", (x0, x1, y0, y1, model.BOARD_Z + 0.025, model.BOARD_Z + 1.75), base
    )
    empty_envelope("P3768 heatsink", (-72, -10, -14, 31, 12.35, model.SINK_TOP), base)
    empty_envelope(
        "Fan intake headroom",
        (-60, -20, -15, 25, model.SINK_TOP, model.RIM - 0.05),
        base,
    )
    # Approximate installed cable boot clearance, with the wire bending right
    # into the rear vestibule between the barrel jack and the bank's ports.
    empty_envelope("P3768 rear ports and plug boots", (-90, 9, 64.1, 86.9, 9, 29), base)
    empty_envelope(
        "Battery connector and bend space", (22, 84, 66.15, 83.5, 12, 33.6), base
    )
    empty_envelope("CSI route to P3768", (6.1, 18.5, -39, 32, 12.0, 25), base)
    for lift in (0.025, 10, 20, 30):
        if tree(parts["battery_bar"], (0, 0, lift)).overlap(base):
            raise ValueError("Battery bar cannot be lowered onto its posts")
    x0, x1, y0, y1, z0, z1 = model.PACK
    for lift in (0.025, 4, 9, 16, 25):
        empty_envelope(
            "P62-E1 battery drop-in", (x0, x1, y0, y1, z0 + lift, z1 + lift), base
        )
    if model.PACK_BAR_Z - z1 < 1 or model.PACK_BAR_Z - z1 > 1.5:
        raise ValueError("Battery bar requires about 1.3 mm of pad clearance")
    print(
        "Checked all five packaged STLs, both lens installation paths, yaw and optical clearance, "
        "the P3768 and fan, and drop-in power-bank fit and cable space"
    )


if __name__ == "__main__":
    main()
