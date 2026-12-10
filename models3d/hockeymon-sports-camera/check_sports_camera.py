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


def surface(mesh, point, direction):
    hit = mesh.ray_cast(point, direction)[0]
    if hit is None:
        raise ValueError(f"Missing surface from {tuple(point)} toward {tuple(direction)}")
    return hit


def check_backplate_tracks(plate, shell):
    band = shell["middle_band"]
    # The tray and lid close both vertical ends of the installed slide.
    for x in (-90, -40, 6):
        for name, z, dz in (("base", m.LOWER_SEAM + 1, -1), ("lid", m.BAND_TOP - 1, 1)):
            direction = Vector((0, 0, dz))
            # Start in solid plate below/above all connector openings.
            edge = surface(plate, (x, m.IO_FACE - 0.6, z), direction)
            stop = surface(shell[name], edge, direction)
            assert 0.10 < (stop - edge).dot(direction) < 0.30, "Uncaptured plate end"
    mid_y = m.IO_FACE - m.IO_TAB_THICKNESS / 2
    for edge, outward in zip(m.IO_WINDOW, (-1, 1)):
        for z in (m.LOWER_SEAM + 0.5, 26, m.BAND_TOP - 0.5):
            root = surface(band, (edge, mid_y, z), (outward, 0, 0))
            back = surface(band, root + Vector((0.01 * outward, 0, 0)), (outward, 0, 0))
            assert abs(back.x - root.x) >= 1.99, "Thin web behind track"
            tip = surface(plate, root, (-outward, 0, 0))
            assert (tip.x - edge) * outward >= 4.0, "Insufficient tab engagement"
            assert 0.25 < abs(tip.x - root.x) < 0.35, "Incorrect groove end clearance"
            for x in (edge + 0.15 * outward, tip.x - 0.15 * outward):
                point = (x, mid_y, z)
                tab_faces = []
                for side in (-1, 1):
                    direction = Vector((0, side, 0))
                    tab = surface(plate, point, direction)
                    jaw = surface(band, point, direction)
                    assert 0.25 < (jaw.y - tab.y) * side < 0.35, "Incorrect sliding fit"
                    outside = surface(band, jaw + 0.01 * direction, direction)
                    assert abs(outside.y - jaw.y) >= 1.99, "Thin track wall"
                    tab_faces.append(tab.y)
                assert tab_faces[1] - tab_faces[0] >= 2.79, "Thin backplate tab"


def check_band_seats(shell):
    band = shell["middle_band"]
    for name, z, up in (("base", m.LOWER_SEAM, 1), ("lid", m.BAND_TOP, -1)):
        for x, y, angle in m.BAND_SEATS:
            rotation = Matrix.Rotation(math.radians(angle), 3, "Z")
            inward = rotation @ Vector((1, 0, 0))
            vertical = Vector((0, 0, up))
            for along in (-12, 0, 12):
                offset = Vector((m.BAND_SETBACK + m.WALL / 2, along, 0))
                center = Vector((x, y, z)) + rotation @ offset
                probe = center + vertical * 0.6
                floor = surface(shell[name], probe, -vertical)
                assert abs(floor.z - z) < 0.02, "Incorrect channel floor"
                for direction in (-inward, inward):
                    rim = surface(shell[name], probe, direction)
                    wall = surface(band, probe, direction)
                    assert 0.25 < (rim - wall).dot(direction) < 0.35, "Incorrect band seat fit"
                    above = rim + direction * 0.8 + vertical * 3
                    top = surface(shell[name], above, -vertical)
                    assert (top.z - z) * up >= 1.49, "Shallow band seat"


def check_case_screws(shell):
    # Pin the two-length post scheme to the literals the layout was built
    # around. Each shallow post is shallow for a measured reason: one clears
    # the controller board, the other keeps the band's thin outer skin at
    # the height it already has on master.
    assert all(xy in m.CASE_SCREWS for xy in m.SHALLOW_POST_SCREWS), "Unknown shallow post"
    assert math.isclose(m.SHALLOW_POST_END, 38.0, abs_tol=1e-9)
    assert math.isclose(min(m.POST_ENDS), 34.95, abs_tol=0.01)
    deep = [e for e in m.POST_ENDS if e < m.SHALLOW_POST_END - 0.01]
    assert len(m.POST_ENDS) == 6 and len(deep) == 4, "Upper-shell post split changed"
    # Nothing may creep back down the side of the controller board.
    keepout = m.box(
        "Board keep-out",
        m.BOARD_XY[0] - 0.5,
        m.BOARD_XY[1] + 0.5,
        m.BOARD_XY[2] - 0.5,
        m.BOARD_XY[3] + 0.5,
        m.COOLER_BOTTOM,
        m.BOARD_Z + 0.5,
    )
    clear(keepout, {"upper shell": shell["lid"]}, "post clear of the board")
    bpy.data.objects.remove(keepout, do_unlink=True)
    for (x, y), post_end in zip(m.CASE_SCREWS, m.POST_ENDS):
        # Probe the annular bearing faces and the blind end on the screw axis.
        up = (0, 0, 1)
        seat = surface(shell["base"], (x + 2.4, y, -1), up).z
        post = surface(shell["lid"], (x + 2.4, y, m.LOWER_SEAM), up).z
        end = surface(shell["lid"], (x, y, m.LOWER_SEAM), up).z
        tip = seat + m.CASE_SCREW_LENGTH
        assert seat >= 3, "Socket head projects below the tray"
        # Four posts drop far enough for the screw to thread a whole 8 mm
        # insert. Two cannot, and take what is left, which is still past
        # the 1.5 x diameter guideline.
        wanted = 5.0 if post_end == m.SHALLOW_POST_END else m.M3_INSERT_LENGTH
        assert math.isclose(post, post_end, abs_tol=0.02), "Post moved"
        assert tip - post >= wanted, "Case screw engagement too short"
        assert end - tip >= 0.6, "Case screw bottoms in its pilot"
        assert end - post >= m.M3_INSERT_LENGTH + 0.6, "Pilot misses an 8 mm insert"
        head = m.cylinder("M3 socket head", (x, y), 2.75, seat - 3, seat - 0.01)
        shank = m.cylinder("M3 screw shank", (x, y), 1.5, seat, tip)
        clear(head, shell, "recessed head fit")
        clear(shank, shell, "bottom-to-top screw path")
        for gauge in (head, shank):
            bpy.data.objects.remove(gauge, do_unlink=True)


def check_band_prints_unsupported(band):
    """Upright on the bed, no band surface may be shallow enough to draw supports."""
    lands = [m.camera_transform(index).inverted() for index in (0, 1)]
    shallow = math.cos(math.radians(40))
    area = 0.0
    for polygon in band.data.polygons:
        center = band.matrix_world @ polygon.center
        normal = band.matrix_world.to_3x3() @ polygon.normal
        if normal.z > -shallow or center.z < m.LOWER_SEAM + 0.05:
            continue
        # The rounded lens-socket lands leave the bed at 28 degrees or more.
        if center.z < m.LOWER_SEAM + 3 and any(
            -23 < (pose @ center).y < -16.5 and abs((pose @ center).x) < 26
            for pose in lands
        ):
            continue
        area += polygon.area
    if area > 0.05:
        raise ValueError(f"Middle band needs supports under {area:.1f} mm² of overhang")


def check_camera_mount_access(index, parts, pcb):
    label = "adjustable" if index else "fixed"
    pose = m.camera_transform(index)
    frame = {label + " carrier": tree(parts[label + "_camera_carrier"])}
    stack = {**frame, "lens housing": tree(parts[label + "_lens_housing"])}

    def check_gauge(gauge, obstacles, context):
        gauge.matrix_world = pose
        clear(gauge, obstacles, context)
        bpy.data.objects.remove(gauge, do_unlink=True)

    # On the bench, slide the board forward 3.4 mm above its final height,
    # then lower it between the four seats and the foot. Check the entire
    # swept volumes with 0.025 mm between the PCB and its mating seats.
    front = m.CAMERA_BOARD_Y + 0.025
    for y_end, low, high in ((35, 12.3, 50.5), (front + 1.8, 8.9, 50.5)):
        check_gauge(
            m.box("PCB sweep", -19.1, 19.1, front, y_end, low, high),
            frame,
            "board installation",
        )
    for y_end, low in ((35, 20.1), (front, 16.7)):
        check_gauge(
            m.box("Lens and actuator sweep", -11.3, 11.3, -31, y_end, low, 42.7),
            frame,
            "populated board installation",
        )

    for x in (-17, 17):
        for z in (11, 45):
            # The rear driver envelope includes the M2 washer and nut.
            for name, radius, y0, y1 in (
                ("M2 shank", 1.0, -14, 0),
                ("Front screwdriver", 2.0, -55, -12.48),
                ("Rear nut driver", 3.0, front + 1.6, 40),
            ):
                gauge = m.cylinder(name, (x, z), radius, -y1, -y0)
                gauge.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
                check_gauge(gauge, stack, label + " camera fastener access")

    # The populated cartridge bolts to the printed tray or turntable from above.
    pcb.matrix_world = pose
    installed = {**stack, "PCB": tree(pcb)}
    mounts = m.CARTRIDGE_BOLTS if index else ((0, 0), (0, m.CLAMP_RADIUS))
    for xy in mounts:
        check_gauge(
            m.cylinder("M3 shank", xy, 1.5, m.FOOT_BOTTOM - 0.1, 15),
            installed,
            "case mounting bolt",
        )
        check_gauge(
            m.cylinder("M3 washer and driver", xy, 3.5, m.FOOT_BOTTOM + 4.825, 55),
            installed,
            "case mounting tool access",
        )


def camera_field_rays(pose):
    # Check both possible alignments of the rectangular sensor in the case.
    for half_width, half_height in ((37.5, 28.1), (28.1, 37.5)):
        for h in (-half_width, 0, half_width):
            for v in (-half_height, 0, half_height):
                local = Vector(
                    (math.tan(math.radians(h)), -1, math.tan(math.radians(v)))
                )
                yield h, v, pose.to_3x3() @ local.normalized()


def check_cameras(parts, shell):
    pcb = m.box(
        "IMX477 PCB", -19.1, 19.1, m.CAMERA_BOARD_Y, m.CAMERA_BOARD_Y + 1.8, 8.9, 47.1
    )
    lens = m.lens_cylinder(
        "Lens keepout", m.LENS_KEEP_OUT_RADIUS, m.LENS_FACE_Y - 3, m.CAMERA_BOARD_Y
    )
    stage = parts["yaw_turntable"]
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
        m.PIVOT_POST_TOP + 0.015,
        m.PIVOT_POST_TOP + m.PIVOT_WASHER_THICKNESS,
    )
    # The retaining washer lives in the 1.8 mm between the post top and the
    # board's lower edge. Yaw only spins the board about Z, so its height
    # never changes and one test covers the sweep.
    pcb.matrix_world = m.camera_transform(1)
    clear(washer, {"PCB": tree(pcb)}, "pivot washer under the board")
    lower = {name: shell[name] for name in ("base", "middle_band")}
    for index, name in enumerate(("fixed_camera_carrier", "adjustable_camera_carrier")):
        carrier = parts[name]
        check_camera_mount_access(index, parts, pcb)
        # Allow the side-exiting ribbon to run 1 mm past the edge, bend back
        # on a 3.5 mm radius, and return inboard along the rear of the PCB.
        x0, x1 = (7, 23.8) if index else (-23.8, -7)
        ribbon = m.box("CSI side exit and return bend", x0, x1, -3.95, 3.8, 21.5, 34.5)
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
                clear(stage, shell, "gear travel", 0.025)
                clear(stage, bank_tree, "loaded stage clearance")
                clear(
                    stage,
                    {"PCB": tree(pcb), "lens": tree(lens), "ribbon": tree(ribbon)},
                    "stage under the camera",
                    0.025,
                )
                clear(
                    carrier,
                    {"stage": tree(stage), "pivot washer": tree(washer)},
                    "carrier on stage",
                    0.025,
                )
            origin = pose @ Vector((0, m.LENS_FACE_Y + 3, m.CAMERA_Z))
            for h, v, ray in camera_field_rays(pose):
                if any(
                    b.ray_cast(origin, ray, 120)[0] is not None for b in shell.values()
                ):
                    raise ValueError(
                        f"Blocked field of view at yaw {angle}, field {h}, {v}"
                    )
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
                for h, v, ray in camera_field_rays(pose):
                    if any(
                        t.ray_cast(origin, ray, 110)[0] is not None for t in optical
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


def check_tpu_feet(parts, shell):
    """Check actual glue sockets, floor webs, ground plane and inlet approach."""
    feet = {name: tree(parts[name]) for name in m.TPU_FOOT_PARTS}
    assert len(feet) == len(m.FEET) == 4
    for name, (x, y) in zip(m.TPU_FOOT_PARTS, m.FEET, strict=True):
        foot = feet[name]
        clear(parts[name], shell, "glue-in foot seating")
        # Multiple rays across the bond face catch partial breaches into the
        # interior, rolled outer edge, screw bores or other floor recesses.
        for radius in (0, 5, 10.8):
            for i in range(16):
                a = math.tau * i / 16
                px, py = x + radius * math.cos(a), y + radius * math.sin(a)
                top = surface(foot, (px, py, 2), (0, 0, -1)).z
                roof = surface(shell["base"], (px, py, -1), (0, 0, 1)).z
                inside = surface(shell["base"], (px, py, roof + 0.01), (0, 0, 1)).z
                assert math.isclose(top, 0.6, abs_tol=0.01), "Uneven foot glue face"
                assert math.isclose(roof, 0.8, abs_tol=0.01), "Incorrect foot pocket depth"
                assert 0.19 < roof - top < 0.21, "Missing adhesive bond clearance"
                assert inside - roof >= 2.59, "Thin or breached floor above foot"
        for dx, dy in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5)):
            ground = surface(foot, (x + dx, y + dy, -30), (0, 0, 1)).z
            assert math.isclose(ground, -22, abs_tol=0.01), "Feet do not share ground plane"
        for i in range(16):
            # Aim at facet interiors, avoiding BVH roundoff on polygon edges.
            a = math.tau * i / 16 + math.pi / 64
            direction = Vector((math.cos(a), math.sin(a), 0))
            point = Vector((x, y, 0.3))
            edge = surface(foot, point, direction)
            pocket = surface(shell["base"], point, direction)
            outside = surface(shell["base"], pocket + direction * 0.01, direction)
            assert math.isclose((edge - point).length, 11 * math.cos(math.pi / 64), abs_tol=0.01)
            assert 0.24 < (pocket - edge).length < 0.26, "Incorrect pocket side clearance"
            assert (outside - pocket).length >= 1.5, "Foot pocket breaks out of tray edge"

    # No foot may intrude into the circular inlet's approach from the table.
    approach = m.cylinder(
        "Fan inlet approach", m.FAN_XY, m.INLET_RADIUS,
        -m.TPU_FOOT_CLEARANCE - 0.1, -0.01,
    )
    clear(approach, feet, "under-tray fan approach")
    bpy.data.objects.remove(approach, do_unlink=True)
    for xy in m.CASE_SCREWS:
        driver = m.cylinder("Case screw driver", xy, 3.5, -30, 0)
        clear(driver, feet, "case screw access with glued feet")
        bpy.data.objects.remove(driver, do_unlink=True)

    # Budget both compression and a completely squeezed-out adhesive layer.
    # Area is a geometric screen for extra table restriction, not a P-Q test.
    loaded_gap = (
        m.TPU_FOOT_CLEARANCE - m.TPU_FOOT_COMPRESSION_ALLOWANCE - m.TPU_FOOT_GLUE_GAP
    )
    gross_inlet_area = math.pi * m.INLET_RADIUS**2
    approach_area = math.tau * m.INLET_RADIUS * loaded_gap
    assert loaded_gap >= 20.79, "Insufficient loaded clearance budget"
    assert approach_area >= 2 * gross_inlet_area - 0.01, "Table approach area too small"
    print(f"TPU feet: 22 mm nominal gap, {loaded_gap:.1f} mm budgeted minimum, "
          f"{approach_area:.0f} mm² radial approach area")


def check_electronics(parts, shell):
    board = m.box(
        "Inverted P3768 PCB", *m.BOARD_XY, m.STAND_TOP + 0.025, m.BOARD_Z + 0.025
    )
    fx, fy = m.FAN_XY
    sink = m.box(
        "Inverted active cooler",
        fx - 29,
        fx + 29,
        fy - 19.5,
        fy + 19.5,
        m.COOLER_BOTTOM,
        m.BOARD_Z - 12,
    )
    for obj in (board, sink):
        clear(obj, shell, "inverted controller fit")
    # Every slot must pass through the actual floor and face the cooler.
    # A 0.8 mm axial gap keeps the baffle clear of the cooler at assembly.
    open_area = 0
    for poly in m.intake_slots():
        open_area += (
            abs(sum(x * b - a * y for (x, y), (a, b) in zip(poly, poly[1:] + poly[:1])))
            / 2
        )
        slot_x = (min(x for x, _ in poly) + max(x for x, _ in poly)) / 2
        for x, y in poly:
            point = (
                slot_x + 0.98 * (x - slot_x), fy + 0.98 * (y - fy),
                -m.TPU_FOOT_CLEARANCE + 0.1,
            )
            if (
                shell["base"].ray_cast(
                    point, (0, 0, 1), m.COOLER_BOTTOM - point[2]
                )[0]
                is not None
            ):
                raise ValueError("Obstructed bottom inlet")
    if open_area < 910:
        raise ValueError("Insufficient bottom grille area")
    # Probe the pointed roof as well as the center. A circular or missing
    # opening fails even if a ray on the vent axis reaches the heatsink.
    wall = shell["middle_band"]
    r = m.VENT_RADIUS
    for y in range(-7, 57, 7):
        for level in m.VENT_LEVELS:
            for dy, dz, open_path in (
                (0, 0, True),
                (0, 1.2 * r, True),
                (-0.45 * r, 1.2 * r, False),
                (0.45 * r, 1.2 * r, False),
            ):
                hit = wall.ray_cast((-104, y + dy, level + dz), (1, 0, 0), 10)[0]
                if (hit is None) != open_path:
                    raise ValueError(f"Incorrect teardrop vent at Y={y}, Z={level}")
    plate = parts["io_plate"]
    fixed = {k: shell[k] for k in ("base", "middle_band")}
    for lift in range(0, 57, 2):
        clear(plate, fixed, "backplate insertion", lift)
        clear(board, fixed, "board insertion", lift)
        clear(sink, fixed, "inverted cooler insertion", lift)
    clear(plate, {"lid": shell["lid"]}, "backplate top clearance")
    check_backplate_tracks(tree(plate), shell)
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


def check_worm_drive(parts, shell):
    hardware = m.drive_hardware()
    shell_and_cap = {**shell, "idler cap": tree(parts["idler_cap"])}
    for name, obj in hardware.items():
        if name != "shaft_seal":
            clear(obj, shell_and_cap, name + " installed")
    clear(parts["front_knob"], shell, "knob rotation")
    clear(parts["idler_cap"], shell, "idler bridge seating", 0.025)
    # The matching metal pair works on its 7.5/4.5 mm pitch radii. Every
    # spacing below is derived from the constant it would otherwise check, so
    # pin each one to the literal the layout was built around and let the
    # inequalities read as the consequence. The mesh itself is swept below.
    spacing = m.IDLER_XY[0] - m.WORM_X
    assert math.isclose(spacing, 12.18, abs_tol=1e-9), "Worm/wheel centers moved"
    assert 0.5 < 8 + 5 - spacing < 1 and spacing > 6.875 + 5 and spacing > 3.875 + 8
    assert math.isclose(m.WORM_Z - m.WHEEL_Z, 3.0, abs_tol=1e-9), "Wheel off the worm"
    # One worm start, so the sector turns once per STAGE_TEETH knob turns
    # whatever the wheel contributes between them.
    assert math.isclose(math.dist(m.IDLER_XY, m.CAMERA_PIVOTS[1]), 35.0, abs_tol=1e-6)
    ratio = m.STAGE_TEETH
    assert ratio == 110 and math.isclose(2 * m.YAW_TRAVEL * ratio / 360, 22 / 3)
    # The brass tooth band must cover the printed rim it now drives directly.
    assert 5.0 <= m.SECTOR_TOP - m.WHEEL_Z <= 6.0, "Sector rim misses the brass band"
    assert m.SECTOR_TOP - m.FOOT_BOTTOM > 6
    pitch = m.MODULE * m.STAGE_TEETH / 2
    assert m.SECTOR_RIM_INNER < pitch - 1.25 * m.MODULE - 2
    # Everything the brass addendum touches has to survive a 0.4 mm nozzle.
    # Measure the tooth as drawn, with the backoff already taken out of both
    # radii, against the fixed radius the brass tip reaches.
    step = math.tau / m.STAGE_TEETH
    slack = m.SECTOR_BACKLASH / pitch
    root = pitch - 1.25 * m.MODULE - m.SECTOR_MESH_BACKOFF
    tip = pitch + m.SECTOR_ADDENDUM - m.SECTOR_MESH_BACKOFF
    half_root = (step * m.SECTOR_ROOT_FRACTION - slack) / 2
    half_tip = (step * m.SECTOR_TIP_FRACTION - slack) / 2
    reach = 35.0 - 8.0
    assert root < reach < tip, "The brass addendum misses the sector flank"
    across = (reach - root) / (tip - root)
    thinnest = 2 * (half_root + (half_tip - half_root) * across) * reach
    assert min(thinnest, 2 * half_tip * tip) > 0.42, "Sub-bead sector flank"
    # The two journals and the permitted stage tilt can open the centers by
    # about 0.40 mm between them, so the mesh has to be deeper than that.
    assert tip - reach > 0.55, "Mesh shallower than the drivetrain's own play"
    # Follow both reference tooth flanks through one complete worm
    # revolution; each subsequent turn advances the wheel by one tooth.
    worm, wheel = hardware["worm"], hardware["wheel"]
    worm_home = worm.matrix_world.copy()
    wheel_home = wheel.matrix_world.copy()
    axis = Matrix.Translation((m.WORM_X, m.WORM_Y, m.WORM_Z))
    for crank in range(0, 361, 10):
        worm.matrix_world = (
            axis
            @ Matrix.Rotation(math.radians(crank), 4, "Y")
            @ axis.inverted()
            @ worm_home
        )
        worm_surface = tree(worm)
        angle = -crank / m.WORM_WHEEL_TEETH
        for offset in (0, -1.5, 1.5):
            wheel.matrix_world = wheel_home @ Matrix.Rotation(
                math.radians(angle + offset), 4, "Z"
            )
            contact = bool(tree(wheel).overlap(worm_surface))
            if contact != bool(offset):
                raise ValueError(
                    f"Worm/wheel mesh at {crank} degrees, wheel offset {offset}"
                )
    worm.matrix_world = worm_home
    wheel.matrix_world = wheel_home
    spindle = tree(hardware["idler_spindle"])
    screw = hardware["wheel_screw"]
    clear(screw, {"brass hub": tree(wheel)}, "wheel screw seating")
    # If the tightened hub screw tries to rotate independently of the steel
    # spindle, its drive face must hit the filed flat.
    home = screw.matrix_world.copy()
    for angle in (-10, 10):
        screw.matrix_world = home @ Matrix.Rotation(math.radians(angle), 4, "Z")
        if not tree(screw).overlap(spindle):
            raise ValueError(f"{screw.name} can slip past the spindle flat")
    screw.matrix_world = home
    # The short leg of a hex key can reach the hub before fitting the camera.
    key = m.wheel_radial_cylinder("Set screw tool access", 0.85, 4.8, 22)
    key.matrix_world = wheel_home
    clear(key, {**shell_and_cap, "wheel": tree(wheel)}, "wheel screw access")
    # Its long leg has to come down through the service opening with the
    # hatch off, past the installed cartridge.
    handle = m.cylinder(
        "Hex key handle", (m.IDLER_XY[0] + 22, m.WORM_Y), 3.0, m.WHEEL_SCREW_Z, m.TOP + 10
    )
    opened = {name: volume for name, volume in shell_and_cap.items() if name != "access_hatch"}
    for name in ("yaw_turntable", "adjustable_camera_carrier"):
        opened[name] = tree(parts[name])
    clear(handle, opened, "hex key through the service opening")
    bpy.data.objects.remove(handle, do_unlink=True)
    # The cap captures the vertical spindle and the two thrust washers fit
    # between the worm hub faces and their support blocks with running play.
    assert math.isclose(m.WORM_BLOCKS[1][0] - m.WORM_BLOCKS[0][1] - 20 - 2 * 0.5, 0.2)
    assert (
        m.SHAFT_BACK > m.WORM_BLOCKS[1][1]
        and m.KNOB_FRONT < m.SHAFT_FRONT < m.KNOB_BACK
    )
    # A nominal shaft with a small inspection clearance can slide through
    # the panel, seal, two pedestals, worm and washers from the front.
    gauge = m.worm_axis_cylinder(
        "Shaft insertion gauge", 1.985, m.SHAFT_FRONT, m.SHAFT_BACK
    )
    clear(
        gauge,
        {
            **shell_and_cap,
            **{
                n: tree(hardware[n])
                for n in ("worm", "front_thrust", "rear_thrust", "shaft_seal")
            },
        },
        "input shaft insertion",
    )
    obstacles = {n: tree(v) for n, v in hardware.items()}
    obstacles["idler cap"] = tree(parts["idler_cap"])
    # The wheel is the mating gear now, so hold it to the conjugate angle and
    # check the mesh itself rather than plain clearance.
    meshing = {n: t for n, t in obstacles.items() if n != "wheel"}
    stage = parts["yaw_turntable"]
    for yaw in range(-12, 13):
        pose = m.camera_transform(1, yaw)
        wheel.matrix_world = wheel_home @ Matrix.Rotation(
            math.radians(-yaw * m.STAGE_TEETH / m.WORM_WHEEL_TEETH), 4, "Z"
        )
        for key in (
            "yaw_turntable",
            "adjustable_camera_carrier",
            "adjustable_lens_housing",
        ):
            obj = parts[key]
            obj.matrix_world = pose
            clear(obj, meshing if key == "yaw_turntable" else obstacles,
                  "drivetrain clearance at yaw " + str(yaw))
        clear(stage, {"brass wheel": tree(wheel)}, f"sector mesh at yaw {yaw}", 0.025)
        # A further 1.5 degrees of wheel rotation must load the engaged
        # flank. Air between the two gears throughout the stroke would also
        # pass a pure collision check, and this bounds the lost motion to
        # about 0.4 degrees of yaw.
        for nudge in (-1.5, 1.5):
            wheel.matrix_world = (
                wheel_home
                @ Matrix.Rotation(
                    math.radians(-yaw * m.STAGE_TEETH / m.WORM_WHEEL_TEETH + nudge),
                    4,
                    "Z",
                )
            )
            if not tree(stage, (0, 0, 0.025)).overlap(tree(wheel)):
                raise ValueError(f"Wheel and sector lose engagement at yaw {yaw}")
        wheel.matrix_world = wheel_home
        if abs(yaw) in (0, 12):
            for lift in range(1, 56, 2):
                clear(
                    parts["adjustable_camera_carrier"],
                    obstacles,
                    "intact mount extraction",
                    lift,
                )
    for key in (
        "yaw_turntable",
        "adjustable_camera_carrier",
        "adjustable_lens_housing",
    ):
        parts[key].matrix_world = m.camera_transform(1)


# The band's outer skin is already under one extrusion bead outside the
# socket at this screw on master, where the socket is 6.0 mm tall. It is
# exempt at that skin and that height, and no thinner or taller, which is
# why its post stays short.
PREEXISTING_THIN_SOCKET = {(95.9, -26): (0.36, 6.0)}
# These two sockets stand in open air inside the band with no skin outside
# them at all. Anywhere else, measuring nothing means the scan broke.
SOCKETS_WITHOUT_BAND_SKIN = {(3.5, -91), (93, 76)}


def check_shell_walls(parts):
    """No pilot or socket may leave the shell thinner than it can print.

    Two revisions of this branch broke exactly this and were caught by hand:
    a 13.5 mm lid pilot that ran into the rolled shoulder, and a lid-post
    socket that stretched the band's sub-bead outer skin. It also owns the
    foot behind the cartridge counterbore and the wall around every M3
    heat-set insert, neither of which has broken, but both of which a
    revision could thin without anything else noticing.
    """
    rays = 72
    lid, band = tree(parts["lid"]), tree(parts["middle_band"])

    def wall(volume, origin, bore):
        """Material outside a bore, and how many rays actually saw it.

        A ray that finds no second surface, or whose first surface is not
        the bore, is dropped. That is right for a free-standing socket with
        no skin outside it, and wrong for a bore that has been breached, so
        callers that care are given the census to check.
        """
        thinnest, counted = None, 0
        for step in range(rays):
            # Offset the fan so it does not land on the bore polygon's own
            # vertices, where a ray can slip between two faces.
            angle = math.tau * step / rays + 0.013
            heading = Vector((math.cos(angle), math.sin(angle), 0))
            crossings, point = [], origin
            for _ in range(4):
                hit = volume.ray_cast(point, heading)[0]
                if hit is None:
                    break
                crossings.append((hit - origin).length)
                point = hit + heading * 0.01
            # Only count a ray that actually left through the bore wall. A
            # tolerance on the bore radius keeps this honest if the bore is
            # resized, rather than quietly measuring nothing.
            if len(crossings) >= 2 and abs(crossings[0] - bore) < 0.35:
                counted += 1
                span = crossings[1] - crossings[0]
                thinnest = span if thinnest is None else min(thinnest, span)
        return thinnest, counted

    def profile(volume, xy, low, high, bore, pose=None):
        """Sample the whole run, blind end included.

        Every sample is returned, including the ones where no ray found
        the bore. A caller that drops those cannot tell a bore that was
        removed over part of its run from one that was never there.
        """
        steps = max(2, math.ceil((high - low) / 0.4))
        points = []
        for i in range(steps + 1):
            point = Vector((xy[0], xy[1], low + (high - low) * i / steps))
            points.append(pose @ point if pose is not None else point)
        return [wall(volume, pt, bore) for pt in points]

    # An exemption keyed on a screw that no longer exists is dead weight.
    for named in (*PREEXISTING_THIN_SOCKET, *SOCKETS_WITHOUT_BAND_SKIN):
        assert named in m.CASE_SCREWS, f"{named} is not a case screw"
    for xy, end in zip(m.CASE_SCREWS, m.POST_ENDS):
        bores = [
            thin
            for thin, _ in profile(
                lid, xy, end + 0.3, end + m.POST_PILOT_DEPTH - 0.05, m.M3_INSERT_PILOT / 2
            )
            if thin is not None
        ]
        assert bores, f"Upper-shell post {xy} has no pilot to measure"
        thin = min(bores)
        assert thin > 1.1, f"Upper-shell post {xy} leaves {thin:.2f} mm beside its pilot"
        # A socket standing in open air inside the band measures nothing,
        # which is legitimate here, so this branch does its own filtering.
        skins = [
            thin
            for thin, _ in profile(
                band, xy, end + 0.5, m.BAND_TOP - 0.5, m.LID_POST_SOCKET_RADIUS
            )
            if thin is not None
        ]
        if not skins:
            assert tuple(xy) in SOCKETS_WITHOUT_BAND_SKIN, (
                f"No band skin measured outside the socket at {xy}"
            )
            continue
        thin = min(skins)
        if thin <= 0.42:
            allowed = PREEXISTING_THIN_SOCKET.get(tuple(xy))
            assert allowed is not None, f"Socket at {xy} leaves {thin:.2f} mm of band skin"
            floor, height = allowed
            assert thin >= floor, f"Pre-existing thin socket at {xy} fell to {thin:.2f} mm"
            assert m.BAND_TOP - end <= height + 0.01, (
                f"Sub-bead band socket at {xy} grew to {m.BAND_TOP - end:.2f} mm"
            )

    # The foot between the cartridge counterbore and the camera-board slot
    # behind it. Growing the boss or its clearance eats this web, and at
    # 0.15 mm the slicer drops it and the counterbore opens into the slot.
    # The boss-wall pass below gauges outward from the pilot, so it cannot
    # see this one: a growing boss never trips it.
    carrier = tree(parts["adjustable_camera_carrier"])
    pose = m.camera_transform(1)
    counterbore = m.CARTRIDGE_BOSS_RADIUS + m.CARTRIDGE_BOSS_CLEARANCE
    inward = (pose.to_3x3() @ Vector((0, -1, 0))).normalized()
    for xy in m.CARTRIDGE_BOLTS:
        for z in (8.7, 9.2, 9.7):
            origin = pose @ Vector((xy[0], xy[1], z))
            crossings, point = [], origin
            for _ in range(4):
                hit = carrier.ray_cast(point, inward)[0]
                if hit is None:
                    break
                crossings.append((hit - origin).length)
                point = hit + inward * 0.01
            assert len(crossings) >= 2, (
                f"Cartridge counterbore at {xy} has opened into the board slot"
            )
            assert abs(crossings[0] - counterbore) < 0.35, (
                f"Cartridge counterbore at {xy} is not where the model says"
            )
            web = crossings[1] - crossings[0]
            assert web > 0.42, (
                f"Cartridge counterbore at {xy} leaves {web:.2f} mm against the slot"
            )

    # Every M3 heat-set insert needs a boss around it that the printer
    # can lay down. The hatch sleeves and the cartridge bosses are the
    # thinnest at 1.40 mm; the usual guidance is two bead widths more, so
    # this is the floor, not a target. A boss can also be breached rather
    # than thinned, which leaves the insert nothing to grip over that arc
    # and reads as a healthy wall everywhere else, so require every ray to
    # find the bore.
    volumes = {name: tree(obj) for name, obj in parts.items()}
    for label, points, mouth, direction, pose, length, holder in insert_sites():
        for xy in points:
            low, high = sorted((mouth + direction * 0.3, mouth + direction * (length - 0.3)))
            walls = profile(
                volumes[holder], xy, low, high, m.M3_INSERT_PILOT / 2, pose
            )
            # Every ray at every level: a census taken only over the levels
            # that still have a boss cannot see one that was removed.
            assert min(seen for _, seen in walls) == rays, (
                f"{label} at {xy} has a breached or missing insert boss"
            )
            thinnest = min(thin for thin, _ in walls)
            assert thinnest > 1.1, (
                f"{label} at {xy} leaves {thinnest:.2f} mm around its insert"
            )


def insert_sites():
    """Every M3 heat-insert pocket: where it opens, which way, how long.

    Five pilots across three rows are too shallow for the 8 mm insert the
    rest are built around and take the 5 mm short insert. Nothing is
    allowed to ask for less. See the fastener table in the README.
    """
    clamp = (m.camera_transform(0) @ Vector((0, m.CLAMP_RADIUS, 0))).xy
    turntable = m.camera_transform(1)
    full = m.M3_INSERT_LENGTH
    sites = [
        ("idler bridge post", m.IDLER_POSTS, m.CAP_BOTTOM, -1, None, full, "base"),
        (
            "battery bar post",
            tuple((x, m.PACK_BAR_Y) for x in m.PACK_SCREWS),
            m.PACK_BAR_Z,
            -1,
            None,
            full,
            "base",
        ),
        ("hatch pocket", m.HATCH_SCREWS, m.TOP, -1, None, full, "lid"),
        (
            "fixed carrier mount",
            (m.CAMERA_PIVOTS[0], tuple(clamp)),
            m.FOOT_BOTTOM,
            -1,
            None,
            m.M3_SHORT_INSERT_LENGTH,
            "base",
        ),
        ("stage pivot", (m.CAMERA_PIVOTS[1],), m.PIVOT_POST_TOP, -1, None, m.M3_SHORT_INSERT_LENGTH, "base"),
        ("cartridge bolt", m.CARTRIDGE_BOLTS, m.STAGE_Z, 1, turntable, m.M3_SHORT_INSERT_LENGTH, "yaw_turntable"),
    ]
    # Four upper-shell posts drop to POST_END and two stay short, but
    # every one of them holds a full-length insert.
    sites += [
        ("upper shell post", (xy,), end, 1, None, full, "lid")
        for xy, end in zip(m.CASE_SCREWS, m.POST_ENDS)
    ]
    return sites


def check_insert_pockets(parts):
    """Each M3 pilot must swallow the insert the README promises it takes.

    Gauged with a Ø4.0 cylinder from the mouth of the pocket, allowing
    0.05 mm at each end.
    """
    import hockeymom_cam_case_blender as original

    sites = insert_sites()
    volumes = {name: tree(obj) for name, obj in parts.items()}
    for label, points, mouth, direction, pose, length, holder in sites:
        assert length >= m.M3_SHORT_INSERT_LENGTH, f"{label} asks for a shorter insert"
        # The floor itself is a bench fact, not a derived one: 5 mm is the
        # shortest insert there is to fit. Pin it like the other literals.
        assert math.isclose(m.M3_SHORT_INSERT_LENGTH, 5.0, abs_tol=1e-9)
        for xy in points:
            seated = mouth + direction * 0.05
            # clear() is an overlap test, so a gauge buried in solid reads
            # clear. Prove the far end is actually in the bore.
            tip = Vector((xy[0], xy[1], seated + direction * (length - 0.1)))
            if pose is not None:
                tip = pose @ tip
            assert not original.point_inside_closed_bvh(volumes[holder], tip), (
                f"{label} has no pocket to take a {length:g} mm insert"
            )
            gauge = m.cylinder(
                f"{length:g} mm insert",
                xy,
                (m.M3_INSERT_PILOT - 0.1) / 2,
                *sorted((seated, seated + direction * (length - 0.1))),
            )
            if pose is not None:
                gauge.matrix_world = pose
            clear(gauge, volumes, f"{label} takes a {length:g} mm insert")
            bpy.data.objects.remove(gauge, do_unlink=True)


def check_m3_screw_length(parts):
    """Every M3 heat-insert pilot must swallow the screw it is given.

    The gauge starts at the bare bearing face of the head and takes no
    credit for the washer that would lift it, so each site keeps a real
    margin. Two sites are measured from the washer instead, because there
    the washer is what makes the length fit: the stage pivot, and the fixed
    carrier, whose 10 mm screw lands exactly on the pilot floor without it.
    """
    # A washer whose hole clears an M3 head cannot retain one.
    assert m.PIVOT_WASHER_BORE < 5.5, "An M3 head pulls through the pivot washer"
    clamp = (m.camera_transform(0) @ Vector((0, m.CLAMP_RADIUS, 0))).xy
    turntable = m.camera_transform(1)
    full = m.M3_SCREW_LENGTH
    # The six upper-shell posts take a 40 mm screw through the whole stack
    # into a 9.0 mm pilot, so the 8 mm rule does not describe them.
    # check_case_screws owns that path end to end.
    sites = (
        ("idler bridge post", m.IDLER_POSTS, m.CAP_BOTTOM + 4.4, -1, None, m.LONG_SCREW_LENGTH),
        (
            # The one site whose washer has to count: 10 mm of screw into
            # 10.00 mm of depth lands exactly on the floor without it.
            "fixed carrier mount",
            (m.CAMERA_PIVOTS[0], tuple(clamp)),
            m.FOOT_BOTTOM + 4.8 + m.WASHER_THICKNESS,
            -1,
            None,
            m.FIXED_CARRIER_SCREW_LENGTH,
        ),
        (
            "battery bar post",
            tuple((x, m.PACK_BAR_Y) for x in m.PACK_SCREWS),
            m.PACK_BAR_Z + 4,
            -1,
            None,
            m.LONG_SCREW_LENGTH,
        ),
        ("hatch screw", m.HATCH_SCREWS, m.TOP + m.HATCH_THICKNESS, -1, None, full),
        ("cartridge bolt", m.CARTRIDGE_BOLTS, m.FOOT_BOTTOM + 4.8, -1, turntable, full),
        (
            "stage pivot",
            (m.CAMERA_PIVOTS[1],),
            m.PIVOT_POST_TOP + m.PIVOT_WASHER_THICKNESS,
            -1,
            None,
            m.M3_PIVOT_SCREW_LENGTH,
        ),
    )
    volumes = {name: tree(obj) for name, obj in parts.items()}
    for label, points, head, direction, pose, length in sites:
        for xy in points:
            gauge = m.cylinder(
                f"M3 x {length:g} shank",
                xy,
                1.6,
                *sorted((head, head + direction * length)),
            )
            if pose is not None:
                gauge.matrix_world = pose
            clear(gauge, volumes, f"{label} M3 x {length:g} seating")
            bpy.data.objects.remove(gauge, do_unlink=True)
    # The retaining washer and head own the space above the yaw axis. Growing
    # either the post or the turntable hub into it would foul the board.
    for name, radius, low, high in (
        (
            "Pivot washer",
            6.1,
            m.PIVOT_POST_TOP + 0.05,
            m.PIVOT_POST_TOP + m.PIVOT_WASHER_THICKNESS + 0.1,
        ),
        (
            "Pivot screw head",
            2.9,
            m.PIVOT_POST_TOP + m.PIVOT_WASHER_THICKNESS + 0.1,
            m.PIVOT_POST_TOP + m.PIVOT_WASHER_THICKNESS + 3.2,
        ),
    ):
        gauge = m.cylinder(name, m.CAMERA_PIVOTS[1], radius, low, high)
        clear(gauge, volumes, "stage pivot retention")
        bpy.data.objects.remove(gauge, do_unlink=True)


def check_mount_and_m3(parts):
    import hockeymom_cam_case_blender as original

    base = parts["base"]
    # Reuse the original mount's seat, backing and insertion checks in its
    # coordinate frame, with this enclosure's actual floor thickness.
    base.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Z"))
    saved_floor = original.BOTTOM_THICKNESS
    try:
        original.BOTTOM_THICKNESS = m.FLOOR
        original.validate_final_bottom_mount_nut_holder(base, (m.TRIPOD_Y, -m.TRIPOD_X))
        volume = tree(base)
        apothem = original.bottom_mount_nut_pocket_across_flats() / 2
        shoulder = original.bottom_mount_nut_snap_shoulder_axis()
        def solid(radial, tangent, axial, angle):
            x = radial * math.cos(angle) - tangent * math.sin(angle)
            y = radial * math.sin(angle) + tangent * math.cos(angle)
            point = Vector(original.bottom_mount_frame_point((m.TRIPOD_Y, -m.TRIPOD_X), x, y, axial))
            return original.point_inside_closed_bvh(volume, point)
        for index in range(6):
            angle = math.radians(60 * index)
            assert solid(apothem - 0.2, 0, shoulder + 0.1, angle), "Missing retaining lip"
            assert not solid(apothem + 1.05, 0, shoulder, angle), "Blocked tongue back relief"
            for side in (-1, 1):
                assert not solid(apothem + 0.4, side * 2.05, shoulder, angle), "Blocked tongue side slot"
    finally:
        original.BOTTOM_THICKNESS = saved_floor
        base.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))

    cable = m.box("Cable tie access", 8, 12, -12, -4, 5.1, 8.4)
    clear(cable, {"base": tree(base)}, "cable tie threading")
    bpy.data.objects.remove(cable, do_unlink=True)

    for name, points, low, high in (
        ("access_hatch", m.HATCH_SCREWS, m.TOP - 0.1, m.TOP + m.HATCH_THICKNESS + 0.1),
        ("idler_cap", m.IDLER_POSTS, m.CAP_BOTTOM - 0.1, m.CAP_BOTTOM + 4.5),
        ("adjustable_camera_carrier", m.CARTRIDGE_BOLTS, m.FOOT_BOTTOM - 0.1, m.FOOT_BOTTOM + 4.9),
        ("yaw_turntable", m.CARTRIDGE_BOLTS, m.STAGE_Z - 0.1, m.FOOT_BOTTOM + 0.1),
    ):
        for xy in points:
            gauge = m.cylinder("M3 shank gauge", xy, 1.6, low, high)
            if name in ("adjustable_camera_carrier", "yaw_turntable"):
                gauge.matrix_world = m.camera_transform(1)
            clear(gauge, {name: tree(parts[name])}, "M3 fastening")
            bpy.data.objects.remove(gauge, do_unlink=True)


def main():
    validate_print_project(
        m.GENERATED / "hockeymon_sports_camera.3mf",
        [m.GENERATED / f"{name}.stl" for name in m.PARTS],
        plates=m.PRINT_PLATES,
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
    check_band_seats(shell)
    check_case_screws(shell)
    check_band_prints_unsupported(parts["middle_band"])
    check_mount_and_m3(parts)
    check_m3_screw_length(parts)
    check_insert_pockets(parts)
    check_shell_walls(parts)
    check_cameras(parts, shell)
    check_lens_seals(parts, shell)
    check_tpu_feet(parts, shell)
    check_electronics(parts, shell)
    check_worm_drive(parts, shell)
    with zipfile.ZipFile(m.GENERATED / "hockeymon_sports_camera.3mf") as archive:
        settings = ET.fromstring(archive.read("Metadata/model_settings.config"))
        project = json.loads(archive.read("Metadata/project_settings.config"))
        assert project["printer_settings_id"] == "Bambu Lab P1S 0.4 nozzle"
        assert project["printer_model"] == "Bambu Lab P1S"
        assert project["printer_variant"] == "0.4" and project["nozzle_diameter"] == ["0.4"]
        assert project["printable_area"] == ["0x0", "256x0", "256x256", "0x256"]
        assert project["bed_exclude_area"] == ["0x0", "18x0", "18x28", "0x28"]
        assert project["filament_settings_id"] == ["Generic PETG", "Generic TPU"]
        assert project["filament_diameter"] == ["1.75", "1.75"]
        types = project["filament_type"]
        for obj, name in zip(settings.findall("object"), m.PARTS, strict=True):
            for node in (obj, obj.find("part")):
                slot = int(node.find("metadata[@key='extruder']").get("value"))
                assert types[slot - 1] == (
                    "TPU" if name.endswith(("tpu_boot", "tpu_foot")) else "PETG"
                )
    print(
        "Verified 20 parts on four material-specific plates, four glue-in TPU feet and intact socket floors, front worm drive and keyed spindle installation, bottom fan inlet and side exhaust, support-free band bores, mixed materials, TPU flange seating, focus and field clearance, populated board installation, camera and foot bolt access, both intact camera removal paths, direct brass-wheel sector engagement and travel stops, "
        "insert pockets, boss walls and screw depth at every M3 pilot, P3768 connectors and underboard airflow, reinforced backplate tracks, tray and lid locating channels and six 40 mm through screws"
    )


if __name__ == "__main__":
    main()
