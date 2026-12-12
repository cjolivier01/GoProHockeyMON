"""Verify Manifold support and reject unapplied Booleans without losing operands."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import bmesh
import bpy


source = Path(__file__).with_name("hockeymom_cam_case_blender.py")
model = {"__name__": "boolean_regression", "__file__": str(source)}
exec(compile(source.read_bytes(), str(source), "exec"), model)


def cubes():
    model["clear_scene"]()
    bpy.ops.mesh.primitive_cube_add()
    base = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(location=(1, 0, 0))
    return base, bpy.context.object


def check_volume(base, expected):
    model["validate_object"](base)
    mesh = bmesh.new()
    try:
        mesh.from_mesh(base.data)
        assert abs(mesh.calc_volume() - expected) < 1e-6
    finally:
        mesh.free()


# Reproduce FINISHED with an unapplied modifier even on a working Blender build.
for solver in ("MANIFOLD", "EXACT"):
    base, tool = cubes()
    no_op = Mock(return_value={"FINISHED"})
    failing_bpy = SimpleNamespace(
        app=bpy.app, data=bpy.data, context=bpy.context,
        ops=SimpleNamespace(object=SimpleNamespace(
            select_all=bpy.ops.object.select_all, modifier_apply=no_op,
        )),
    )
    with patch.dict(model, {"bpy": failing_bpy}):
        try:
            model["apply_boolean"](base, tool, "UNION", "Failed_Union", solver=solver)
        except RuntimeError as error:
            message = str(error)
            assert f"solver={solver}" in message, message
            assert bpy.app.binary_path in message, message
            assert bpy.app.version_string in message, message
            assert "hockeymon-camera-case-open" in message, message
        else:
            raise AssertionError("An unapplied Boolean was accepted")
    assert no_op.call_count == 1
    assert bpy.data.objects.get(tool.name) == tool
    assert len(base.modifiers) == 1
    assert base.modifiers[0].object == tool
    base.modifiers.clear()
    check_volume(base, 8)
    check_volume(tool, 8)
print("BOOLEAN_FAILURE_DIAGNOSTICS PASS")

for operation, expected_volume in (("UNION", 12), ("DIFFERENCE", 4), ("INTERSECT", 4)):
    base, tool = cubes()
    tool_name = tool.name
    model["apply_boolean"](base, tool, operation, "Regression", solver="MANIFOLD")
    assert bpy.data.objects.get(tool_name) is None
    check_volume(base, expected_volume)

print("BOOLEAN_SOLVERS_REGRESSION PASS", bpy.app.version_string)
