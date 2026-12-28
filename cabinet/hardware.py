"""Provisional mounts and fixed slide installation envelopes."""
import cadquery as cq

from .model import MM


SLIDE_CANDIDATE = 'KV 8908-16'


def cut_mounting_slots(model, back):
    layout = model.layout
    t = layout.thickness
    for row in range(9):
        z = model.p['back_bottom'] + 2 + row
        for column in range(5):
            x = 3.25 + column * 5.5 + (2.75 if row % 2 else 0)
            if x + 2.25 > layout.width - t:
                continue

            slot = (
                cq.Workplane('XZ')
                .center(x * MM, z * MM)
                .slot2D(4.5 * MM, .5 * MM, 0)
                .extrude((t + .2) * MM, both=True)
                .val()
            )
            back['shape'] = back['shape'].cut(slot)


def add_mount_rails(model):
    layout = model.layout
    bays = (
        ('left', layout.thickness, model.p['left_clear']),
        ('right', layout.right_x, layout.right_clear),
    )
    rows = (('low', model.p['toe_kick_height'] - 2.5), ('high', layout.top_z - 3))
    for side, x, width in bays:
        for label, z in rows:
            model.add(f'mount_rail_{side}_{label}', x, layout.thickness, z, width, .5, 2.5)


def add_slide_envelopes(model, mechanism, z):
    p = model.p
    layout = model.layout
    width = p['slide_side_clearance']
    y = layout.front - p['slide_length']
    for side, x in (('left', layout.right_x), ('right', layout.width - layout.thickness - width)):
        model.envelope(
            f'{mechanism}_slide_{side}_installation_envelope',
            x, y, z, width, p['slide_length'], p['slide_height'], 'hardware',
        )
