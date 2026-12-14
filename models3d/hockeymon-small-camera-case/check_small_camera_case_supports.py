"""Slice the actual base with supports off and reject Bambu Studio warnings.

Requires Bambu Studio's CLI (and xvfb-run when there is no display). The
temporary project and isolated slicer data directory leave user settings and
the generated print project untouched.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path,
                        default=HERE / "hockeymon_small_camera_case.3mf")
    parser.add_argument("--slicer", default="bambu-studio")
    args = parser.parse_args()
    slicer = shutil.which(args.slicer)
    if slicer is None:
        parser.error(f"Bambu Studio executable not found: {args.slicer}")
    launcher = []
    if not os.environ.get("DISPLAY"):
        xvfb = shutil.which("xvfb-run")
        if xvfb is None:
            parser.error("Headless slicing requires xvfb-run")
        launcher = [xvfb, "-a"]

    with tempfile.TemporaryDirectory(prefix="small-case-support-check-") as temp:
        directory = Path(temp)
        project = directory / "supports-disabled.3mf"
        with zipfile.ZipFile(args.project) as source, zipfile.ZipFile(
            project, "w", zipfile.ZIP_DEFLATED
        ) as target:
            for info in source.infolist():
                payload = source.read(info)
                if info.filename == "Metadata/project_settings.config":
                    settings = json.loads(payload)
                    settings["enable_support"] = "0"
                    payload = json.dumps(settings).encode()
                elif info.filename == "Metadata/model_settings.config":
                    settings = ET.fromstring(payload)
                    for override in settings.findall(".//metadata[@key='enable_support']"):
                        override.set("value", "0")
                    payload = ET.tostring(settings, encoding="utf-8")
                target.writestr(info, payload)
        command = launcher + [slicer, "--datadir", str(directory / "config"),
                              "--slice", "1", "--outputdir", str(directory), str(project)]
        log = directory / "slice.log"
        with log.open("w") as output:
            result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT,
                                    timeout=300, check=False)
        if result.returncode:
            raise RuntimeError(log.read_text(errors="replace")[-5000:])
        report = json.loads((directory / "result.json").read_text())
        assert report["return_code"] == 0, report
        plates = report["sliced_plates"]
        assert len(plates) == 1 and plates[0]["id"] == 1, plates
        plate = plates[0]
        assert len(plate["objects"]) == 1, plate["objects"]
        assert plate["objects"][0]["name"] == "hockeymon small camera case base", plate["objects"]
        assert not plate["warning_message"], plate["warning_message"]
        assert not any("support" in feature.lower() and seconds > 0
                       for feature, seconds in plate["feature_type_times"].items()), plate
        print("SMALL_CAMERA_SUPPORTS PASS base sliced with supports disabled, "
              "no floating-cantilever warning and no support toolpaths")


if __name__ == "__main__":
    main()
