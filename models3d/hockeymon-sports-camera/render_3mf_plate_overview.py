"""Render the sports camera's actual 3MF print plates."""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "mission1-field-case" / "render_3mf_plate_overview.py"
spec = importlib.util.spec_from_file_location("print_plate_overview_shared", SOURCE)
overview = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = overview
spec.loader.exec_module(overview)

overview.PLATE_SIZE = overview.PLATE_DEPTH = 256.0
overview.PLATE_STRIDE_X = overview.PLATE_STRIDE_Y = overview.PLATE_SIZE * 1.2
overview.BED_EXCLUDE_SIZE = (18.0, 28.0)
overview.PROJECT_TITLE = "HOCKEYMON SPORTS CAMERA"
overview.PROJECT_NOTICE = "20 PARTS  /  THREE PETG PLATES  /  ONE TPU PLATE"
overview.MATERIAL_LEGEND = (
    "RIGID PETG ENCLOSURE AND MOUNTS  /  TWO TPU LENS BOOTS AND FOUR TPU FEET"
)

if __name__ == "__main__":
    generated = HERE / "generated"
    project = overview.ThreeMFProject(generated / "hockeymon_sports_camera.3mf")
    overview.render_overview(project, generated / "plate_overview.png", 1800)
