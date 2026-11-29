"""Build and verify the expanded field-case exports before replacing the previous kit."""

from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def verify_export(path):
    if path.suffix == ".stl":
        with path.open("rb") as stream:
            header = stream.read(84)
        triangles = int.from_bytes(header[80:84], "little")
        if not triangles or path.stat().st_size != 84 + 50 * triangles:
            raise ValueError(f"Invalid binary STL: {path}")
    else:
        with ZipFile(path) as archive:
            bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"Corrupt 3MF member: {bad_member}")


def main(outputs):
    try:
        from shapely import constrained_delaunay_triangles
    except ImportError as error:
        import bpy
        raise RuntimeError(
            f"{bpy.app.binary_path} needs Shapely 2.1+ in its Blender Python. "
            "Install it there or set BLENDER to a configured executable."
        ) from error

    source = Path(__file__).with_name("mission1_field_case_blender.py")
    with TemporaryDirectory(dir=outputs[0].parent) as directory:
        model = runpy.run_path(str(source), init_globals={
            "EXPORT_STL": True,
            "EXPORT_DIRECTORY": directory,
            "BUILD_REFERENCE_MOCKUPS": True,
        })
        model["build_mission1_field_case"]()
        for output in outputs:
            verify_export(Path(directory) / output.name)
        for output in outputs:
            (Path(directory) / output.name).replace(output)


if __name__ == "__main__":
    main([Path(arg) for arg in sys.argv[sys.argv.index("--") + 1:]])
