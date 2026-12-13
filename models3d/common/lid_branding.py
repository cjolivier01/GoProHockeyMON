"""Shared Mission 1 lettering and hockey artwork for camera lids."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mission1-field-case'))
import mission1_field_case_blender as artwork

INLAY_DEPTH = artwork.LID_INLAY_DEPTH
# The camera side is -Y. Leave the service hatch at Y=-60 unobstructed.
ARTWORK_Y_OFFSET = 32.0


def build_lid_inlay(lid, top, cut, fuse, *, transform=None,
                    name='HockeyMON yellow inlay'):
    z0 = top - INLAY_DEPTH
    text = artwork.add_text_mesh(
        name, 'HockeyMON', artwork.LID_LOGO_TEXT_SIZE,
        artwork.LID_LOGO_TEXT_MAX_WIDTH,
        (0, artwork.LID_LOGO_TEXT_CENTER_Y + ARTWORK_Y_OFFSET, z0),
        INLAY_DEPTH, font=artwork.load_embedded_logo_font(),
        outline_offset=artwork.LID_LOGO_TEXT_OUTLINE_OFFSET,
    )
    # Text is read from above: its right runs toward -X and its top toward -Y.
    text.rotation_euler.z = math.pi
    pieces = [text]

    def rounded(name, size, xy):
        return artwork.add_rounded_prism(
            name, *size, z0, top, size[1] / 2, xy,
        )

    icon_y = artwork.LID_HOCKEY_ICON_CENTER_Y + ARTWORK_Y_OFFSET
    sticks = []
    for handle, heel, blade_xy in zip(
        artwork.LID_HOCKEY_STICK_HANDLES_XY,
        artwork.LID_HOCKEY_STICK_HEELS_XY,
        artwork.LID_HOCKEY_STICK_BLADE_CENTERS_XY,
    ):
        dx, dy = heel[0] - handle[0], heel[1] - handle[1]
        shaft = rounded('Hockey stick shaft',
                        (math.hypot(dx, dy), artwork.LID_HOCKEY_STICK_SHAFT_WIDTH), (0, 0))
        shaft.matrix_world = Matrix.Translation(
            ((handle[0] + heel[0]) / 2, icon_y + (handle[1] + heel[1]) / 2, 0)
        ) @ Matrix.Rotation(math.atan2(dy, dx), 4, 'Z')
        blade = rounded('Hockey stick blade', artwork.LID_HOCKEY_STICK_BLADE_SIZE,
                        (blade_xy[0], icon_y + blade_xy[1]))
        fuse(shaft, blade)
        sticks.append(shaft)
    fuse(sticks[0], sticks[1])
    pieces.append(sticks[0])
    puck = artwork.LID_HOCKEY_PUCK_CENTER_XY
    pieces.append(rounded('Hockey puck', artwork.LID_HOCKEY_PUCK_SIZE,
                          (puck[0], icon_y + puck[1])))
    width, height = artwork.LID_LOGO_BLOCK_SIZE
    for i in range(4):
        pieces.append(artwork.add_rounded_prism(
            'Logo block', width, height, z0, top, 0.7,
            ((i - 1.5) * (width + artwork.LID_LOGO_BLOCK_GAP),
             artwork.LID_LOGO_BLOCK_CENTER_Y + ARTWORK_Y_OFFSET),
        ))
    bpy.ops.object.select_all(action='DESELECT')
    for obj in pieces:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = text
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    artwork.cleanup_mesh(text)
    if transform is not None:
        text.data.transform(transform)
    cutter = text.copy()
    cutter.data = text.data.copy()
    bpy.context.collection.objects.link(cutter)
    for vertex in cutter.data.vertices:
        if vertex.co.z > top - 0.01:
            vertex.co.z += artwork.LID_INLAY_CUTTER_OVERTRAVEL
    cut(lid, cutter)
    return text
