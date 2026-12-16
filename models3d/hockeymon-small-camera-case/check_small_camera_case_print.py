"""Check generated meshes, compound lid, gaskets and the P1S profile."""
import ast
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from print_3mf import MANIFEST, stl_payload, validate_print_project
from small_camera_print import FILAMENT_COLORS, PREFIX, filament_slot, lid_inlays, print_plates


def main():
    project = HERE / (PREFIX[:-1] + ".3mf")
    with zipfile.ZipFile(project) as archive:
        manifest = json.loads(archive.read(MANIFEST))
        profile = json.loads(archive.read("Metadata/project_settings.config"))
        settings = ET.fromstring(archive.read("Metadata/model_settings.config"))
    paths = [HERE / record["source"] for record in manifest["parts"]]
    assert HERE / (PREFIX + "spring_plunger.stl") in paths
    ring = HERE / (PREFIX + "cartridge_retainer.stl")
    assert ring in paths
    ring_vertices, _ = stl_payload(ring)
    radii = {round((x*x + y*y)**0.5, 2) for x, y, z in ring_vertices}
    assert radii == {1.7, 6.0}
    assert abs(max(z for x, y, z in ring_vertices) - 1.8) < 0.001
    tree = ast.parse((HERE / "hockeymon_small_camera_case_blender.py").read_text())
    drive_style = next(ast.literal_eval(node.value) for node in tree.body
                      if isinstance(node, ast.Assign) and any(
                          isinstance(target, ast.Name) and target.id == "CAMERA_IDLER_SECTOR_DRIVE_STYLE"
                          for target in node.targets))
    post = HERE / (PREFIX + "pinion_gear_post.stl")
    assert (post in paths) == (drive_style == "purchased_wheel_direct"), "Missing or unsupported printed post"
    pinion = HERE / (PREFIX + "idler_spur_pinion.stl")
    assert (pinion in paths) == (drive_style == "printed_coaxial_pinion"), "Missing or unsupported printed pinion"
    branded = any(record.get("inlays") for record in manifest["parts"])
    inlays = lid_inlays(HERE) if branded else {}
    validate_print_project(project, paths, plates=print_plates(paths), inlays=inlays)
    assert manifest["bed_size_mm"] == [256, 256]
    assert profile["printer_settings_id"] == "Bambu Lab P1S 0.4 nozzle"
    assert profile["printer_model"] == "Bambu Lab P1S"
    assert profile["printer_settings_id"] in profile["print_compatible_printers"]
    assert profile["nozzle_diameter"] == ["0.4"]
    assert profile["filament_colour"] == list(FILAMENT_COLORS)
    assert len(set(profile["filament_colour"])) == 6, "Every filament needs a distinct color"
    assert profile["filament_multi_colour"] == list(FILAMENT_COLORS)
    assert profile["filament_type"] == ["PETG", "PETG", "TPU-AMS", "TPU-AMS", "TPU", "TPU-AMS"]
    assert profile["filament_settings_id"] == [
        "Bambu PETG HF @BBL P1S 0.4 nozzle"] * 2 + ["Bambu TPU for AMS @BBL X1C"] * 2 + ["TPU 85A custom @BBL P1S 0.4 nozzle", "Bambu TPU for AMS @BBL X1C"]
    assert profile["filament_ids"] == ["GFG02", "GFG02", "GFU02", "GFU02", "GFU04", "GFU02"]
    assert profile["nozzle_temperature"] == ["245", "245", "230", "230", "225", "230"]
    assert profile["filament_max_volumetric_speed"] == ["21", "21", "18", "18", "2.2", "18"]
    assert profile["filament_density"] == ["1.28", "1.28", "1.26", "1.26", "1.18", "1.26"]
    assert "machine: P1S-0.4" in profile["machine_start_gcode"]
    assert len(profile["flush_volumes_matrix"]) == 36
    clamp_ids = set()
    gasket_ids = set()
    for obj in settings.findall("object"):
        shell = obj.find("part/metadata[@key='source_file']").get("value")
        if "worm_knurled_thumb_knob" in shell:
            assert obj.find("metadata[@key='extruder']").get("value") == "6"
        if "rear_cable_clamp_" in shell:
            clamp_ids.add(obj.get("id"))
        if "rear_cable_clamp_" in shell or shell.endswith(("pinion_gear_post.stl", "spring_plunger.stl", "cartridge_retainer.stl")):
            for key,value in (("extruder","2"), ("wall_loops","4"),
                              ("sparse_infill_density","100%"), ("enable_support","0")):
                assert obj.find(f"metadata[@key='{key}']").get("value") == value
        if "camera_bracket_" in shell:
            for key, value in (("wall_loops", "4"), ("sparse_infill_density", "100%")):
                assert obj.find(f"metadata[@key='{key}']").get("value") == value
        if "fan_gasket_" in shell:
            gasket_ids.add(obj.get("id"))
            assert obj.find("metadata[@key='extruder']").get("value") == "5"
            for key,value in (("sparse_infill_density","2%"), ("sparse_infill_pattern","gyroid"),
                              ("top_shell_layers","2"), ("bottom_shell_layers","2"),
                              ("top_shell_thickness","0"), ("bottom_shell_thickness","0"),
                              ("wall_loops","1"), ("minimum_sparse_infill_area","0")):
                assert obj.find(f"metadata[@key='{key}']").get("value") == value

        for part in obj.findall("part"):
            source = part.find("metadata[@key='source_file']").get("value")
            slot = int(part.find("metadata[@key='extruder']").get("value"))
            # Optional flexible seals/fairings keep slot 3; all default rigid
            # internals use red PETG-HF, with the thumb knob in green TPU for AMS.
            flexible = any(word in source for word in ("boot_seal", "lid_fan"))
            assert slot == filament_slot(source) or (flexible and slot == 3), source
    if clamp_ids:
        assert len(clamp_ids) == 2
        matching = [plate for plate in settings.findall("plate") if {
            instance.find("metadata[@key='object_id']").get("value")
            for instance in plate.findall("model_instance")} == clamp_ids]
        assert len(matching) == 1, "Both reusable clamps must share a red PETG plate"
    if gasket_ids:
        assert len(gasket_ids) == 2
        matching_plates = [plate for plate in settings.findall("plate") if {
            instance.find("metadata[@key='object_id']").get("value")
            for instance in plate.findall("model_instance")} == gasket_ids]
        assert len(matching_plates) == 1, "The two gaskets must share their own plate"
    if branded:
        lid = next(obj for obj in settings.findall("object") if any(
            part.find("metadata[@key='source_file']").get("value") == PREFIX + "lid.stl"
            for part in obj.findall("part")))
        assert len(lid.findall("part")) == 2
        assert lid.find("metadata[@key='extruder']").get("value") == "3"
        paths.append(HERE / (PREFIX + "lid_logo_inlay.stl"))
    for path in paths:
        vertices, faces = stl_payload(path)
        edges = {}
        for face in faces:
            for a, b in zip(face, (*face[1:], face[0])):
                edge = min(a, b), max(a, b)
                edges[edge] = edges.get(edge, 0) + 1
        assert all(count == 2 for count in edges.values()), path.name
        assert abs(min(v[2] for v in vertices)) < 0.001, path.name
        if "fan_gasket_" in path.name:
            assert abs(max(v[2] for v in vertices) - 2.0) < 0.001
        if path.name.endswith("lid_logo_inlay.stl"):
            assert abs(max(v[2] for v in vertices) - 0.8) < 0.001
    print(f"SMALL_CAMERA_PRINT PASS {len(paths)} watertight STLs, "
          f"{len(settings.findall('plate'))} plates, P1S 0.4 mm, six material slots")


if __name__ == "__main__":
    main()
