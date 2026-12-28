"""Equal-height storage drawers and fixed upper front."""
from .fronts import handle_opening
from .parameters import REVEAL


def build(model):
    layout = model.layout
    upper_fixed_z = 29.125
    seam = 2 * REVEAL
    bottom = 21.125
    top = upper_fixed_z - seam
    height = (top - bottom - seam) / 2
    assert height > 0, 'Dog platform leaves no room for the drawer fronts'

    x = layout.right_x + model.p['drawer_side_space'] + seam
    width = layout.right_clear - 2 * (model.p['drawer_side_space'] + seam)
    y = 4.5
    depth = 12
    thickness = .5
    side_height = height - 1.875
    assert side_height > 0, 'Drawer front leaves no room for the drawer box sides'

    for index, z in enumerate((bottom, bottom + height + seam), start=1):
        name = f'drawer_{index}'
        front = model.add(
            f'{name}_front', layout.right_face_x, layout.front, z,
            layout.right_face_width, layout.front_thickness, height,
        )
        handle_opening(model, front)
        base_z = z + thickness
        model.add(f'{name}_bottom', x, y, base_z, width, depth, thickness)
        side_z = base_z + thickness
        for side, side_x in (('left', x), ('right', x + width - thickness)):
            model.add(f'{name}_{side}', side_x, y, side_z, thickness, depth, side_height)
        model.add(f'{name}_back', x + thickness, y, side_z, width - 2 * thickness, thickness, side_height)

    model.add(
        'upper_fixed_front', layout.right_face_x, layout.front, upper_fixed_z,
        layout.right_face_width, layout.front_thickness, layout.top_z - REVEAL - upper_fixed_z,
    )
