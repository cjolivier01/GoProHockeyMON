"""Bake the vendor B0251 STEP into the offline Blender reference asset.

Run with FreeCAD's Python environment, for example:
ARDUCAM_STEP_PATH=/path/to/B0251.STEP freecad.cmd convert_arducam_reference.py
Only needed when refreshing the reference, not for ordinary model builds.
"""

import gzip
import hashlib
import json
import os
from pathlib import Path

import FreeCAD
import Import

SOURCE_URL = "https://www.welectron.com/mediafiles/productimg/arducam/Mechanical_Drawing/UC-698%28B0251%29.STEP"
SOURCE_SHA256 = "5c44c99c7fb7c8072af3aa38842ec6e5bd488ea85291d8d42575f7667fd2ff0f"
HERE = Path(__file__).resolve().parent


def main():
    source = Path(os.environ["ARDUCAM_STEP_PATH"])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_SHA256, (
        "Different STEP revision: inspect its dimensions and component labels first"
    )
    Import.open(str(source))
    groups = {name: {"vertices": [], "triangles": []} for name in
              ("pcb", "mount", "sensor", "connector", "electronics")}
    for obj in FreeCAD.ActiveDocument.Objects:
        if obj.TypeId != "Part::Feature" or obj.Shape.isNull():
            continue
        # The source contains nested App::Part placements. Apply the global
        # placement exactly once; tessellating local shapes piles SMDs at zero.
        # Omit the stock 75-degree lens and its front glass; the assembly uses
        # a separately dimensioned LN056 reference instead.
        if obj.Name in ("Part__Feature170", "Part__Feature171"):
            continue
        shape = obj.Shape.copy()
        shape.Placement = obj.getGlobalPlacement()
        vertices, triangles = shape.tessellate(0.05)
        role = {"Part__Feature": "pcb", "Part__Feature169": "mount",
                "Part__Feature113": "sensor", "Part__Feature108": "connector"
                }.get(obj.Name, "electronics")
        for triangle in triangles:
            group = groups[role]
            start = len(group["vertices"])
            group["vertices"].extend([[round(v, 5) for v in vertices[i]] for i in triangle])
            group["triangles"].append([start, start + 1, start + 2])
    # Deduplicate only identical vertices; keep the vendor's surfaces intact.
    for group in groups.values():
        lookup, unique, remap = {}, [], []
        for vertex in group["vertices"]:
            key = tuple(vertex)
            if key not in lookup:
                lookup[key] = len(unique)
                unique.append(vertex)
            remap.append(lookup[key])
        group["vertices"] = unique
        group["triangles"] = [[remap[i] for i in face] for face in group["triangles"]]
    asset = {"source_url": SOURCE_URL, "source_sha256": SOURCE_SHA256,
             "units": "mm", "tessellation_mm": 0.05, "groups": groups}
    output = HERE / "b0251_reference.json.gz"
    output.write_bytes(gzip.compress(json.dumps(asset, separators=(",", ":")).encode(), mtime=0))
    print(f"Saved {output}: {sum(len(g['triangles']) for g in groups.values())} triangles")


# FreeCAD's command-line script runner does not set __name__ to __main__.
if "ARDUCAM_STEP_PATH" in os.environ:
    main()
