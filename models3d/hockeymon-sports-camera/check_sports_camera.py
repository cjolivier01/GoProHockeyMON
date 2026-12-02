"""Check hardware fit, cartridge kinematics and service paths on assembled meshes."""

import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hockeymon_sports_camera_blender as m
from print_3mf import validate_print_project


def tree(obj, offset=(0, 0, 0)):
    points = [obj.matrix_world @ v.co + Vector(offset) for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    return BVHTree.FromPolygons(
        points, [t.vertices[:] for t in obj.data.loop_triangles], all_triangles=True
    )


def clear(obj, obstacles, context, lift=0):
    volume = tree(obj, (0, 0, lift))
    for label, other in obstacles.items():
        if volume.overlap(other):
            raise ValueError(f"{obj.name} hits {label} during {context}")


def check_cameras(parts, shell):
    pcb = m.box(
        "IMX477 PCB", -19.1, 19.1, m.CAMERA_BOARD_Y, m.CAMERA_BOARD_Y + 1.8, 8.9, 47.1
    )
    lens = m.lens_cylinder(
        "Lens keepout", m.LENS_KEEP_OUT_RADIUS, m.LENS_FACE_Y - 3, m.CAMERA_BOARD_Y
    )
    ribbon = m.box("CSI slack", -6.5, 6.5, -3.6, 8, 15.5, 24)
    stage, pinion = parts["yaw_turntable"], parts["yaw_pinion"]
    pinion_home = pinion.matrix_world.copy()
    bank = m.box(
        "Battery margin",
        m.PACK[0] - 0.5,
        m.PACK[1] + 0.5,
        m.PACK[2] - 0.5,
        m.PACK[3] + 0.5,
        *m.PACK[4:],
    )
    bank_tree = {"battery": tree(bank)}
    washer = m.cylinder(
        "Wide pivot washer",
        m.CAMERA_PIVOTS[1],
        6.0,
        m.FOOT_BOTTOM + 0.015,
        m.FOOT_BOTTOM + 0.8,
    )
    lower = {name: shell[name] for name in ("base", "middle_band")}
    for index, name in enumerate(("fixed_camera_carrier", "adjustable_camera_carrier")):
        carrier = parts[name]
        for step in range(-24, 25) if index else (0,):
            angle = step / 2
            pose = m.camera_transform(index, angle)
            for obj in (carrier, pcb, lens, ribbon):
                obj.matrix_world = pose
                clear(obj, shell, f"yaw {angle}", 0.025)
                clear(obj, bank_tree, "loaded battery clearance")
            clear(lens, {"carrier": tree(carrier)}, "lens fit")
            clear(ribbon, {"carrier": tree(carrier)}, "ribbon fit")
            if index:
                stage.matrix_world = pose
                rotation = Matrix.Rotation(
                    math.radians(-angle * m.STAGE_TEETH / m.PINION_TEETH), 4, "Z"
                )
                pinion.matrix_world = pinion_home @ rotation
                clear(stage, shell, "gear travel", 0.025)
                clear(stage, bank_tree, "loaded stage clearance")
                clear(pinion, shell, "dial travel", 0.025)
                clear(stage, {"pinion": tree(pinion)}, "gear mesh", 0.025)
                clear(
                    carrier,
                    {
                        "pinion": tree(pinion),
                        "stage": tree(stage),
                        "pivot washer": tree(washer),
                    },
                    "carrier on stage",
                    0.025,
                )
                # A further 3 degrees of pinion rotation must load the engaged
                # flank. Air between two gears throughout the stroke would also
                # pass a pure collision check.
                for nudge in (-3, 3):
                    pinion.matrix_world = (
                        pinion_home
                        @ rotation
                        @ Matrix.Rotation(math.radians(nudge), 4, "Z")
                    )
                    if not tree(stage, (0, 0, 0.025)).overlap(tree(pinion)):
                        raise ValueError(
                            f"Gear drive loses engagement at {angle} degrees"
                        )
            origin = pose @ Vector((0, m.LENS_FACE_Y + 3, m.CAMERA_Z))
            for h in (-37.5, 0, 37.5):
                for v in (-28.1, 0, 28.1):
                    direction = pose.to_3x3() @ Vector(
                        (math.tan(math.radians(h)), -1, math.tan(math.radians(v)))
                    )
                    if any(
                        b.ray_cast(origin, direction.normalized(), 120)[0] is not None
                        for b in shell.values()
                    ):
                        raise ValueError(f"Blocked field of view at {angle} degrees")
            if step in (-24, 0, 24):
                for lift in range(1, 56):
                    for obj in (carrier, pcb, lens):
                        clear(obj, lower, "populated mount removal", lift)
        carrier.matrix_world = m.camera_transform(index)
    for angle in (-13, 13):
        stage.matrix_world = m.camera_transform(1, angle)
        if not tree(stage, (0, 0, 0.025)).overlap(shell["base"]):
            raise ValueError("Missing mechanical travel stop")
    stage.matrix_world = m.camera_transform(1)
    pinion.matrix_world = pinion_home


def check_lens_seals(parts, shell):
    # Arducam does not specify actuator housing dimensions or focus stroke.
    # Check the documented optical envelope with extra travel and separately
    # check a square motor-body allowance inside the printed weather housing.
    actuator = m.box(
        "Actuator allowance", -11.3, 11.3, -17.4, m.CAMERA_BOARD_Y, 16.7, 39.3
    )
    travel = m.lens_cylinder(
        "Moving focus allowance", m.LENS_KEEP_OUT_RADIUS, -30.5, -15.9
    )
    for index, label in enumerate(("fixed", "adjustable")):
        neutral = m.camera_transform(index)
        housing = parts[label + "_lens_housing"]
        # All contact forward of this cut is intentional cuff compression.
        dry = housing.copy()
        dry.data = housing.data.copy()
        bpy.context.collection.objects.link(dry)
        dry.matrix_world = Matrix.Identity(4)
        m.cut(dry, m.box("Omit cuff sealing land", -40, 40, -50, -31.68, 0, 60))
        for direction, y in ((-1, m.GROOVE_FRONT), (1, m.GROOVE_BACK)):
            # Sample straight runs as well as the rounded gasket corners.
            perimeter = m.boot_outline(0.94)
            for a, b in zip(perimeter, perimeter[1:] + perimeter[:1]):
                length = math.ceil(math.dist(a, b))
                for j in range(length):
                    x, z = Vector(a).lerp(Vector(b), j / length)
                    origin = neutral @ Vector((x, y - direction * 0.04, z))
                    ray = neutral.to_3x3() @ Vector((0, direction, 0))
                    hits = [
                        surface.ray_cast(origin, ray, 0.09)[0]
                        for surface in shell.values()
                    ]
                    if all(hit is None for hit in hits):
                        raise ValueError(
                            f"Gap in {label} boot pressure land at {x:.2f}, {z:.2f}"
                        )
        for yaw in range(-12, 13, 2) if index else (0,):
            pose = m.camera_transform(index, yaw)
            for obj in (housing, dry, actuator, travel):
                obj.matrix_world = pose
            clear(housing, shell, "rigid lens housing sweep")
            clear(actuator, {"housing": tree(housing)}, "stationary motor envelope")
            clear(travel, {"housing": tree(housing)}, "motor focus clearance")
            loops = m.boot_loops(yaw, True)
            # Move the contacting faces 0.03 mm into the compressed TPU for
            # mesh intersection tests. The pressure lands are checked above.
            loops = [
                [
                    (
                        x,
                        y - 0.03
                        if abs(y - m.GROOVE_BACK) < 1e-6
                        else y + 0.03
                        if abs(y - m.GROOVE_FRONT) < 1e-6
                        else y,
                        z,
                    )
                    for x, y, z in loop
                ]
                for loop in loops
            ]
            boot = m.ring_mesh("Deflected boot", loops)
            boot.matrix_world = neutral
            clear(boot, shell, "bellows at yaw " + str(yaw))
            clear(boot, {"housing": tree(dry)}, "dry side of lens housing")
            boot_surface = tree(boot)
            triangles = [set(face.vertices) for face in boot.data.loop_triangles]
            if any(
                a < b and triangles[a].isdisjoint(triangles[b])
                for a, b in boot_surface.overlap(boot_surface)
            ):
                raise ValueError(f"Bellows folds intersect at yaw {yaw}")
            optical = [boot_surface, tree(housing), *shell.values()]
            for px, pz in ((0, 0), (-1, 0), (1, 0), (0, 1), (0, -1)):
                origin = pose @ Vector((px, -25.0, m.CAMERA_Z + pz))
                for h in (-37.5, 0, 37.5):
                    for v in (-28.1, 0, 28.1):
                        ray = pose.to_3x3() @ Vector(
                            (math.tan(math.radians(h)), -1, math.tan(math.radians(v)))
                        )
                        if any(
                            t.ray_cast(origin, ray.normalized(), 110)[0] is not None
                            for t in optical
                        ):
                            raise ValueError(
                                f"Weather housing vignettes at yaw {yaw}, field {h}, {v}"
                            )
            if abs(yaw) in (0, 12):
                lower = {name: shell[name] for name in ("base", "middle_band")}
                for lift in range(1, 55, 2):
                    clear(housing, lower, "intact housing removal", lift)
                    clear(boot, lower, "boot flange removal", lift)
            bpy.data.objects.remove(boot, do_unlink=True)
        housing.matrix_world = neutral
        bpy.data.objects.remove(dry, do_unlink=True)


def check_electronics(parts, shell):
    board = m.box("P3768 PCB", *m.BOARD_XY, m.BOARD_Z + 0.02, m.BOARD_Z + 1.57)
    # STEP heatsink extends 29.866 above the PCB underside; the lowest
    # underside components need approximately 4.81 mm below the board.
    sink = m.box("Active cooler", -69, -11, 5.85, 44.8, m.BOARD_Z + 12, m.SINK_TOP)
    under = m.box(
        "Under-board airflow", -78, -7, 17, 59, m.FLOOR + 0.03, m.BOARD_Z - 4.81
    )
    for obj in (board, sink, under):
        clear(obj, shell, "controller fit")
    plate = parts["io_plate"]
    fixed = {k: shell[k] for k in ("base", "middle_band")}
    for lift in range(0, 57, 2):
        clear(plate, fixed, "backplate insertion", lift)
        clear(board, fixed, "board insertion", lift)
    clear(board, {"plate": tree(plate)}, "PCB rear edge")
    for name, depth, points in m.PORT_PROFILES:
        nose = m.cross_section(
            name, m.port_profile(points), m.BOARD_REAR + 0.025, m.BOARD_REAR + depth
        )
        clear(nose, {**fixed, "plate": tree(plate)}, "I/O mating face")
        if abs(m.IO_FACE - (m.BOARD_REAR + depth)) > 0.16:
            raise ValueError(f"{name} face is recessed or proud by over 0.16 mm")
    pack = m.box("P62-E1", *m.PACK)
    for lift in (0.025, 5, 14, 26, 48):
        clear(pack, fixed, "battery removal", lift)
        clear(parts["battery_bar"], fixed, "hold-down removal", lift)
    for xy in m.CASE_SCREWS:
        # M3 fastener enters at the counterbore shoulder. The sleeve and
        # boss must admit the shank to the selected insert's lower face.
        rod = m.cylinder("M3 screw", xy, 1.5, 3.26, m.POST_END + 0.1)
        clear(rod, shell, "bottom-to-top screw path")
        tip = 3.25 + 45
        assert m.POST_END + 4 < tip < m.POST_END + 7


def main():
    validate_print_project(
        m.GENERATED / "hockeymon_sports_camera.3mf",
        [m.GENERATED / f"{name}.stl" for name in m.PARTS],
    )
    parts = m.build_assembly()
    shell = {
        name: tree(parts[name])
        for name in ("base", "middle_band", "lid", "access_hatch")
    }
    clear(parts["middle_band"], {"base": shell["base"]}, "band seating", 0.025)
    clear(
        parts["lid"],
        {"band": shell["middle_band"], "base": shell["base"]},
        "lid seating",
        0.025,
    )
    check_cameras(parts, shell)
    check_lens_seals(parts, shell)
    check_electronics(parts, shell)
    with zipfile.ZipFile(m.GENERATED / "hockeymon_sports_camera.3mf") as archive:
        settings = ET.fromstring(archive.read("Metadata/model_settings.config"))
        types = json.loads(archive.read("Metadata/project_settings.config"))[
            "filament_type"
        ]
        for obj, name in zip(settings.findall("object"), m.PARTS, strict=True):
            for node in (obj, obj.find("part")):
                slot = int(node.find("metadata[@key='extruder']").get("value"))
                assert types[slot - 1] == (
                    "TPU" if name.endswith("tpu_boot") else "PETG"
                )
    print(
        "Verified fourteen plates, mixed materials, TPU flange seating, focus and field clearance, both intact camera removal paths, left gear engagement and travel stops, "
        "P3768 connectors and underboard airflow, sliding backplate and six through screws"
    )


if __name__ == "__main__":
    main()
