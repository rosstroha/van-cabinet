"""Left bay access, provisional components and the bed-side service passage."""
import cadquery as cq

from .fronts import handle_opening, vent
from .model import MM, box
from .parameters import REVEAL


def add_fronts(model):
    layout = model.layout
    t = layout.thickness
    bottom = model.p['toe_kick_height'] + REVEAL
    service_z = 26
    door = model.add(
        'tank_access_door', REVEAL, layout.front, bottom,
        layout.left_face_width, t, service_z - 2 * REVEAL - bottom,
    )
    vent(model, door, 6.5, 22.8)
    vent(model, door, 6.5, 4)
    handle_opening(model, door)
    model.add(
        'sink_service_front', REVEAL, layout.front, service_z,
        layout.left_face_width, t, layout.top_z - REVEAL - service_z,
    )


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
    model.envelope(
        'COMET_19L_reserved_envelope', x, 3, t + carrier['dims'][2],
        width, 170 / MM, 475 / MM, 'tank',
    )
    sink = model.envelope(
        'VA930_sink_reserved_envelope', x, 2.125, layout.height - 145 / MM,
        width, 380 / MM, 145 / MM, 'sink',
    )
    _cut_sink_opening(model, sink)


def cut_water_passage(model):
    # Bed is on the right when viewed from the front. Route behind the drawers.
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
