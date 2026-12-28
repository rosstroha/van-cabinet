"""Storage drawers with integral overlay fronts and captured bottoms."""
import cadquery as cq

from .fronts import handle_opening
from .model import MM
from .parameters import REVEAL


def _front_relief(side, radius):
    """T-bone relief at each stopped dado end, inside the front only."""
    x, y, z = side['origin']
    width, depth, height = side['dims']
    for cx in (x + radius, x + width - radius):
        for cz in (z, z + height):
            yield cq.Solid.makeCylinder(
                radius * MM, depth * MM, (cx * MM, y * MM, cz * MM), (0, 1, 0)
            )


def _box(model, name, front, x, width, height):
    layout = model.layout
    t = layout.thickness
    joint = model.p['drawer_joint_depth']
    radius = model.p['drawer_cutter_diameter'] / 2
    rear = 4.5  # Keep the rear datum clear of the water passage.
    depth = layout.front + joint - rear
    z = front['origin'][2] + .5
    wall_height = height - 1.375
    bottom_z = z + t / 2
    if joint >= min(t, layout.front_thickness) or radius * 2 > t:
        raise ValueError('Drawer joint must leave backing stock and fit the cutter')
    if wall_height <= 1.5 * t or height - .5 - wall_height - radius <= model.p['handle_height']:
        raise ValueError('Drawer grooves or relief would break through a wall or pull')

    # The bottom and back share a footprint across the box. Cut their mating
    # recesses from the full blanks before removing the groove from the back.
    inner_x = x + t - joint
    span = width - 2 * (t - joint)
    bottom_y = rear + t - joint
    bottom = model.add(f'{name}_bottom', inner_x, bottom_y, bottom_z,
                       span, depth - t + joint, t)
    back = model.add(f'{name}_back', inner_x, rear, z, span, t, wall_height)
    front_tools = [bottom['shape']]
    for edge, side_x in (('left', x), ('right', x + width - t)):
        side = model.add(f'{name}_{edge}', side_x, rear, z, t, depth, wall_height)
        front_tools.append(side['shape'])
        front_tools.extend(_front_relief(side, radius))
        side['shape'] = side['shape'].cut(back['shape']).cut(bottom['shape']).clean()

    back['shape'] = back['shape'].cut(bottom['shape'])
    front['shape'] = front['shape'].cut(*front_tools).clean()


def build(model):
    layout = model.layout
    upper_fixed_z = 29.125
    seam = 2 * REVEAL
    bottom = 21.125
    top = upper_fixed_z - seam
    height = (top - bottom - seam) / 2
    assert height > 0, 'Dog platform leaves no room for the drawer fronts'

    slide_space = model.p['drawer_side_space']
    x = layout.right_x + slide_space
    width = layout.right_clear - 2 * slide_space

    for index, z in enumerate((bottom, bottom + height + seam), start=1):
        name = f'drawer_{index}'
        front = model.add(
            f'{name}_front', layout.right_face_x, layout.front, z,
            layout.right_face_width, layout.front_thickness, height,
        )
        handle_opening(model, front)
        _box(model, name, front, x, width, height)

    model.add(
        'upper_fixed_front', layout.right_face_x, layout.front, upper_fixed_z,
        layout.right_face_width, layout.front_thickness, layout.top_z - REVEAL - upper_fixed_z,
    )
