"""Left bay access, provisional components and the bed-side service passage."""
import cadquery as cq

from .fronts import handle_opening, vent
from .hardware import cut_hinge_cups
from .model import MM, box
from .parameters import REVEAL


def add_fronts(model):
    layout = model.layout
    bottom = model.p['toe_kick_height'] + REVEAL
    door = model.add(
        'tank_access_door', REVEAL, layout.front, bottom,
        layout.left_face_width, layout.front_thickness, layout.top_z - REVEAL - bottom,
    )
    vent(model, door, 6.5, 22.8)
    vent(model, door, 6.5, 4)
    handle_opening(model, door, from_left=True)
    cut_hinge_cups(model, door)


def _cut_sink_opening(model, sink):
    top = model.part('countertop')
    x, y, z = sink['origin']
    width, depth, height = sink['dims']
    cut_width = model.p['sink_cutout_width_mm'] / MM
    cut_depth = model.p['sink_cutout_depth_mm'] / MM
    if cut_width >= width or cut_depth >= depth:
        raise ValueError('The sink opening must leave bearing under the rim on all four sides.')

    cut_x = x + (width - cut_width) / 2
    cut_y = y + (depth - cut_depth) / 2
    opening = box(cut_x, cut_y, z, cut_width, cut_depth, height)
    top['shape'] = top['shape'].cut(opening)

    # Reserve the full outer footprint below the top until the bowl profile is known.
    # Only the opening is available to the sink within the countertop thickness.
    below = box(x, y, z, width, depth, model.layout.top_z - z)
    sink['shape'] = below.fuse(opening).clean()


def add_components(model):
    layout = model.layout
    t = layout.thickness
    clear = model.p['left_clear']
    carrier = model.add('tank_carrier', t + .25, 2.75, t, clear - .5, 7.25, .1, 'hardware', panel=False)
    width = 280 / MM
    x = t + (clear - width) / 2
    tank = model.envelope(
        'COMET_19L_reserved_envelope', x, 3, t + carrier['dims'][2],
        width, 170 / MM, 475 / MM, 'tank',
    )
    sink = model.envelope(
        'VA930_sink_reserved_envelope', x, model.p['sink_from_wall'], layout.height - 145 / MM,
        width, 380 / MM, 145 / MM, 'sink',
    )
    _cut_sink_opening(model, sink)
    _water_clearance(model, tank)


def _water_clearance(model, tank):
    """Reserve the full bore diameter under the sled and up behind the lifted tank."""
    p = model.p
    y = p['water_entry_from_wall']
    z = p['water_entry_height']
    radius = p['water_entry_diameter'] / 2
    riser = tank['origin'][0] + tank['dims'][0] / 2
    top = p['toe_kick_height'] + tank['dims'][2]
    bend = p['left_clear'] / 4
    width = model.layout.width

    # The bend is illustrative. The hose and its minimum bend radius are unknown.
    path = (
        cq.Workplane('XZ', origin=(0, y * MM, 0))
        .moveTo(width * MM, z * MM)
        .lineTo((riser + bend) * MM, z * MM)
        .tangentArcPoint((-bend * MM, bend * MM), relative=True)
        .lineTo(riser * MM, top * MM)
        .wire()
        .val()
    )
    route = model.envelope(
        'water_passage_installation_envelope', riser - radius, y - radius, z - radius,
        width - riser + radius, 2 * radius, top - z + radius, 'hardware',
    )
    route['centerline'] = path
    route['shape'] = (
        cq.Workplane('YZ', origin=(width * MM, y * MM, z * MM))
        .circle(radius * MM)
        .sweep(path)
        .val()
    )


def cut_water_passage(model):
    # The bed adjoins the right side when viewed from the front.
    p = model.p
    for name in ('right_side', 'divider'):
        panel = model.part(name)
        x = panel['origin'][0]
        t = panel['dims'][0]
        hole = (
            cq.Workplane('YZ')
            .center(p['water_entry_from_wall'] * MM, p['water_entry_height'] * MM)
            .circle(p['water_entry_diameter'] / 2 * MM)
            .extrude((t + .2) * MM, both=True)
            .translate(((x + t / 2) * MM, 0, 0))
            .val()
        )
        before = panel['shape'].Volume()
        panel['shape'] = panel['shape'].cut(hole)
        removed = (before - panel['shape'].Volume()) / MM**3
        assert removed > .1, f'Water passage did not cut {name}'
        model.service_cuts.append(dict(part=name, removed_volume_in3=round(removed, 6)))
