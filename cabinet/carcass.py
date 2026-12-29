"""Carcass, recessed plinth and structural countertop blank."""
from .hardware import cut_mounting_slots
from .model import box


def build(model):
    p = model.p
    layout = model.layout
    t = layout.thickness
    inside_width = layout.width - 2 * t
    toe_height = p['toe_kick_height']
    kick_front = layout.kick_front

    left = model.add('left_side', 0, 0, 0, t, layout.carcass_front, layout.top_z)
    right = model.add('right_side', layout.width - t, 0, 0, t, layout.carcass_front, layout.top_z)
    back = model.add('back', t, 0, p['back_bottom'], inside_width, t, layout.top_z - p['back_bottom'])
    cut_mounting_slots(model, back)
    divider = model.add('divider', layout.divider_x, t, 0, t, layout.carcass_front - t, layout.top_z)

    for panel in (left, right, divider):
        recess = box(
            panel['origin'][0] - .01, kick_front, -.01,
            t + .02, layout.depth - kick_front + .1, toe_height + .01,
        )
        panel['shape'] = panel['shape'].cut(recess)

    # The toe kick crosses the divider but stops between the sides.
    notch = box(layout.divider_x - .01, kick_front - t, -.01, t + .02, t + .02, toe_height + .01)
    divider['shape'] = divider['shape'].cut(notch)
    model.add('tank_base', t, t, 0, p['left_clear'], kick_front - t - t, t)
    strip_depth = p['floor_strip_depth']
    model.add('right_floor_strip', layout.right_x, kick_front - t - strip_depth, 0,
              layout.right_clear, strip_depth, t)
    kick = model.add('toe_kick', t, kick_front - t, 0, inside_width, t, toe_height)
    relief = box(
        layout.sled_x, kick_front - t, layout.kick_under_sled,
        layout.sled_width, t, p['toe_kick_sled_relief'],
    )
    kick['shape'] = kick['shape'].cut(relief)
    model.add('countertop', 0, 0, layout.top_z, layout.width, layout.depth, p['top_thickness'], 'top')

    rail_height = 2.5
    for side, x, width in (('left', t, p['left_clear']), ('right', layout.right_x, layout.right_clear)):
        model.add(f'lower_structural_rail_{side}', x, t, toe_height - rail_height, width, .5, rail_height)
