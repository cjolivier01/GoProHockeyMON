"""Choose between the PATH and user-local Blender installations for model builds."""

import os
from pathlib import Path
import shutil
import subprocess
import sys


def blender_executable(explicit=None):
    if explicit:
        # An absolute path survives the build recipes' changes of directory.
        if os.path.dirname(explicit):
            return os.path.abspath(explicit)
        return os.path.abspath(found) if (found := shutil.which(explicit)) else explicit

    system = shutil.which("blender")
    local = shutil.which(str(Path.home() / "Apps" / "Blender" / "blender"))
    if system and local and not Path(system).samefile(local):
        # Keep PATH precedence whenever its embedded Python can build the full kit.
        probe = (
            "import bpy, numpy; from shapely import constrained_delaunay_triangles; "
            "from shapely.geometry import Polygon; "
            "constrained_delaunay_triangles(Polygon([(0, 0), (1, 0), (0, 1)])); "
            "assert bpy.app.version >= (5, 2, 0)"
        )
        for candidate in (system, local):
            try:
                result = subprocess.run(
                    [candidate, "--background", "--factory-startup",
                     "--python-exit-code", "1", "--python-expr", probe],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            except OSError:
                continue
            if result.returncode == 0:
                return os.path.abspath(candidate)
    # Individual models can still run on an older installation.
    return os.path.abspath(system or local) if system or local else "blender"


if __name__ == "__main__":
    print(blender_executable(sys.argv[1] if len(sys.argv) > 1 else None))
