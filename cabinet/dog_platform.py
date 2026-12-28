"""Dog deck and attached full-overlay face."""
from .fronts import handle_opening
from .hardware import add_slide_envelopes
from .parameters import DECK_THICKNESS, REVEAL


def build(model):
    layout = model.layout
    z = model.p['dog_deck_z']
    model.add(
        'dog_deck', layout.deck_x, layout.deck_y, z,
        layout.deck_width, layout.deck_depth, DECK_THICKNESS, moving='dog',
    )
    front = model.add(
        'dog_front', layout.right_face_x, layout.front, z - REVEAL,
        layout.right_face_width, layout.front_thickness, 3.125, moving='dog',
    )
    handle_opening(model, front)
    add_slide_envelopes(model, 'dog', z)
