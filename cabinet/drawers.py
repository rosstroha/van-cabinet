"""Storage drawers with separate overlay faces and captured bottoms."""
import cadquery as cq

from .fronts import handle_opening
from .model import MM, box
from .parameters import REVEAL

# Blum TANDEM plus BLUMOTION 563H3050B, US catalog pp. 11, 14–15.
# Use factory metric dimensions rather than the rounded inch equivalents.
BOX_LENGTH = 305 / MM
INSIDE_DEDUCTION = 42 / MM
BOTTOM_RECESS = 13 / MM
LOWER_CLEARANCE = 14 / MM
NOTCH_WIDTH = 35 / MM
RUNNER_LENGTH = 319 / MM
SETBACK = 3 / MM


def _runner_prep(inner_front, back, bottom, inside_left, inside_right):
    """Clear both runner corridors. Only the back takes the hook bores."""
    _, rear, z = back['origin']
    for edge, direction in ((inside_left, 1), (inside_right, -1)):
        start = edge if direction == 1 else edge - NOTCH_WIDTH
        # Front relief follows the planning envelope, pending a clip test fit.
        for wall in (inner_front, back):
            notch = box(start, wall['origin'][1], z, NOTCH_WIDTH, wall['dims'][1], BOTTOM_RECESS)
            wall['shape'] = wall['shape'].cut(notch).clean()

        # A 10 mm bore reaches the captured bottom beyond the back groove.
        center = (edge * MM + direction * 7, rear * MM, z * MM + 24)
        drill = cq.Solid.makeCylinder(3, 10, center, (0, 1, 0))
        for panel in (back, bottom):
            panel['shape'] = panel['shape'].cut(drill).clean()


def _runners(model, name, z, side_gap):
    """Reserve the mounting flange and U-shaped under-drawer corridor."""
    layout = model.layout
    rear = layout.carcass_front - SETBACK - RUNNER_LENGTH
    low = z - LOWER_CLEARANCE
    span = INSIDE_DEDUCTION / 2 + NOTCH_WIDTH
    for side, x in (('left', layout.right_x), ('right', layout.width - layout.thickness - span)):
        runner = model.envelope(
            f'{name}_tandem_{side}_installation_envelope', x, rear, low,
            span, RUNNER_LENGTH, 46 / MM, 'hardware',
        )
        # Leave the side wall clear above the 14 mm under-runner space.
        # The outside flange height is a planning allowance, not a rail profile.
        wall_x = x + side_gap if side == 'left' else x + NOTCH_WIDTH
        channel_x = x + span - NOTCH_WIDTH if side == 'left' else x
        side_wall = box(wall_x, rear, z, layout.thickness, RUNNER_LENGTH, 32 / MM)
        above_bottom = box(channel_x, rear, z + BOTTOM_RECESS, NOTCH_WIDTH, RUNNER_LENGTH, 19 / MM)
        runner['shape'] = runner['shape'].cut(side_wall, above_bottom).clean()


def _rear_catch(model, name, rear, index):
    """Clearance only: the fixed catch and keeper share one latched volume."""
    layout = model.layout
    center = layout.right_center
    # Center the block between the 1″-pitch mounting slots, below the water
    # passage for the lower drawer and above it for the upper drawer.
    block_thickness = .375
    slot_gap_center = model.p['back_bottom'] + 3.5 + 4 * (index - 1)
    shelf_top = slot_gap_center + block_thickness / 2
    # Southco J-C3-8: 72 mm keeper, 7 mm frame setback, 13.7 mm body.
    # Round up to 14 mm high and allow 45 mm behind the drawer for engagement.
    model.envelope(
        f'{name}_southco_installation_envelope',
        center - 36 / MM, rear - 45 / MM, shelf_top,
        72 / MM, 45 / MM, 14 / MM, 'hardware',
    )
    model.envelope(
        f'{name}_catch_support_installation_envelope',
        center - 1.5, layout.thickness, shelf_top - block_thickness,
        3, rear - 7 / MM - layout.thickness, block_thickness, 'hardware',
    )


def _box(model, name, front, x, width, height):
    layout = model.layout
    t = layout.thickness
    joint = model.p['drawer_joint_depth']
    rear = layout.front - BOX_LENGTH
    z = front['origin'][2] + LOWER_CLEARANCE
    wall_height = height - 1.375
    bottom_z = z + BOTTOM_RECESS

    if joint >= t or model.p['drawer_cutter_diameter'] > t:
        raise ValueError('Drawer joint must leave backing stock and fit the cutter')
    if wall_height <= BOTTOM_RECESS + t or height - LOWER_CLEARANCE - wall_height <= model.p['handle_height']:
        raise ValueError('Drawer walls must capture the bottom and clear the pull')

    # Both end walls seat in the side rabbets. The bottom engages all four walls.
    inset = t - joint
    span = width - 2 * inset
    inner_front = model.add(f'{name}_inner_front', x + inset, layout.front - t, z, span, t, wall_height)
    back = model.add(f'{name}_back', x + inset, rear, z, span, t, wall_height)
    bottom = model.add(
        f'{name}_bottom', x + inset, rear + inset, bottom_z,
        span, BOX_LENGTH - 2 * inset, t,
    )

    for edge, side_x in (('left', x), ('right', x + width - t)):
        side = model.add(f'{name}_{edge}', side_x, rear, z, t, BOX_LENGTH, wall_height)
        side['shape'] = side['shape'].cut(inner_front['shape'], back['shape'], bottom['shape']).clean()

    for wall in (inner_front, back):
        wall['shape'] = wall['shape'].cut(bottom['shape'])

    _runner_prep(inner_front, back, bottom, x + t, x + width - t)
    return rear, z


def build(model):
    layout = model.layout
    upper_fixed_z = 29.125
    seam = 2 * REVEAL
    bottom = 21.125
    top = upper_fixed_z - seam
    height = (top - bottom - seam) / 2
    assert height > 0, 'Dog platform leaves no room for the drawer fronts'

    slide_space = INSIDE_DEDUCTION / 2 - layout.thickness
    if not 12 <= layout.thickness * MM <= 16:
        raise ValueError('Verify TANDEM 563H fit for drawer sides outside the 12–16 mm sizing table')
    x = layout.right_x + slide_space
    width = layout.right_clear - 2 * slide_space

    for index, z in enumerate((bottom, bottom + height + seam), start=1):
        name = f'drawer_{index}'
        front = model.add(
            f'{name}_front', layout.right_face_x, layout.front, z,
            layout.right_face_width, layout.front_thickness, height,
        )
        handle_opening(model, front)
        rear, box_z = _box(model, name, front, x, width, height)
        _runners(model, name, box_z, slide_space)
        _rear_catch(model, name, rear, index)

    model.add(
        'upper_fixed_front', layout.right_face_x, layout.front, upper_fixed_z,
        layout.right_face_width, layout.front_thickness, layout.top_z - REVEAL - upper_fixed_z,
    )
