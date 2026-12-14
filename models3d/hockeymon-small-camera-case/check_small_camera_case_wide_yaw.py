"""Check asymmetric stops, retained datums, and outside fan insert geometry."""
from pathlib import Path
import bpy

source = Path(__file__).with_name("hockeymon_small_camera_case_blender.py")
m = {"__name__": "wide_yaw_regression", "__file__": str(source)}
exec(compile(source.read_bytes(), str(source), "exec"), m)
m["clear_scene"]()
cameras, footprint = m["resolve_camera_layout"]()
footprint = m["radially_expand_loop"](footprint, m["CAMERA_CARTRIDGE_SHELL_EXPANSION"])
footprint, mechanism = m["resolve_rear_envelope_converged"](footprint, cameras)
cam = m["adjustable_camera"](cameras)
assert (m["REAR_FAN_FRAME_SIZE"],m["REAR_FAN_DEPTH"],m["REAR_FAN_MOUNT_SPACING"]) == (60,15,50)
assert (m["FAN_GASKET_OUTER_SIZE"],m["FAN_GASKET_INNER_DIAMETER"]) == (62,55)
assert m["adjustable_yaw_bounds"]() == (-5.0, 20.0)
assert (mechanism["hard_stop_yaw_min_deg"], mechanism["hard_stop_yaw_max_deg"]) == (-7.0, 22.0)
assert [cam["angle"] + angle - cameras[0]["angle"] for angle in (-5,20)] == [65,90]
assert abs(mechanism["pivot"].x + 75.725403) < 0.001
assert abs(mechanism["pivot"].y + 40.815754) < 0.001
assert abs(max(x for x,y in footprint)-min(x for x,y in footprint)-166.71747) < 0.001
assert abs(max(y for x,y in footprint)-min(y for x,y in footprint)-230.85688) < 0.001
assert abs(m["BODY_HEIGHT"]-74.653) < 0.001
# Use production carrier geometry and the actual stationary stop-pin dimensions.
carrier = m["create_rotating_camera_carrier"](cam,mechanism,footprint)
x,y=mechanism["hard_stop_pin_position"]
stop = m["add_cylinder_z"]("Stationary_Stop",m["CAMERA_HARD_STOP_PIN_DIAMETER"]/2,
    m["BOTTOM_THICKNESS"],m["BOTTOM_THICKNESS"]+m["CAMERA_CARRIER_BOTTOM_CLEARANCE"]
    +m["CAMERA_CARRIER_TRAY_THICKNESS"]+m["CAMERA_HARD_STOP_SLOT_REINFORCEMENT_EXTRA_HEIGHT"]-0.05,x,y)

# The slot must stop the actual manufactured cartridge at BOTH asymmetric ends.
# This catches reversed offsets and accidental removal of the fixed stop pin.
for yaw, blocked in ((-6.9,False), (21.9,False), (-7.5,True), (22.5,True)):
    posed = m["posed_carrier_copy"](carrier, cam, yaw, "Stop_Contact_Probe")
    volume = m["intersection_metrics"](stop, posed, "physical_stop_contact")[2]
    bpy.data.objects.remove(posed, do_unlink=True)
    assert volume > 0.005 if blocked else volume < 0.001, (yaw, volume, blocked)

# Complete curved shell fixture exercises the real pad and pocket construction.
outer=tuple((z,m["scale_loop"](footprint,scale)) for z,scale in m["BODY_SECTIONS"])
inner=tuple((z,m["inset_footprint_loop"](m["scale_loop"](footprint,m["body_scale_at_z"](z)),
    m["BODY_WALL_THICKNESS"])) for z in (m["BOTTOM_THICKNESS"],6,12,m["BASE_HEIGHT"]))
base=m["hollow_loft_solid"]("Fan_Insert_Fixture",outer,inner)
m["add_rear_fan_mounts"](base,footprint)
m["activate_validation_bvh_cache"]([base])
m["validate_rear_fan_insert_mounts"](base, footprint)
m["close_validation_bvh_cache"]()
# A full-depth pilot destroys the retaining shoulder and must be rejected.
record = m["rear_fan_insert_records"](footprint,m["rear_fan_center_tangents"]()[0])[0]
probe = m["cylinder_prism_axis"]("Destroyed_Insert_Shoulder",record["angle"],
    record["face"]-1,record["entry"]+1,m["REAR_FAN_INSERT_HOLE_DIAMETER"]/2,
    record["tangent"],record["z"])
bad_base = m["duplicate_object"](base,"Base_Without_Insert_Shoulder")
m["boolean_difference"](bad_base,[probe])
try:
    m["activate_validation_bvh_cache"]([bad_base])
    m["validate_rear_fan_insert_mounts"](bad_base,footprint)
except RuntimeError as error:
    assert "backing shoulder" in str(error), str(error)
else:
    raise AssertionError("Through pilot accepted without insert backing")
finally:
    m["close_validation_bvh_cache"]()
bpy.data.objects.remove(bad_base,do_unlink=True)
m["_RESOLVED_CAMERA_LENS_FACE_OUTSET"] = None
for setting,bad_value in (("REAR_FAN_INSERT_DEPTH",4.9),
                          ("REAR_FAN_INSERT_BACKING_THICKNESS",1.4),
                          ("ADJUSTABLE_CAMERA_PREVIEW_YAW_DEG",-6.0)):
    original=m[setting];m[setting]=bad_value
    try:
        m["validate_config"]()
    except ValueError:
        pass
    else:
        raise AssertionError(f"Invalid {setting} was accepted")
    finally:
        m[setting]=original
print("WIDE_YAW_REGRESSION PASS 65-90 rated separation, 63-92 physical stops, retained envelope/pivot, eight outside insert pockets and missing-shoulder rejection")
