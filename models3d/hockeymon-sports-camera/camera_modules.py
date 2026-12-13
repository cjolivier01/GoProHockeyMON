"""B0251 vendor board CAD and dimensioned LN056 assembly guides, never prints."""

import gzip
import json
import math
from functools import lru_cache
from pathlib import Path

import bpy
from mathutils import Matrix

COLLECTION = "Purchased Camera Modules"
PCB_THICKNESS = 2.38231934
# Relative to the optical axis, after a 180-degree roll (FFC exits upward).
PCB_BOUNDS = (-12.5, 12.5, -6.98, 16.882)
PCB_HOLES = tuple((x, z) for x in (-10.5, 10.5) for z in (-4.98, 7.52))
SENSOR_FACE = 1.64  # Vendor CAD package face; actual focus is set on the bench.
LENS_FRONT_FROM_PCB = SENSOR_FACE + 22.0
LENS_MAX_RADIUS = 8.6
COLORS = {
    "pcb": (0.04, 0.32, 0.15, 1),
    "mount": (0.035, 0.045, 0.05, 1),
    "sensor": (0.12, 0.15, 0.22, 1),
    "barrel": (0.025, 0.03, 0.035, 1),
    "glass": (0.10, 0.30, 0.45, 1),
    "electronics": (0.38, 0.40, 0.42, 1),
    "connector": (0.76, 0.73, 0.62, 1),
    "ribbon": (0.88, 0.42, 0.04, 1),
}
LENS_SOURCE = "https://www.arducam.com/blog/doc/Arducam_M12_Lens_Kit_for_Pi_HQ_Camera.pdf"


@lru_cache(maxsize=1)
def reference_data():
    with gzip.open(Path(__file__).with_name("b0251_reference.json.gz"), "rt") as stream:
        return json.load(stream)


def revolved_reference(name, profile, create_mesh):
    count = 96
    vertices = [(r * math.cos(i * math.tau / count), r * math.sin(i * math.tau / count), z)
                for r, z in profile for i in range(count)]
    faces = []
    for row in range(len(profile)):
        nxt = (row + 1) % len(profile)
        for i in range(count):
            j = (i + 1) % count
            faces.append((row * count + i, row * count + j, nxt * count + j, nxt * count + i))
    return create_mesh(name, vertices, faces)


def ribbon_reference(board_y, center_z, create_mesh):
    # 22-pin ribbon exits up; bend back at R3 without rotating the sensor 90°.
    y = board_y + 3.6
    path = [(y, center_z + 17.55)]
    path += [(y + 3 - 3 * math.cos(a), center_z + 18 + 3 * math.sin(a))
             for a in [i * math.pi / 24 for i in range(13)]]
    # Stop at the bend. The free cable must turn around the hatch posts on
    # its way to the controller; a straight rear extension would hit a post.
    verts, faces = [], []
    for i, (yy, zz) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dy, dz)
        ny, nz = -dz / length * 0.125, dy / length * 0.125
        verts.extend([(x, yy + sign * ny, zz + sign * nz)
                      for x, sign in ((-5.5, -1), (5.5, -1), (5.5, 1), (-5.5, 1))])
    faces.append((3, 2, 1, 0))
    for row in range(len(path) - 1):
        for i in range(4):
            j = (i + 1) % 4
            faces.append((row * 4 + i, row * 4 + j, (row + 1) * 4 + j, (row + 1) * 4 + i))
    faces.append(tuple(range(len(verts) - 4, len(verts))))
    return create_mesh("Upward CSI ribbon guide", verts, faces)


def add_camera_modules(parts, *, board_y, center_z, create_mesh):
    previous = bpy.data.collections.get(COLLECTION)
    if previous is not None:
        for obj in tuple(previous.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(previous)
    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)
    data = reference_data()
    for index, station in enumerate(("Fixed", "Adjustable")):
        carrier = parts[f"{station.lower()}_camera_carrier"]
        # Vendor XY is the PCB plane; Z=0 is its lens-facing mounting face.
        # Both cameras are rolled 180°, keeping the 4056-pixel axis horizontal.
        local = (Matrix.Translation((0, board_y, center_z))
                 @ Matrix.Rotation(math.pi / 2, 4, "X")
                 @ Matrix.Rotation(math.pi, 4, "Z"))
        objects = {role: create_mesh(role, mesh["vertices"], mesh["triangles"])
                   for role, mesh in data["groups"].items()}
        objects["barrel"] = revolved_reference("LN056 M12 barrel", (
            (6, 4.65), (6, 17.65), (8.6, 17.65), (8.6, 21.65),
            (7.5, 21.65), (4.5, 19.5), (4.5, 4.65)), create_mesh)
        objects["glass"] = revolved_reference("LN056 front glass guide", (
            (0.01, 20), (7.4, 20), (7.4, 21.65), (6.8, 22.2),
            (5.2, 22.9), (2.5, 23.5), (0.01, LENS_FRONT_FROM_PCB)), create_mesh)
        for obj in objects.values():
            obj.data.transform(local)
        objects["ribbon"] = ribbon_reference(board_y, center_z, create_mesh)
        for role, obj in objects.items():
            obj.name = f"B0251 {station} - {role}"
            obj.parent = carrier
            obj.matrix_basis = Matrix.Identity(4)
            for owner in tuple(obj.users_collection):
                owner.objects.unlink(obj)
            collection.objects.link(obj)
            obj["camera_station"] = index
            obj["sports_camera_component"] = role
            obj["reference_only"] = True
            obj["source_url"] = LENS_SOURCE if role in ("barrel", "glass") else data["source_url"]
            obj["reference_note"] = (
                "Dimensioned LN056 envelope / schematic glass; focus position requires bench verification"
                if role in ("barrel", "glass") else
                "Schematic ribbon route, R3 bend; continue to the controller with slack"
                if role == "ribbon" else "Vendor STEP reference; original dimensions retained")
            obj.color = COLORS[role]
            material = bpy.data.materials.get(f"B0251 {role}") or bpy.data.materials.new(f"B0251 {role}")
            material.diffuse_color = obj.color
            obj.data.materials.append(material)
    bpy.context.view_layer.update()


def scene_camera_modules():
    return {(obj["camera_station"], obj["sports_camera_component"]): obj
            for obj in bpy.context.scene.objects if "sports_camera_component" in obj}
