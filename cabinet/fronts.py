"""Cut the bed-inspired slots and finger pulls. Keep their locations for the drawings."""
import cadquery as cq

from .model import MM, box


def vent(model, part, center_x, z):
    _, y, _ = part['origin']
    _, depth, _ = part['dims']
    cutter = None
    for index in range(9):
        x = center_x + (index - 4) * .42
        length = .85 if index in (0, 8) else 1.25
        width = .125
        angle = 45
        slot = (
            cq.Workplane('XZ')
            .center(x * MM, z * MM)
            .slot2D(length * MM, width * MM, angle)
            .extrude((depth + .2) * MM, both=True)
            .translate((0, (y + depth / 2) * MM, 0))
            .val()
        )
        cutter = slot if cutter is None else cutter.fuse(slot)
        model.vents.append((x, z, length, width, angle))

    part['shape'] = part['shape'].cut(cutter)


def handle_opening(model, part, *, from_left=False):
    p = model.p
    x, y, z = part['origin']
    width, depth, height = part['dims']
    opening_width = p['handle_width']
    opening_height = p['handle_height']
    inset = p['handle_edge_inset']
    opening_x = x + inset if from_left else x + width - inset - opening_width
    bottom = z + height - opening_height
    radius = opening_height / 2
    assert opening_width > 2 * radius
    assert opening_height < height
    assert opening_x >= x and opening_x + opening_width <= x + width

    cutter = box(
        opening_x, y - .1, bottom + radius,
        opening_width, depth + .2, height - radius,
    )
    cutter = cutter.fuse(box(
        opening_x + radius, y - .1, bottom,
        opening_width - 2 * radius, depth + .2, radius,
    ))
    for center_x in (opening_x + radius, opening_x + opening_width - radius):
        corner = (
            cq.Workplane('XZ')
            .center(center_x * MM, (bottom + radius) * MM)
            .circle(radius * MM)
            .extrude((depth + .2) * MM, both=True)
            .translate((0, (y + depth / 2) * MM, 0))
            .val()
        )
        cutter = cutter.fuse(corner)

    part['shape'] = part['shape'].cut(cutter)
    model.handles[part['name']] = (opening_x, bottom, opening_width, opening_height)
