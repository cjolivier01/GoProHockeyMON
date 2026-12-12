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
overview.PROJECT_NOTICE = "17 PARTS  /  FOUR PETG PLATES  /  ONE TPU PLATE"
overview.MATERIAL_LEGEND = (
    "RIGID PETG ENCLOSURE AND MOUNTS  /  TWO FLEXIBLE TPU LENS BOOTS"
)

if __name__ == "__main__":
    generated = HERE / "generated"
    project = overview.ThreeMFProject(generated / "hockeymon_sports_camera.3mf")
    overview.render_overview(project, generated / "plate_overview.png", 1800)
    overview.PROJECT_TITLE = "PURCHASED DRIVE FIT REFERENCES"
    overview.PROJECT_NOTICE = "2 NOMINAL SURROGATES / REFERENCE ONLY"
    overview.MATERIAL_LEGEND = "FIT CHECK ONLY / USE THE MATCHED METAL PAIR IN SERVICE"
    # The shared overview heading assumes a wider, multi-plate grid.
    add_text = overview.add_text
    def reference_label(name, body, location, size, material, **kwargs):
        if name == "Overview_Title":
            body, size = "PURCHASED DRIVE FIT REFERENCES\nONE 256 x 256 mm PLATE", 8
        return add_text(name, body, location, size, material, **kwargs)
    overview.add_text = reference_label
    project = overview.ThreeMFProject(generated / "purchased_drive_fit_references.3mf")
    overview.render_overview(project, generated / "drive_reference_plate.png", 1400)
