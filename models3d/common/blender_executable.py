"""Choose between the PATH and user-local Blender installations for model builds."""

from pathlib import Path
import shutil
import subprocess


def default_blender():
    system = shutil.which("blender")
    local = shutil.which(str(Path.home() / "Apps" / "Blender" / "blender"))
    if system and local and not Path(system).samefile(local):
        # Keep PATH precedence whenever its embedded Python can build the full kit.
        probe = (
            "import bpy, numpy; from shapely import constrained_delaunay_triangles; "
            "assert bpy.app.version >= (5, 2, 0)"
        )
        for candidate in (system, local):
            result = subprocess.run(
                [candidate, "--background", "--factory-startup",
                 "--python-exit-code", "1", "--python-expr", probe],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            if result.returncode == 0:
                return candidate
    # Individual models can still run on an older installation.
    return system or local or "blender"


if __name__ == "__main__":
    print(default_blender())
