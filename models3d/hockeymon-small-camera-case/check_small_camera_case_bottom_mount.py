"""Check forward mount placement, limited boss/post contact and intact access."""
from pathlib import Path
import math

import bmesh
from mathutils import Vector

source = Path(__file__).with_name("hockeymon_small_camera_case_blender.py")
m = {"__name__": "bottom_mount_regression", "__file__": str(source)}
exec(compile(source.read_bytes(), str(source), "exec"), m)
m["clear_scene"]()
m["validate_config"]()
cameras, footprint = m["resolve_camera_layout"]()
footprint = m["radially_expand_loop"](footprint, m["CAMERA_CARTRIDGE_SHELL_EXPANSION"])
footprint, mechanism = m["resolve_rear_envelope_converged"](footprint, cameras)
lid_posts = m["resolve_fastener_post_positions"](cameras, footprint, mechanism)
brackets = m["resolve_camera_bracket_post_positions"](
    cameras, footprint, lid_posts, mechanism, None)
args = (cameras, footprint, lid_posts, brackets)
position = m["resolve_bottom_mount_hole_position"](*args)
m["BOTTOM_MOUNT_BRACKET_POST_RIM_OVERLAP_ENABLED"] = False
previous = m["resolve_bottom_mount_hole_position"](*args)
m["BOTTOM_MOUNT_BRACKET_POST_RIM_OVERLAP_ENABLED"] = True
assert abs(previous[0] + 5.01371686004) < 1e-6
assert abs(position[0] + 16.5986012932) < 1e-6
assert position[1] == previous[1] == 0.0
assert 11.5 < previous[0] - position[0] < 11.7
assert abs(max(x for x, y in footprint) - min(x for x, y in footprint) - 166.71747) < 0.001
assert len(lid_posts) == 2
assert all(abs(x - 1.0) < 1e-6 and abs(abs(y) - 95.0) < 1e-6 for x, y in lid_posts)

nearest = min((post for pair in brackets for post in pair),
              key=lambda post: math.dist(position, post))
distance = math.dist(position, nearest)
assert abs(12.0 + 9.0 - distance - 0.4) < 1e-6
assert 19.125 + 9.0 - distance > 7.5  # Outer support rim intentionally merges.
assert abs(nearest[0] + 35.3149490356) < 1e-6

# More forward movement would bury the raised boss beyond the permitted edge.
for candidate in ((position[0] - 0.2, 0.0), (-43.358735, 0.0)):
    try:
        m["validate_bottom_mount_bracket_post_clearance"](candidate, brackets)
    except ValueError as error:
        assert "raised nut boss" in str(error)
    else:
        raise AssertionError("Excessive boss/post overlap was accepted")

# Manual placement must obey the same limit, even with automatic search off.
front, rear = min(x for x, y in footprint), max(x for x, y in footprint)
m["BOTTOM_MOUNT_HOLE_AUTO_FRONT_TO_BACK"] = False
m["BOTTOM_MOUNT_HOLE_FRONT_TO_BACK_FRACTION"] = (position[0] - 0.2 - front) / (rear - front)
try:
    m["resolve_bottom_mount_hole_position"](*args)
except ValueError:
    pass
else:
    raise AssertionError("Unsafe manual mount placement was accepted")
m["BOTTOM_MOUNT_HOLE_AUTO_FRONT_TO_BACK"] = True
m["BOTTOM_MOUNT_HOLE_FRONT_TO_BACK_FRACTION"] = 0.5

# A tilted pole recess retains the original full-rim keepout.
m["BOTTOM_MOUNT_FORWARD_TILT_DEG"] = 20.0
assert m["bottom_mount_bracket_post_min_distance"]() == m["bottom_mount_feature_radius"]() + 11.0
m["BOTTOM_MOUNT_FORWARD_TILT_DEG"] = 0.0

# Build real posts and the complete nut mount on a floor fixture.
base = m["add_beveled_box"]("Mount_Floor_Fixture", (200, 240, 3.2), (-40, 0, 1.6), bevel=0)
m["add_camera_bracket_posts"](base, cameras, brackets)
m["add_bottom_mount_hole"](base, position)
m["validate_object"](base)
m["validate_final_bottom_mount_nut_holder"](base, position)

# Check all four printed post faces independently of the travel calculation.
# With higher posts the screws could bottom out before the rails engage.
tree, inverse, mesh = m["object_bvh_record"](base)
try:
    for pair, expected_travel in zip(brackets, (1.20, 1.15)):
        for x, y in pair:
            seat, _ = m["camera_bracket_thumb_seat_z_bounds"](x, y)
            top = seat - expected_travel
            for offset, solid in ((-0.03, True), (0.03, False)):
                sample = inverse @ Vector((x + 4, y, top + offset))
                assert m["point_inside_closed_bvh"](tree, sample) == solid, (x, y, top)
finally:
    mesh.free()

# The entire raised core, inset by the allowed single line, clears the post.
core = m["add_cylinder_z"]("Protected_Nut_Boss_Core", 11.6,
    m["bottom_mount_nut_holder_base_axis"](), m["bottom_mount_nut_holder_top_axis"](), *position)
camera = cameras[1]
seat_bottom, _ = m["camera_bracket_thumb_seat_z_bounds"](*nearest)
top = seat_bottom - m["camera_bracket_clamp_travel"](camera)
post = m["add_tapered_cylinder_z"]("Original_Bracket_Post", 9.0,
    m["FASTENER_POST_DIAMETER"] / 2.0, 3.2 - m["BOOLEAN_OVERLAP"], top, *nearest)
assert m["intersection_metrics"](core, post, "protected_boss_core", force_exact=True)[2] < 0.001

# No mount cut may remove material from the nearby post's load-bearing root.
z0, z1 = 3.3, 16.0
def post_radius(z):
    start = 3.2 - m["BOOLEAN_OVERLAP"]
    return 9.0 + (m["FASTENER_POST_DIAMETER"] / 2.0 - 9.0) * (z - start) / (top - start)
witness = m["add_tapered_cylinder_z"]("Post_Root_Witness",
    post_radius(z0) - 0.05, post_radius(z1) - 0.05, z0, z1, *nearest)
bm = bmesh.new()
bm.from_mesh(witness.data)
expected = abs(bm.calc_volume(signed=True))
bm.free()
actual = m["intersection_metrics"](witness, base, "post_root_material", force_exact=True)[2]
assert abs(actual - expected) < 0.001, (actual, expected)

for label, probe in (
    ("bolt", m["add_cylinder_z"]("Bolt_Access", 3.35, -1, 14, *position)),
    ("nut", m["add_bottom_mount_hex_prism"]("Nut_Pocket_Access", position,
        m["bottom_mount_nut_pocket_across_flats"]() - 0.1,
        m["bottom_mount_nut_seat_axis"]() + 0.05,
        m["bottom_mount_nut_snap_shoulder_axis"]() - 0.05, 0.0)),
):
    assert m["intersection_metrics"](base, probe, label, force_exact=True)[2] < 0.001

print("BOTTOM_MOUNT_REGRESSION PASS 11.585 mm forward, Y=0, rim/post union, "
      "0.4 mm maximum boss-edge overlap, intact post root, nut/bolt access, "
      "manual intrusion rejection and conservative tilted-mount fallback")
