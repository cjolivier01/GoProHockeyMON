"""Build the low-profile HockeyMON IMX477 enclosure in Blender (millimeters)."""

import math
import json
import sys
import zipfile
from xml.etree import ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import convex_hull_2d


def project_directory():
    script = Path(__file__)
    directories = [script.resolve().parent]
    # Run Script gives __file__ a virtual path inside the .blend. An
    # external Text keeps its disk path, which may be relative to the scene.
    active_text = getattr(bpy.context.space_data, "text", None)
    for block in (active_text, bpy.data.texts.get(script.name)):
        if block and block.filepath:
            directories.append(Path(bpy.path.abspath(block.filepath)).resolve().parent)
    if bpy.data.filepath:
        directories.append(Path(bpy.data.filepath).resolve().parent)
    directories.append(Path.cwd())
    for directory in directories:
        for project in (directory, directory / "hockeymon-sports-camera"):
            if (project / "p3768_rear_io.py").is_file():
                return project
    raise FileNotFoundError(
        "Could not locate hockeymon-sports-camera/p3768_rear_io.py. "
        "Open the generator from the repository in Blender's Text Editor."
    )


HERE = project_directory()
GENERATED = HERE / "generated"
sys.path[:0] = [str(HERE.parent / name) for name in ("hockeymon-camera-case", "common")]
sys.path.insert(0, str(HERE))
from hockeymom_cam_case_blender import (
    apply_boolean,
    add_bottom_mount_hole,
    bottom_mount_feature_radius,
    camera_worm_center_z,
    create_camera_worm,
    create_mesh_object,
    knurled_cylinder_prism_axis,
    polygon_prism_z,
)
from p3768_rear_io import PORT_PROFILES
from panorama import write_diagram
from print_3mf import PrintPlate, export_print_project, stl_payload, validate_print_project
from lid_branding import build_lid_inlay, INLAY_DEPTH
from camera_modules import (add_camera_modules, scene_camera_modules, PCB_THICKNESS,
                            PCB_BOUNDS, PCB_HOLES, LENS_FRONT_FROM_PCB)

FLOOR = 3.4
WALL = 3.2
LOWER_SEAM = 8.0
BAND_TOP = 44.0
RIM = 49.5
TOP = 54.0
BAND_SETBACK = 1.0
# Distances are from the outside of the tray. Screw length is under the head.
# Every M3 pilot is built around an 8 mm threaded heat-set insert, and the
# case screw has to thread through all of it. The upper-shell posts
# therefore end where the case screw under its head leaves that much
# engagement. Where a boss is longer than the insert needs, its pilot runs
# on past it so a longer screw can be used later, rather than stopping in
# solid plastic.
M3_INSERT_LENGTH = 8.0
# The shortest insert on the bench. Nothing may ask for less than this.
M3_SHORT_INSERT_LENGTH = 5.0
# The fixed camera carrier has 10.4 mm of depth under its bare head, so it keeps the longer
# screw it has on master: an M3 x 8 would bite only 2.7 mm there.
FIXED_CARRIER_SCREW_LENGTH = 10.0
FIXED_CARRIER_PILOT_DEPTH = 5.6
# The idler bridge has 16 mm pilots. An M3 x 12 engages 7.1 mm of
# its 8 mm insert; an M3 x 8 would engage only 3.1 mm.
LONG_SCREW_LENGTH = 12.0
WASHER_THICKNESS = 0.5
SCREW_SEAT_Z = 3.25
CASE_SCREW_LENGTH = 40.0
POST_END = SCREW_SEAT_Z + CASE_SCREW_LENGTH - (M3_INSERT_LENGTH + 0.3)
# Set by the deep posts, whose pilots have to stay below the rolled
# shoulder: the wall beside a bore holds 1.55 mm up to BAND_TOP, thins
# through the shoulder and is under half a millimeter past 48.2 mm. That
# also caps the case screw. With the 0.70 mm the pilot keeps past the tip,
# 40 mm is the longest that fits; 42 would bottom and jack the lid.
POST_PILOT_DEPTH = 9.0
# The sleeve tongues enter recessed, concealed perimeter channels.
SEAT_CLEARANCE = 0.30
SEAT_DEPTH = 1.5
SEAT_AXIAL_CLEARANCE = 0.20
# A local rise in the lower joint puts the complete input-shaft port in the
# purple base. Its 18 mm crown clears the seal boss; rounded 16 mm shoulders
# return to the normal seam without moving the shaft or the shell envelope.
SHAFT_SEAM_TOP = 30.0
SHAFT_SEAM_CROWN_HALF = 9.0
SHAFT_SEAM_HALF_WIDTH = 25.0
TONGUE_OUTER = 2.85
TONGUE_INNER = 4.45
CASE_SCREWS = ((3.5, -91), (91.5, -26), (93, 76), (62, 78), (-93, 76), (-91.5, -26))
LID_POST_RADIUS = 3.6
LID_POST_SOCKET_RADIUS = 3.82
POST_ENDS = (POST_END,) * len(CASE_SCREWS)
DEEPEST_POST = POST_END
# Each sleeve joins the inside of the band via a short radial web.
SLEEVE_DIRECTIONS = ((0, -1), (1, 0), (1, 0), (0, 1), (-1, 0), (-1, 0))
HATCH_CENTER = (14, -60)
HATCH_OPENING_HALF = 10.0
# Both screws clear the swept camera stack, so the lid can carry a sleeve
# under each pilot and still swallow a complete M3 x 8 screw.
HATCH_SCREWS = ((-16, -60), (44, -60))
HATCH_THICKNESS = 2.3
HATCH_INSERT_FLOOR = 43.3

# Arducam B0251 + LN056. Local +Y points toward the rear of each module.
CAMERA_PIVOTS = ((-41.5, -65), (41.5, -65))
CAMERA_YAWS = (-35, 35)
YAW_TRAVEL = 12
CAMERA_Z = 28.0
LENS_FACE_Y = -32.8
CAMERA_BOARD_Y = LENS_FACE_Y + LENS_FRONT_FROM_PCB
CAMERA_BOARD_BACK = CAMERA_BOARD_Y + PCB_THICKNESS
CAMERA_MOUNT_BACK = -3.8
CAMERA_PITCH = 34.0  # Separate weather-housing fasteners; preserve the old flange.
LENS_KEEP_OUT_RADIUS = 8.9
LENS_FOCUS_ALLOWANCE = 0.5
# Design crop, not a calibrated camera FOV. LN056 is advertised at 140° H.
PANORAMA_HFOV = 110.0
PANORAMA_VFOV = 60.0
PANORAMA_OVERLAP_MIN = 0.25
# Explicit optical assumption: pupil <=4 mm behind the front, radius <=1.5 mm.
# Verify with real footage after focusing; no vendor pupil location is given.
PUPIL_RECESS_MAX = 4.0
PUPIL_RADIUS = 1.5
FOOT_BOTTOM = 7.0
CLAMP_RADIUS = 14.0
# Local Y increases toward the electronics. Each boot flange slides down a
# groove split between the middle band and lid. The glass and collar yaw.
GROOVE_FRONT = -20.6
GROOVE_BACK = -18.55
HOOD_RADIUS = 15.7
GLASS_RADIUS = 15.0
WINDOW_CLEAR_RADIUS = 14.1
GLASS_BACK = -33.6
GLASS_FRONT = GLASS_BACK - 2.0

# P3768 A04 fabrication drill coordinates, measured from the PCB's left/I/O
# edges in NVIDIA's top view. Use the four developer-kit stand holes.
IO_FACE = 86.0
# The right track fits between the PCB edge and the rear lid post.
IO_WINDOW = (-51.0, 50.85)
IO_TRACK_DEPTH = 4.4
IO_TAB_THICKNESS = 2.8
IO_SLIDE_CLEARANCE = 0.30  # Per face, including each groove root.
IO_TRACK_WALL = 2.0
BOARD_RIGHT = 50.0
BOARD_REAR = IO_FACE - 1.65
BOARD_XY = (BOARD_RIGHT - 100, BOARD_RIGHT, BOARD_REAR - 79, BOARD_REAR)
# Inverted P3768. BOARD_Z denotes its original underside (the upper PCB face).
BOARD_Z = 37.4
STAND_TOP = BOARD_Z - 1.57
BOARD_INSERT_LENGTH = 5.0
BOARD_PILOT_DEPTH = 7.2
BOARD_SCREW_LENGTH = 8.0
BOARD_HOLES = tuple(
    (BOARD_XY[0] + x, BOARD_REAR - y) for x in (4.0, 90.0) for y in (17.0, 75.0)
)
FAN_XY = (BOARD_XY[0] + 48, BOARD_REAR - 59)
FAN_BAFFLE_RADIUS = 22.6
COOLER_BOTTOM = BOARD_Z - 29.866
FEET = ((-73, -56), (73, -56), (-73, 63), (73, 63))
INLET_RADIUS = 20.8

# External power leaves both flanks clear and the controller centered.
TRIPOD_X = 0.0
# Choose the closest whole-millimeter position ahead of the intake, keeping
# 1 mm between the baffle and the mount's tilt-dependent projected footprint.
TRIPOD_Y = math.floor(
    FAN_XY[1] - math.sqrt(
        (bottom_mount_feature_radius() + FAN_BAFFLE_RADIUS + 1.0) ** 2
        - (TRIPOD_X - FAN_XY[0]) ** 2
    )
)
CABLE_TIES = ((-62, -8), (62, -8))
M3_CLEARANCE = 3.4
M3_INSERT_PILOT = 4.1
# The default screw at an M3 heat-insert pilot. Sites with the depth for a
# longer one say so; see FIXED_CARRIER_SCREW_LENGTH and LONG_SCREW_LENGTH.
M3_SCREW_LENGTH = 8.0
# Four teardrop rows match the open area and height of five round rows.
VENT_RADIUS = 2.6
VENT_LEVELS = (12.2, 19.7, 27.2, 34.7)

PARTS = (
    "base",
    "middle_band",
    "lid",
    "access_hatch",
    "io_plate",
    "yaw_turntable",
    "yaw_retainer",
    "idler_cap",
    "front_knob",
    "fixed_camera_carrier",
    "adjustable_camera_carrier",
    "fixed_lens_housing",
    "adjustable_lens_housing",
    "fixed_tpu_boot",
    "adjustable_tpu_boot",
    "worm_shaft_reference",
    "pinion_shaft",
    "lid_logo_inlay",
)
PRINT_PARTS = PARTS[:-1]

# Slots 1–3 are PETG-HF; the flexible boots retain their own TPU profile.
FILAMENT_COLORS = ("#7A3DB8", "#161616", "#FFE100", "#2850E0")


def filament_slot(name):
    if name == "lid_logo_inlay":
        return 3
    if name.endswith("tpu_boot"):
        return 4
    return 1 if name in ("base", "lid", "access_hatch") else 2


def lid_inlays(directory):
    return {"lid": ((directory / "lid_logo_inlay.stl", 3),)}


PRINT_PLATES = (
    PrintPlate("Purple PETG-HF base", (("base",),), 13),
    PrintPlate("Black PETG-HF middle sleeve", (("middle_band",),), 24),
    PrintPlate("Purple PETG-HF lid with yellow inlay", (("lid",),), 13),
    PrintPlate(
        "PETG camera mounts and hardware",
        (
            ("io_plate", "access_hatch"),
            ("fixed_camera_carrier", "adjustable_camera_carrier",
             "fixed_lens_housing", "adjustable_lens_housing"),
            ("yaw_turntable", "idler_cap", "front_knob", "yaw_retainer",
             "worm_shaft_reference", "pinion_shaft"),
        ),
        13,
    ),
    PrintPlate("TPU lens boots", (("fixed_tpu_boot", "adjustable_tpu_boot"),), 24),
)

# Nominal purchased-hardware surrogates, kept out of the working case project.
# These are the same meshes used in the assembly's drive-clearance checks.
DRIVE_REFERENCES = (
    ("purchased_worm_reference", "worm", math.pi / 2),
    ("purchased_worm_wheel_reference", "wheel", 0),
)
DRIVE_REFERENCE_PLATES = (
    PrintPlate("REFERENCE ONLY - purchased worm and wheel", (
        tuple(name for name, _, _ in DRIVE_REFERENCES),
    ), 20),
)
DRIVE_COLLECTION = "Purchased Drive Hardware"


def box(name, x0, x1, y0, y1, z0, z1):
    return polygon_prism_z(name, ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), z0, z1)


def ring(xy, radius, sides=48, phase=0):
    return [
        (
            xy[0] + radius * math.cos(phase + math.tau * i / sides),
            xy[1] + radius * math.sin(phase + math.tau * i / sides),
        )
        for i in range(sides)
    ]


def cylinder(name, xy, radius, z0, z1, sides=48, phase=0):
    return polygon_prism_z(name, ring(xy, radius, sides, phase), z0, z1)


def teardrop(name, xy, radius, z0, z1, apex, sides=48):
    """Round bore with a 45-degree roof toward `apex`; it prints sideways unsupported."""
    start = apex + math.pi / 4
    loop = [
        (
            xy[0] + radius * math.cos(start + 1.5 * math.pi * i / sides),
            xy[1] + radius * math.sin(start + 1.5 * math.pi * i / sides),
        )
        for i in range(sides + 1)
    ]
    peak = radius * math.sqrt(2)
    loop.append((xy[0] + peak * math.cos(apex), xy[1] + peak * math.sin(apex)))
    return polygon_prism_z(name, loop, z0, z1)


def cut(target, tool):
    return apply_boolean(target, tool, "DIFFERENCE", tool.name, solver="EXACT")


def fuse(target, tool):
    return apply_boolean(target, tool, "UNION", tool.name, solver="EXACT")


def inset(loop, offset):
    """Offset the convex outer profile by a constant wall thickness."""
    points = [Vector(pt) for pt in loop]
    directions = [
        (points[(i + 1) % len(points)] - p).normalized() for i, p in enumerate(points)
    ]
    inner = []
    for i, point in enumerate(points):
        before, after = directions[i - 1], directions[i]
        normals = Vector((-before.y - after.y, before.x + after.x))
        inner.append(tuple(point + offset * normals / (1 + before.dot(after))))
    return inner


def camera_transform(index, adjustment=0):
    yaw = math.radians(CAMERA_YAWS[index] + adjustment)
    return Matrix.Translation((*CAMERA_PIVOTS[index], 0)) @ Matrix.Rotation(yaw, 4, "Z")


def cross_section(name, profile, y0, y1):
    """Extrude an X/Z profile along Y."""
    obj = polygon_prism_z(name, profile, -y1, -y0)
    obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return obj


def lens_cylinder(name, radius, y0, y1):
    obj = cylinder(name, (0, CAMERA_Z), radius, -y1, -y0, sides=64)
    obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return obj


def receiver(base, name, xy, radius, top, bore, depth):
    fuse(base, cylinder(name, xy, radius, FLOOR - 0.5, top))
    cut(base, cylinder(name + " insert pocket", xy, bore / 2, top - depth, top + 0.3))


def body_plan():
    # One continuous elliptical nose, straight flanks and tangent rear radii.
    points = [
        (102 * math.cos(a * math.pi / 96), -15 + 86 * math.sin(a * math.pi / 96))
        for a in range(96, 193)
    ]
    for cx, start in ((92, 0), (-92, 90)):
        for i in range(19):
            a = math.radians(start + 5 * i)
            points.append((cx + 10 * math.cos(a), 77 + 10 * math.sin(a)))
    # Subdivide existing straight segments only at the raised seam. This
    # resolves the curved shoulders without changing the original XY outline.
    refined = []
    for a, b in zip(points, points[1:] + points[:1]):
        steps = 4 if min(a[1], b[1]) < -85 and min(abs(a[0] - WORM_X), abs(b[0] - WORM_X)) < SHAFT_SEAM_HALF_WIDTH + 4 else 1
        refined.extend(tuple(a[k] + (b[k] - a[k]) * j / steps for k in (0, 1))
                       for j in range(steps))
    return refined


def lower_seam_rise(point):
    """Height above the normal seam at an outer-perimeter station."""
    x, y = point[:2]
    distance = abs(x - WORM_X)
    if y >= -85 or distance >= SHAFT_SEAM_HALF_WIDTH:
        return 0.0
    if distance <= SHAFT_SEAM_CROWN_HALF:
        return SHAFT_SEAM_TOP - LOWER_SEAM
    t = (distance - SHAFT_SEAM_CROWN_HALF) / (SHAFT_SEAM_HALF_WIDTH - SHAFT_SEAM_CROWN_HALF)
    return (SHAFT_SEAM_TOP - LOWER_SEAM) * (1 + math.cos(math.pi * t)) / 2


def loft(name, rings):
    count = len(rings[0][0])
    verts = [(x, y, z) for loop, z in rings for x, y in loop]
    faces = [tuple(reversed(range(count)))]
    for row in range(len(rings) - 1):
        for i in range(count):
            a = row * count + i
            b = row * count + (i + 1) % count
            faces.append((a, b, b + count, a + count))
    faces.append(tuple(range(len(verts) - count, len(verts))))
    return create_mesh_object(name, verts, faces)


def rolled_edge(height, radius):
    # In print coordinates start at 45 degrees and blend tangentially into
    # the vertical perimeter. Both skins can grow directly from a flat bed.
    join = radius * (1 - math.sqrt(0.5))
    if height <= join:
        return 2 * join - height
    return radius - math.sqrt(max(0, radius**2 - (radius - height) ** 2))


def capsule(cx, cy, half_span, radius):
    points = []
    for dx, start in ((half_span, -90), (-half_span, 90)):
        for i in range(25):
            a = math.radians(start + 7.5 * i)
            points.append((cx + dx + radius * math.cos(a), cy + radius * math.sin(a)))
    return points


def boot_outline(margin=0):
    """Slide-in gasket profile. Both sides stay straight up to the lid seam."""
    profile = []
    for x, z, r, start in (
        (12, 22.8, 12.0, -90),
        (22.8, 44.5, 1.2, 0),
        (-22.8, 44.5, 1.2, 90),
        (-12, 22.8, 12.0, 180),
    ):
        for i in range(25):
            a = math.radians(start + 90 * i / 24)
            profile.append(
                (x + (r + margin) * math.cos(a), z + (r + margin) * math.sin(a))
            )
    return profile


def socket_tool(index, margin, front, rear):
    solid = cross_section("Lens gasket seat", boot_outline(margin), front, rear)
    solid.matrix_world = camera_transform(index)
    return solid


def socket_lip(index, bottom, top):
    # Build up the shallow side of the curved nose to leave continuous
    # pressure lands on both faces of the outer TPU flange.
    lip = loft(
        "Gasket pressure land",
        [
            (boot_outline(r), -y)
            for r, y in ((4.2, -17.4), (4.2, -19.1), (3.15, -21.6), (2.3, -22.45))
        ],
    )
    lip.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    if bottom == BAND_TOP:
        # Fade the projecting land into the rolled roof above the gasket.
        # In the cap's inverted print orientation this is a supported slope.
        trim = loft(
            "Upper gasket chamfer",
            [
                ([(-40, -55), (40, -55), (40, y), (-40, y)], z)
                for y, z in ((-22.46, 46.2), (-17.06, 51.6))
            ],
        )
        cut(lip, trim)
    lip.matrix_world = camera_transform(index)
    apply_boolean(
        lip,
        box("Shell section", -140, 140, -130, 130, bottom, top),
        "INTERSECT",
        "Split gasket seat",
        solver="EXACT",
    )
    return lip


def cut_boot_socket(shell, index):
    cut(shell, socket_tool(index, 0, -55, -10))
    cut(shell, socket_tool(index, 2.1, GROOVE_FRONT, GROOVE_BACK))


def ring_mesh(name, loops):
    """A closed annular skin; consecutive loops follow its section perimeter."""
    n = len(loops[0])
    faces = []
    for i in range(len(loops)):
        j = (i + 1) % len(loops)
        for k in range(n):
            l = (k + 1) % n
            faces.append((i * n + k, i * n + l, j * n + l, j * n + k))
    obj = create_mesh_object(name, [v for ring in loops for v in ring], faces)
    return obj


def build_lens_housing(index):
    # The printable housing carries the window and the boot load. Both are
    # isolated from the focus mechanism. Its rear flange shares the PCB screws.
    angles = [i * math.tau / 96 for i in range(96)]

    def section(r, y, boxiness):
        loop = []
        for a in angles:
            c, s = math.cos(a), math.sin(a)
            d = (abs(c) ** boxiness + abs(s) ** boxiness) ** (1 / boxiness)
            loop.append((r * c / d, y, CAMERA_Z + r * s / d))
        return loop

    rings = [
        section(r, y, power)
        for r, y, power in (
            (14.15, -12.15, 6),
            (14.15, -17.7, 6),
            (13.4, -20.2, 3),
            (14.4, -24, 2),
            (HOOD_RADIUS, -31.7, 2),
            (HOOD_RADIUS, GLASS_BACK, 2),
            (WINDOW_CLEAR_RADIUS, GLASS_BACK, 2),
            (WINDOW_CLEAR_RADIUS, -31.7, 2),
            (11.4, -23.4, 2),
            (11.8, -20.2, 3),
            (12.6, -17.6, 8),
            (12.6, -12.15, 8),
        )
    ]
    hood = ring_mesh("LN056 wide-angle window housing", rings)
    corners = [
        (-17, 7.8),
        (17, 7.8),
        (20.2, 11),
        (20.2, 45),
        (17, 48.2),
        (-17, 48.2),
        (-20.2, 45),
        (-20.2, 11),
    ]
    flange = cross_section("Housing mounting flange", corners, -12.45, -10.8)
    mount_opening = section(12.6, 0, 8)
    cut(
        flange,
        cross_section(
            "M12 holder clearance", [(x, z) for x, _, z in mount_opening], -13, -10
        ),
    )
    for x in (-CAMERA_PITCH / 2, CAMERA_PITCH / 2):
        for z in (CAMERA_Z - CAMERA_PITCH / 2, CAMERA_Z + CAMERA_PITCH / 2):
            hole = cylinder("M2 clearance", (x, z), 1.15, 10, 14)
            hole.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            cut(flange, hole)
            bpy.ops.mesh.primitive_cone_add(
                vertices=48,
                radius1=2.1,
                radius2=1.12,
                depth=0.98,
                rotation=(-math.pi / 2, 0, 0),
                location=(x, -12.01, z),
            )
            cut(flange, bpy.context.object)
    fuse(hood, flange)
    # B0251 nuts are on the lens-facing PCB surface. Relief is confined to
    # the rear of the weather flange; the 34 mm housing screws stay separate.
    for x, dz in PCB_HOLES:
        pocket = cylinder("B0251 nut clearance", (x, CAMERA_Z + dz), 2.7, 10.5, 11.4)
        pocket.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        cut(hood, pocket)
    hood.matrix_world = camera_transform(index)
    return hood


def boot_loops(yaw=0, installed=False):
    """Free print or estimated installed pose; fixed flange, rotating cuff."""
    outline = boot_outline()
    # The long straight edges need intermediate points for the round corrugations.
    samples = []
    for i, (x, z) in enumerate(outline):
        x1, z1 = outline[(i + 1) % len(outline)]
        steps = max(1, math.ceil(math.hypot(x1 - x, z1 - z) / 1.15))
        samples.extend((i, j / steps) for j in range(steps))

    def rim(offset, y):
        contour = boot_outline(offset)
        loop = []
        for i, t in samples:
            a, b = contour[i], contour[(i + 1) % len(contour)]
            loop.append((a[0] + (b[0] - a[0]) * t, y, a[1] + (b[1] - a[1]) * t))
        return loop

    unit = []
    for x, _, z in rim(0, 0):
        direction = Vector((x, z - CAMERA_Z)).normalized()
        unit.append(tuple(direction))
    front = GROOVE_FRONT + 0.12
    back = GROOVE_BACK if installed else GROOVE_BACK + 0.04
    # The two crests and intermediate roots are continuous around the full eye.
    # Negative free-state interference is intentional at the barrel and glass.
    cuff = HOOD_RADIUS if installed else HOOD_RADIUS - 0.25
    glass = GLASS_RADIUS if installed else GLASS_RADIUS - 0.15
    bead_front = GROOVE_FRONT if installed else GROOVE_FRONT - 0.13
    loops = [
        rim(1.85, back),
        rim(1.85, front),
        rim(1.24, front),
        rim(0.94, bead_front),
        rim(0.64, front),
        rim(-0.28, front),
    ]
    # An ellipse-to-round transition leaves room for lateral travel where
    # the boot emerges from the rigid eye. Fractions interpolate its bend.
    folds = [
        (22.1, 16.6, -20.65, 0),
        (19.2, 16.2, -23.1, 0.42),
        (20.4, 17.1, -25.4, 0.56),
        (19.8, 17.0, -28.35, 0.71),
        (21.2, 18.5, -30.8, 0.83),
        (17.5, 17.3, -35.65, 1),
    ]

    def circle(rx, rz, y, f):
        rotation = Matrix.Rotation(math.radians(yaw * f), 4, "Z")
        power = 2 + 2.2 * (1 - f)
        loop = []
        for c, s in unit:
            d = (abs(c) ** power + abs(s) ** power) ** (1 / power)
            loop.append(
                tuple(rotation @ Vector((rx * c / d, y, CAMERA_Z + rz * s / d)))
            )
        return loop

    loops += [circle(*r) for r in folds]
    for r, y in (
        (16.8, -36.35),
        (WINDOW_CLEAR_RADIUS, -36.35),
        (WINDOW_CLEAR_RADIUS, GLASS_FRONT),
        (glass, GLASS_FRONT),
        (glass, GLASS_BACK),
        (cuff, GLASS_BACK),
        (cuff, -31.7),
        (cuff + 0.25, -31.45),
    ):
        loops.append(circle(r, r, y, 1))
    # Constant printable wall along the corrugations; the flange web closes
    # the space between the shaped case perimeter and the first fold.
    # The glass cuff grows continuously from the inner fold in print order.
    # This tapered backing keeps its first perimeter attached on every layer.
    loops.append(circle(18.1, 15.8, -28.95, 0.76))
    for rx, rz, y, f in reversed(folds[:-2]):
        loops.append(circle(rx - 1.15, rz - 1.15, y, f))
    loops.append(circle(folds[0][0] - 1.15, folds[0][1] - 1.15, back, 0))
    return loops


def build_boot(index, yaw=0, installed=False):
    boot = ring_mesh("TPU lens bellows", boot_loops(yaw, installed))
    boot.matrix_world = camera_transform(index)
    return boot


def perimeter_ring(name, sections, *, rise_weights=None):
    """Annular loft; raised sections share heights across the wall thickness."""
    body = body_plan()
    weights = rise_weights if rise_weights is not None else [0] * len(sections)
    rises = [lower_seam_rise(point) for point in body]
    def loop(z, offset, weight):
        return [(x, y, z + weight * rise)
                for (x, y), rise in zip(inset(body, offset), rises, strict=True)]
    loops = [loop(z, outer, weight) for (z, outer, _), weight in zip(sections, weights, strict=True)]
    loops += [loop(z, inner, weight) for (z, _, inner), weight in reversed(list(zip(sections, weights, strict=True)))]
    obj = ring_mesh(name, loops)
    if any(weights):
        # Swept shoulder quads are nonplanar; use a consistent diagonal.
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        bmesh.ops.triangulate(mesh, faces=list(mesh.faces), quad_method='FIXED', ngon_method='BEAUTY')
        mesh.to_mesh(obj.data)
        mesh.free()
        obj.data.update()
    return obj


def front_seam_patch(name, sections, rise_weights):
    """Restrict a seam loft to the nose, leaving all other interfaces alone."""
    obj = perimeter_ring(name, sections, rise_weights=rise_weights)
    apply_boolean(obj, box('Front seam extent',
                          WORM_X - SHAFT_SEAM_HALF_WIDTH - 1,
                          WORM_X + SHAFT_SEAM_HALF_WIDTH + 1,
                          -115, -85, -1, BAND_TOP),
                  'INTERSECT', 'Front seam extent', solver='EXACT')
    return obj


def raise_band_front_seam(band):
    # Replace the old lower tongue locally with the same cross section swept
    # over the raised rim. The sleeve still assembles by straight vertical lift.
    cut(band, front_seam_patch('Remove old low nose wall', [
        (LOWER_SEAM - 0.3, -0.2, 4.75),
        (LOWER_SEAM + SEAT_DEPTH + 2.0, -0.2, 4.75),
    ], (0, 1)))
    # The nearby case-screw sleeve keeps its original floor datum. Relieve
    # only its front web where the raised base rim now passes in front of it.
    cut(band, front_seam_patch('Raised rim web clearance', [
        (LOWER_SEAM - 0.3, -0.2, 6.5),
        (LOWER_SEAM + SEAT_DEPTH + SEAT_AXIAL_CLEARANCE, -0.2, 6.5),
    ], (0, 1)))
    fuse(band, front_seam_patch('Raised nose tongue', [
        (LOWER_SEAM, TONGUE_OUTER + 0.3, TONGUE_INNER - 0.3),
        (LOWER_SEAM + 0.3, TONGUE_OUTER, TONGUE_INNER),
        (LOWER_SEAM + SEAT_DEPTH, TONGUE_OUTER, TONGUE_INNER),
        # Overlap inside the retained wall rather than making coincident
        # swept faces at the shoulder transition.
        (LOWER_SEAM + SEAT_DEPTH + 2.0, BAND_SETBACK + 0.05, BAND_SETBACK + WALL - 0.05),
        (LOWER_SEAM + SEAT_DEPTH + 3.0, BAND_SETBACK + 0.05, BAND_SETBACK + WALL - 0.05),
    ], (1, 1, 1, 1, 1)))


def add_band_seats(shell, seam, inverted=False):
    # A continuous rim hides the groove; all of it lies within the original
    # outer envelope. The lower joint rises over the input-shaft port; screw
    # sleeve feet keep the original axial datum at z=8 / z=44.
    direction = 1 if inverted else -1
    mouth = seam - direction * SEAT_DEPTH
    weights = (0, 0) if inverted else (1, 1)
    outer = TONGUE_OUTER - SEAT_CLEARANCE
    inner = TONGUE_INNER + SEAT_CLEARANCE
    lip = perimeter_ring("Concealed perimeter rim", [
        (mouth, 0.8, 6.2), (seam + direction * 0.35, 0.8, 6.2),
    ], rise_weights=weights)
    for index in (0, 1):
        cut(lip, socket_tool(index, 4.5, -55, -10))
    # Leave the existing removable panel/track interface clear.
    cut(lip, box("Rear panel rim relief", IO_WINDOW[0] - IO_TRACK_DEPTH - IO_TRACK_WALL - 0.3,
                 IO_WINDOW[1] + IO_TRACK_DEPTH + IO_TRACK_WALL + 0.3,
                 IO_FACE - IO_TAB_THICKNESS - IO_SLIDE_CLEARANCE - IO_TRACK_WALL - 0.3,
                 IO_FACE + IO_SLIDE_CLEARANCE + IO_TRACK_WALL + 0.3,
                 min(mouth, seam) - 0.5, max(mouth, seam) + 0.5))
    if inverted:
        cut(lip, box("Fan lead rim relief", 67.7, 74.3, 81.4, 88.3, mouth - 0.1, seam + 0.4))
    fuse(shell, lip)
    groove = perimeter_ring("Continuous recessed channel", [
        (mouth - direction * 0.1, outer, inner),
        (seam + direction * SEAT_AXIAL_CLEARANCE, outer, inner),
    ], rise_weights=weights)
    if inverted:
        for xy in CASE_SCREWS:
            cut(groove, cylinder("Keep post root", xy, LID_POST_RADIUS + 0.05,
                                 mouth - 0.2, seam + 0.5))
    cut(shell, groove)
    if not inverted:
        # The six sleeve feet bear on the original tray datum. Their local
        # pockets interrupt only the inner groove wall, keeping the rim intact.
        for (x, y), (dx, dy) in zip(CASE_SCREWS, SLEEVE_DIRECTIONS):
            pocket = cylinder("Sleeve foot pocket", (x, y), 3.8, seam, mouth + 0.2)
            end = (x + dx * 10, y + dy * 10)
            fuse(pocket, box("Sleeve rib pocket", min(x, end[0]) - 2.1,
                             max(x, end[0]) + 2.1, min(y, end[1]) - 2.1,
                             max(y, end[1]) + 2.1, seam, mouth + 0.2))
            apply_boolean(pocket, polygon_prism_z("Keep outside rim", inset(body_plan(), outer),
                          seam - 0.1, mouth + 0.3), "INTERSECT", "Hidden foot pocket", solver="EXACT")
            cut(shell, pocket)
        for xy in CASE_SCREWS:
            cut(shell, cylinder("Clear seat screw bore", xy, 1.72, -1, mouth + 1))


def build_base():
    body = body_plan()
    levels = [0, 0.8, 1.6, 2.4, 3.2, 4, 4.8, 5.6, 6.4, 7.2, 7.6, LOWER_SEAM]
    base = loft(
        "Lower shell",
        [
            (inset(body, max(rolled_edge(min(z, 8), 8), max(0, z - 7.4))), z)
            for z in levels
        ],
    )
    cavity = polygon_prism_z("Interior", inset(body, 6.2), FLOOR, LOWER_SEAM + 1)
    for xy in CASE_SCREWS:
        cut(cavity, cylinder("Keep screw seat", xy, 4.3, FLOOR - 1, LOWER_SEAM + 2))
    cut(base, cavity)
    receiver(base, "Fixed carrier pivot", CAMERA_PIVOTS[0], 5.5, FOOT_BOTTOM, M3_INSERT_PILOT, FIXED_CARRIER_PILOT_DEPTH)
    clamp = camera_transform(0) @ Vector((0, CLAMP_RADIUS, 0))
    receiver(base, "Fixed carrier clamp", clamp.xy, 4.5, FOOT_BOTTOM, M3_INSERT_PILOT, FIXED_CARRIER_PILOT_DEPTH)
    # The +X station appears on the left when the lenses face up in plan.
    # Sink the floor the two cartridge bolt tips sweep over, then stand the
    # thrust land back up in it. A full M3 x 8 clears the tray by 1.6 mm at
    # every yaw angle rather than the bare 0.4 mm the plain floor leaves,
    # which is less than the length tolerance on the screw itself. The
    # annulus keeps 2.2 mm of the 3.4 mm sealed floor.
    cut(base, cylinder("Cartridge bolt relief", CAMERA_PIVOTS[1], 11.8, 2.2, FLOOR + 0.1))
    fuse(base, cylinder("Thrust land", CAMERA_PIVOTS[1], 8.2, 2.0, STAGE_Z))
    # The deleted pinion used to set the wheel's height. Carry the journal
    # boss up to the wheel instead: it seats the wheel 0.15 mm under its
    # running height and lengthens the spindle bearing from 3.4 to 13.5 mm,
    # which is most of what keeps the mesh from being pushed open.
    fuse(base, cylinder("Idler journal boss", IDLER_XY, 5.0, FLOOR - 0.3, WHEEL_Z - 0.15))
    receiver(
        base,
        "Stage pivot",
        CAMERA_PIVOTS[1],
        3.85,
        PIVOT_POST_TOP,
        M3_INSERT_PILOT,
        PIVOT_PILOT_DEPTH,
    )
    cut(base, cylinder("Idler lower journal", IDLER_XY, 2.12, 0.85, WHEEL_Z + 0.15))
    for xy in IDLER_POSTS:
        receiver(base, "Idler cap post", xy, 3.65, CAP_BOTTOM, M3_INSERT_PILOT, 16.0)
    for y0, y1 in WORM_BLOCKS:
        fuse(
            base,
            box(
                "Worm shaft pedestal",
                WORM_X - 4.4,
                WORM_X + 3.7,
                y0,
                y1,
                FLOOR - 0.2,
                WORM_Z + 4.1,
            ),
        )
        cut(base, worm_axis_cylinder("Plain worm journal", 2.12, y0 - 0.2, y1 + 0.2))
    stop = camera_transform(1) @ Vector((0, CLAMP_RADIUS, 0))
    fuse(base, cylinder("Travel stop", stop.xy, 1.5, FLOOR - 0.25, 6.8))
    for xy in CASE_SCREWS:
        cut(base, cylinder("M3 through", xy, 1.72, -1, LOWER_SEAM + 1))
        cut(base, cylinder("Recessed socket head", xy, 3.05, -1, SCREW_SEAT_Z))
    for xy in BOARD_HOLES:
        # Component-side keepouts near the fan header restrict the tip.
        fuse(base, cylinder("P3768 standoff foot", xy, 4.1, FLOOR - 0.2, STAND_TOP - 8))
        receiver(base, "P3768 standoff", xy, 3.1, STAND_TOP, 3.5, BOARD_PILOT_DEPTH)
    # Two low crossbars hold loose power/CSI slack down with a small cable tie.
    for x, y in CABLE_TIES:
        fuse(
            base, box("Cable tie bridge", x - 5, x + 5, y - 3, y + 3, FLOOR - 0.3, 11.0)
        )
        cut(base, box("Cable tie tunnel", x - 2.2, x + 2.2, y - 4, y + 4, 5.0, 8.5))

    # The original case defines forward along -X; this enclosure uses -Y.
    # Reuse its configured seat and six relieved snap tongues unchanged.
    base.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Z"))
    # Construct the small snap tongues at a local origin; translating their
    # Boolean operands first can leave coincident sliver edges in Blender.
    mount_position = Vector((TRIPOD_Y, -TRIPOD_X, 0))
    base.data.transform(Matrix.Translation(-mount_position))
    add_bottom_mount_hole(base, (0, 0))
    base.data.transform(Matrix.Translation(mount_position))
    base.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
    # The inverted cooler draws straight through a guarded intake. The short
    # annular baffle separates that inlet from heated air leaving the fins.
    fuse(
        base,
        cylinder("Fan intake baffle", FAN_XY, FAN_BAFFLE_RADIUS, FLOOR - 0.2, COOLER_BOTTOM - 0.8),
    )
    cut(base, cylinder("Fan plenum", FAN_XY, 21.0, FLOOR, COOLER_BOTTOM))
    for loop in intake_slots():
        cut(base, polygon_prism_z("Bottom intake slot", loop, -0.2, FLOOR + 0.2))
    for xy in FEET:
        cut(base, cylinder("Rubber foot locator", xy, 7.2, -0.3, 0.35))
    fuse(base, front_seam_patch('Raised shaft-port wall', [
        (LOWER_SEAM - 0.6, 0.6, 6.2), (LOWER_SEAM, 0.6, 6.2),
    ], (0, 1)))
    for apex in (math.pi / 2, -math.pi / 2):
        fuse(base, worm_axis_teardrop('Front seal boss', 7.25, PORT_FACE, -94.3, apex))
    add_band_seats(base, LOWER_SEAM)
    cut(base, worm_axis_teardrop('Smooth shaft passage', 2.32, PORT_FACE - 0.3, -93.9))
    cut(base, worm_axis_teardrop('4 x 10 x 4 lip seal pocket', 5.0,
                                PORT_FACE - 0.3, PORT_FACE + 4.05))
    return base


def build_band():
    body = body_plan()
    sections = [
        (LOWER_SEAM, TONGUE_OUTER + 0.3, TONGUE_INNER - 0.3),
        (LOWER_SEAM + 0.3, TONGUE_OUTER, TONGUE_INNER),
        (LOWER_SEAM + SEAT_DEPTH, TONGUE_OUTER, TONGUE_INNER),
        (LOWER_SEAM + SEAT_DEPTH + 2.0, BAND_SETBACK, BAND_SETBACK + WALL),
        (BAND_TOP - SEAT_DEPTH - 2.0, BAND_SETBACK, BAND_SETBACK + WALL),
        (BAND_TOP - SEAT_DEPTH, TONGUE_OUTER, TONGUE_INNER),
        (BAND_TOP - 0.3, TONGUE_OUTER, TONGUE_INNER),
        (BAND_TOP, TONGUE_OUTER + 0.3, TONGUE_INNER - 0.3),
    ]
    band = loft("Middle band", [(inset(body, outside), z) for z, outside, _ in sections])
    cavity = loft("Interior", [(inset(body, inside), z) for z, _, inside in
                               [(sections[0][0] - 0.1, *sections[0][1:]), *sections,
                                (sections[-1][0] + 0.1, *sections[-1][1:])]])
    for index in (0, 1):
        cut(cavity, socket_tool(index, 4.2, -50, -16.7))
    cut(band, cavity)
    for (x, y), (dx, dy), end in zip(CASE_SCREWS, SLEEVE_DIRECTIONS, POST_ENDS):
        fuse(band, cylinder("Through sleeve", (x, y), 3.5, LOWER_SEAM, end))
        # Join even the offset front/rear sleeves to the curved wall. Trim the
        # outside later to preserve the continuous surface.
        rib_end = (x + dx * 10, y + dy * 10)
        fuse(
            band,
            box(
                "Sleeve rib",
                min(x, rib_end[0]) - 1.8,
                max(x, rib_end[0]) + 1.8,
                min(y, rib_end[1]) - 1.8,
                max(y, rib_end[1]) + 1.8,
                LOWER_SEAM,
                end,
            ),
        )
        cut(
            band,
            cylinder("Through sleeve bore", (x, y), 1.85, LOWER_SEAM - SEAT_DEPTH - 1, end + 1),
        )
    apply_boolean(
        band,
        loft("Outer trim", [(inset(body, outer), z) for z, outer, _ in
                            [(sections[0][0] - 0.1, *sections[0][1:]), *sections,
                             (sections[-1][0] + 0.1, *sections[-1][1:])]]),
        "INTERSECT",
        "Smooth perimeter",
        solver="EXACT",
    )
    for index in (0, 1):
        fuse(band, socket_lip(index, LOWER_SEAM - 0.4, BAND_TOP + 0.4))
        cut_boot_socket(band, index)
    # Every sideways bore ends in a 45 degree roof, so the band prints upright
    # without supports even when the slicer has them enabled.
    for y in range(-7, 57, 7):
        for level in VENT_LEVELS:
            for near, far in ((-104, -94), (94, 104)):
                vent = teardrop(
                    "Teardrop side exhaust", (-level, y), VENT_RADIUS, near, far, math.pi
                )
                vent.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
                cut(band, vent)
    # Build each track across the curved rear corner before cutting its slot.
    # Both retaining walls and the web behind the root have two full mm.
    groove_inner = IO_FACE - IO_TAB_THICKNESS - IO_SLIDE_CLEARANCE
    groove_outer = IO_FACE + IO_SLIDE_CLEARANCE
    left, right = IO_WINDOW
    for edge, outward in ((left, -1), (right, 1)):
        root = edge + outward * IO_TRACK_DEPTH
        end = root + outward * IO_TRACK_WALL
        xs = sorted((edge, end))
        fuse(band, box("Rear track stock", *xs, groove_inner - IO_TRACK_WALL,
                       groove_outer + IO_TRACK_WALL, LOWER_SEAM, BAND_TOP))
    cut(band, box("Panel window", left, right, groove_inner - IO_TRACK_WALL - 1,
                  groove_outer + IO_TRACK_WALL + 1, LOWER_SEAM - SEAT_DEPTH - 1, BAND_TOP + SEAT_DEPTH + 1))
    cut(band, box("Backplate tracks", left - IO_TRACK_DEPTH, right + IO_TRACK_DEPTH,
                  groove_inner, groove_outer, LOWER_SEAM - SEAT_DEPTH - 1, BAND_TOP + SEAT_DEPTH + 1))
    for xy, end in zip(CASE_SCREWS, POST_ENDS):
        cut(band, cylinder("Lid post socket", xy, LID_POST_SOCKET_RADIUS, end, BAND_TOP + SEAT_DEPTH + 1))
    cut(band, box("Fan lead exit", 68, 74, 81.7, 88, BAND_TOP - 6, BAND_TOP + SEAT_DEPTH + 1))
    cut(band, box("Trim lower seam", -140, 140, -130, 130, 0, LOWER_SEAM))
    cut(band, box("Trim upper seam", -140, 140, -130, 130, BAND_TOP, TOP + 1))
    raise_band_front_seam(band)
    # Explicit triangulation avoids an overlapping STL diagonal where a
    # sleeve foot meets the curved perimeter's concave bottom face.
    mesh = bmesh.new()
    mesh.from_mesh(band.data)
    bmesh.ops.triangulate(mesh, faces=list(mesh.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh.to_mesh(band.data)
    mesh.free()
    band.data.update()
    return band


def build_lid():
    body = body_plan()
    # Print the roof exterior down. A raised shoulder meets the recessed band.
    zs = [BAND_TOP + i * 0.5 for i in range(21)]
    rings = [(inset(body, rolled_edge(TOP - z, 14)), z) for z in zs]
    lid = loft("Upper shell", [(rings[0][0], DEEPEST_POST)] + rings)
    # Carve the interior and leave the downward posts in the original solid.
    # This keeps every post within the rolled outside surface.
    cavity = polygon_prism_z("Skirt clearance", inset(body, -1), DEEPEST_POST - 1, BAND_TOP)
    fuse(
        cavity,
        polygon_prism_z("Hollow shoulder", inset(body, 7.5), DEEPEST_POST - 0.5, RIM),
    )
    for xy, end in zip(CASE_SCREWS, POST_ENDS):
        cut(cavity, cylinder("Keep lid post", xy, LID_POST_RADIUS, end, RIM + 0.5))
    # Continue the flange grooves through the cap. The lower shell remains
    # open at the top so the booted module can lift vertically out of the case.
    for index in (0, 1):
        cap_seat = socket_tool(index, 4.2, -50, -16.7)
        cut(cap_seat, box("Lower band", -140, 140, -130, 130, 0, BAND_TOP))
        cut(cavity, cap_seat)
    cut(lid, cavity)
    for index in (0, 1):
        fuse(lid, socket_lip(index, BAND_TOP, RIM + 1.4))
        cut_boot_socket(lid, index)
        # Leave a pocket inside the rolled shoulder for the upper PCB corners
        # and screw heads while retaining the continuous exterior lens arch.
        points = []
        for angle in range(-YAW_TRAVEL, YAW_TRAVEL + 1, 3) if index else (0,):
            pose = camera_transform(index, angle)
            points.extend(
                (pose @ Vector((x, y, 0))).xy for x in (-21.6, 21.6) for y in (-14, 1)
            )
        outline = [points[i] for i in convex_hull_2d(points)]
        cut(
            lid,
            polygon_prism_z("Carrier clearance", outline, BAND_TOP - 0.5, RIM - 0.1),
        )

    for xy, end in zip(CASE_SCREWS, POST_ENDS):
        cut(
            lid,
            cylinder(
                "Downward M3 insert",
                xy,
                M3_INSERT_PILOT / 2,
                end - 0.1,
                end + POST_PILOT_DEPTH,
            ),
        )
    cut(
        lid,
        polygon_prism_z(
            "Yaw service opening",
            capsule(*HATCH_CENTER, HATCH_OPENING_HALF, 13),
            RIM - 1,
            TOP + 1,
        ),
    )
    # The 4.5 mm roof alone leaves an M3 x 8 standing on the blind end, so
    # hang a short sleeve below each pilot in the space between the cameras.
    # The lid prints roof down, which turns a flat blind end into a ceiling
    # the slicer fills with support inside the pilot. Close it at 45 degrees
    # and run the cone all the way to a point: a sliced coupon showed even a
    # 0.9 mm flat at the apex still draws support down the whole bore.
    cone = M3_INSERT_PILOT / 2
    for xy in HATCH_SCREWS:
        fuse(lid, cylinder("Hatch insert sleeve", xy, 3.45, HATCH_INSERT_FLOOR - 0.3, RIM + 0.2))
        cut(
            lid,
            loft(
                "Hatch M3 insert",
                [
                    (ring(xy, 0.02), HATCH_INSERT_FLOOR),
                    (ring(xy, cone), HATCH_INSERT_FLOOR + cone - 0.02),
                    (ring(xy, cone), TOP + 0.2),
                ],
            ),
        )
    add_band_seats(lid, BAND_TOP, inverted=True)
    return lid


def port_profile(points):
    # Inverting the PCB about the front-to-back axis reverses both X and Z.
    return [(BOARD_XY[0] + 4 + x, BOARD_Z - z) for x, z in points]


def build_io_plate():
    left, right = IO_WINDOW
    back, face = IO_FACE - 1.35, IO_FACE
    # Coplanar exterior faces put both rectangular tabs directly on the bed.
    # Thicken only the strips outside the PCB and connector envelope.
    tip_left = left - IO_TRACK_DEPTH + IO_SLIDE_CLEARANCE
    tip_right = right + IO_TRACK_DEPTH - IO_SLIDE_CLEARANCE
    tab_back = face - IO_TAB_THICKNESS
    outline = [
        (tip_left, tab_back), (left + 0.45, tab_back), (left + 0.45, back),
        (right - 0.45, back), (right - 0.45, tab_back), (tip_right, tab_back),
        (tip_right, face), (tip_left, face),
    ]
    plate = polygon_prism_z(
        "P3768 I/O plate", outline, LOWER_SEAM + 0.15, BAND_TOP - 0.2
    )
    for name, _, points in PORT_PROFILES:
        cut(
            plate,
            cross_section(
                name + " opening",
                inset(port_profile(points), -0.40),
                back - 0.5,
                face + 0.5,
            ),
        )
    return plate


def build_hatch():
    cover = loft(
        "Yaw access hatch",
        [
            (capsule(*HATCH_CENTER, 19, r), z)
            for r, z in (
                (18.2, TOP),
                (18.2, TOP + 0.55),
                (17.8, TOP + HATCH_THICKNESS - 0.75),
                (16.8, TOP + HATCH_THICKNESS),
            )
        ],
    )
    for xy in HATCH_SCREWS:
        cut(cover, cylinder("Hatch screw", xy, M3_CLEARANCE / 2, TOP - 1, TOP + 3))
        bpy.ops.mesh.primitive_cone_add(
            vertices=32,
            radius1=M3_CLEARANCE / 2,
            radius2=3.15,
            depth=1.45,
            location=(*xy, TOP + HATCH_THICKNESS - 0.675),
        )
        cut(cover, bpy.context.object)
    seal = polygon_prism_z(
        "Hatch O-ring gland",
        capsule(*HATCH_CENTER, HATCH_OPENING_HALF, 15.65),
        TOP - 0.3,
        TOP + 1.15,
    )
    cut(
        seal,
        polygon_prism_z(
            "Gland clearance",
            capsule(*HATCH_CENTER, HATCH_OPENING_HALF, 13.7),
            TOP - 0.5,
            TOP + 1.5,
        ),
    )
    cut(cover, seal)
    return cover


def clamp_slot():
    # Round-capped arc. With a 3 mm screw in the 3.7 mm slot the clearance
    # at each end adds about 1.4 degrees to the centerline travel.
    limit = math.radians(YAW_TRAVEL - 1.15)
    directions = [-limit + 2 * limit * i / 24 for i in range(25)]
    width = 1.85
    outer = [
        (math.sin(a) * (CLAMP_RADIUS + width), math.cos(a) * (CLAMP_RADIUS + width))
        for a in directions
    ]
    inner = [
        (math.sin(a) * (CLAMP_RADIUS - width), math.cos(a) * (CLAMP_RADIUS - width))
        for a in reversed(directions)
    ]

    def cap(angle, starting):
        return [
            (
                math.sin(angle) * CLAMP_RADIUS
                + width * math.sin(angle + starting + math.pi * i / 12),
                math.cos(angle) * CLAMP_RADIUS
                + width * math.cos(angle + starting + math.pi * i / 12),
            )
            for i in range(1, 12)
        ]

    loop = outer + cap(limit, 0) + inner + cap(-limit, math.pi)
    return polygon_prism_z(
        "Yaw clamp slot", list(reversed(loop)), STAGE_Z - 1, FOOT_BOTTOM + 1
    )


# Matched one-start module-0.5 worm and 30T wheel from hockeymon-camera-case,
# in that case's purchased-wheel-direct arrangement: the brass wheel's own
# tooth band drives the printed sector on the removable left stage. There is
# no printed gear between them. One module serves the whole train.
MODULE = 0.5
WORM_WHEEL_TEETH = 30
STAGE_TEETH = 110
STAGE_Z = 3.95
IDLER_XY = (
    CAMERA_PIVOTS[1][0] - MODULE * (STAGE_TEETH + WORM_WHEEL_TEETH) / 2,
    CAMERA_PIVOTS[1][1],
)
WORM_X = IDLER_XY[0] - (7.5 + 4.5 + 0.18)
WORM_Z = 17.5
WHEEL_Z = WORM_Z - 3.0
WORM_Y = IDLER_XY[1]
WORM_BLOCKS = ((WORM_Y - 17.6, WORM_Y - 13.1), (WORM_Y + 8.1, WORM_Y + 12.6))
CAP_BOTTOM = WHEEL_Z + 12.30
SPINDLE_BOTTOM = 1.15
SPINDLE_TOP = SPINDLE_BOTTOM + 29
# The owner's wheel accepts a roughly 3.75 mm rod; the previous nominal
# 4 mm print would enter neither that wheel nor the printed base journal.
# Correct the replaceable shaft without resizing either existing journal.
SPINDLE_DIAMETER = 3.70
SPINDLE_FLAT_DEPTH = 0.50
SPINDLE_FLAT_X = SPINDLE_DIAMETER / 2 - SPINDLE_FLAT_DEPTH
SPINDLE_LEAD_IN = 0.25  # 45-degree relief at both ends, within the 29 mm length
WHEEL_BORE_DIAMETER = 3.75  # Owner's fit reference; input worm retains its 4 mm bore.
WHEEL_SCREW_Z = WHEEL_Z + 9  # middle of the purchased wheel's upper hub
IDLER_POSTS = [(IDLER_XY[0], WORM_Y + offset) for offset in (-15, 15)]
# The sector teeth ride a rim that reaches the brass tooth band 14.5 mm up.
# Seven tooth pitches either side of center leave about three spare teeth
# beyond each travel stop.
# The turntable plate is only 3.05 mm thick, nowhere near a 5 mm insert, so
# the two cartridge inserts stand in bosses that reach up into counterbores
# in the camera foot. The counterbore is a coarse pilot that stops the
# carrier spinning while the screws are started, not a locator: it runs out
# into the pivot relief inboard and the nut-access slot outboard, so it has
# side wall over a little more than half its circumference, in two
# arcs, and its fit is looser than the bolts'
# own clearance. A vertically printed boss entering a horizontally printed
# bore wants the slack. The boss is sized so the counterbore around it
# still leaves half a millimetre of foot against the board slot behind it,
# rather than a sliver the slicer drops.
CARTRIDGE_BOLTS = ((-10, 1), (10, 1))
CARTRIDGE_BOSS_RADIUS = 3.45
CARTRIDGE_BOSS_CLEARANCE = 0.40
CARTRIDGE_BOSS_TOP = 9.8
SECTOR_SPAN = 7
SECTOR_TOP = WHEEL_Z + 5.8
SECTOR_RIM_INNER = MODULE * STAGE_TEETH / 2 - 6.0
# A module-0.5 involute tooth tapers to 0.28 mm at its tip, thinner than one
# 0.42 mm extrusion bead, and the backoff below puts exactly that tip in
# mesh. Use the fattened trapezoidal tooth hockeymon-camera-case drives with
# this same brass wheel: fixed fractions of the circular pitch at root and
# tip, less the backlash allowance.
# A standard 1-module addendum only reaches 0.40 mm into the brass wheel.
# Narrow the tip so the tooth can stand 0.70 mm proud
# and still fit the wheel's tooth space, which buys 0.60 mm of engagement
# and keeps the tip a printable 0.51 mm, 0.76 mm where the brass reaches.
SECTOR_ADDENDUM = 0.70
SECTOR_ROOT_FRACTION = 0.78
SECTOR_TIP_FRACTION = 0.40
SECTOR_BACKLASH = 0.12
# The brass band is cut for a worm, so its teeth lean 2.25 degrees across the
# face instead of standing parallel to the printed ones. Draw the sector
# flanks back radially, the way hockeymon-camera-case opens the center
# distance for its own direct drive, and keep the ratio on tooth counts. In
# CAD the pair stops binding just under 0.50 mm; the camera case's own 0.60
# leaves room for a printed tooth that comes out thick. With the taller
# tooth above it costs 0.18 degrees of total yaw backlash.
SECTOR_MESH_BACKOFF = 0.60
# The fixed post carries a separate stepped cap. Its broad lip retains the
# turntable below the PCB; its narrow neck raises a normal M3 washer and
# an 8 mm screw into the open space behind the PCB. The cap seats on the
# post, not the turntable, leaving 0.10 mm axial running clearance.
PIVOT_POST_TOP = FOOT_BOTTOM + 0.10
PIVOT_PILOT_DEPTH = 5.65
PIVOT_RETAINER_RADIUS = 6.0
PIVOT_RETAINER_LIP_TOP = 8.5
PIVOT_RETAINER_TOP = 9.6
PIVOT_RETAINER_NECK_RADIUS = 3.2
PIVOT_WASHER_THICKNESS = WASHER_THICKNESS
PIVOT_WASHER_BORE = 3.2
PIVOT_WASHER_RADIUS = 3.5
M3_PIVOT_SCREW_LENGTH = 8.0
PORT_FACE = -102.4
KNOB_BACK = PORT_FACE - 0.85
KNOB_FRONT = KNOB_BACK - 7.0
SHAFT_FRONT = KNOB_BACK - 5.6
SHAFT_BACK = SHAFT_FRONT + 58.0


def intake_slots():
    # Round the ends of each grille slot inside a circular fan footprint.
    fx, fy = FAN_XY
    radius = 2.0
    for column in range(-3, 4):
        dx = column * 5.2
        half = math.sqrt((INLET_RADIUS - radius) ** 2 - dx**2)
        loop = []
        for y, start in ((fy + half, 0), (fy - half, 180)):
            for i in range(17):
                a = math.radians(start + 180 * i / 16)
                loop.append((fx + dx + radius * math.cos(a), y + radius * math.sin(a)))
        yield loop


def worm_axis_cylinder(name, radius, y0, y1):
    obj = cylinder(name, (WORM_X, WORM_Z), radius, -y1, -y0, sides=64)
    obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return obj


def worm_axis_teardrop(name, radius, y0, y1, apex=math.pi / 2):
    """Worm-axis bore or boss whose 45-degree roof points up, or down as a keel."""
    obj = teardrop(name, (WORM_X, WORM_Z), radius, -y1, -y0, apex, sides=64)
    obj.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return obj


def build_front_knob():
    knob = knurled_cylinder_prism_axis(
        "Front thumb knob",
        -90,
        -KNOB_BACK,
        -KNOB_FRONT,
        8.0,
        0.65,
        24,
        0.45,
        WORM_X,
        WORM_Z,
    )
    cut(
        knob,
        worm_axis_cylinder(
            "Blind grip on 4 mm rod", 1.95, SHAFT_FRONT - 0.12, KNOB_BACK + 0.2
        ),
    )
    cut(knob, worm_axis_cylinder("Lead in", 2.12, KNOB_BACK - 0.55, KNOB_BACK + 0.3))
    return knob


def build_idler_cap():
    x, y = IDLER_XY
    cap = polygon_prism_z(
        "Upper idler bearing bridge",
        [
            (x - 3.6, y - 15),
            (x - 2.3, y - 18),
            (x + 2.3, y - 18),
            (x + 3.6, y - 15),
            (x + 3.6, y + 15),
            (x + 2.3, y + 18),
            (x - 2.3, y + 18),
            (x - 3.6, y + 15),
        ],
        CAP_BOTTOM,
        CAP_BOTTOM + 4.4,
    )
    for xy in IDLER_POSTS:
        cut(
            cap,
            cylinder("M3 clearance", xy, M3_CLEARANCE / 2, CAP_BOTTOM - 0.1, CAP_BOTTOM + 4.6),
        )
    cut(
        cap,
        cylinder(
            "Blind upper idler journal",
            IDLER_XY,
            2.14,
            CAP_BOTTOM - 0.2,
            CAP_BOTTOM + 3.4,
        ),
    )
    return cap


def build_pinion_shaft():
    """Replacement PETG-HF shaft for the measured wheel and existing case."""
    radius = SPINDLE_DIAMETER / 2
    spindle = loft("Pinion shaft", [
        (ring(IDLER_XY, radius - SPINDLE_LEAD_IN), SPINDLE_BOTTOM),
        (ring(IDLER_XY, radius), SPINDLE_BOTTOM + SPINDLE_LEAD_IN),
        (ring(IDLER_XY, radius), SPINDLE_TOP - SPINDLE_LEAD_IN),
        (ring(IDLER_XY, radius - SPINDLE_LEAD_IN), SPINDLE_TOP),
    ])
    # A continuous D-flat seats the hub screw and supports the full length
    # on the print bed. The remaining round surface runs in both journals.
    x, y = IDLER_XY
    cut(
        spindle,
        box("Wheel set screw flat", x + SPINDLE_FLAT_X, x + 3,
            y - 3, y + 3, SPINDLE_BOTTOM - 0.2, SPINDLE_TOP + 0.2),
    )
    return spindle


def drive_hardware():
    """Installed drive geometry for checks, illustrations and fit references."""
    mechanism = {
        "worm_center": Vector((WORM_X, WORM_Y - 2.5, 0)),
        "idler_center": Vector((*IDLER_XY, 0)),
        "shaft_angle_deg": -90,
        "shaft_direction": Vector((0, -1, 0)),
        "gear_direction": Vector((-1, 0, 0)),
    }
    worm = create_camera_worm(mechanism)
    worm.data.transform(Matrix.Translation((0, 0, WORM_Z - camera_worm_center_z())))
    # The reference helix from the field case extends half a thread beyond
    # its nominal end. Face it to length before adding the thrust washer.
    cut(
        worm,
        box(
            "Finished worm end",
            WORM_X - 6,
            WORM_X + 6,
            WORM_Y + 7.5,
            WORM_Y + 9,
            WORM_Z - 6,
            WORM_Z + 6,
        ),
    )
    wheel = worm_wheel_reference()
    shaft = worm_axis_cylinder("Input shaft", 2, SHAFT_FRONT, SHAFT_BACK)
    spindle = build_pinion_shaft()
    # Schematic hub screw without threads. Its inner face bears on the flat.
    screw = wheel_radial_cylinder("Wheel set screw", 1.25, SPINDLE_FLAT_X, 4.75)
    cut(screw, wheel_radial_cylinder("Hex socket", 0.72, 3.65, 4.95, sides=6))
    screw.matrix_world = Matrix.Translation((*IDLER_XY, 0))
    parts = {
        "worm": worm,
        "wheel": wheel,
        "wheel_screw": screw,
        "input_shaft": shaft,
        "idler_spindle": spindle,
    }
    for name, y0 in (("front_thrust", WORM_Y - 13.0), ("rear_thrust", WORM_Y + 7.5)):
        washer = worm_axis_cylinder(name, 3.9, y0, y0 + 0.5)
        cut(washer, worm_axis_cylinder("Washer bore", 2.1, y0 - 0.1, y0 + 0.6))
        parts[name] = washer
    seal = worm_axis_cylinder("Rotary lip seal", 5, PORT_FACE + 0.04, PORT_FACE + 4.04)
    cut(seal, worm_axis_cylinder("Seal lip", 2, PORT_FACE - 0.1, PORT_FACE + 4.2))
    parts["shaft_seal"] = seal
    return parts


def add_scene_drive_hardware(parts):
    """Keep the installed drive visible, reusing its printable shaft objects."""
    previous = bpy.data.collections.get(DRIVE_COLLECTION)
    if previous is not None:
        bpy.data.collections.remove(previous)
    collection = bpy.data.collections.new(DRIVE_COLLECTION)
    bpy.context.scene.collection.children.link(collection)
    hardware = drive_hardware()
    # Reuse both printable objects so each axis has only one installed shaft.
    for key, name in (("input_shaft", "worm_shaft_reference"),
                      ("idler_spindle", "pinion_shaft")):
        bpy.data.objects.remove(hardware[key], do_unlink=True)
        hardware[key] = parts[name]
    names = {
        "worm": "Purchased Worm - Reference",
        "wheel": "Purchased Worm Wheel (Pinion) - Reference",
        "wheel_screw": "Wheel Set Screw - Reference",
        "front_thrust": "Front Thrust Washer - Reference",
        "rear_thrust": "Rear Thrust Washer - Reference",
        "shaft_seal": "Rotary Shaft Seal - Reference",
    }
    for key, obj in hardware.items():
        if key in names:
            obj.name = names[key]
        obj["sports_drive_key"] = key
        obj.color = ((0.78, 0.55, 0.22, 1) if key in ("worm", "wheel")
                     else (0.08, 0.40, 0.44, 1) if key == "idler_spindle"
                     else (0.12, 0.14, 0.16, 1) if key == "shaft_seal"
                     else (0.55, 0.60, 0.65, 1))
        for parent in tuple(obj.users_collection):
            parent.objects.unlink(obj)
        collection.objects.link(obj)
        obj.hide_viewport = obj.hide_render = False
        obj.hide_set(False)
    return hardware


def scene_drive_hardware():
    """Return the same installed objects used by the viewport and fit checks."""
    collection = bpy.data.collections[DRIVE_COLLECTION]
    return {obj["sports_drive_key"]: obj for obj in collection.objects}


def teeth(count, centers, module=MODULE):
    pitch = module * count / 2
    pressure = math.radians(20)
    base = pitch * math.cos(pressure)
    root, tip = pitch - 1.25 * module, pitch + module
    # Remove 0.12 mm from each tooth at the pitch circle for FDM backlash.
    half = math.pi / (2 * count) - 0.06 / pitch
    contour = []
    for center in centers:
        flank = []
        for r in [root] + [
            max(base, root) + (tip - max(base, root)) * i / 6 for i in range(1, 7)
        ]:
            a = math.acos(min(1, base / r))
            flank.append((r, half + math.tan(pressure) - pressure - (math.tan(a) - a)))
        for r, t in [(r, -t) for r, t in flank] + flank[::-1]:
            contour.append((r * math.cos(center + t), r * math.sin(center + t)))
    return contour


def wheel_radial_cylinder(name, radius, x0, x1, sides=48):
    obj = cylinder(name, (0, 0), radius, x0, x1, sides=sides)
    obj.data.transform(
        Matrix.Translation((0, 0, WHEEL_SCREW_Z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    )
    return obj


def worm_wheel_reference():
    # Illustrate the purchased wheel with the mating lead across its face.
    # Set a tooth (not a gap) at the pitch point of the right-hand worm.
    centers = [i * math.tau / WORM_WHEEL_TEETH for i in range(WORM_WHEEL_TEETH)]
    rings = []
    for i in range(13):
        h = -3 + 0.5 * i
        twist = -math.atan2(h, 4.5) / WORM_WHEEL_TEETH
        contour = teeth(WORM_WHEEL_TEETH, [a + twist for a in centers])
        rings.append((contour, WORM_Z + h))
    wheel = loft("Purchased 30-tooth worm wheel", rings)
    fuse(wheel, cylinder("Wheel hub", (0, 0), 5, WORM_Z + 2.9, WHEEL_Z + 12))
    cut(wheel, cylinder("Measured wheel bore", (0, 0), WHEEL_BORE_DIAMETER / 2,
                        WHEEL_Z - 0.1, WHEEL_Z + 12.1))
    cut(wheel, wheel_radial_cylinder("Set screw bore", 1.27, 0, 5.2))
    wheel.matrix_world = Matrix.Translation((*IDLER_XY, 0))
    return wheel


def sector_contour():
    """Trapezoidal flanks centered on a space, to clear the wheel's tooth."""
    pitch = MODULE * STAGE_TEETH / 2
    root = pitch - 1.25 * MODULE - SECTOR_MESH_BACKOFF
    tip = pitch + SECTOR_ADDENDUM - SECTOR_MESH_BACKOFF
    step = math.tau / STAGE_TEETH
    slack = SECTOR_BACKLASH / pitch
    half_root = (step * SECTOR_ROOT_FRACTION - slack) / 2
    half_tip = (step * SECTOR_TIP_FRACTION - slack) / 2
    center = math.pi - math.radians(CAMERA_YAWS[1])
    contour = []
    for index in range(-SECTOR_SPAN, SECTOR_SPAN):
        middle = center + (index + 0.5) * step
        for radius, half in (
            (root, -half_root),
            (tip, -half_tip),
            (tip, half_tip),
            (root, half_root),
        ):
            contour.append(
                (radius * math.cos(middle + half), radius * math.sin(middle + half))
            )
    return contour


def build_turntable():
    stage = cylinder("Rotary stage", (0, 0), 14, STAGE_Z, FOOT_BOTTOM, sides=72)
    contour = sector_contour()
    fuse(
        stage,
        polygon_prism_z("Sector web", [(0, 0)] + contour, STAGE_Z, FOOT_BOTTOM),
    )
    # Stand the teeth up to the brass tooth band on a rim outboard of the
    # camera foot. The web beneath it carries the mesh load into the hub.
    # Rebuild the span the contour covers rather than recovering it with
    # atan2, which would wrap once the sector reaches past half a turn.
    step = math.tau / STAGE_TEETH
    reach = (SECTOR_SPAN - 0.5) * step + (step * SECTOR_ROOT_FRACTION) / 2
    center = math.pi - math.radians(CAMERA_YAWS[1])
    inner = [
        (SECTOR_RIM_INNER * math.cos(a), SECTOR_RIM_INNER * math.sin(a))
        for a in (center + reach - 2 * reach * i / 48 for i in range(49))
    ]
    fuse(
        stage,
        polygon_prism_z("Sector rim", contour + inner, FOOT_BOTTOM, SECTOR_TOP),
    )
    fuse(stage, box("Stop ear", -7.7, 7.7, 8, 18.0, STAGE_Z, FOOT_BOTTOM))
    cut(stage, clamp_slot())
    cut(
        stage,
        cylinder("Journal clearance", (0, 0), 4.04, STAGE_Z - 0.5, PIVOT_POST_TOP + 0.5),
    )
    for xy in CARTRIDGE_BOLTS:
        fuse(
            stage,
            cylinder(
                "Cartridge boss", xy, CARTRIDGE_BOSS_RADIUS, FOOT_BOTTOM - 0.2, CARTRIDGE_BOSS_TOP
            ),
        )
    for xy in CARTRIDGE_BOLTS:
        # One tool: the insert pocket, a 45 degree step up to the screw
        # clearance so the slicer does not pack the pocket with support,
        # then the clearance itself.
        cut(
            stage,
            loft(
                "Cartridge bolt and insert",
                [
                    (ring(xy, M3_INSERT_PILOT / 2), STAGE_Z - 0.4),
                    (ring(xy, M3_INSERT_PILOT / 2), CARTRIDGE_BOSS_TOP - 0.75),
                    (ring(xy, M3_CLEARANCE / 2), CARTRIDGE_BOSS_TOP - 0.40),
                    (ring(xy, M3_CLEARANCE / 2), CARTRIDGE_BOSS_TOP + 0.4),
                ],
            ),
        )
    stage.matrix_world = camera_transform(1)
    return stage


def build_yaw_retainer():
    """Stationary cap: wide retaining lip, tapered neck, ordinary M3 hardware."""
    cap = cylinder("Turntable retaining lip", (0, 0), PIVOT_RETAINER_RADIUS,
                   PIVOT_POST_TOP, PIVOT_RETAINER_LIP_TOP, sides=72)
    fuse(cap, loft("Retainer neck", [
        (ring((0, 0), 3.85), PIVOT_RETAINER_LIP_TOP - 0.1),
        (ring((0, 0), PIVOT_RETAINER_NECK_RADIUS), 9.15),
        (ring((0, 0), PIVOT_RETAINER_NECK_RADIUS), PIVOT_RETAINER_TOP),
    ]))
    cut(cap, cylinder("Retainer screw clearance", (0, 0), M3_CLEARANCE / 2,
                      PIVOT_POST_TOP - 0.5, PIVOT_RETAINER_TOP + 0.5))
    cap.matrix_world = camera_transform(1)
    return cap


def build_carrier(index):
    carrier = cross_section(
        "Camera frame",
        (
            (-18, 7),
            (18, 7),
            (21, 10),
            (21, 46),
            (18, 49),
            (-18, 49),
            (-21, 46),
            (-21, 10),
        ),
        -12,
        -8,
    )
    foot = (
        (-19, -12),
        (19, -12),
        (19, -7),
        (7, 12),
        (7, 24),
        (-7, 24),
        (-7, 12),
        (-19, -7),
    )
    fuse(carrier, polygon_prism_z("Carrier foot", foot, FOOT_BOTTOM, FOOT_BOTTOM + 4.8))
    # Carry the load beneath the PCB and outside the turntable. These ribs
    # run from the camera face across the thin section under the board.
    for sign in (-1, 1):
        x0, x1 = sorted((sign * 11.5, sign * 18.5))
        rib = box("Under-board rib", x0, x1, -11.5, 0.3, 4.7, 7.6)
        if index:
            cut(rib, cylinder("Turntable clearance", (0, 0), 14.5, 4, FOOT_BOTTOM + 0.3))
        fuse(carrier, rib)
        # Open the whole side behind each lower post to a nut driver.
        x0, x1 = sorted((sign * 13.6, sign * 23))
        cut(carrier, box("Lower screw access", x0, x1, -6.05, 25, 7.65, 14))
    cut(carrier, box("PCB lower edge", -20, 20, -6.05, -3.35, 8.55, 13))
    cut(carrier, lens_cylinder("Motor body clearance", 17.8, -13, -5.1))
    # Insert the populated board just above the foot, then lower it onto its seats.
    cut(carrier, box("M12 holder clearance", -11.6, 11.6, -13, -5.1, 28, 43.1))
    cut(carrier, box("B0251 board edge clearance", -12.8, 12.8, -13,
                     CAMERA_BOARD_BACK + 0.2, CAMERA_Z - 7.25, CAMERA_Z + 17.9))
    for x in (-CAMERA_PITCH / 2, CAMERA_PITCH / 2):
        for z in (CAMERA_Z - CAMERA_PITCH / 2, CAMERA_Z + CAMERA_PITCH / 2):
            post = cylinder("Housing nut seat", (x, z), 2.65, 5.6, 8.35)
            post.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            fuse(carrier, post)
            bore = cylinder("M2 PCB screw", (x, z), 1.15, 4.5, 13)
            bore.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            cut(carrier, bore)
    # Separate B0251 board mounting from the weather-housing screws. The
    # rear bridge clears the source CAD's electronics; four seats support
    # the PCB's back face on its 21 x 12.5 mm mounting pattern.
    for sign in (-1, 1):
        x0, x1 = sorted((sign * 13.8, sign * 21))
        fuse(carrier, box("Board bridge side", x0, x1, -10.7, CAMERA_MOUNT_BACK,
                          CAMERA_Z - 7.5, CAMERA_Z + 10.1))
    for dz in (-4.98, 7.52):
        z = CAMERA_Z + dz
        fuse(carrier, box("Rear PCB bridge", -20, 20, -5.5, CAMERA_MOUNT_BACK, z - 2.5, z + 2.5))
    for x, dz in PCB_HOLES:
        z = CAMERA_Z + dz
        seat = loft("B0251 PCB seat", [
            (ring((x, z), 2.4), 5.0),
            (ring((x, z), 2.4), 5.1),
            (ring((x, z), 1.65), 5.9),
            (ring((x, z), 1.65), -CAMERA_BOARD_BACK),
        ])
        seat.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        fuse(carrier, seat)
        bore = cylinder("B0251 M2 clearance", (x, z), 1.15, -CAMERA_MOUNT_BACK - 0.5,
                        -CAMERA_BOARD_Y + 0.5)
        bore.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        cut(carrier, bore)
        # Rear-inserted M2 x 8 flat heads leave the vertical M3 carrier tool
        # paths clear. Nuts go on the lens side before the weather housing.
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=1.12, radius2=2.1,
            depth=0.98, rotation=(-math.pi / 2, 0, 0),
            location=(x, CAMERA_MOUNT_BACK - 0.49, z))
        cut(carrier, bpy.context.object)
    if index == 1:
        # Clear the stage pivot and travel stop, leaving two mounting toes.
        cut(
            carrier,
            cylinder(
                "Pivot washer relief", (0, 0), 6.35, FOOT_BOTTOM - 0.5, FOOT_BOTTOM + 6
            ),
        )
        cut(
            carrier,
            box("Open fork", -5.8, 5.8, -3.5, 25, FOOT_BOTTOM - 1, FOOT_BOTTOM + 6),
        )
        cut(
            carrier,
            box(
                "Shorten rotating foot",
                -25,
                25,
                8.2,
                25,
                FOOT_BOTTOM - 1,
                FOOT_BOTTOM + 6,
            ),
        )
        for xy in CARTRIDGE_BOLTS:
            # The foot counterbores over the turntable's insert bosses. Its
            # roof prints as a sideways bore, so give it a 45 degree crown.
            cut(
                carrier,
                teardrop(
                    "Cartridge boss socket",
                    xy,
                    CARTRIDGE_BOSS_RADIUS + CARTRIDGE_BOSS_CLEARANCE,
                    FOOT_BOTTOM - 0.5,
                    CARTRIDGE_BOSS_TOP + 0.2,
                    math.pi / 2,
                ),
            )
            cut(
                carrier,
                cylinder(
                    "M3 cartridge bolt",
                    xy,
                    M3_CLEARANCE / 2,
                    FOOT_BOTTOM - 1,
                    FOOT_BOTTOM + 6,
                ),
            )
    else:
        for y in (0, CLAMP_RADIUS):
            cut(
                carrier,
                cylinder(
                    "Fixed mount bolt", (0, y), 1.7, FOOT_BOTTOM - 1, FOOT_BOTTOM + 6
                ),
            )
    cut(carrier, box("Housing flange seat", -25, 25, -13, -10.8, 0, 54))
    carrier.matrix_world = camera_transform(index)
    return carrier


def build_assembly():
    # Inspection often leaves the hardware collection active. Build into the
    # scene root so replacing that collection cannot orphan the new case parts.
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection
    # Run Script must also replace objects hidden during an earlier inspection.
    for obj in tuple(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    parts = (
        build_base(),
        build_band(),
        build_lid(),
        build_hatch(),
        build_io_plate(),
        build_turntable(),
        build_yaw_retainer(),
        build_idler_cap(),
        build_front_knob(),
        build_carrier(0),
        build_carrier(1),
        build_lens_housing(0),
        build_lens_housing(1),
        build_boot(0),
        build_boot(1),
        worm_axis_cylinder("REFERENCE ONLY - replace with steel shaft", 2, SHAFT_FRONT, SHAFT_BACK),
        build_pinion_shaft(),
    )
    parts += (build_lid_inlay(parts[2], TOP, cut, fuse),)
    for obj, name in zip(parts, PARTS, strict=True):
        obj.name = name.replace("_", " ").title()
        rgb = FILAMENT_COLORS[filament_slot(name) - 1].lstrip('#')
        rgba = tuple(int(rgb[i:i+2], 16) / 255 for i in (0, 2, 4)) + (1,)
        material = bpy.data.materials.get(rgb) or bpy.data.materials.new(rgb)
        material.diffuse_color = rgba
        obj.data.materials.clear()
        obj.data.materials.append(material)
        obj.color = rgba
    parts = dict(zip(PARTS, parts))
    add_scene_drive_hardware(parts)
    add_camera_modules(parts, board_y=CAMERA_BOARD_Y, center_z=CAMERA_Z,
                       create_mesh=create_mesh_object)
    return parts


def export_stl(obj, path, orientation, frame=None):
    world = obj.matrix_world.copy()
    try:
        obj.matrix_world = orientation
        points = [orientation @ vertex.co for vertex in (frame or obj).data.vertices]
        center = [
            sum((min(p[i] for p in points), max(p[i] for p in points))) / 2
            for i in (0, 1)
        ]
        obj.location -= Vector((*center, min(p.z for p in points)))
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        if hasattr(bpy.ops.wm, "stl_export"):
            bpy.ops.wm.stl_export(filepath=str(path), export_selected_objects=True)
        else:
            bpy.ops.export_mesh.stl(filepath=str(path), use_selection=True)
    finally:
        obj.matrix_world = world


def validate_printable(obj, path, *, allow_islands=False):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    try:
        if any(not edge.is_manifold or not edge.is_contiguous for edge in bm.edges):
            raise ValueError(
                f"{obj.name} contains open or inconsistently oriented edges"
            )
        if bm.calc_volume(signed=True) <= 0:
            raise ValueError(f"{obj.name} must enclose positive volume")
    finally:
        bm.free()
    vertices, faces = stl_payload(path)
    edges = {}
    for face in faces:
        for a, b in zip(face, (*face[1:], face[0])):
            edge = (min(a, b), max(a, b))
            edges[edge] = edges.get(edge, 0) + 1
    if not vertices or any(count != 2 for count in edges.values()):
        raise ValueError(f"Exported mesh is not watertight: {path.name}")
    connected = {0}
    pending = [0]
    neighbors = [set() for _ in vertices]
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    while pending:
        for node in neighbors[pending.pop()] - connected:
            connected.add(node)
            pending.append(node)
    if not allow_islands and len(connected) != len(vertices):
        raise ValueError(f"Exported mesh contains disconnected pieces: {path.name}")


def configure_print_project(project):
    # Preset labels alone do not carry their speeds, cooling, temperatures or
    # printer start/end code. Embed the validated P1S/PETG-HF settings snapshot.
    profile = json.loads((HERE / "bambu_p1s_petg_hf.json").read_text())
    with zipfile.ZipFile(project) as archive:
        members = {info.filename: archive.read(info) for info in archive.infolist()}
    members["Metadata/project_settings.config"] = json.dumps(profile).encode()
    settings = ET.fromstring(members["Metadata/model_settings.config"])
    for obj in settings.findall("object"):
        name = obj.find("metadata[@key='name']").get("value")
        obj.find("metadata[@key='extruder']").set('value', str(filament_slot(name.replace(' ', '_'))))
        for part in obj.findall('part'):
            source = part.find("metadata[@key='source_file']").get('value')
            part.find("metadata[@key='extruder']").set('value', str(filament_slot(Path(source).stem)))
        if name in ("yaw retainer", "pinion shaft"):
            for key, value in (("wall_loops", "4"), ("sparse_infill_density", "100%")):
                ET.SubElement(obj, "metadata", {"key": key, "value": value})
        if name in ("fixed camera carrier", "adjustable camera carrier"):
            ET.SubElement(obj, "metadata", {"key": "wall_loops", "value": "4"})
        if name == "pinion shaft":
            for key, value in (("brim_type", "outer_only"), ("brim_width", "6"),
                               ("enable_support", "0")):
                ET.SubElement(obj, "metadata", {"key": key, "value": value})
    members["Metadata/model_settings.config"] = ET.tostring(settings, encoding="utf-8")
    with zipfile.ZipFile(project, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)


def export_project(parts, directory=GENERATED):
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory, prefix=".print-build-") as temp:
        stage = Path(temp)
        stls = []
        for name, obj in parts.items():
            angle = (
                math.pi / 2
                if name.endswith("camera_carrier") or name in ("front_knob", "worm_shaft_reference", "pinion_shaft")
                else -math.pi / 2
                if name == "io_plate" or name.endswith(("tpu_boot", "lens_housing"))
                else math.pi
                if name in ("lid", "lid_logo_inlay", "access_hatch", "idler_cap")
                else 0
            )
            path = stage / f"{name}.stl"
            # Pinion flat faces +X in the assembly; rotate it onto the bed.
            axis = "Y" if name == "pinion_shaft" else "X"
            export_stl(obj, path, Matrix.Rotation(angle, 4, axis),
                       frame=parts['lid'] if name == 'lid_logo_inlay' else None)
            validate_printable(obj, path, allow_islands=name == 'lid_logo_inlay')
            stls.append(path)
        project = export_print_project(
            stage / "hockeymon_sports_camera.3mf",
            [p for p in stls if p.stem in PRINT_PARTS],
            inlays=lid_inlays(stage),
            bed_size=(256, 256),
            bambu_printer_model="Bambu Lab P1S",
            excluded_corner=(18, 28),
            title="HockeyMON sports camera printable parts",
            tpu_parts=[name for name in parts if name.endswith("tpu_boot")],
            plates=PRINT_PLATES,
        )
        configure_print_project(project)
        validate_print_project(project, [p for p in stls if p.stem in PRINT_PARTS],
                               plates=PRINT_PLATES, inlays=lid_inlays(stage))
        hardware = scene_drive_hardware()
        reference_stls = []
        for name, key, angle in DRIVE_REFERENCES:
            path = stage / f"{name}.stl"
            export_stl(hardware[key], path, Matrix.Rotation(angle, 4, "X"))
            validate_printable(hardware[key], path)
            reference_stls.append(path)
        reference_project = export_print_project(
            stage / "purchased_drive_fit_references.3mf",
            reference_stls,
            bed_size=(256, 256),
            bambu_printer_model="Bambu Lab P1S",
            excluded_corner=(18, 28),
            title="REFERENCE ONLY - nominal purchased worm and wheel fit models",
            plates=DRIVE_REFERENCE_PLATES,
        )
        configure_print_project(reference_project)
        for path in (*stls, project, *reference_stls, reference_project):
            path.replace(directory / path.name)
        (directory / "battery_bar.stl").unlink(missing_ok=True)


def main(directory=GENERATED):
    parts = build_assembly()
    export_project(parts, directory)
    write_diagram(directory / "camera_coverage.svg", PANORAMA_HFOV, CAMERA_YAWS,
                  PANORAMA_VFOV, PUPIL_RECESS_MAX, PUPIL_RADIUS, LENS_FOCUS_ALLOWANCE)
    bpy.ops.object.select_all(action="DESELECT")
    # Save a ready-to-open assembly without changing the user's current file.
    bpy.ops.wm.save_as_mainfile(
        filepath=str(directory / "hockeymon_sports_camera.blend"), copy=True,
    )
    return parts


if __name__ == "__main__":
    main()
