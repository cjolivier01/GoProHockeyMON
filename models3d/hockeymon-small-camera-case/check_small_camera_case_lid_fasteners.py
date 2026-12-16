"""Check two outboard lid screws and the rear fan/gasket post reservation."""
from pathlib import Path
import bpy

source = Path(__file__).with_name("hockeymon_small_camera_case_blender.py")
m = {"__name__": "lid_fastener_regression", "__file__": str(source)}
exec(compile(source.read_bytes(), str(source), "exec"), m)
# Isolate this fixture from optional legacy export configurations.
targets = ((-5.0, -95.0), (-5.0, 95.0))
m.update(FASTENER_POST_TARGETS_XY=targets, MANUAL_FASTENER_POST_POSITIONS_XY=targets,
         FASTENER_POST_PLACEMENT="auto", FAN_MOUNT_MODE="rear_wall_pair",
         REAR_BATTERY_SLOT_ENABLED=False, REAR_CABLE_ENTRIES_ENABLED=True,
         FAN_ACOUSTIC_ATTENUATOR_ENABLED=False, REAR_HEIGHT_REDUCTION=0.0,
         REAR_FAN_CENTER_TANGENTS=None, REAR_FAN_CENTERLINE_OFFSET=55.0,
         REAR_FAN_ALIGN_TO_LOCAL_WALL=False, FAN_VIBRATION_ISOLATION_ENABLED=True)
m["clear_scene"]()
m["validate_config"]()
cameras, footprint = m["resolve_camera_layout"]()
footprint = m["radially_expand_loop"](footprint, m["CAMERA_CARTRIDGE_SHELL_EXPANSION"])
footprint, mechanism = m["resolve_rear_envelope_converged"](footprint, cameras)
positions = m["resolve_fastener_post_positions"](cameras, footprint, mechanism)
assert len(positions) == 2
assert all(abs(x-1.0)<0.001 and abs(abs(y)-95.0)<0.001 for x,y in positions)
assert m["LID_FRONT_ANCHOR_ENABLED"] and m["LID_LIP_ENABLED"]
assert abs(max(x for x,y in footprint)-min(x for x,y in footprint)-166.71747)<0.001
assert abs(max(y for x,y in footprint)-min(y for x,y in footprint)-230.85688)<0.001
assert m["BASE_HEIGHT"] == 74.0 and abs(m["BODY_HEIGHT"]-78.653)<0.001

# Check the 50 mm requirement to the post edge, including the gasket footprint.
radius = m["FASTENER_POST_DIAMETER"]/2
records = m["rear_fan_lid_post_reservations"](footprint)
assert m["REAR_FAN_LID_POST_CLEARANCE_DEPTH"] == 50.0
for record in records:
    limit = record["inner_wall"]-50.0-radius
    y = record["center_tangent"]
    m["validate_lid_post_fan_clearance"](((limit,y),),footprint)
    for bad in ((limit+0.1,y), (15,y+m["FAN_GASKET_OUTER_SIZE"]/2+radius-0.1)):
        try:
            m["validate_lid_post_fan_clearance"]((bad,),footprint)
        except ValueError as error:
            assert "rear fan reservation" in str(error)
        else:
            raise AssertionError("Post inside the fan/gasket reservation was accepted")

# Manual placement must not restore the deleted posts in front of the fans.
m["FASTENER_POST_PLACEMENT"] = "manual"
m["MANUAL_FASTENER_POST_POSITIONS_XY"] = ((15.0,-55.0),(15.0,55.0))
try:
    m["resolve_fastener_post_positions"](cameras,footprint,mechanism)
except ValueError as error:
    assert "rear-fan" in str(error)
else:
    raise AssertionError("Unsafe manual lid posts were accepted")
m["MANUAL_FASTENER_POST_POSITIONS_XY"] = positions
assert m["resolve_fastener_post_positions"](cameras,footprint,mechanism) == positions
m["FASTENER_POST_PLACEMENT"] = "auto"
m["FORCE_LAYOUT_SYMMETRY"] = False
assert len(m["resolve_fastener_post_positions"](cameras,footprint,mechanism)) == 2
m["FORCE_LAYOUT_SYMMETRY"] = True
# Four-point layouts remain configurable and use the same fan reservation.
four = ((15.,-55.),(15.,55.),*targets)
assert len(m["resolve_fastener_post_positions"](cameras,footprint,mechanism,four)) == 4

# Exercise actual lid cuts: two open screw bores, solid roof at the deleted pair.
lid = m["create_lid"](positions,footprint,cameras)
for (x,y), open_hole in [*((p,True) for p in positions), ((15.,-55.),False), ((15.,55.),False)]:
    probe = m["add_cylinder_z"]("Lid_Screw_Witness",1.0,m["BASE_HEIGHT"]+0.1,
                                m["BODY_HEIGHT"]-0.1,x,y)
    volume = m["intersection_metrics"](lid,probe,"lid_screw_count")[2]
    assert volume < 0.001 if open_hole else volume > 10.0, (x,y,volume)
    bpy.data.objects.remove(probe,do_unlink=True)
print("LID_FASTENER_REGRESSION PASS two screws, retained front anchor/lip, unchanged envelope, 50 mm post-edge clearance, manual/auto/four-point layouts, lid bores")
