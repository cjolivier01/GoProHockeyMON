"""Check hardware fit, cartridge kinematics and service paths on assembled meshes."""

import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hockeymon_sports_camera_blender as m
from print_3mf import stl_payload, validate_print_project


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
    for x in (m.IO_WINDOW[0] + 3, sum(m.IO_WINDOW) / 2, m.IO_WINDOW[1] - 3):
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
    """Sample the actual concealed groove/tongue around the full perimeter."""
    import hockeymom_cam_case_blender as original
    body = [Vector((x, y, 0)) for x, y in m.body_plan()]
    band = shell["middle_band"]
    for name, seam, direction in (("base", m.LOWER_SEAM, -1), ("lid", m.BAND_TOP, 1)):
        quadrants = set()
        samples = 0
        for start, end in zip(body, body[1:] + body[:1]):
            tangent = (end - start).normalized()
            inward = Vector((-tangent.y, tangent.x, 0))
            for fraction in (0.25, 0.5, 0.75):
                edge = start.lerp(end, fraction)
                point = edge + inward * 3.65
                local_seam = seam + (m.lower_seam_rise(edge) if name == "base" else 0)
                point.z = local_seam - direction * 0.7
                # Camera and I/O openings, and post sockets, interrupt the
                # sleeve locally; the remaining perimeter must all locate.
                # Local reliefs serve the screw ribs, lens flanges, shaft
                # seal and removable I/O panel; sample the rest continuously.
                def at_rib(xy, heading):
                    a = Vector((*xy, 0))
                    d = Vector((*heading, 0))
                    q = point.copy(); q.z = 0
                    t = max(0, min(10, (q - a).dot(d)))
                    return (q - a - t * d).length < 2.5
                if any(at_rib(xy, d) for xy, d in zip(m.CASE_SCREWS, m.SLEEVE_DIRECTIONS)):
                    continue
                if any(abs((m.camera_transform(i).inverted() @ point).x) < 32
                       and -55 < (m.camera_transform(i).inverted() @ point).y < -10 for i in (0, 1)):
                    continue
                if point.y > 80 and m.IO_WINDOW[0] - 7 < point.x < m.IO_WINDOW[1] + 7:
                    continue
                if name == "lid" and point.y > 80 and 67 < point.x < 75:
                    continue
                if not original.point_inside_closed_bvh(band, point):
                    continue
                samples += 1
                quadrants.add((edge.x > 0, edge.y > -15))
                for ray in (-inward, inward):
                    tongue = surface(band, point, ray)
                    groove = surface(shell[name], point, ray)
                    assert 0.25 < (groove - tongue).dot(ray) < 0.35, (
                        f"{name} perimeter fit at {tuple(point)}"
                    )
                vertical = Vector((0, 0, direction))
                tip = surface(band, point, vertical)
                floor = surface(shell[name], point, vertical)
                assert 0.15 < (floor - tip).dot(vertical) < 0.25, "Tongue bottoms in channel"
                # An intact outside wall conceals the slot at every station.
                outer_face = surface(shell[name], point, -inward)
                outside = surface(shell[name], outer_face - inward * 0.02, -inward)
                assert (outside - outer_face).length >= 1.0, "Visible/thin channel outer rim"
        assert samples >= 120 and len(quadrants) == 4, "Channel does not wrap around the case"


def check_post_outer_skin(parts):
    """No case post or its socket may open the sleeve's exterior wall."""
    import hockeymom_cam_case_blender as original
    band = tree(parts["middle_band"])
    outline = [Vector((x, y, 0)) for x, y in m.body_plan()]
    for xy in m.CASE_SCREWS:
        center = Vector((*xy, 0))
        candidates = []
        for start, end in zip(outline, outline[1:] + outline[:1]):
            edge = end - start
            fraction = max(0, min(1, (center - start).dot(edge) / edge.length_squared))
            point = start + fraction * edge
            inward = Vector((-edge.y, edge.x, 0)).normalized()
            candidates.append(((point - center).length, point, inward))
        _, edge, inward = min(candidates, key=lambda row: row[0])
        low = m.LOWER_SEAM + m.lower_seam_rise(edge)
        for z in [low + 0.05, *range(math.ceil(low + 0.1), 44), m.BAND_TOP - 0.05]:
            point = edge + inward * 3.65
            point.z = z
            assert original.point_inside_closed_bvh(band, point), (
                f"Post at {xy} opens the sleeve wall at Z={z}"
            )
            outer = surface(band, point, -inward)
            inner = surface(band, point, inward)
            assert (inner - outer).dot(inward) >= 0.95, (
                f"Post at {xy} leaves an unprintable exterior skin at Z={z}"
            )


def check_case_screws(shell):
    assert len(m.POST_ENDS) == 6
    assert all(math.isclose(end, 34.95, abs_tol=0.01) for end in m.POST_ENDS)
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
        wanted = m.M3_INSERT_LENGTH
        assert math.isclose(post, post_end, abs_tol=0.02), "Post moved"
        sleeve_top = surface(shell["middle_band"], (x + 2.5, y, post_end + 2), (0, 0, -1)).z
        assert abs(sleeve_top - post_end) < 0.02, "Lid does not bear on sleeve foot"
        assert tip - post >= wanted, "Case screw engagement too short"
        assert end - tip >= 0.6, "Case screw bottoms in its pilot"
        assert end - post >= m.M3_INSERT_LENGTH + 0.6, "Pilot misses an 8 mm insert"
        head = m.cylinder("M3 socket head", (x, y), 2.75, seat - 3, seat - 0.01)
        shank = m.cylinder("M3 screw shank", (x, y), 1.5, seat, tip)
        clear(head, shell, "recessed head fit")
        clear(shank, shell, "bottom-to-top screw path")
        for gauge in (head, shank):
            bpy.data.objects.remove(gauge, do_unlink=True)


def check_band_overhangs(band):
    """Only the raised front notch and existing lens lands may need support."""
    lands = [m.camera_transform(index).inverted() for index in (0, 1)]
    shallow = math.cos(math.radians(40))
    area = 0.0
    notch_area = 0.0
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
        if (center.y < -90 and abs(center.x - m.WORM_X) < m.SHAFT_SEAM_HALF_WIDTH + 1
                and center.z < m.SHAFT_SEAM_TOP + m.SEAT_DEPTH + 2.1):
            notch_area += polygon.area
            continue
        area += polygon.area
    print(f'Raised sleeve notch: {notch_area:.1f} mm² of supported underside')
    if area > 0.05:
        raise ValueError(f"Middle band needs supports under {area:.1f} mm² of overhang")


def check_camera_mount_access(index, parts, references):
    label = "adjustable" if index else "fixed"
    pose = m.camera_transform(index)
    carrier = parts[label + "_camera_carrier"]
    frame = {label + " carrier": tree(carrier)}
    housing = parts[label + "_lens_housing"]
    stack = {**frame, "lens housing": tree(housing)}

    def gauge(obj, obstacles, context):
        obj.matrix_world = pose
        clear(obj, obstacles, context)
        bpy.data.objects.remove(obj, do_unlink=True)

    # Install the populated B0251 straight from the front before the housing.
    # Rear seats support only the four board holes. Check source geometry,
    # including its real asymmetric outline and lens-holder mounting ears.
    for distance in [0.025, *range(1, 36)]:
        shift = pose.to_3x3() @ Vector((0, -distance, 0))
        for role in ("pcb", "mount", "sensor", "electronics", "connector", "barrel", "glass"):
            obj = references[(index, role)]
            assert not tree(obj, shift).overlap(frame[label + " carrier"]), (
                f"B0251 {role} blocked during front installation by {distance} mm")
    for x, dz in m.PCB_HOLES:
        z = m.CAMERA_Z + dz
        for name, radius, y0, y1 in (
            ("B0251 M2 x 8 shank", 1.0, m.CAMERA_MOUNT_BACK - 8, m.CAMERA_MOUNT_BACK),
            ("B0251 front nut driver", 3.0, -55, m.CAMERA_BOARD_Y - 0.025),
            ("B0251 rear screwdriver", 2.0, m.CAMERA_MOUNT_BACK + 0.025, 35),
        ):
            obj = m.cylinder(name, (x, z), radius, -y1, -y0)
            obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            obstacles = frame if "front nut driver" in name else stack
            obstacles = {**obstacles, "M12 holder": tree(references[(index, "mount")])}
            gauge(obj, obstacles, "B0251 screw access")
        # Lens-side washer/nut stack clears the housing and M12 holder.
        obj = m.cylinder("B0251 washer and nut", (x, z), 2.5,
                         -m.CAMERA_BOARD_Y + 0.025, -m.CAMERA_BOARD_Y + 1.9)
        obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        gauge(obj, {**stack, "M12 holder": tree(references[(index, "mount")])},
              "B0251 installed nut")
    for x in (-17, 17):
        for z in (11, 45):
            for name, radius, y0, y1 in (
                ("Housing M2 shank", 1.0, -12.45, -0.45),
                ("Housing front screwdriver", 2.0, -55, -12.48),
                ("Housing rear nut driver", 3.0, -5.575, 35),
            ):
                obj = m.cylinder(name, (x, z), radius, -y1, -y0)
                obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
                gauge(obj, stack, "weather housing fastener access")
    # Tighten the carrier bolts before plugging in the flexible camera end.
    installed = {**stack, **{role: tree(obj) for (i, role), obj in references.items()
                             if i == index and role != "ribbon"}}
    mounts = m.CARTRIDGE_BOLTS if index else ((0, 0), (0, m.CLAMP_RADIUS))
    for xy in mounts:
        gauge(m.cylinder("M3 shank", xy, 1.5, m.FOOT_BOTTOM - 0.1, 15),
              installed, "case mounting bolt")
        gauge(m.cylinder("M3 washer and driver", xy, 3.5, m.FOOT_BOTTOM + 4.825, 55),
              installed, "case mounting tool access")


def camera_field_rays(pose):
    # Sampling describes a 110 x 60-degree design crop, not a lens calibration.
    for h in [i * m.PANORAMA_HFOV / 22 for i in range(-11, 12)]:
        for v in [i * m.PANORAMA_VFOV / 6 for i in range(-3, 4)]:
            local = Vector((math.tan(math.radians(h)), -1, math.tan(math.radians(v))))
            yield h, v, pose.to_3x3() @ local.normalized()


def check_camera_references(parts):
    from camera_modules import reference_data
    references = m.scene_camera_modules()
    roles = {"pcb", "mount", "sensor", "electronics", "connector", "barrel", "glass", "ribbon"}
    assert set(references) == {(i, role) for i in (0, 1) for role in roles}
    assert reference_data()["source_sha256"] == "5c44c99c7fb7c8072af3aa38842ec6e5bd488ea85291d8d42575f7667fd2ff0f"
    for (index, role), obj in references.items():
        label = "adjustable" if index else "fixed"
        assert obj.parent == parts[label + "_camera_carrier"]
        assert obj.visible_get() and not obj.hide_render and obj["reference_only"]
        assert obj not in parts.values(), "Purchased camera leaked into print parts"
    # Independently check source PCB dimensions, roll and real hole centers.
    for index in (0, 1):
        pcb = references[index, "pcb"]
        points = [v.co for v in pcb.data.vertices]
        extents = tuple(max(p[i] for p in points) - min(p[i] for p in points) for i in range(3))
        assert all(abs(a - b) < 0.001 for a, b in zip(extents, (25, 2.38231934, 23.862)))
        assert abs(max(p.z for p in points) - (m.CAMERA_Z + 16.882)) < 0.001
        carrier = tree(parts[("fixed" if index == 0 else "adjustable") + "_camera_carrier"])
        for x in (-10.5, 10.5):
            for z in (m.CAMERA_Z - 4.98, m.CAMERA_Z + 7.52):
                start = m.camera_transform(index) @ Vector((x, m.CAMERA_BOARD_Y - 1, z))
                ray = m.camera_transform(index).to_3x3() @ Vector((0, 1, 0))
                assert tree(pcb).ray_cast(start, ray, 5)[0] is None, "Board hole misaligned"
                assert carrier.ray_cast(start, ray, 12)[0] is None, "Seat hole misaligned"
                # The annular seat reaches the back of the actual PCB.
                start = m.camera_transform(index) @ Vector((x + 1.5, m.CAMERA_BOARD_Y - 1, z))
                hit = surface(carrier, start, ray)
                local = m.camera_transform(index).inverted() @ hit
                assert abs(local.y - m.CAMERA_BOARD_BACK) < 0.01
    return references


def check_cameras(parts, shell):
    references = check_camera_references(parts)
    stage, retainer = parts["yaw_turntable"], parts["yaw_retainer"]
    lower = {name: shell[name] for name in ("base", "middle_band")}
    for index, label in enumerate(("fixed", "adjustable")):
        carrier, housing = parts[label + "_camera_carrier"], parts[label + "_lens_housing"]
        check_camera_mount_access(index, parts, references)
        modules = {role: obj for (i, role), obj in references.items() if i == index}
        for step in range(-24, 25) if index else (0,):
            angle = step / 2
            pose = m.camera_transform(index, angle)
            carrier.matrix_world = housing.matrix_world = pose
            if index:
                stage.matrix_world = pose
            bpy.context.view_layer.update()
            clear(carrier, shell, f"carrier yaw {angle}", 0.025)
            # The PCB touches its four supports. Offset its mesh 0.025 mm
            # toward the lens for intersection testing of the seated assembly.
            seats = tree(carrier)
            hood = tree(housing)
            for role, obj in modules.items():
                clear(obj, shell, f"B0251 {role} yaw {angle}")
                volume = tree(obj, pose.to_3x3() @ Vector((0, -0.025, 0)) if role == "pcb" else (0, 0, 0))
                assert not volume.overlap(seats), f"B0251 {role} hits carrier"
                assert not volume.overlap(hood), f"B0251 {role} hits housing"
            if index:
                clear(stage, shell, "gear travel", 0.025)
                clear(stage, {role: tree(obj) for role, obj in modules.items()}, "stage under B0251", 0.025)
                clear(carrier, {"stage": tree(stage), "pivot retainer": tree(retainer)}, "carrier on stage", 0.025)
                clear(retainer, {**{role: tree(obj) for role, obj in modules.items()}, "stage": tree(stage)},
                      "retainer clears populated camera")
            if step in (-24, 0, 24):
                for lift in range(1, 56):
                    for obj in (carrier, *modules.values()):
                        clear(obj, lower, "populated B0251 removal", lift)
        carrier.matrix_world = housing.matrix_world = m.camera_transform(index)
        bpy.context.view_layer.update()
    for angle in (-13, 13):
        stage.matrix_world = m.camera_transform(1, angle)
        assert tree(stage, (0, 0, 0.025)).overlap(shell["base"]), "Missing mechanical travel stop"
    stage.matrix_world = m.camera_transform(1)


def check_panorama(parts):
    intervals = []
    for label in ("fixed", "adjustable"):
        pose = parts[label + "_camera_carrier"].matrix_world
        rays = [pose.to_3x3() @ Vector((math.tan(math.radians(h)), -1, 0))
                for h in (-m.PANORAMA_HFOV / 2, m.PANORAMA_HFOV / 2)]
        intervals.append(tuple(math.degrees(math.atan2(v.x, -v.y)) for v in rays))
    left, right = sorted(intervals)
    overlap = left[1] - right[0]
    coverage = right[1] - left[0]
    assert coverage >= 180 - 1e-6, "Nominal crop does not span 180 degrees"
    assert overlap / m.PANORAMA_HFOV >= 0.25, "Insufficient overlap for panorama"
    assert m.PANORAMA_HFOV <= 140, "Crop exceeds rated LN056 field"
    required = 180 / 1.75
    separation = required * 0.75
    adjustment = separation - (m.CAMERA_YAWS[1] - m.CAMERA_YAWS[0])
    assert abs(adjustment) < m.YAW_TRAVEL
    assert m.GLASS_BACK < m.LENS_FACE_Y - m.LENS_FOCUS_ALLOWANCE - 0.29
    print(f"Panorama DESIGN: {coverage:.2f} degrees, {overlap:.2f} degrees overlap "
          f"({100 * overlap / m.PANORAMA_HFOV:.2f}% of each {m.PANORAMA_HFOV:.1f}-degree crop). "
          f"Exact 25% alternative: {required:.3f}-degree crops, {separation:.3f}-degree axes. "
          "Actual lens coverage, pupil, focus and capture crop require calibration.")


def check_lens_seals(parts, shell):
    # Conservative cylindrical allowance for the manual-focus LN056. The
    # real mount and connector are checked from vendor CAD in check_cameras.
    travel = m.lens_cylinder("LN056 focus allowance", m.LENS_KEEP_OUT_RADIUS,
                            m.LENS_FACE_Y - m.LENS_FOCUS_ALLOWANCE, -20.5)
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
            for obj in (housing, dry, travel):
                obj.matrix_world = pose
            clear(housing, shell, "rigid lens housing sweep")
            clear(travel, {"housing": tree(housing)}, "LN056 manual focus clearance")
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
            clear(boot, {"housing": tree(dry)}, f"dry side of lens housing at yaw {yaw}")
            boot_surface = tree(boot)
            triangles = [set(face.vertices) for face in boot.data.loop_triangles]
            if any(
                a < b and triangles[a].isdisjoint(triangles[b])
                for a, b in boot_surface.overlap(boot_surface)
            ):
                raise ValueError(f"Bellows folds intersect at yaw {yaw}")
            optical = [boot_surface, tree(housing), *shell.values()]
            pupil_samples = [(0, 0)] + [
                (m.PUPIL_RADIUS * math.cos(a), m.PUPIL_RADIUS * math.sin(a))
                for a in [i * math.tau / 16 for i in range(16)]]
            for px, pz in pupil_samples:
                origin = pose @ Vector((px, m.LENS_FACE_Y + m.PUPIL_RECESS_MAX
                                        + m.LENS_FOCUS_ALLOWANCE, m.CAMERA_Z + pz))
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
    bpy.data.objects.remove(travel, do_unlink=True)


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
            point = (slot_x + 0.98 * (x - slot_x), fy + 0.98 * (y - fy), -7.6)
            if (
                shell["base"].ray_cast(point, (0, 0, 1), m.COOLER_BOTTOM + 7.6)[0]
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
                for side in (-1, 1):
                    hit = wall.ray_cast((104 * side, y + dy, level + dz), (-side, 0, 0), 10)[0]
                    if (hit is None) != open_path:
                        raise ValueError(f"Incorrect teardrop vent at side={side}, Y={y}, Z={level}")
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


def check_drive_exports(hardware):
    """Printed shaft and fit references must match the checked installed meshes."""
    for name, key, angle in (*m.DRIVE_REFERENCES, ("pinion_shaft", "idler_spindle", math.pi / 2)):
        orientation = Matrix.Rotation(angle, 4, "Y" if name == "pinion_shaft" else "X")
        expected = [orientation @ v.co for v in hardware[key].data.vertices]
        shift = Vector((
            (min(p.x for p in expected) + max(p.x for p in expected)) / 2,
            (min(p.y for p in expected) + max(p.y for p in expected)) / 2,
            min(p.z for p in expected),
        ))
        expected = [p - shift for p in expected]
        exported, faces = stl_payload(m.GENERATED / f"{name}.stl")
        if name == "pinion_shaft":
            dimensions = [max(p[i] for p in exported) - min(p[i] for p in exported)
                          for i in range(3)]
            assert all(abs(actual - expected) < 0.001
                       for actual, expected in zip(dimensions, (29, 3.70, 3.20))), (
                "Pinion shaft must lie horizontally on its full-length D-flat"
            )
            bed_area = 0
            for face in faces:
                a, b, c = (Vector(exported[i]) for i in face)
                if max(abs(p.z) for p in (a, b, c)) < 0.001:
                    bed_area += (b - a).cross(c - a).length / 2
            assert 72 < bed_area < 74, "Pinion flat does not fully contact the bed"
        # Compare both ways so a missing thread or a stale tooth cannot pass
        # merely because the other mesh contains the surviving vertices.
        for source, target in ((expected, exported), (exported, expected)):
            index = KDTree(len(target))
            for i, point in enumerate(target):
                index.insert(point, i)
            index.balance()
            assert all(index.find(point)[2] < 0.0005 for point in source), (
                f"{name} export differs from the checked drive geometry"
            )


def check_pinion_fit(parts, hardware):
    """Check the replacement against the owner's fit gauge and existing journals."""
    shaft = hardware["idler_spindle"]
    center = Vector((*m.IDLER_XY, 0))
    vertices = [shaft.matrix_world @ v.co - center for v in shaft.data.vertices]
    # A 3.75 mm cylindrical gauge must contain the whole shaft, including
    # the D-flat corners. Pin this to the reported rod, not a model constant.
    radii = [math.hypot(p.x, p.y) for p in vertices]
    assert 1.849 < max(radii) < 1.851, "Pinion exceeds the 3.70 mm fit envelope"
    assert min(1.875 - radius for radius in radii) > 0.024, "No wheel fit clearance"
    for end in (1.15, 30.15):
        rim = [math.hypot(p.x, p.y) for p in vertices if abs(p.z - end) < 0.001]
        assert rim and 1.599 < max(rim) < 1.601, "Missing pinion insertion lead-in"
    obstacles = {name: tree(parts[name]) for name in ("base", "idler_cap")}
    obstacles["wheel"] = tree(hardware["wheel"])
    home = shaft.matrix_world.copy()
    axis = Matrix.Translation(center)
    try:
        for angle in range(0, 360, 15):
            shaft.matrix_world = axis @ Matrix.Rotation(math.radians(angle), 4, "Z") @ axis.inverted() @ home
            clear(shaft, obstacles, f"3.70 mm pinion rotation at {angle} degrees")
    finally:
        shaft.matrix_world = home
    # Measure the actual saved wheel bore and both journals, so shrinking a
    # socket or leaving a stale nominal-4 mm wheel cannot silently pass.
    for name, z, diameter in (("wheel", m.WHEEL_Z + 2, 3.75),
                              ("base", 5, 4.24), ("idler_cap", m.CAP_BOTTOM + 1, 4.28)):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            point = Vector((*m.IDLER_XY, z))
            hit = surface(obstacles[name], point, (dx, dy, 0))
            assert abs((hit - point).length * 2 - diameter) < 0.002, f"Changed {name} bore"
    print("Verified 3.70 x 29 mm pinion, 0.25 mm lead-ins, 3.75 mm wheel and unchanged journals")


def check_project_overwrite(parts):
    """Rebuilding over slicer saves replaces both projects without backup clutter."""
    with TemporaryDirectory() as temporary:
        directory = Path(temporary)
        for name in ("hockeymon_sports_camera.3mf", "purchased_drive_fit_references.3mf"):
            with zipfile.ZipFile(directory / name, "w") as archive:
                archive.writestr("Metadata/project_settings.config", '{"slicer_save": true}')
        m.export_project(parts, directory)
        expected = {f"{name}.stl" for name in m.PARTS}
        expected.update(f"{name}.stl" for name, _, _ in m.DRIVE_REFERENCES)
        expected.update(("hockeymon_sports_camera.3mf", "purchased_drive_fit_references.3mf"))
        assert {p.name for p in directory.iterdir()} == expected, "Unexpected export backups"
        for project in directory.glob("*.3mf"):
            with zipfile.ZipFile(project) as archive:
                assert "Metadata/print_manifest.json" in archive.namelist()


def check_scene_drive_hardware(parts):
    hardware = m.scene_drive_hardware()
    assert set(hardware) == {
        "worm", "wheel", "wheel_screw", "input_shaft", "idler_spindle",
        "front_thrust", "rear_thrust", "shaft_seal",
    }, "Incomplete purchased drive in the saved Blender assembly"
    assert hardware["input_shaft"] == parts["worm_shaft_reference"], "Duplicate input shaft"
    assert hardware["idler_spindle"] == parts["pinion_shaft"], "Duplicate pinion shaft"
    tagged = [obj for obj in bpy.context.scene.objects if "sports_drive_key" in obj]
    assert len(tagged) == len(hardware), "Duplicate drive references in the scene"
    for key, obj in hardware.items():
        assert obj.visible_get() and not obj.hide_render, f"Hidden drive reference: {key}"
    return hardware


def check_sector_engagement(parts, hardware):
    """Measure the longer printed teeth and load both flanks with opened centers."""
    stage, wheel = parts["yaw_turntable"], hardware["wheel"]
    # Read the saved meshes, independently of the contour parameters. The
    # former 27.60 mm tips could not reach deeply enough into the 8 mm wheel.
    tooth_vertices = [v.co for v in stage.data.vertices if 14.49 < v.co.z < 20.31]
    tip = max(math.hypot(v.x, v.y) for v in tooth_vertices)
    wheel_tip = max(math.hypot(v.co.x, v.co.y) for v in wheel.data.vertices)
    centers = (stage.matrix_world.translation - wheel.matrix_world.translation).xy.length
    overlap = tip + wheel_tip - centers
    assert 0.85 < overlap < 1.0, f"Insufficient radial tooth engagement: {overlap:.3f} mm"
    assert centers - tip - 6.875 > 0.20, "Sector tips bottom in the nominal wheel roots"
    # Every sampled height must retain at least one extrusion width at the
    # actual tip edges; extra reach made from a sub-bead spike is not useful.
    tips = {}
    for v in tooth_vertices:
        if abs(math.hypot(v.x, v.y) - tip) < 0.002:
            tips.setdefault(round(v.z, 3), set()).add(tuple(round(c, 5) for c in v))
    assert len(tips) >= 12, "Missing swept tooth faces"
    for z, points in tips.items():
        assert len(points) >= 28, f"Missing tooth tips at Z={z}"
        width = min((Vector(a) - Vector(b)).length for a in points for b in points if a != b)
        assert width > 0.42, f"Unprintable tooth tip at Z={z}: {width:.3f} mm"
    stage_home, wheel_home = stage.matrix_world.copy(), wheel.matrix_world.copy()
    try:
        for yaw_step in range(-48, 49):
            yaw = yaw_step / 4
            stage.matrix_world = m.camera_transform(1, yaw)
            stage_surface = tree(stage, (0, 0, 0.025))
            for opening in (-0.10, 0.65):
                # This isolates the sector mesh margin, not the complete
                # drivetrain's bearing/deflection tolerance stack. A 0.65 mm
                # opening exceeds the old pair's 0.58 mm free-running limit.
                for nudge in (0, -3, 3):
                    wheel.matrix_world = (
                        Matrix.Translation((-opening, 0, 0)) @ wheel_home
                        @ Matrix.Rotation(math.radians(-yaw * 110 / 30 + nudge), 4, "Z")
                    )
                    contact = bool(stage_surface.overlap(tree(wheel)))
                    assert contact == bool(nudge), (
                        f"Sector mesh at yaw {yaw}, center opening {opening}, wheel nudge {nudge}"
                    )
    finally:
        stage.matrix_world, wheel.matrix_world = stage_home, wheel_home
    print(f"Verified {overlap:.2f} mm sector engagement and printable swept tips; "
          "97 yaw positions retain both flanks with centers opened 0.65 mm")


def check_worm_drive(parts, shell):
    hardware = check_scene_drive_hardware(parts)
    check_drive_exports(hardware)
    check_pinion_fit(parts, hardware)
    check_sector_engagement(parts, hardware)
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
    # The measured mesh and offset sweep above enforce the engagement
    # margin; this nominal sweep additionally checks the complete mechanism.
    assert tip - reach > 0.85, "Reduced nominal sector engagement"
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
    # If the tightened hub screw tries to rotate independently of the printed
    # spindle, its drive face must hit the modeled flat.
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


# The relocated posts stand clear of the wall above their sleeve seats.
# Their exterior skin is checked independently along the full height.
SOCKETS_WITHOUT_BAND_SKIN = {(3.5, -91), (91.5, -26), (93, 76), (62, 78), (-93, 76), (-91.5, -26)}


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
    for named in SOCKETS_WITHOUT_BAND_SKIN:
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
        assert thin >= 1.1, f"Socket at {xy} leaves {thin:.2f} mm of band skin"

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
    # All six upper-shell screws engage the full-length insert.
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
    margin. The pivot and fixed carrier include their specified washers.
    Extend every shank by 0.30 mm to check bottom clearance as well.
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
            "fixed carrier mount",
            (m.CAMERA_PIVOTS[0], tuple(clamp)),
            m.FOOT_BOTTOM + 4.8 + m.WASHER_THICKNESS,
            -1,
            None,
            m.FIXED_CARRIER_SCREW_LENGTH,
        ),
        ("hatch screw", m.HATCH_SCREWS, m.TOP + m.HATCH_THICKNESS, -1, None, full),
        ("cartridge bolt", m.CARTRIDGE_BOLTS, m.FOOT_BOTTOM + 4.8, -1, turntable, full),
        (
            "stage pivot",
            (m.CAMERA_PIVOTS[1],),
            m.PIVOT_RETAINER_TOP + m.PIVOT_WASHER_THICKNESS,
            -1,
            None,
            m.M3_PIVOT_SCREW_LENGTH,
        ),
    )
    volumes = {name: tree(obj) for name, obj in parts.items()}
    for label, points, head, direction, pose, length in sites:
        assert length in (8, 10, 12, 16, 20, 40), (
            f"{label} requires an unavailable/short M3 screw: {length:g} mm"
        )
        for xy in points:
            gauge = m.cylinder(
                f"M3 x {length:g} shank",
                xy,
                1.6,
                *sorted((head, head + direction * (length + 0.30))),
            )
            if pose is not None:
                gauge.matrix_world = pose
            clear(gauge, volumes, f"{label} M3 x {length:g} seating")
            bpy.data.objects.remove(gauge, do_unlink=True)
    # Both common M3 socket heads and button heads fit above the stepped cap.
    for name, radius, low, high in (
        (
            "Pivot washer",
            m.PIVOT_WASHER_RADIUS,
            m.PIVOT_RETAINER_TOP + 0.05,
            m.PIVOT_RETAINER_TOP + m.PIVOT_WASHER_THICKNESS + 0.1,
        ),
        (
            "Pivot screw head",
            2.9,
            m.PIVOT_RETAINER_TOP + m.PIVOT_WASHER_THICKNESS + 0.1,
            m.PIVOT_RETAINER_TOP + m.PIVOT_WASHER_THICKNESS + 3.2,
        ),
    ):
        gauge = m.cylinder(name, m.CAMERA_PIVOTS[1], radius, low, high)
        clear(gauge, volumes, "stage pivot retention")
        bpy.data.objects.remove(gauge, do_unlink=True)


def check_yaw_retention(parts):
    """Prove the cap clamps the post, captures the stage, and clears the PCB."""
    base = tree(parts["base"])
    cap = tree(parts["yaw_retainer"])
    stage = tree(parts["yaw_turntable"])
    x, y = m.CAMERA_PIVOTS[1]
    assert m.M3_PIVOT_SCREW_LENGTH == 8.0
    assert m.PIVOT_WASHER_BORE == 3.2 and m.PIVOT_WASHER_RADIUS == 3.5
    assert m.PIVOT_WASHER_THICKNESS == 0.5
    # Measure the actual bearing faces, rather than comparing constants
    # derived from the same height. The screw clamps this stationary pair.
    for angle in range(0, 360, 30):
        a = math.radians(angle)
        for radius in (2.7, 3.4):
            px, py = x + radius * math.cos(a), y + radius * math.sin(a)
            post_top = surface(base, (px, py, 15), (0, 0, -1)).z
            cap_bottom = surface(cap, (px, py, 6.5), (0, 0, 1)).z
            assert abs(post_top - cap_bottom) < 0.02, "Retainer does not seat on fixed post"
        px, py = x + 5.0 * math.cos(a), y + 5.0 * math.sin(a)
        stage_top = surface(stage, (px, py, 15), (0, 0, -1)).z
        cap_bottom = surface(cap, (px, py, 6.5), (0, 0, 1)).z
        cap_top = surface(cap, (px, py, 15), (0, 0, -1)).z
        assert 0.08 <= cap_bottom - stage_top <= 0.20, "Yaw stage is pinched or loose"
        assert cap_top - cap_bottom >= 1.35, "Retaining lip is too thin"
    assert tree(parts["yaw_turntable"], (0, 0, 0.3)).overlap(cap), (
        "Turntable can lift past its retainer"
    )
    # Normal 8 mm screw: 5 mm into the post, with 0.65 mm spare to its floor.
    floor = surface(base, (x, y, 7), (0, 0, -1)).z
    tip = m.PIVOT_RETAINER_TOP + m.PIVOT_WASHER_THICKNESS - 8.0
    assert tip - floor >= 0.60, "Pivot screw bottoms before the cap clamps"
    assert m.PIVOT_POST_TOP - tip >= 4.9, "Insufficient pivot thread engagement"
    # Driver access is needed before the populated carrier is installed.
    driver = m.cylinder("Pivot hex driver", (x, y), 1.5, 13.2, 60)
    clear(driver, {k: tree(parts[k]) for k in
                  ("base", "middle_band", "yaw_turntable", "yaw_retainer", "idler_cap")},
          "pivot tool access before fitting carrier")
    bpy.data.objects.remove(driver, do_unlink=True)


def check_board_fasteners(parts):
    """The four M2.5 standoffs accept 5 mm inserts and standard 8 mm screws."""
    import hockeymom_cam_case_blender as original

    base = tree(parts["base"])
    assert m.BOARD_INSERT_LENGTH == 5.0 and m.BOARD_SCREW_LENGTH == 8.0
    head = m.BOARD_Z + m.WASHER_THICKNESS
    tip = head - m.BOARD_SCREW_LENGTH
    for xy in m.BOARD_HOLES:
        end = surface(base, (*xy, m.STAND_TOP + 1), (0, 0, -1)).z
        assert tip - end >= 1.0, "Board screw bottoms in standoff"
        assert m.STAND_TOP - tip >= 5.5, "Board screw does not reach through 5 mm insert"
        for label, radius, low, high in (
            ("M2.5 insert", 1.70, m.STAND_TOP - 4.95, m.STAND_TOP - 0.05),
            ("M2.5 x 8 screw", 1.35, tip - 0.3, head),
        ):
            gauge = m.cylinder(label, xy, radius, low, high)
            clear(gauge, {"base": base}, label)
            assert not original.point_inside_closed_bvh(base, Vector((*xy, low))), (
                f"{label} has no open pocket"
            )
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

    for x, y in m.CABLE_TIES:
        cable = m.box("Cable tie access", x - 2, x + 2, y - 4, y + 4, 5.1, 8.4)
        clear(cable, {"base": tree(base)}, "cable tie threading")
        bpy.data.objects.remove(cable, do_unlink=True)
    assert m.TRIPOD_X == 0.0, "Mount must stay on the left/right centerline"
    assert abs(sum(m.BOARD_XY[:2])) < 1e-8, "Controller is not centered"
    # Keep the support's projected footprint clear of the entire intake baffle.
    reach = original.bottom_mount_feature_radius() + m.FAN_BAFFLE_RADIUS + 1.0
    assert math.dist((m.TRIPOD_X, m.TRIPOD_Y), m.FAN_XY) >= reach, (
        "Mount support must retain at least 1 mm air-guide clearance"
    )
    assert math.dist((m.TRIPOD_X, m.TRIPOD_Y + 1), m.FAN_XY) < reach, (
        "Mount could move closer to the center while retaining 1 mm air-guide clearance"
    )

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


def check_raised_shaft_port(parts, shell):
    """The base owns the complete port; the notched sleeve lifts off its rim."""
    import hockeymom_cam_case_blender as original
    base, band = shell['base'], shell['middle_band']
    # Independent probes around the existing 10 mm seal seat, including the
    # teardrop roof, must all belong to the base rather than the sleeve.
    for dx, dz in ((-5.8, 0), (5.8, 0), (0, -5.8), (0, 8), (-4.5, 4.5), (4.5, 4.5)):
        point = Vector((m.WORM_X + dx, m.PORT_FACE + 0.5, m.WORM_Z + dz))
        assert original.point_inside_closed_bvh(base, point), 'Port wall is missing from base'
        assert not original.point_inside_closed_bvh(band, point), 'Port wall still belongs to sleeve'
    seat = surface(base, (m.WORM_X + 4.5, m.PORT_FACE + 0.1, m.WORM_Z), (0, 1, 0))
    assert abs(seat.y - (m.PORT_FACE + 4.05)) < 0.01, 'Seal pocket depth changed'
    back = surface(base, seat + Vector((0, 0.02, 0)), (0, 1, 0))
    assert back.y - seat.y >= 3.8, 'Insufficient material behind seal seat'
    seal = m.worm_axis_cylinder('Seal fit gauge', 4.95, m.PORT_FACE + 0.05, m.PORT_FACE + 3.95)
    clear(seal, shell, 'seal insertion into base')
    assert not original.point_inside_closed_bvh(base, Vector((m.WORM_X, m.PORT_FACE + 3.9, m.WORM_Z)))
    bpy.data.objects.remove(seal, do_unlink=True)
    # Check the complete curved groove, including the crown directly above
    # the port, with gauges cut short of the clearance boundaries.
    outline = [Vector((*point, 0)) for point in m.body_plan()]
    crown = shoulders = 0
    for a, b in zip(outline, outline[1:] + outline[:1]):
        edge = (a + b) / 2
        if edge.y > -90 or abs(edge.x - m.WORM_X) > 24:
            continue
        tangent = (b - a).normalized()
        inward = Vector((-tangent.y, tangent.x, 0))
        rise = (m.lower_seam_rise(a) + m.lower_seam_rise(b)) / 2
        probe = edge + 3.65 * inward
        probe.z = m.LOWER_SEAM + rise + 0.7
        assert original.point_inside_closed_bvh(band, probe), 'Missing tongue on raised joint'
        for ray in (-inward, inward):
            gap = (surface(base, probe, ray) - surface(band, probe, ray)).dot(ray)
            assert 0.25 < gap < 0.35, f'Raised groove clearance {gap:.3f} mm at {tuple(probe)}'
        tip = surface(band, probe, (0, 0, -1))
        floor = surface(base, probe, (0, 0, -1))
        assert 0.15 < tip.z - floor.z < 0.25, 'Raised tongue bottoms in its groove'
        if abs(edge.x - m.WORM_X) < 8:
            assert abs(tip.z - 30.0) < 0.01, 'Seam does not pass above the whole seal boss'
            crown += 1
        else:
            shoulders += 1
    assert crown >= 12 and shoulders >= 25, 'Incomplete raised perimeter coverage'
    hardware = m.scene_drive_hardware()
    obstacles = {'base': base, 'knob': tree(parts['front_knob']),
                 **{key: tree(hardware[key]) for key in ('input_shaft', 'shaft_seal')}}
    for lift in (0.025, 0.25, 1, 3, 8, 15, 25, 40):
        clear(parts['middle_band'], obstacles, f'sleeve lift with shaft installed ({lift:g} mm)', lift)
    print(f'Verified base-owned seal port and curved groove: {crown} crown / {shoulders} shoulder stations; sleeve lifts clear of installed shaft')


def check_lid_branding(parts):
    """Every yellow island is flush, backed by the roof, and clear of the hatch."""
    logo = parts['lid_logo_inlay']
    points = [logo.matrix_world @ v.co for v in logo.data.vertices]
    assert abs(min(p.z for p in points) - 53.2) < 0.001
    assert abs(max(p.z for p in points) - 54.0) < 0.001
    assert min(p.y for p in points) > -40, 'Artwork crowds the service hatch'
    assert max(abs(p.x) for p in points) < 65
    assert max(p.y for p in points) < 55
    roof = tree(parts['lid'])
    logo.data.calc_loop_triangles()
    samples = 0
    for triangle in logo.data.loop_triangles:
        vertices = [points[i] for i in triangle.vertices]
        if not all(abs(v.z - 53.2) < 0.001 for v in vertices):
            continue
        center = sum(vertices, Vector()) / 3
        outer = surface(roof, (center.x, center.y, 55), (0, 0, -1))
        inner = surface(roof, (center.x, center.y, 49), (0, 0, 1))
        assert abs(outer.z - center.z) < 0.001, 'Inlay floats or intersects lid'
        assert outer.z - inner.z > 3.69, 'Inlay leaves insufficient roof backing'
        samples += 1
    assert samples > 100, 'No printable lettering / hockey artwork'
    # Both STLs must use the same print frame; independent centering silently
    # moves the asymmetric artwork out of its matching pocket.
    rotation = Matrix.Rotation(math.pi, 4, 'X')
    lid_points = [rotation @ v.co for v in parts['lid'].data.vertices]
    origin = Vector((*(sum((min(v[a] for v in lid_points), max(v[a] for v in lid_points))) / 2
                       for a in (0, 1)), min(v.z for v in lid_points)))
    vertices, _ = stl_payload(m.GENERATED / 'lid_logo_inlay.stl')
    index = KDTree(len(vertices))
    for i, point in enumerate(vertices):
        index.insert(point, i)
    index.balance()
    assert all(index.find(rotation @ point - origin)[2] < 0.0005 for point in points), (
        'Lid and artwork exports do not share their installed alignment'
    )
    clear(logo, {'hatch': tree(parts['access_hatch'])}, 'lid branding')
    print(f'Verified flush yellow artwork: {samples} bonded faces, 3.7 mm roof backing, shared STL frame')


def main():
    validate_print_project(
        m.GENERATED / "hockeymon_sports_camera.3mf",
        [m.GENERATED / f"{name}.stl" for name in m.PRINT_PARTS],
        inlays=m.lid_inlays(m.GENERATED),
        plates=m.PRINT_PLATES,
    )
    validate_print_project(
        m.GENERATED / "purchased_drive_fit_references.3mf",
        [m.GENERATED / f"{name}.stl" for name, _, _ in m.DRIVE_REFERENCES],
        plates=m.DRIVE_REFERENCE_PLATES,
    )
    for name in ("base", "middle_band", "lid"):
        plate = next(p for p in m.PRINT_PLATES if any(name in row for row in p.rows))
        assert plate.rows == ((name,),), f"{name} must have its own plate"
    # Inspect the artifact left by Run Script, including post-export visibility
    # and installed transforms, rather than reconstructing missing hardware here.
    bpy.ops.wm.open_mainfile(filepath=str(m.GENERATED / "hockeymon_sports_camera.blend"))
    parts = {name: bpy.data.objects[name.replace("_", " ").title()] for name in m.PARTS}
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
    check_raised_shaft_port(parts, shell)
    check_lid_branding(parts)
    check_band_seats(shell)
    check_case_screws(shell)
    check_post_outer_skin(parts)
    check_band_overhangs(parts["middle_band"])
    check_mount_and_m3(parts)
    check_m3_screw_length(parts)
    check_yaw_retention(parts)
    check_board_fasteners(parts)
    check_insert_pockets(parts)
    check_shell_walls(parts)
    check_cameras(parts, shell)
    check_lens_seals(parts, shell)
    check_panorama(parts)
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
        assert project["filament_settings_id"] == ["Bambu PETG HF @BBL P1S 0.4 nozzle"] * 3 + ["Generic TPU"]
        assert project["print_settings_id"] == "0.20mm Standard @BBL X1C"
        assert project["layer_height"] == "0.2" and project["wall_loops"] == "2"
        assert project["sparse_infill_density"] == "15%"
        assert project["filament_max_volumetric_speed"][0] == "21"
        assert project["slow_down_layer_time"][0] == "10"
        assert project["filament_density"] == ["1.28"] * 3 + ["1.24"]
        assert project["nozzle_temperature"][0] == "245"
        assert project["enable_support"] == "1" and project["support_type"] == "normal(auto)"
        assert project["support_filament"] == project["support_interface_filament"] == "0"
        assert "machine: P1S-0.4" in project["machine_start_gcode"]
        with zipfile.ZipFile(m.GENERATED / "purchased_drive_fit_references.3mf") as references:
            assert json.loads(references.read("Metadata/project_settings.config")) == project
        assert project["filament_diameter"] == ["1.75"] * 4
        assert project["filament_colour"] == list(m.FILAMENT_COLORS)
        assert project["filament_max_volumetric_speed"] == ["21"] * 3 + ["3.2"]
        assert project["nozzle_temperature"] == ["245"] * 3 + ["240"]
        assert len(project["flush_volumes_matrix"]) == 16
        types = project["filament_type"]
        for obj, name in zip(settings.findall("object"), m.PRINT_PARTS, strict=True):
            if name.endswith("camera_carrier") or name == "yaw_turntable":
                assert obj.find("metadata[@key='wall_loops']").get("value") == "4"
            if name in ("yaw_retainer", "pinion_shaft"):
                assert obj.find("metadata[@key='wall_loops']").get("value") == "4"
                assert obj.find("metadata[@key='sparse_infill_density']").get("value") == "100%"
            if name == "pinion_shaft":
                assert obj.find("metadata[@key='brim_type']").get("value") == "outer_only"
                assert obj.find("metadata[@key='brim_width']").get("value") == "6"
                assert obj.find("metadata[@key='enable_support']").get("value") == "0"
            assert int(obj.find("metadata[@key='extruder']").get("value")) == m.filament_slot(name)
            for node in obj.findall("part"):
                slot = int(node.find("metadata[@key='extruder']").get("value"))
                part_name = Path(node.find("metadata[@key='source_file']").get("value")).stem
                assert slot == m.filament_slot(part_name)
                assert types[slot - 1] == (
                    "TPU" if name.endswith("tpu_boot") else "PETG"
                )
    check_project_overwrite(parts)
    # Reproduce Run Script after selecting the hardware collection for inspection.
    # Its replacement must not orphan freshly built parts or invalidate context.collection.
    bpy.context.view_layer.active_layer_collection = (
        bpy.context.view_layer.layer_collection.children[m.DRIVE_COLLECTION]
    )
    parts["lid"].hide_set(True)
    rebuilt = m.build_assembly()
    hardware = check_scene_drive_hardware(rebuilt)
    check_camera_references(rebuilt)
    assert len(bpy.context.scene.objects) == len(set(rebuilt.values()) | set(hardware.values()) | set(m.scene_camera_modules().values()))
    assert all(obj.name in bpy.context.scene.objects for obj in rebuilt.values())
    print("Verified Run Script rebuild with Purchased Drive Hardware active and lid hidden")
    print(
        f"Verified saved Blender assembly with visible purchased worm, wheel and both shafts, {len(m.PARTS)} parts on five material-specific plates, dedicated base/sleeve/lid plates, two separately packaged purchased-drive reference exports, standard-length screws, stepped yaw retention and 5 mm board inserts, front worm drive and keyed spindle installation, bottom fan inlet and side exhaust, support-free vent roofs and supported raised front notch, mixed materials, TPU flange seating, LN056 focus and assumed-pupil crop clearance, B0251 board installation, camera and foot bolt access, both intact camera removal paths, direct brass-wheel sector engagement and travel stops, "
        "insert pockets, boss walls and screw depth at every M3 pilot, P3768 connectors and underboard airflow, reinforced backplate tracks, tray and lid locating channels and six 40 mm through screws"
    )


if __name__ == "__main__":
    main()
