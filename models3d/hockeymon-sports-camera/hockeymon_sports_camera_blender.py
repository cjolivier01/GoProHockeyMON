"""Build the low-profile HockeyMON IMX477 enclosure in Blender (millimeters)."""

import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
GENERATED = HERE / "generated"
sys.path[:0] = [str(HERE.parent / name) for name in ("hockeymon-camera-case", "common")]
from hockeymom_cam_case_blender import apply_boolean, polygon_prism_z
from print_3mf import export_print_project, stl_payload

FLOOR = 3.4
WALL = 3.2
RIM = 51.0
LID = 3.0
BODY = (
    (-28, -101),
    (28, -101),
    (102, -49.2),
    (102, 79),
    (94, 87),
    (-94, 87),
    (-102, 79),
    (-102, -49.2),
)
LID_SCREWS = ((0, -95), (96, -39), (95, 77), (15, 81.5), (-96.5, 74), (-96, -39))

# Arducam B0249. Local +Y points toward the rear of each module.
CAMERA_PIVOTS = ((-46, -65), (46, -65))
CAMERA_YAWS = (-35, 35)
YAW_TRAVEL = 12
CAMERA_Z = 28.0
CAMERA_BOARD_Y = -5.6
CAMERA_PITCH = 34.0
LENS_KEEP_OUT_RADIUS = 16.5
LENS_FACE_Y = -37.0
FOOT_BOTTOM = 7.0
CLAMP_RADIUS = 18.0
EYE_WIDTH = 48.0
EYE_HEIGHT = 39.0

# P3768 A04 fabrication drill coordinates, measured from the PCB's left/I/O
# edges in NVIDIA's top view. Use the four developer-kit stand holes.
BOARD_RIGHT = 6.0
BOARD_REAR = 64.0
BOARD_XY = (BOARD_RIGHT - 100, BOARD_RIGHT, BOARD_REAR - 79, BOARD_REAR)
BOARD_Z = 10.6
BOARD_HOLES = tuple(
    (BOARD_RIGHT - x, BOARD_REAR - y) for x in (4.0, 90.0) for y in (17.0, 75.0)
)
FAN_XY = (BOARD_RIGHT - 46, BOARD_REAR - 59)
SINK_TOP = 40.0

# INIU P62-E1 upper published envelope (ports face the rear).
PACK = (19.5, 90.5, -44.0, 66.0, 4.6, 33.6)
PACK_SCREWS = (14.0, 94.8)
PACK_BAR_Y = 39.0
PACK_BAR_Z = 34.9
TRIPOD_Y = -39.0

PARTS = (
    "base",
    "lid",
    "fixed_camera_carrier",
    "adjustable_camera_carrier",
    "battery_bar",
)


def box(name, x0, x1, y0, y1, z0, z1):
    return polygon_prism_z(name, ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), z0, z1)


def cylinder(name, xy, radius, z0, z1, sides=48, phase=0):
    loop = [
        (
            xy[0] + radius * math.cos(phase + math.tau * i / sides),
            xy[1] + radius * math.sin(phase + math.tau * i / sides),
        )
        for i in range(sides)
    ]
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


def camera_eye(index):
    half_w, half_h = EYE_WIDTH / 2, EYE_HEIGHT / 2
    chamfer = 7.0
    profile = (
        (-half_w + chamfer, CAMERA_Z - half_h),
        (half_w - chamfer, CAMERA_Z - half_h),
        (half_w, CAMERA_Z - half_h + chamfer),
        (half_w, CAMERA_Z + half_h - chamfer),
        (half_w - chamfer, CAMERA_Z + half_h),
        (-half_w + chamfer, CAMERA_Z + half_h),
        (-half_w, CAMERA_Z + half_h - chamfer),
        (-half_w, CAMERA_Z - half_h + chamfer),
    )
    eye = cross_section("Chamfered lens eye", profile, -40, -11.5)
    eye.matrix_world = camera_transform(index)
    return eye


def build_base():
    base = polygon_prism_z("Base", BODY, 0, RIM)
    cut(base, polygon_prism_z("Interior", inset(BODY, WALL), FLOOR, RIM + 1))
    for index, pivot in enumerate(CAMERA_PIVOTS):
        cut(base, camera_eye(index))
        clamp = camera_transform(index) @ Vector((0, CLAMP_RADIUS, 0))
        receiver(base, "Carrier pivot", pivot, 5.5, FOOT_BOTTOM, 4.1, 5.2)
        receiver(base, "Carrier clamp", clamp.xy, 4.5, FOOT_BOTTOM, 4.1, 5.2)
    for xy in BOARD_HOLES:
        receiver(base, "P3768 standoff", xy, 3.9, BOARD_Z, 3.5, 6.2)
    for xy in LID_SCREWS:
        receiver(base, "Lid post", xy, 5.2, RIM, 4.1, 8.2)

    # Keep the rear I/O row accessible, including the barrel jack nearest the pack.
    cut(base, box("Rear I/O and DC access", -93, 9.5, 81.5, 88, 8.1, RIM + 1))
    for y in (-9, 1, 11, 21, 31):
        cut(base, box("Heatsink side exhaust", -103, -97, y - 2.4, y + 2.4, 23, 37))

    x0, x1, y0, y1, _, _ = PACK
    for x in (x0 + 8, x1 - 8):
        fuse(
            base,
            box("Battery rest", x - 3, x + 3, y0 + 3, y1 - 3, FLOOR - 0.3, PACK[4]),
        )
    for y in (y0 - 2.4, y1 + 0.8):
        for x in (x0 + 1, x1 - 6):
            fuse(base, box("Battery end stop", x, x + 5, y, y + 1.6, FLOOR - 0.3, 11.5))
    for x in (x0 - 2.5, x1 + 0.8):
        fuse(
            base,
            box("Battery side guide", x, x + 1.7, y0 + 4, y1 - 3, FLOOR - 0.3, 11.5),
        )
    for x in PACK_SCREWS:
        receiver(base, "Battery bar post", (x, PACK_BAR_Y), 3.5, PACK_BAR_Z, 4.1, 7.0)

    # Two low crossbars hold loose power/CSI slack down with a small cable tie.
    for x, y in ((10, -30), (16, 75)):
        fuse(
            base, box("Cable tie bridge", x - 5, x + 5, y - 3, y + 3, FLOOR - 0.3, 11.0)
        )
        cut(base, box("Cable tie tunnel", x - 2.2, x + 2.2, y - 4, y + 4, 5.0, 8.5))

    tripod = (0, TRIPOD_Y)
    fuse(
        base,
        cylinder(
            "Tripod load pad", tripod, 16.5, FLOOR - 0.3, 11.5, phase=math.tau / 96
        ),
    )
    cut(base, cylinder("Tripod stud through bore", tripod, 3.45, -1, 13))
    cut(
        base,
        cylinder("Captive 1/4-20 nut", tripod, 11.5 / math.sqrt(3), 5.2, 12, sides=6),
    )
    return base


def build_lid():
    lid = polygon_prism_z("Lid", BODY, RIM, RIM + LID)
    for x in (-94.5, 94.5):
        for y in (-27, 59):
            fuse(
                lid,
                box("Locating tab", x - 3.9, x + 3.9, y - 4, y + 4, RIM - 2, RIM + 0.3),
            )
    for x, y in LID_SCREWS:
        cut(lid, cylinder("Lid screw clearance", (x, y), 1.7, RIM - 1, RIM + LID + 1))
        bpy.ops.mesh.primitive_cone_add(
            vertices=48,
            radius1=1.6,
            radius2=3.3,
            depth=1.7,
            location=(x, y, RIM + LID - 0.73),
        )
        cut(lid, bpy.context.object)
    x, y = FAN_XY
    for index in range(-4, 5):
        dx = index * 4.7
        half_length = math.sqrt(23**2 - dx**2)
        cut(
            lid,
            box(
                "Fan intake slot",
                x + dx - 1.45,
                x + dx + 1.45,
                y - half_length,
                y + half_length,
                RIM - 1,
                RIM + LID + 1,
            ),
        )
    return lid


def clamp_slot():
    # Round-capped arc. With a 3 mm screw in the 3.7 mm slot the clearance
    # at each end adds about 1.1 degrees to the centerline travel.
    limit = math.radians(YAW_TRAVEL - 0.87)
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
        "Yaw clamp slot", list(reversed(loop)), FOOT_BOTTOM - 1, FOOT_BOTTOM + 7
    )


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
    cut(carrier, lens_cylinder("CS mount access", 17.8, -13, -5.1))
    for x in (-CAMERA_PITCH / 2, CAMERA_PITCH / 2):
        for z in (CAMERA_Z - CAMERA_PITCH / 2, CAMERA_Z + CAMERA_PITCH / 2):
            post = cylinder("PCB seat", (x, z), 2.65, -CAMERA_BOARD_Y, 8.35)
            post.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            fuse(carrier, post)
            bore = cylinder("M2 PCB screw", (x, z), 1.15, 4.5, 13)
            bore.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
            cut(carrier, bore)
    cut(carrier, cylinder("Pivot bore", (0, 0), 1.7, FOOT_BOTTOM - 1, FOOT_BOTTOM + 6))
    lock = (
        clamp_slot()
        if index
        else cylinder(
            "Fixed yaw bore", (0, CLAMP_RADIUS), 1.7, FOOT_BOTTOM - 1, FOOT_BOTTOM + 6
        )
    )
    cut(carrier, lock)
    carrier.matrix_world = camera_transform(index)
    return carrier


def build_battery_bar():
    left, right = PACK_SCREWS
    bar = box(
        "Battery bar",
        left - 3.4,
        right + 3.4,
        PACK_BAR_Y - 7,
        PACK_BAR_Y + 7,
        PACK_BAR_Z,
        PACK_BAR_Z + 4,
    )
    for x in PACK_SCREWS:
        cut(
            bar,
            cylinder(
                "Battery bar screw clearance",
                (x, PACK_BAR_Y),
                1.75,
                PACK_BAR_Z - 1,
                PACK_BAR_Z + 5,
            ),
        )
    return bar


def build_assembly():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    parts = (
        build_base(),
        build_lid(),
        build_carrier(0),
        build_carrier(1),
        build_battery_bar(),
    )
    for obj, name in zip(parts, PARTS):
        obj.name = name.replace("_", " ").title()
    return dict(zip(PARTS, parts))


def export_stl(obj, path, orientation):
    world = obj.matrix_world.copy()
    try:
        obj.matrix_world = orientation
        points = [orientation @ vertex.co for vertex in obj.data.vertices]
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


def validate_printable(obj, path):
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
    if len(connected) != len(vertices):
        raise ValueError(f"Exported mesh contains disconnected pieces: {path.name}")


def export_project(parts, directory=GENERATED):
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory, prefix=".print-build-") as temp:
        stage = Path(temp)
        stls = []
        for name, obj in parts.items():
            angle = (
                math.pi / 2
                if name.endswith("camera_carrier")
                else math.pi
                if name == "lid"
                else 0
            )
            path = stage / f"{name}.stl"
            export_stl(obj, path, Matrix.Rotation(angle, 4, "X"))
            validate_printable(obj, path)
            stls.append(path)
        project = export_print_project(
            stage / "hockeymon_sports_camera.3mf",
            stls,
            title="HockeyMON sports camera printable parts",
        )
        for path in (*stls, project):
            path.replace(directory / path.name)


if __name__ == "__main__":
    export_project(build_assembly())
