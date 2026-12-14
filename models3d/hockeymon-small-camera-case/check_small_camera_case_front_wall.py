"""Check the exported front skin and reject a watertight wall with a hole."""
import argparse
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from print_3mf import stl_payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=HERE / "hockeymon_small_camera_case_base.stl")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    source = HERE / "hockeymon_small_camera_case_blender.py"
    m = {"__name__": "front_wall_regression", "__file__": str(source)}
    exec(compile(source.read_bytes(), str(source), "exec"), m)
    m["clear_scene"]()
    cameras, footprint = m["resolve_camera_layout"]()
    footprint = m["radially_expand_loop"](footprint, m["CAMERA_CARTRIDGE_SHELL_EXPANSION"])
    footprint, _ = m["resolve_rear_envelope_converged"](footprint, cameras)
    # The default base prints centered in XY. Its front/rear extents match
    # the configured footprint and its left/right extents are symmetric.
    center_x = (min(x for x, _ in footprint) + max(x for x, _ in footprint)) / 2.0
    vertices, faces = stl_payload(args.input)
    base = m["create_mesh_object"]("Exported_Base_Front_Wall",
                                   [(x + center_x, y, z) for x, y, z in vertices], faces)
    m["validate_object"](base)
    m["validate_lower_front_wall"](base, footprint)

    # A 1 mm square through-hole still leaves a valid single closed mesh.
    # The skin witness must reject it on either side of the front wall.
    z = m["BOTTOM_THICKNESS"] + 2.0
    for tangent in (-20.0, 20.0):
        bad = m["duplicate_object"](base, "Base_With_Front_Wall_Hole")
        radius = m["radial_surface_distance"](
            180.0, tangent, m["scale_loop"](footprint, m["body_scale_at_z"](z)),
        )
        center = m["axis_point"](180.0, radius - m["BODY_WALL_THICKNESS"] / 2.0, tangent, z)
        cutter = m["add_beveled_box"]("Injected_Front_Wall_Hole",
            (m["BODY_WALL_THICKNESS"] * 4, 1.0, 1.0), tuple(center), bevel=0)
        m["boolean_difference"](bad, [cutter], solver="MANIFOLD")
        m["validate_object"](bad)
        try:
            m["validate_lower_front_wall"](bad, footprint)
        except RuntimeError as error:
            assert "Lower front wall is open or thinned" in str(error), str(error)
        else:
            raise AssertionError("A watertight base with a front through-hole was accepted")
        finally:
            bpy.data.objects.remove(bad, do_unlink=True)
    print("FRONT_WALL_REGRESSION PASS exported lower front skin is intact; "
          "watertight through-holes on both sides are rejected")


if __name__ == "__main__":
    main()
