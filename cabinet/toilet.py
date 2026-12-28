"""Attached moving front, flat sled and reserved toilet volume."""
from .fronts import handle_opening, vent
from .hardware import add_slide_envelopes
from .parameters import DECK_THICKNESS, REVEAL, TOILET_SIZE


def add_front(model):
    layout = model.layout
    bottom = model.p['toe_kick_height'] + REVEAL
    front = model.add(
        'toilet_drawer_front', layout.right_face_x, layout.front, bottom,
        layout.right_face_width, layout.front_thickness, 17.875 - bottom, moving='toilet',
    )
    vent(model, front, layout.right_center, 13.5)
    handle_opening(model, front)


def add_sled(model):
    layout = model.layout
    z = model.p['toe_kick_height']
    y = layout.deck_y
    model.add(
        'toilet_sled', layout.deck_x, y, z,
        layout.deck_width, layout.deck_depth, DECK_THICKNESS, moving='toilet',
    )
    add_slide_envelopes(model, 'toilet', z)
    x = layout.right_x + (layout.right_clear - TOILET_SIZE[0]) / 2
    model.envelope(
        'toilet_335_reserved_envelope', x, y, z + DECK_THICKNESS,
        *TOILET_SIZE, 'toilet', 'toilet',
    )
