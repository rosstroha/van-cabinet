"""Review dependencies, not approval or a substitute for whole-model validation."""

SCOPES = ('structure', 'pullouts', 'door', 'plumbing', 'drawers')

# Only narrow inputs whose interfaces are known. Shared datums, fronts, hardware,
# carcass and validation code, and any new input invalidate every scope by default.
# File changes cover the whole module: e.g. drawers.py also places faces beside
# the door and dog deck, runners on the divider and catches near wall anchors.
_INPUTS = {
    ('structure', 'pullouts'): ('dog_weight_lb', 'person_weight_lb', 'toilet_sled_depth'),
    ('structure', 'pullouts', 'door'): (
        'toilet_travel', 'dog_travel', 'cabinet/toilet.py', 'slide_length',
        'slide_side_clearance', 'decision:Toilet support concept',
    ),
    ('structure', 'pullouts', 'door', 'drawers'): (
        'dog_deck_z', 'slide_height', 'cabinet/dog_platform.py', 'decision:Dog platform',
        'handle_width', 'handle_height', 'handle_edge_inset',
    ),
    ('structure', 'door', 'plumbing'): (
        'sink_from_wall', 'sink_cutout_width_mm', 'sink_cutout_depth_mm',
        'decision:Structural countertop',
    ),
    ('structure', 'plumbing'): (
        'c_pillar_foot_depth', 'c_pillar_foot_height', 'c_pillar_foot_width',
        'c_pillar_foot_clearance', 'cabinet/vehicle.py',
    ),
    ('structure', 'pullouts', 'door', 'plumbing'): (
        'toe_kick_height', 'toe_kick_recess', 'decision:Component envelopes',
    ),
    ('structure', 'pullouts', 'plumbing', 'drawers'): (
        'water_entry_height', 'water_entry_from_wall', 'water_entry_diameter',
        'back_bottom',
    ),
    ('structure', 'plumbing', 'drawers'): ('decision:Storage drawer construction',),
    ('drawers',): ('drawer_joint_depth', 'drawer_cutter_diameter'),
}
_BY_INPUT = {key: scopes for scopes, keys in _INPUTS.items() for key in keys}


def affected_scopes(key):
    """Accept a parameter name, repository-relative path or decision:<title>."""
    return _BY_INPUT.get(key, SCOPES)


# Keep shared safety and interface findings visible from either side of a joint.
_COMMON = {'vehicle-limits', 'restraint'}
_SLIDES = {'toilet-slides', 'dog-slides'}
_LOADS = {'seated-load', 'dog-load'}
_STORAGE = {'drawer-1', 'drawer-2', 'catch-1', 'catch-2'}
_WATER = {'water-passage', 'cnc-bores'}
_ACCESS = {'access-door', 'tank-removal', 'sink-service', 'sink-template'}
_CHECKS = {
    'structure': _LOADS | {
        'assembly', 'anchors', 'motion', 'running-clearance', 'sink-template',
        'cnc-stock', 'cnc-back', 'cnc-bores', 'cnc-pulls', 'pillar',
    },
    'pullouts': _SLIDES | _LOADS | _WATER | {
        'anchors', 'motion', 'running-clearance', 'access-door', 'cnc-vents', 'cnc-pulls',
    },
    'door': _ACCESS | _SLIDES | {'hinge-cups', 'motion', 'cnc-vents', 'cnc-pulls'},
    'plumbing': _ACCESS | _WATER | {'hinge-cups', 'pillar', 'motion', 'running-clearance', 'toilet-slides'},
    'drawers': _STORAGE | _WATER | {
        'access-door', 'motion', 'dog-slides', 'cnc-pulls', 'cnc-back', 'anchors',
    },
}


_BY_SCOPE = {scope: frozenset(_COMMON | checks) for scope, checks in _CHECKS.items()}


def check_ids(scope):
    """Engineering findings to include when inspecting one scope."""
    return _BY_SCOPE[scope]
