"""Render the active guide pages with all supported fan-station selectors."""
from pathlib import Path
import runpy
import tempfile

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle

guide = runpy.run_path(str(Path(__file__).with_name(
    "generate_hockeymon_small_camera_case_dimension_pdf.py")))
config = guide["C"]
# Use a deliberate non-default pad gap for the automatic-spacing fixture.
config["REAR_FAN_PAD_SIZE"] = 45.0
config["REAR_FAN_PAD_GAP"] = 7.0

with tempfile.TemporaryDirectory() as temporary:
    with PdfPages(Path(temporary)/"fan_positions.pdf") as pdf:
        class CheckPositions:
            def savefig(self, figure):
                drawn_centers = tuple(patch.center[0] for patch in figure.axes[0].patches
                    if isinstance(patch, Circle)
                    and patch.radius == config["REAR_FAN_AIR_OPENING_DIAMETER"]/2)
                assert drawn_centers == expected, (drawn_centers, expected)
                pdf.savefig(figure)

        for offset, explicit, expected in (
            (50.0, None, (-50.0, 50.0)),
            (None, (-50.0, 50.0), (-50.0, 50.0)),
            (999.0, (-55.0, 45.0), (-55.0, 45.0)),
            (None, None, (-26.0, 26.0)),
        ):
            config["REAR_FAN_CENTERLINE_OFFSET"] = offset
            config["REAR_FAN_CENTER_TANGENTS"] = explicit
            guide["page_external_power"](CheckPositions())
            guide["page_rear_fans"](CheckPositions())
        assert pdf.get_pagecount() == 8
print("SMALL_CASE_DIMENSION_REGRESSION PASS symmetric, explicit and automatic fan stations")
