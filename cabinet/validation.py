"""Solid validity, stock, installed clearances and sampled motion checks."""
from itertools import combinations, product

from . import dog_platform, drawers
from .hardware import HINGE, TOILET_SLIDE, hinge_cup_layout
from .model import MM, VOLUME_TOLERANCE
from .parameters import MAX_WIDTH
from .vehicle import pillar_foot


def _volume(a, b):
    return a.intersect(b).Volume() / MM**3


def _part_clashes(model, deployed):
    shapes = [
        (part['name'], model.positioned(part, True) if deployed else part['shape'])
        for part in model.parts
    ]
    clashes = []
    for (a, left), (b, right) in combinations(shapes, 2):
        volume = _volume(left, right)
        if volume > VOLUME_TOLERANCE:
            clashes.append(dict(a=a, b=b, volume_in3=round(volume, 6)))
    return clashes


def _component_clashes(model):
    clashes = []
    for envelope, part in product(model.env, model.parts):
        volume = _volume(envelope['shape'], part['shape'])
        if volume > VOLUME_TOLERANCE:
            clashes.append(dict(a=envelope['name'], b=part['name'], volume_in3=round(volume, 6)))
    return clashes


def _motion_clashes(model, mechanism):
    moving = [part for part in model.parts + model.env if part['moving'] == mechanism]
    obstacles = [part for part in model.parts if part['moving'] != mechanism]
    stroke = model.p[mechanism + '_travel']
    clashes = []
    for travel in (0, stroke / 2, stroke):
        for part in moving:
            moved = part['shape'].translate((0, travel * MM, 0))
            for obstacle in obstacles:
                volume = _volume(moved, obstacle['shape'])
                if volume > VOLUME_TOLERANCE:
                    clashes.append(dict(
                        part=part['name'], travel_inches=travel,
                        obstacle=obstacle['name'], volume_in3=round(volume, 6),
                    ))
    return clashes


def _combined_clashes(model):
    clashes = []
    for fraction in (0, .5, 1):
        travel = {
            'toilet': fraction * model.p['toilet_travel'],
            'dog': fraction * model.p['dog_travel'],
            'drawers': fraction * drawers.BOX_LENGTH,
            '': 0,
        }
        shapes = []
        for part in model.parts + model.env:
            # The STEP assemblies keep storage closed. Sample the viewer stroke here.
            storage = part['panel'] and part['name'].startswith('drawer_')
            distance = travel['drawers' if storage else part['moving']]
            shape = part['shape']
            if distance:
                shape = shape.translate((0, distance * MM, 0))
            shapes.append((part['name'], distance, shape))

        for (a, a_travel, left), (b, b_travel, right) in combinations(shapes, 2):
            # Equal displacements preserve the stowed fit.
            if a_travel == b_travel:
                continue
            volume = _volume(left, right)
            if volume > VOLUME_TOLERANCE:
                clashes.append(dict(
                    a=a, b=b, toilet_travel_inches=travel['toilet'],
                    dog_travel_inches=travel['dog'], drawer_travel_inches=travel['drawers'],
                    volume_in3=round(volume, 6),
                ))
    return clashes


def _pillar_clashes(model):
    foot = pillar_foot(model)
    clashes = []
    for part in model.parts:
        volume = _volume(part['shape'], foot)
        if volume > VOLUME_TOLERANCE:
            clashes.append(dict(part=part['name'], volume_in3=round(volume, 6)))
    return clashes


def validate(model):
    p = model.p
    layout = model.layout
    checks = [
        dict(name=part['name'], valid=part['shape'].isValid(), solids=len(part['shape'].Solids()))
        for part in model.parts + model.env
    ]
    invalid = [check['name'] for check in checks if not check['valid'] or check['solids'] != 1]
    if invalid:
        # Boolean operations and engineering measurements need valid, single solids.
        return dict(
            status='failed', outer_inches=list(layout.outer), solid_checks=checks,
            failures=['Invalid or non-single solids: ' + ', '.join(invalid)], engineering=[],
        )

    pillar = _pillar_clashes(model)

    panels = model.panels
    return dict(
        status='preliminary_geometry_only',
        outer_inches=list(layout.outer),
        max_width_inches=MAX_WIDTH,
        width_margin_inches=MAX_WIDTH - layout.width,
        dog_deck_inches=list(model.part('dog_deck')['dims']),
        handle_openings=dict(
            parts=list(model.handles), width_inches=p['handle_width'],
            height_inches=p['handle_height'], edge_inset_inches=p['handle_edge_inset'],
            left_pull_parts=['tank_access_door'],
        ),
        dog_deck_stowed_front_y_inches=round(layout.depth - layout.front, 6),
        drawer_front_height_inches=round(model.part('drawer_1_front')['dims'][2], 6),
        right_clear_inches=layout.right_clear,
        rear_gap_inches=model.part('back')['origin'][1],
        c_pillar_depth_inches=p['c_pillar_foot_depth'],
        solid_checks=checks,
        c_pillar_foot=dict(
            width_inches=p['c_pillar_foot_width'], height_inches=p['c_pillar_foot_height'],
            depth_inches=p['c_pillar_foot_depth'], clearance_inches=p['c_pillar_foot_clearance'],
            notch_inches=list(layout.notch), position='left rear corner',
            notched_parts=model.notched_parts, intersections=pillar,
        ),
        front_overhang_inches=p['front_overhang'],
        front_thickness_inches=layout.front_thickness,
        carcass_depth_inches=layout.carcass_front,
        front_gap_inches=round(layout.front - layout.carcass_front, 6),
        access_door=dict(
            hinge_side='right', mounting_panel='divider', hinge_type=HINGE,
            cnc_face='inside', cnc_origin='bottom hinge-side corner, hinge edge on left',
            cups=hinge_cup_layout(p, model.part('tank_access_door')['dims'][2] * MM),
            drilling_confirmed=False,
        ),
        toe_kick_inches=dict(
            height=p['toe_kick_height'],
            recess=p['toe_kick_recess'] - p['front_overhang'],
            sled_relief=dict(
                from_left_end=layout.sled_x - layout.thickness,
                width=layout.sled_width,
                depth=p['toe_kick_sled_relief'],
                remaining_height=layout.kick_under_sled,
            ),
        ),
        cabinet_has_feet=False,
        carcass_floor_z_inches=0,
        water_entry=dict(
            side='right', height=p['water_entry_height'], from_wall=p['water_entry_from_wall'],
            diameter=p['water_entry_diameter'], cuts=model.service_cuts,
        ),
        parts_fit_48_in_stock=all(sorted(part['dims'])[-2] <= 48 for part in panels),
        parts_fit_48_by_48_in_stock=all(max(part['dims']) <= 48 for part in panels),
        stowed_part_intersections=_part_clashes(model, False),
        deployed_part_intersections=_part_clashes(model, True),
        dog_motion_stowed_intersections=_motion_clashes(model, 'dog'),
        toilet_motion_stowed_intersections=_motion_clashes(model, 'toilet'),
        combined_motion_stowed_intersections=_combined_clashes(model),
        dog_platform=dict(
            runner=dog_platform.RUNNER, shelf_lock=dog_platform.LOCK, rod=dog_platform.ROD,
            rod_cut_mm=round((layout.right_clear - 2 * dog_platform.ROD_INSET) * MM, 3),
            walking_height_inches=p['dog_deck_z'] + model.part('dog_deck')['dims'][2],
            preview_travel_inches=p['dog_travel'], runner_length_mm=dog_platform.RUNNER_MM,
            hardware_clearance_only=True, jumping_capacity_verified=False,
        ),
        toilet_slide_envelope=dict(
            candidate=TOILET_SLIDE, side_clearance_inches=p['slide_side_clearance'],
            closed_length_inches=p['slide_length'], vertical_envelope_inches=p['slide_height'],
            toilet_travel_inches=p['toilet_travel'],
            fully_extended_length_inches=p['slide_length'] + p['toilet_travel'],
            modeled_as_installation_clearance_not_hardware=True,
        ),
        storage_drawers=dict(
            runner=f'Blum TANDEM plus BLUMOTION {drawers.RUNNER}',
            runner_length_mm=drawers.RUNNER_LENGTH * MM,
            preview_travel_inches=drawers.BOX_LENGTH,
            usable_depth_mm=round((drawers.BOX_LENGTH - 2 * layout.thickness) * MM, 3),
            locking_devices=['T51.1901 L', 'T51.1901 R'],
            catch='Southco C3-805',
            hardware_clearance_only=True,
            clip_mount_confirmed=False,
            fastener_drilling_confirmed=False,
        ),
        component_intersections=_component_clashes(model),
        caveats=[
            f'{TOILET_SLIDE} and {dog_platform.RUNNER} envelopes omit telescoping geometry',
            'Dog shelf lock and rod spaces do not verify release access, engagement, jumping loads or closed restraint.',
            'KV manufacturer prohibits use as a pull-out platform supporting human weight; toilet seated use is not approved by this hardware selection',
            'No human load rating or verification for seated use',
            'No travel lock, anchoring, door attachment fastener or structural load path is modeled',
            'No full motion/hinge/plumbing verification',
            'Structural countertop has a provisional rectangular opening. Confirm the corner template, rim support and joints.',
            'Upper drawer runners, latched catches and supports are static clearance spaces. Verify operating travel and retention.',
            'Trial-fit the T51.1901 clips against the inner fronts before cutting the provisional runner reliefs. Verify overlay fasteners.',
            'Clearance envelopes omit fittings and moving lids',
            f'Depth {layout.depth:g} inches is provisional; confirm against actual finished van',
            'C-pillar foot check assumes projection from the wall plane at finished-floor height',
        ],
    )


def clash_failures(report):
    checks = (
        ('Stowed part clashes', report['stowed_part_intersections']),
        ('Deployed part clashes', report['deployed_part_intersections']),
        ('Dog platform motion clashes', report['dog_motion_stowed_intersections']),
        ('Toilet drawer motion clashes', report['toilet_motion_stowed_intersections']),
        ('Combined toilet, dog and storage motion clashes', report['combined_motion_stowed_intersections']),
        ('C-pillar foot clearance clashes', report['c_pillar_foot']['intersections']),
    )
    failures = [label for label, clashes in checks if clashes]
    if report['component_intersections']:
        failures.append('Unexpected component clash')
    if any(check['id'] == 'motion' and check['status'] == 'blocked' for check in report['engineering']):
        failures.append('Continuous pull-out path or fixed fit clash')
    return failures
