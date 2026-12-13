"""Compare the delivered post STL with the original case's shaft and collar."""
from pathlib import Path
import tempfile

from mathutils import Vector

HERE = Path(__file__).resolve().parent


def load_model(path):
    model = {"__name__": "post_regression", "__file__": str(path)}
    exec(compile(path.read_bytes(), str(path), "exec"), model)
    return model


small = load_model(HERE / "hockeymon_small_camera_case_blender.py")
original = load_model(HERE.parent / "hockeymon-camera-case" / "hockeymom_cam_case_blender.py")
from print_3mf import stl_payload


def geometry(path):
    vertices, faces = stl_payload(path)
    points = {tuple(round(value, 3) for value in vertex) for vertex in vertices}
    volume = abs(sum(Vector(vertices[a]).dot(Vector(vertices[b]).cross(Vector(vertices[c])))
                     for a, b, c in faces) / 6)
    return points, volume


if small["camera_idler_uses_direct_purchased_wheel"]():
    original["clear_scene"]()
    shaft = original["create_idler_shaft_reference"]({"idler_center": Vector((0, 0, 0))})
    original["validate_object"](shaft)
    with tempfile.TemporaryDirectory() as temporary:
        reference = Path(temporary) / "original_post.stl"
        original["export_single_stl"](reference, shaft, print_face_down=True)
        actual = HERE / small["CAMERA_IDLER_POST_STL_NAME"]
        # Coplanar caps can triangulate differently after the assembly build.
        # Compare their complete vertex geometry and enclosed volume instead.
        actual_points, actual_volume = geometry(actual)
        original_points, original_volume = geometry(reference)
        assert actual_points == original_points, "Post differs from original shaft/collar"
        assert abs(actual_volume - original_volume) < 0.001
    vertices, _ = stl_payload(actual)
    low, high = min(v[2] for v in vertices), max(v[2] for v in vertices)
    assert abs(low) < 0.001
    foot = [v for v in vertices if v[2] < 0.001]
    tip = [v for v in vertices if v[2] > high - 0.001]
    assert abs(max(v[0] for v in foot) - min(v[0] for v in foot) - 8.0) < 0.001
    assert abs(max(v[0] for v in tip) - min(v[0] for v in tip) - 4.0) < 0.001
    print(f"PINION_POST_REGRESSION PASS exact original mesh, 4 mm shaft, 8 mm collar on bed, length={high:.3f} mm")
else:
    print("PINION_POST_REGRESSION SKIP legacy pinion requires a metal shaft with a local flat")
