"""Build and verify the expanded field-case exports before replacing the previous kit."""

from argparse import ArgumentParser
from pathlib import Path
import runpy
import shutil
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


def publish_exports(staging, outputs, retired=()):
    # Claim the short publication step across independent Make invocations.
    # Keeping backups outside staging also preserves them if rollback fails.
    previous = outputs[0].parent / ".field-case-previous-exports"
    try:
        previous.mkdir()
    except FileExistsError as error:
        raise RuntimeError(
            f"Another field-case export is publishing, or an interrupted build "
            f"left files to recover in {previous}"
        ) from error
    saved = []
    installed = []
    try:
        for output in (*outputs, *retired):
            if output.is_file() or output.is_symlink():
                output.replace(previous / output.name)
                saved.append(output)
        for output in outputs:
            (staging / output.name).replace(output)
            installed.append(output)
    except BaseException:
        for output in reversed(installed):
            output.unlink()
        for output in reversed(saved):
            (previous / output.name).replace(output)
        previous.rmdir()
        raise
    shutil.rmtree(previous)


def main(outputs, retired=()):
    try:
        from shapely import constrained_delaunay_triangles, geos_version
    except ImportError as error:
        import bpy
        raise RuntimeError(
            f"{bpy.app.binary_path} needs Shapely 2.1+ in its Blender Python. "
            "Install it there or set BLENDER to a configured executable."
        ) from error
    if geos_version < (3, 10, 0):
        raise RuntimeError("Field-case triangulation needs GEOS 3.10+ in Blender's Shapely")

    source = Path(__file__).with_name("mission1_field_case_blender.py")
    with TemporaryDirectory(dir=outputs[0].parent) as directory:
        model = runpy.run_path(str(source), init_globals={
            "EXPORT_STL": True,
            "EXPORT_DIRECTORY": directory,
            "BUILD_REFERENCE_MOCKUPS": True,
        })
        model["build_mission1_field_case"]()
        staging = Path(directory)
        for output in outputs:
            verify_export(staging / output.name)
        publish_exports(staging, outputs, retired)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("outputs", nargs="+", type=Path)
    parser.add_argument("--retire", nargs="+", type=Path, default=())
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    main(args.outputs, args.retire)
