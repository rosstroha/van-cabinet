"""MOVENTO shelf and lock planning spaces, not hardware machining profiles."""
from .fronts import handle_opening
from .model import MM, box
from .parameters import DECK_THICKNESS


# Blum US MOVENTO, pp. 14–15 and 28, frameless installation.
RUNNER = 'Blum MOVENTO 763.3810S'
LOCK = '295H5700'
ROD = 'ZST.1089W'
NOMINAL_MM = 381
RUNNER_MM = 392
MIN_DEPTH_MM = 401
SIDE_GAP = 11 / MM
EDGE_WIDTH = 10 / MM
RECESS = 13 / MM
REAR_CLEAR = 20 / MM
ROD_INSET = 43.5 / MM
FRONT_TOP = 20.6875


def _hardware(model, rear, z):
    layout = model.layout
    start = layout.carcass_front - (RUNNER_MM + 3) / MM
    low = z - RECESS - 16 / MM
    lock_rear = rear - 28 / MM

    # Reserve the rod's cut length across the rear linkage space.
    model.envelope(
        'dog_sync_rod_installation_envelope', layout.right_x + ROD_INSET, lock_rear, z - RECESS,
        layout.right_clear - 2 * ROD_INSET, rear - lock_rear, RECESS, 'hardware', 'dog',
    )

    for side in ('left', 'right'):
        # Measure each clearance from the nearest cabinet wall.
        def x(offset, width):
            if side == 'left':
                return layout.right_x + offset
            return layout.width - layout.thickness - offset - width

        # Partition the side gap between the stationary mounting flange and
        # the moving release lever. Confirm their actual profiles on hardware.
        flange = 6 / MM
        span = SIDE_GAP + EDGE_WIDTH + 50 / MM
        runner = model.envelope(
            f'dog_movento_{side}_installation_envelope', x(0, span), start, low,
            span, RUNNER_MM / MM, 38 / MM, 'hardware',
        )
        above_rail = box(
            x(flange, span - flange), start, z - RECESS,
            span - flange, RUNNER_MM / MM, 22 / MM,
        )
        runner['shape'] = runner['shape'].cut(above_rail).clean()

        # These rectangular zones locate the two lock halves and release
        # access. They do not simulate the hook engaging the fixed latch.
        model.envelope(
            f'dog_latch_{side}_installation_envelope',
            x(0, flange), layout.carcass_front - 56 / MM, low + 38 / MM,
            flange, 56 / MM, z + DECK_THICKNESS - (low + 38 / MM), 'hardware',
        )
        model.envelope(
            f'dog_lock_{side}_installation_envelope',
            x(SIDE_GAP, ROD_INSET - SIDE_GAP), lock_rear, z - RECESS,
            ROD_INSET - SIDE_GAP, rear + REAR_CLEAR - lock_rear, RECESS, 'hardware', 'dog',
        )
        model.envelope(
            f'dog_release_{side}_installation_envelope',
            x(flange, SIDE_GAP - flange), lock_rear, z - RECESS,
            SIDE_GAP - flange, rear + 75 / MM - lock_rear, RECESS + DECK_THICKNESS, 'hardware', 'dog',
        )


def build(model):
    layout = model.layout
    z = model.p['dog_deck_z']
    left = layout.right_x + SIDE_GAP
    width = layout.right_clear - 2 * SIDE_GAP
    depth = (NOMINAL_MM - 28) / MM
    rear = layout.front - depth

    model.add('dog_deck', left, rear, z, width, depth, DECK_THICKNESS, moving='dog')
    for side, x in (('left', left), ('right', left + width - EDGE_WIDTH)):
        model.add(
            f'dog_edge_{side}', x, rear + REAR_CLEAR, z - RECESS,
            EDGE_WIDTH, depth - REAR_CLEAR, RECESS, moving='dog',
        )

    front_bottom = 17.9375
    front = model.add(
        'dog_front', layout.right_face_x, layout.front, front_bottom,
        layout.right_face_width, layout.front_thickness, FRONT_TOP - front_bottom, moving='dog',
    )
    handle_opening(model, front)
    _hardware(model, rear, z)
