"""Render the actual HockeyMON small-case 256 × 256 mm 3MF plates as a labeled PNG."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "mission1-field-case" / "render_3mf_plate_overview.py"
spec = importlib.util.spec_from_file_location("print_plate_overview_shared", SHARED)
overview = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = overview
spec.loader.exec_module(overview)

overview.PLATE_SIZE = 256.0
overview.PLATE_DEPTH = 256.0
overview.PLATE_STRIDE_X = 307.2
overview.PLATE_STRIDE_Y = 307.2
overview.BED_EXCLUDE_SIZE = (18.0, 28.0)
overview.PROJECT_TITLE = "HOCKEYMON SMALL CAMERA CASE"
overview.PROJECT_NOTICE = "BAMBU P1S 0.4 MM  •  LID AND FLUSH ARTWORK PRINT TOGETHER"
overview.MATERIAL_LEGEND = "BASE / INTERNALS = PETG-HF  •  LID / GREEN KNOB = TPU FOR AMS  •  BLACK GASKETS = TPU 85A (EXTERNAL)"
overview.MATERIAL_COLORS = {
    1: (1.0, 1.0, 1.0, 1.0),
    2: (0.83, 0.18, 0.18, 1.0),
    3: (0.48, 0.24, 0.72, 1.0),
    4: (1.0, 0.42, 0.05, 1.0),
    5: (0.06, 0.06, 0.06, 1.0),
    6: (0.10, 0.71, 0.36, 1.0),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "hockeymon_small_camera_case.3mf")
    parser.add_argument("--output", type=Path, default=HERE / "docs/images/external_power_print_plates.png")
    parser.add_argument("--width", type=int, default=2400)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.width < 800:
        parser.error("--width must be at least 800 pixels")
    project = overview.ThreeMFProject(args.input.expanduser().resolve())
    overview.render_overview(project, args.output.expanduser().resolve(), args.width)


if __name__ == "__main__":
    main()
