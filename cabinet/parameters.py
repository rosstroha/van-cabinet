"""Read the design inputs and derive the shared cabinet datums in inches."""
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = ROOT / 'parameters.json'
MAX_WIDTH = 30.125
REVEAL = .0625
DECK_THICKNESS = .75
TOILET_SIZE = (13.46, 15.03, 13.5)
REQUIRED = (
    'width', 'depth', 'height', 'plywood', 'top_thickness', 'left_clear',
    'front_thickness', 'front_gap', 'sink_from_wall', 'sink_cutout_width_mm', 'sink_cutout_depth_mm',
    'hinge_lower_from_bottom_mm', 'hinge_upper_from_top_mm',
    'handle_width', 'handle_height', 'handle_edge_inset',
    'c_pillar_foot_depth', 'c_pillar_foot_height', 'c_pillar_foot_width', 'c_pillar_foot_clearance',
    'toe_kick_height', 'toe_kick_sled_relief', 'toe_kick_recess', 'floor_strip_depth', 'back_bottom',
    'water_entry_height', 'water_entry_from_wall', 'water_entry_diameter',
    'toilet_sled_depth', 'dog_deck_z', 'slide_length', 'slide_side_clearance', 'slide_height',
    'drawer_joint_depth', 'drawer_cutter_diameter',
    'toilet_travel', 'dog_travel', 'dog_weight_lb', 'person_weight_lb',
)


def load_parameters(path=PARAMETERS):
    return json.loads(path.read_text(encoding='utf-8'))


def cad_inputs(parameters, root=ROOT):
    """Keep dimensions readable for review diffs and fingerprint the code that interprets them."""
    inputs = dict(parameters)
    sources = [root / 'build_concept.py', root / 'requirements-cad.txt']
    sources.extend(sorted((root / 'cabinet').rglob('*.py')))
    for path in sources:
        inputs[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()

    return inputs


class Layout:
    """Coordinates before export: the rear wall is y=0, the floor is z=0."""

    def __init__(self, p):
        for key in REQUIRED:
            value = p[key]
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError(f'Invalid positive numeric parameter: {key}')

        self.width = p['width']
        self.depth = p['depth']
        self.height = p['height']
        self.thickness = t = p['plywood']
        assert self.width <= MAX_WIDTH, 'Width exceeds side step limit'
        assert self.height >= 30 and self.depth >= 17.75, (
            'Rework vertical/operating clearances before shrinking further'
        )
        assert p['c_pillar_foot_width'] <= self.width, 'C-pillar foot wider than cabinet'

        self.divider_x = t + p['left_clear']
        self.right_x = self.divider_x + t
        self.right_clear = self.width - t - self.right_x
        self.right_center = self.right_x + self.right_clear / 2
        assert p['left_clear'] >= 12.5 and self.right_clear >= 15.5

        overhang = p['front_overhang']
        self.front_thickness = p['front_thickness']
        if not 0 <= overhang < self.depth - self.front_thickness - p['front_gap']:
            raise ValueError('Front overhang must leave room for the cabinet fronts.')

        # Pull-outs meet their attached faces. The fixed panels stop short of them.
        self.front = self.depth - overhang - self.front_thickness
        self.carcass_front = self.front - p['front_gap']
        self.top_z = self.height - p['top_thickness']
        self.kick_front = self.depth - p['toe_kick_recess']
        assert 0 < self.kick_front < self.carcass_front and p['toe_kick_height'] >= 3
        self.kick_under_sled = p['toe_kick_height'] - p['toe_kick_sled_relief']
        if self.kick_under_sled <= 0:
            raise ValueError('Sled relief must leave a continuous toe kick.')
        if not 0 < p['floor_strip_depth'] <= self.kick_front - 2 * t:
            raise ValueError('Floor strip must fit between the divider rear edge and the toe kick.')
        assert p['back_bottom'] < self.top_z - 10, 'Back panel is too short for the mounting slots'

        seam_x = self.divider_x + t / 2
        self.left_face_width = seam_x - 2 * REVEAL
        self.right_face_x = seam_x + REVEAL
        self.right_face_width = self.width - REVEAL - self.right_face_x

        self.sled_x = self.right_x + p['slide_side_clearance']
        self.sled_width = self.right_clear - 2 * p['slide_side_clearance']
        self.sled_depth = p['toilet_sled_depth']
        self.sled_y = self.front - self.sled_depth
        assert self.sled_width > 0, 'Slides leave no room for the toilet drawer'
        assert p['toe_kick_height'] + DECK_THICKNESS + TOILET_SIZE[2] < p['dog_deck_z'], (
            'Toilet must clear dog platform'
        )

        self.foot = tuple(p[f'c_pillar_foot_{axis}'] for axis in ('width', 'depth', 'height'))
        self.notch = tuple(size + p['c_pillar_foot_clearance'] for size in self.foot)
        assert all(size < limit for size, limit in zip(self.notch, self.outer))

    @property
    def outer(self):
        return self.width, self.depth, self.height
