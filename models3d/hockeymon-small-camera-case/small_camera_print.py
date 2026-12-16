"""Material assignments for the small camera's standard P1S 0.4 mm project."""
import json
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET
from print_3mf import PrintPlate

HERE = Path(__file__).resolve().parent
PREFIX = "hockeymon_small_camera_case_"
FILAMENT_COLORS = ("#FFFFFF", "#D32F2F", "#7A3DB8", "#FF6B0D", "#101010", "#19B55B")


def filament_slot(source, flexible_parts=()):
    name = Path(source).stem.removeprefix(PREFIX)
    if name.startswith("fan_gasket_"):
        return 5
    if name == "worm_knurled_thumb_knob":
        return 6
    if name == "lid_logo_inlay":
        return 4
    if name == "lid" or Path(source).stem in flexible_parts:
        return 3
    return 1 if name == "base" else 2


def lid_inlays(directory):
    return {PREFIX + "lid": ((Path(directory) / (PREFIX + "lid_logo_inlay.stl"), 4),)}


def print_plates(paths):
    gaskets = tuple(p.stem for p in paths if "fan_gasket_" in p.stem)
    clamps = tuple(p.stem for p in paths if "rear_cable_clamp_" in p.stem)
    plates = []
    ring = PREFIX + "cartridge_retainer"
    plunger = PREFIX + "spring_plunger"
    for path in paths:
        if path.stem in (*gaskets, *clamps, plunger, ring):
            continue
        name = path.stem.removeprefix(PREFIX)
        if name == "rotating_camera_cartridge":
            plates.append(PrintPlate("Rotating cartridge, retainer and spring plunger",
                                     ((path.stem, ring, plunger),), 10))
        else:
            label = ("Green TPU for AMS thumb knob" if name == "worm_knurled_thumb_knob"
                     else name.replace("_", " "))
            plates.append(PrintPlate(label, ((path.stem,),)))
    if clamps:
        plates.append(PrintPlate("Red PETG HF reusable cable clamps", (clamps,), 8))
    if gaskets:
        plates.append(PrintPlate("Black TPU 85A gaskets - external feed", (gaskets,), 12))
    return plates


def configure_print_project(project, flexible_parts=()):
    profile = json.loads((HERE / "bambu_p1s_petg_hf_tpu_ams.json").read_text())
    with zipfile.ZipFile(project) as archive:
        members = {info.filename: archive.read(info) for info in archive.infolist()}
    members["Metadata/project_settings.config"] = json.dumps(profile).encode()
    settings = ET.fromstring(members["Metadata/model_settings.config"])
    for obj in settings.findall("object"):
        shell = obj.find("part/metadata[@key='source_file']").get("value")
        slot = filament_slot(shell, flexible_parts)
        obj.find("metadata[@key='extruder']").set("value", str(slot))
        for part in obj.findall("part"):
            source = part.find("metadata[@key='source_file']").get("value")
            part.find("metadata[@key='extruder']").set(
                "value", str(filament_slot(source, flexible_parts)))
        if "rear_cable_clamp_" in shell or shell.endswith(("pinion_gear_post.stl", "spring_plunger.stl", "cartridge_retainer.stl")):
            for key, value in (("wall_loops", "4"), ("sparse_infill_density", "100%"),
                               ("enable_support", "0")):
                ET.SubElement(obj, "metadata", {"key": key, "value": value})
        if "camera_bracket_" in shell:
            # The spring arms carry sustained load. Keep their section solid.
            for key, value in (("wall_loops", "4"), ("sparse_infill_density", "100%")):
                ET.SubElement(obj, "metadata", {"key": key, "value": value})
        if slot == 5:
            # Thin skins and one perimeter leave a compliant sparse core.
            # Clear thickness overrides so they cannot fill the 2 mm pad.
            for key, value in (("sparse_infill_density", "2%"),
                               ("sparse_infill_pattern", "gyroid"),
                               ("wall_loops", "1"), ("top_shell_layers", "2"),
                               ("bottom_shell_layers", "2"),
                               ("top_shell_thickness", "0"),
                               ("bottom_shell_thickness", "0"),
                               ("minimum_sparse_infill_area", "0"),
                               ("enable_support", "0")):
                ET.SubElement(obj, "metadata", {"key": key, "value": value})
    members["Metadata/model_settings.config"] = ET.tostring(settings, encoding="utf-8")
    with zipfile.ZipFile(project, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
