"""Exercise real rear cable slots, lid capture and retained drive datums."""
from pathlib import Path

import bpy

source = Path(__file__).with_name("hockeymon_small_camera_case_blender.py")
m = {"__name__": "external_power_regression", "__file__": str(source)}
exec(compile(source.read_bytes(), str(source), "exec"), m)
# Exercise this feature independently of the active export configuration,
# including when the user selects the supported legacy battery/lid-fan mode.
m.update(REAR_BATTERY_SLOT_ENABLED=False, FAN_MOUNT_MODE="rear_wall_pair",
         REAR_CABLE_ENTRIES_ENABLED=True, FAN_ACOUSTIC_ATTENUATOR_ENABLED=False,
         REAR_HEIGHT_REDUCTION=0.0, COMPACT_REAR_WALL_X=40.0,
         REAR_FAN_CENTER_TANGENTS=None, REAR_FAN_CENTERLINE_OFFSET=55.0,
         REAR_CABLE_STRAIGHT_RUN=24.0)
m["clear_scene"]()
m["validate_config"]()
assert not m["REAR_BATTERY_SLOT_ENABLED"] and not m["lid_fan_enabled"]()
assert m["REAR_FAN_FRAME_SIZE"] == 60 and m["BOTTOM_MOUNT_NUT_HOLDER_ENABLED"]
cameras, footprint = m["resolve_camera_layout"]()
footprint = m["radially_expand_loop"](footprint, m["CAMERA_CARTRIDGE_SHELL_EXPANSION"])
original = m["adjustable_mechanism_layout"](cameras, footprint)
footprint, mechanism = m["resolve_rear_envelope_converged"](footprint, cameras)
for key in ("pivot", "idler_center", "worm_center", "wall_point", "inner_block", "outer_block"):
    assert (mechanism[key] - original[key]).length < 0.001, key
assert (mechanism["hard_stop_yaw_min_deg"], mechanism["hard_stop_yaw_max_deg"]) == (-7.0, 22.0)
assert max(x for x, _ in footprint) == m["COMPACT_REAR_WALL_X"]
assert max(x for x, _ in footprint) - min(x for x, _ in footprint) < 170

# Build actual loft walls and lid lip, then exercise drop-in loading and the
# closed passage. This catches a cable cut that stops at the lid's inner lip.
outer = tuple((z, m["scale_loop"](footprint, scale)) for z, scale in m["BODY_SECTIONS"])
inner = tuple((z, m["inset_footprint_loop"](
    m["scale_loop"](footprint, m["body_scale_at_z"](z)), m["BODY_WALL_THICKNESS"]))
    for z in (m["BOTTOM_THICKNESS"], 6, 12, m["BASE_HEIGHT"]))
base = m["hollow_loft_solid"]("Cable_Fixture_Base", outer, inner)
lid = m["create_lid"]((), footprint, cameras)
m["add_rear_fan_mounts"](base, footprint)
blind_base = m["duplicate_object"](base, "Blind_Entry_Base")
blind_lid = m["duplicate_object"](lid, "Blind_Entry_Lid")
records = m["add_rear_cable_entries"](base, lid, footprint)
clamps = m["create_rear_cable_clamps"](footprint)
assert len(records) == 2
for part in (base, lid, *clamps):
    m["triangulate_mesh"](part)
    m["validate_object"](part)
m["validate_rear_cable_entries"](base, lid, footprint)
for record in records:
    for lift in (0, 1, 4, 8):
        probe = m["cylinder_prism_axis"]("Cable_Loading", 0, record["x0"], record["x1"],
            m["REAR_CABLE_DIAMETER"]/2, record["y"], record["z"]+lift)
        assert m["intersection_metrics"](base, probe, "cable_drop_in")[2] < 0.001
        bpy.data.objects.remove(probe, do_unlink=True)
    # Solid roof above each slot must still capture the cable.
    roof = m["add_beveled_box"]("Cable_Capture_Roof", (1, 1, 1),
        (record["x"]-1.5, record["y"], m["BASE_HEIGHT"]+1), bevel=0)
    assert m["intersection_metrics"](lid, roof, "retained_roof")[2] > 0.99
    bpy.data.objects.remove(roof, do_unlink=True)
m["validate_rear_cable_clamps"](base, lid, footprint, clamps)
# A blocked driver corridor must be rejected, even when cable passages remain open.
record = records[0]
block = m["add_beveled_box"]("Blocked_Clamp_Driver", (8,8,3),
    (record["clamp_x"],record["y"]-m["REAR_CABLE_CLAMP_SCREW_PITCH"]/2,78),bevel=0)
try:
    m["validate_rear_cable_clamps"](base,lid,footprint,clamps,(block,))
except RuntimeError as error:
    assert "driver access" in str(error) or "bar removal" in str(error), str(error)
else:
    raise AssertionError("Blocked clamp service access accepted")
bpy.data.objects.remove(block,do_unlink=True)

# Prove a later feature obstructing either channel is rejected.
for record in records:
    blocked = m["add_beveled_box"]("Blocked_Cable", (2, 8, 8),
        (record["x"]-2, record["y"], record["z"]), bevel=0)
    try:
        m["validate_rear_cable_entries"](base, lid, footprint, (blocked,))
    except RuntimeError as error:
        assert "blocked by" in str(error), str(error)
    else:
        raise AssertionError("Blocked rear cable channel accepted")
    bpy.data.objects.remove(blocked, do_unlink=True)
# Reject an undersized lead allowance at configuration time and independently
# prove that the geometry validator detects blind recesses if called directly.
m["REAR_CABLE_STRAIGHT_RUN"] = 1.0
try:
    m["validate_config"]()
except ValueError as error:
    assert "cross the wall and lid lip" in str(error), str(error)
else:
    raise AssertionError("Too-short cable cutter accepted by configuration")
m["add_rear_cable_entries"](blind_base, blind_lid, footprint)
try:
    m["validate_rear_cable_entries"](blind_base, blind_lid, footprint)
except RuntimeError as error:
    assert "blocked by" in str(error), str(error)
else:
    raise AssertionError("Blind cable recess accepted as a through passage")
print("EXTERNAL_POWER_REGRESSION PASS drive datums, two cable entries, drop-in loading, reusable clamp hardware/service access, lid capture, blocked-channel and blind-recess rejection")
