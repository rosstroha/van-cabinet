"""Engineering screens on the stowed, wall-to-front (+Y) concept, before STEP export."""
from itertools import combinations

import cadquery as cq

from . import dog_platform, drawers
from .hardware import HINGE, NOMINAL_OVERLAY_MM, PLATE_HEIGHT_MM, TOILET_SLIDE, hinge_cup_layout


INCH = 25.4  # Shapes and all internal lengths are in mm. Parameters are in inches.
EPS = 1e-5  # Geometric noise, not a fabrication allowance.
TANK = 'COMET_19L_reserved_envelope'
SINK = 'VA930_sink_reserved_envelope'
TOILET = 'toilet_335_reserved_envelope'


def _in(mm):
    value = 0 if abs(mm) < EPS else mm / INCH
    return f'{value:.4f}'.rstrip('0').rstrip('.') + ' in'


def _check(key, title, status, detail, *names):
    return dict(id=key, title=title, status=status, detail=detail, parts=list(dict.fromkeys(names)))


def _overlap(a, b, travel_a=0, travel_b=0):
    # Abutting faces, including the deck/toilet interface, have no shared volume.
    return (min(a.xmax, b.xmax) > max(a.xmin, b.xmin) + EPS
            and min(a.ymax + travel_a, b.ymax + travel_b) > max(a.ymin, b.ymin) + EPS
            and min(a.zmax, b.zmax) > max(a.zmin, b.zmin) + EPS)


def _obstructions(probe, shapes, bounds, exclude=()):
    box = probe.BoundingBox()
    return [name for name, shape in shapes.items()
            if name not in exclude and _overlap(box, bounds[name])
            and probe.intersect(shape).Volume() > EPS]


def _sweep(shape, box, travel):
    """Extrude the full rear profile, including holes, for an exact +Y prism sweep."""
    if not travel:
        return shape

    caps = [face for face in shape.Faces() if face.BoundingBox().ymax <= box.ymin + EPS]
    if len(caps) != 1:
        return None

    cap = caps[0]
    outer = cap.outerWire()
    holes = cap.innerWires()
    original = cq.Solid.extrudeLinear(outer, holes, (0, box.ylen, 0))
    if abs(original.Volume() - shape.Volume()) > EPS or original.cut(shape).Volume() > EPS:
        return None

    return cq.Solid.extrudeLinear(outer, holes, (0, box.ylen + travel, 0))


def _motion(p, records, shapes, bounds):
    groups = {q['name']: q['moving'] for q in records}
    travel = {group: p[group + '_travel'] * INCH for group in ('toilet', 'dog')}
    movers = [name for name, group in groups.items() if group in travel]
    swept = {}
    collisions = []
    unresolved = []

    for a, b in combinations(shapes, 2):
        ga, gb = groups[a], groups[b]

        # Rigidly linked parts never move relative to each other. Independent
        # slides can occupy ANY pair of positions, not only equal extensions.
        da = travel.get(ga, 0) if ga != gb else 0
        db = travel.get(gb, 0) if ga != gb else 0
        if not _overlap(bounds[a], bounds[b], da, db):
            continue

        # Build exact solids only for broad-phase candidates. Keep stationary
        # installation envelopes in the comparison, even against other hardware.
        pair = []
        for name, distance in ((a, da), (b, db)):
            if not distance:
                pair.append(shapes[name])
            else:
                if name not in swept:
                    swept[name] = _sweep(shapes[name], bounds[name], distance)
                pair.append(swept[name])

        if any(shape is None for shape in pair):
            unresolved.append((a, b))
        elif pair[0].intersect(pair[1]).Volume() > EPS:
            collisions.append((a, b))

    detail = (f"Toilet 0 to {_in(travel['toilet'])}, dog 0 to {_in(travel['dog'])}, independently. "
              'Includes fixed parts, hardware spaces and component boxes. Face contact is allowed. ')
    if collisions:
        detail += 'Resolve solid overlaps: ' + '; '.join(f'{a} / {b}' for a, b in collisions) + '. '
    if unresolved:
        detail += 'Check non-prismatic paths: ' + '; '.join(f'{a} / {b}' for a, b in unresolved) + '.'
    if not collisions and not unresolved:
        detail += 'No positive-volume overlap. Telescoping members, lids and hinge arcs are absent.'

    affected = [name for pair in collisions + unresolved for name in pair]
    yield _check('motion', 'Continuous pull-out paths and fixed fit',
                 'blocked' if collisions else 'unknown' if unresolved else 'pass',
                 detail, *(affected or movers))

    # The full-height shoulders touch the sled's lateral limits. Measure only
    # solid stock directly under the sled, excluding those vertical faces.
    sled = bounds['toilet_sled']
    kick = bounds['toe_kick']
    under_sled = cq.Solid.makeBox(
        sled.xlen, kick.ylen, kick.zlen, (sled.xmin, kick.ymin, kick.zmin),
    )
    stock = shapes['toe_kick'].intersect(under_sled)
    kick_gap = sled.zmin - stock.BoundingBox().zmax
    headroom = bounds['dog_deck'].zmin - bounds[TOILET].zmax
    dog_front = bounds['dog_front']
    toilet_front = bounds['toilet_drawer_front']
    seam = dog_front.zmin - toilet_front.zmax
    lip = dog_front.zmax - bounds['dog_deck'].zmax
    front_rise = toilet_front.zmax - bounds[TOILET].zmax
    rear_clearance = bounds[TOILET].ymin + travel['toilet'] - toilet_front.ymax
    yield _check('running-clearance', 'Pull-out running clearance',
                 'blocked' if min(kick_gap, headroom, seam) < -EPS else 'warning',
                 f'Sled above toe kick: {_in(kick_gap)} across {_in(sled.xlen)}. '
                 'Check sideways play at both notch shoulders. '
                 f'Toilet below dog deck: {_in(headroom)}. '
                 f'Seam between moving fronts: {_in(seam)}. Dog front lip above deck: {_in(lip)}. '
                 f'Toilet front above reserved toilet: {_in(front_rise)}. '
                 f'Deployed toilet rear clearance past the closed-front plane: {_in(rear_clearance)}. '
                 'Check step access, lid swing, finish, slide play and deflection before use.',
                 'toe_kick', 'toilet_sled', TOILET, 'dog_deck', 'dog_front', 'toilet_drawer_front')

    yield _toilet_slides(shapes, bounds, travel['toilet'])
    yield from _dog_slides(p, bounds, travel['dog'])

    yield _check('seated-load', 'Seated toilet use restriction', 'warning',
                 'KV 8908-16 remains accepted for concept comparison. KV prohibits supporting a person on these slides. '
                 f"Do not sit on the pull-out. The {p['person_weight_lb']:g} lb target requires independent, verified support.",
                 'toilet_sled', TOILET, 'toilet_slide_left_installation_envelope',
                 'toilet_slide_right_installation_envelope')


def _toilet_slides(shapes, bounds, travel):
    sides = ['toilet_slide_left_installation_envelope', 'toilet_slide_right_installation_envelope']
    deck = bounds['toilet_sled']
    left, right = (bounds[name] for name in sides)
    gaps = (deck.xmin - bounds['divider'].xmax, bounds['right_side'].xmin - deck.xmax)
    side = min(*gaps, left.xlen, right.xlen)
    length = min(left.ylen, right.ylen)
    height = min(left.zlen, right.zlen)
    rear = min(left.ymin, right.ymin) - bounds['lower_structural_rail_right'].ymax
    coverage = min(min(rail.ymax, deck.ymax) - max(rail.ymin, deck.ymin) for rail in (left, right))
    fits = (side >= .75 * INCH - EPS and length >= 16 * INCH - EPS
            and height >= 3 * INCH - EPS and travel <= 16 * INCH + EPS)

    # The attached front advances with the rail, never through it.
    obstructions = []
    for name in sides:
        rail = bounds[name]
        corridor = cq.Solid.makeBox(rail.xlen, rail.ylen + travel, rail.zlen,
                                    (rail.xmin, rail.ymin, rail.zmin))
        obstructions.extend(_obstructions(corridor, shapes, bounds, (name, 'toilet_drawer_front')))
    issue = ''
    if obstructions:
        issue = 'Review projected rail path at ' + ', '.join(dict.fromkeys(obstructions)) + '. '

    return _check('toilet-slides', 'Toilet slide installation', 'warning' if fits else 'blocked',
                  f'{TOILET_SLIDE} concept needs 0.75 × 16 × 3 in per side, 16 in nominal travel. '
                  f'Minimum reserved width {_in(side)}, length {_in(length)}, height {_in(height)}. '
                  f'Clearance to rear stock {_in(rear)}. '
                  f'Deck edge offers {_in(coverage)} length × {_in(deck.zlen)} height. '
                  f'{issue}Verify hole pattern, mounting faces, fastener access and moving rail sections.',
                  *sides, 'toilet_sled', 'toilet_drawer_front', 'lower_structural_rail_right',
                  'divider', 'right_side', *obstructions)


def _dog_slides(p, bounds, travel):
    deck = bounds['dog_deck']
    face = bounds['dog_front']
    opening = bounds['right_side'].xmin - bounds['divider'].xmax
    depth = bounds['right_side'].ymax - bounds['back'].ymax
    rod = bounds['dog_sync_rod_installation_envelope']
    rails = [bounds[f'dog_movento_{side}_installation_envelope'] for side in ('left', 'right')]
    bottom = min(rail.zmin for rail in rails)
    front_gap = bottom - bounds['toilet_drawer_front'].zmax
    pull_gap = face.zmax - p['handle_height'] * INCH - deck.zmax
    upper_gap = bounds['drawer_1_front'].zmin - face.zmax
    parts = [name for name in bounds if name.startswith('dog_')]

    fits = (
        212 <= opening <= 1176
        and depth >= dog_platform.MIN_DEPTH_MM - EPS
        and abs(travel - dog_platform.NOMINAL_MM) < EPS
        and abs(deck.xlen - (opening - 22)) < EPS
        and abs(deck.ylen - (dog_platform.NOMINAL_MM - 28)) < EPS
        and 16 <= deck.zlen <= 25
        and abs(rod.xlen - (opening - 87)) < EPS
        and all(abs(rail.ylen - dog_platform.RUNNER_MM) < EPS for rail in rails)
        and min(front_gap, upper_gap, pull_gap) > EPS
    )
    yield _check(
        'dog-slides', 'Dog deck · MOVENTO and pull-out shelf lock', 'warning' if fits else 'blocked',
        f'{dog_platform.RUNNER}, {dog_platform.LOCK} open lock, {dog_platform.ROD} rod cut to {rod.xlen:.1f} mm. '
        f'Inside depth {depth:.1f} mm, minimum {dog_platform.MIN_DEPTH_MM} mm. '
        f'Shelf {deck.xlen:.1f} × {deck.ylen:g} mm at {_in(deck.zmax)}. '
        f'Runner space above toilet front: {_in(front_gap)}. Shelf below pull: {_in(pull_gap)}. '
        f'Gap to storage drawer face: {_in(upper_gap)}. '
        f'Confirm both latches engage at full extension ({_in(travel)} preview), side lever access, '
        'overlay attachment, clip and divider screw locations. Hardware shapes reserve space only.',
        *parts, 'right_side', 'divider', 'back', 'drawer_1_front', 'toilet_drawer_front',
    )
    yield _check(
        'dog-load', 'Dog platform support', 'unknown',
        f"Target: {p['dog_weight_lb']:g} lb dog plus the moving assembly. "
        'Blum rates MOVENTO 763 drawers at 125 lb static and 110 lb cycling on a 21 in test box. '
        'These ratings do not establish landing or push-off capacity. Verify deck, attachments and '
        'lock engagement before use. The open lock does not secure the shelf for driving.',
        *parts, 'divider', 'right_side',
    )


def _plumbing(p, shapes, bounds):
    tank, sink = bounds[TANK], bounds[SINK]
    kick = bounds['toe_kick']
    door = bounds['tank_access_door']
    divider = bounds['divider']
    lift = max(0, kick.zmax - tank.zmin)
    # In the viewer's 90° preview the door projects one width into the aisle,
    # with its thickness extending left of the right-front pivot.
    exit_y = door.ymax + door.xlen
    hinge_margin = door.xmax - door.ylen - tank.xmax
    overlay = door.xmax - divider.xmin
    reveal = bounds['toilet_drawer_front'].xmin - door.xmax
    cups = hinge_cup_layout(p, door.zlen)
    lower, upper = cups['y_from_bottom_mm']
    skin = door.ylen - cups['depth_mm']
    correction = overlay - NOMINAL_OVERLAY_MM
    yield _check('hinge-cups', 'CNC hinge pockets · inside face', 'warning',
                 f'{HINGE}: two Ø{cups["diameter_mm"]} × {cups["depth_mm"]} mm blind pockets. '
                 f'Centers {cups["x_from_hinge_edge_mm"]:g} mm from the hinge edge, '
                 f'{lower:g} and {upper:.3f} mm from the bottom. Nominal face remaining: {skin:.2f} mm. '
                 'Verify the exact hinge and measured stock on a scrap door before machining.',
                 'tank_access_door')

    yield _check('access-door', 'Right-hand Euro hinges and tank access', 'unknown',
                 f'Full-height door: {_in(door.ylen)} thick, {_in(overlay)} overlay on the divider, '
                 f'{_in(door.ymin - divider.ymax)} closed gap and {_in(reveal)} to the next front. '
                 f'A {PLATE_HEIGHT_MM} mm plate gives {NOMINAL_OVERLAY_MM} mm nominal overlay. '
                 f'Required lateral correction: {correction:+.2f} mm. '
                 f'The 90° preview leaves {_in(hinge_margin)} beside the bare tank without hardware. '
                 'Check the hinge arm against the tank path, plate screws against the opposite slides, '
                 '110° swing against adjacent fronts and positive latching before drilling.',
                 'tank_access_door', 'divider', TANK, 'toilet_drawer_front', 'dog_front',
                 'toilet_slide_left_installation_envelope', 'dog_movento_left_installation_envelope',
                 'dog_latch_left_installation_envelope')

    # Test the bare tank through the opening and past the open door. The carrier stays installed.
    vertical = cq.Solid.makeBox(tank.xlen, tank.ylen, tank.zlen + lift,
                                (tank.xmin, tank.ymin, tank.zmin))
    forward = cq.Solid.makeBox(tank.xlen, exit_y - tank.ymin + tank.ylen, tank.zlen,
                               (tank.xmin, tank.ymin, tank.zmin + lift))
    obstacles = []
    for probe in (vertical, forward):
        obstacles.extend(_obstructions(probe, shapes, bounds, (TANK, 'tank_access_door')))
    if hinge_margin < -EPS:
        obstacles.append('tank_access_door')
    overhead = sink.zmin - tank.zmax - lift
    side = min(tank.xmin - bounds['left_side'].xmax, divider.xmin - tank.xmax)
    issue = ('Obstructions: ' + ', '.join(dict.fromkeys(obstacles)) + '. ' if obstacles else '')
    yield _check('tank-removal', 'Upright tank removal', 'blocked' if obstacles else 'warning',
                 f'Lift at least {_in(lift)} to reach the {_in(kick.zmax)} toe kick. '
                 f'Pull {_in(door.ymax - tank.ymin)} to clear the cabinet or {_in(exit_y - tank.ymin)} '
                 f'to pass the 90° door preview. Bay side margin {_in(side)}. At minimum lift, '
                 f'{_in(overhead)} below the bare sink. '
                 f'{issue}Allow extra lift to avoid rubbing. Check hinges, grip, ports, '
                 'disconnects and aisle space with the carrier fixed.',
                 TANK, 'tank_carrier', 'toe_kick', 'tank_access_door', *obstacles)

    top = bounds['countertop']
    cx = (sink.xmin + sink.xmax) / 2
    cy = (sink.ymin + sink.ymax) / 2
    width = p['sink_cutout_width_mm']
    depth = p['sink_cutout_depth_mm']
    margins = (cx - width / 2 - top.xmin, top.xmax - cx - width / 2,
               cy - depth / 2 - top.ymin, top.ymax - cy - depth / 2)
    rim = min((sink.xlen - width) / 2, (sink.ylen - depth) / 2)
    opening = cq.Solid.makeBox(width, depth, top.zlen, (cx - width / 2, cy - depth / 2, top.zmin))
    obstructed = opening.intersect(shapes['countertop']).Volume() > EPS
    clamp = min(sink.xmin - bounds['left_side'].xmax, bounds['divider'].xmin - sink.xmax,
                sink.ymin - bounds['back'].ymax, door.ymin - sink.ymax)
    yield _check('sink-template', 'Structural countertop and sink mounting',
                 'blocked' if obstructed or min(margins) <= 0 else 'warning',
                 f'{width:g} × {depth:g} mm rectangular opening: {"obstructed" if obstructed else "clear through the top"}. '
                 f'Minimum edge stock {_in(min(margins))}, nominal rim per side {_in(rim)}. '
                 f'Nearest bay clearance {_in(clamp)}. Cutout to divider {_in(bounds["divider"].xmin - cx - width / 2)}, '
                 f'to rear edge {_in(margins[2])}. Verify corner template, clips, faucet clearance and top joints before cutting.',
                 SINK, 'countertop', 'divider', 'left_side', 'back', 'tank_access_door')
    yield _check('sink-service', 'Drain and tank service', 'unknown',
                 f'Bare sink to tank gap {_in(sink.zmin - tank.zmax)}. Access through the full-height door. '
                 'After sink selection, locate the drain, trap, vent and DIN61 connection. '
                 'Verify DIN96 cleanout access and hose disconnects before lifting the tank.',
                 SINK, TANK, 'tank_access_door')

    passage = 'water_passage_installation_envelope'
    route = shapes[passage]
    conflicts = _obstructions(route, shapes, bounds, (passage,))
    route_top = (p['water_entry_height'] + p['water_entry_diameter'] / 2) * INCH
    sled_gap = bounds['toilet_sled'].zmin - route_top
    rail_gap = bounds[passage].ymin - bounds['lower_structural_rail_right'].ymax
    tank_gap = tank.ymin - bounds[passage].ymax
    issue = 'Blocked by ' + ', '.join(conflicts) + '. ' if conflicts else ''
    yield _check('water-passage', 'Bed-side water passage', 'blocked' if conflicts else 'warning',
                 f'{p["water_entry_diameter"]:g} in bores through right side and divider, '
                 f'{p["water_entry_from_wall"]:g} in from wall and {p["water_entry_height"]:g} in above floor. '
                 f'Full-diameter route {_in(sled_gap)} below sled, {_in(rail_gap)} ahead of rear brace '
                 f'and {_in(tank_gap)} behind tank. {issue}Verify bed framing and services, grommets, '
                 'hose bends, clamps and loaded sled deflection. Bed hole and faucet connection pending.',
                 passage, 'right_side', 'divider', 'toilet_sled', 'lower_structural_rail_right', TANK, *conflicts)


def _cut_geometry(shape, axis):
    """Measure closed through-cuts against each other and the actual notched perimeter."""
    face = max((f for f in shape.Faces() if abs(f.normalAt().toTuple()[axis]) > 1 - EPS),
               key=lambda f: f.Area())
    holes = face.innerWires()
    if not holes:
        return None

    outline = face.outerWire()
    edge = min(wire.distance(outline) for wire in holes)
    web = float('inf')
    boxes = [wire.BoundingBox() for wire in holes]
    for i, j in combinations(range(len(holes)), 2):
        a, b = boxes[i], boxes[j]
        if max(a.xmin - b.xmax, b.xmin - a.xmax, a.zmin - b.zmax, b.zmin - a.zmax) < web:
            web = min(web, holes[i].distance(holes[j]))
    diameter = min(2 * e.radius() for e in face.Edges() if e.geomType() == 'CIRCLE')
    return edge, web, diameter


def _fabrication(p, parts, shapes, bounds):
    stock = {q['name']: sorted(q['dims']) for q in parts if q['panel']}
    widest = max(stock, key=lambda name: stock[name][1])
    longest = max(stock, key=lambda name: stock[name][2])
    width = stock[widest][1]
    yield _check('cnc-stock', 'CNC blank width', 'pass' if width <= 48 else 'blocked',
                 f'Rotating individual blanks needs {width:g} in across a 48 in bed. '
                 f'Longest blank {stock[longest][2]:g} in. Confirm usable travel, hold-down and cutter margins before nesting.',
                 widest, longest)

    vents = ['tank_access_door', 'toilet_drawer_front']
    bores = ['right_side', 'divider']
    for key, label, names, axis in [('vents', 'Vent slots', vents, 1), ('back', 'Back slots', ['back'], 1),
                                    ('bores', 'Water holes', bores, 0)]:
        cuts = [_cut_geometry(shapes[name], axis) for name in names]
        if None in cuts:
            yield _check('cnc-' + key, label + ': remaining stock', 'blocked',
                         'Missing closed cut profile. Check for breakout at the panel edge before machining.',
                         *names)
            continue

        edge, web, diameter = map(min, zip(*cuts))
        spacing = '' if web == float('inf') else f'Minimum web {_in(web)}. '
        yield _check('cnc-' + key, label + ': remaining stock', 'warning',
                     f'{spacing}Minimum cut-to-outline {_in(edge)}. Smallest rounded diameter {_in(diameter)}. '
                     f'Confirm cutter diameter, reach through {_in(stock[names[0]][0] * INCH)} stock and tear-out on a coupon.',
                     *names)

    pulls = [*vents, 'dog_front', 'drawer_1_front', 'drawer_2_front']
    # The open finger pulls belong to the outer wire, not to innerWires().
    inset = p['handle_edge_inset'] * INCH
    opposite = min(bounds[name].xlen for name in pulls) - inset - p['handle_width'] * INCH
    below = min(bounds[name].zlen for name in pulls) - p['handle_height'] * INCH
    yield _check('cnc-pulls', 'Finger pulls and square notches',
                 'blocked' if min(inset, opposite, below) <= EPS else 'warning',
                 f'Inset {_in(inset)} from the left on the access door and right on pull-outs. '
                 f'Minimum opposite edge {_in(opposite)}. Gross depth below pull {_in(below)}. '
                 f"Inside radius {_in(p['handle_height'] * INCH / 2)}. Plan cutter relief or hand finishing "
                 'at square toe-kick and pillar notches.',
                 *pulls, 'toe_kick', 'divider', 'left_side', 'right_side', 'tank_base')

    for i in (1, 2):
        prefix = f'drawer_{i}_'
        panels = [prefix + suffix for suffix in ('front', 'inner_front', 'back', 'left', 'right', 'bottom')]
        front, inner_front, back, left, right, bottom = [bounds[name] for name in panels]
        sides = (left.xmin - bounds['divider'].xmax, bounds['right_side'].xmin - right.xmax)
        engagements = (
            left.xmax - inner_front.xmin, inner_front.xmax - right.xmin, bottom.ymax - inner_front.ymin,
            left.xmax - back.xmin, back.xmax - right.xmin, back.ymax - bottom.ymin,
            left.xmax - bottom.xmin, bottom.xmax - right.xmin,
        )
        depth = p['drawer_joint_depth'] * INCH
        opening = bounds['right_side'].xmin - bounds['divider'].xmax
        inside = right.xmin - left.xmax
        length = inner_front.ymax - back.ymin
        usable = inner_front.ymin - back.ymax
        flush = all(abs(wall.ymax - front.ymin) < EPS for wall in (inner_front, left, right))
        same_stock = all(abs(wall.xlen - inner_front.ylen) < EPS for wall in (left, right))
        recess = bottom.zmin - left.zmin
        lower = left.zmin - front.zmin
        upper = front.zmax - left.zmax
        runners = [prefix + f'tandem_{side}_installation_envelope' for side in ('left', 'right')]
        inside_depth = bounds['right_side'].ymax - bounds['back'].ymax
        fits = (flush and same_stock and all(abs(value - depth) < EPS for value in engagements)
                and abs(inside - (opening - 42)) < EPS and abs(sides[0] - sides[1]) < EPS
                and abs(length - drawers.BOX_LENGTH * INCH) < EPS and abs(recess - 13) < EPS
                and inside_depth >= drawers.MIN_INSIDE_DEPTH * INCH - EPS
                and lower >= 14 - EPS and upper >= 7 - EPS)
        # Blum's standard clip datum is 11.5 mm behind the runner nose.
        clip_offset = inner_front.ymin - bounds[runners[0]].ymax + 11.5
        yield _check(f'drawer-{i}', f'Drawer {i} · Blum TANDEM {drawers.RUNNER}',
                     'warning' if fits else 'blocked',
                     f'Inside depth {inside_depth:.1f} mm, minimum {drawers.MIN_INSIDE_DEPTH * INCH:g} mm. '
                     f'Inside width {inside:.1f} mm, box length {length:g} mm, recess {recess:g} mm. '
                     f'Side gaps {sides[0]:.1f} / {sides[1]:.1f} mm. Minimum joint engagement {_in(min(engagements))}. '
                     f'Inner front {inner_front.ylen:g} mm, usable depth {usable:g} mm. '
                     f'Estimated T51.1901 offset from the inner front’s inside surface: {clip_offset:+.1f} mm '
                     '(positive toward the back). Trial-fit the clips and runners before cutting front reliefs '
                     'or drilling. Verify the overlay attachment.',
                     *runners, *panels)
        catch = prefix + 'southco_installation_envelope'
        support = prefix + 'catch_support_installation_envelope'
        rear_gap = back.ymin - bounds['back'].ymax
        clearance = bounds[catch].ymin - bounds['back'].ymax
        yield _check(f'catch-{i}', f'Drawer {i} · Southco C3-805', 'blocked' if clearance <= EPS else 'unknown',
                     f'{rear_gap:.1f} mm behind box. The {bounds[catch].ylen:g} mm latched envelope leaves '
                     f'{clearance:.1f} mm to the back. Keep anchor heads and washers clear. '
                     'Confirm support strength, screw purchase and keeper alignment. '
                     'Test that BLUMOTION seats the catch unaided and the loaded drawer stays closed during travel. '
                     'The runner clips secure the box to the slides, not the drawer closed.',
                     catch, support, prefix + 'back', 'back')
    yield _check('assembly', 'Carcass assembly and access', 'unknown',
                 f"Divider thickness {_in(bounds['divider'].xlen)} under {_in(bounds['countertop'].zlen)} top. "
                 'Confirm bearing, joints, driver clearance, hinge swing and access to rear fasteners '
                 'before fitting the top, tank, slides and fixed fronts.',
                 'countertop', 'divider', 'back', 'tank_access_door', 'upper_fixed_front')


def _vehicle(p, shapes, bounds):
    width = max(b.xmax for b in bounds.values()) - min(b.xmin for b in bounds.values())
    depth = max(b.ymax for b in bounds.values()) - min(b.ymin for b in bounds.values())
    height = max(b.zmax for b in bounds.values()) - min(b.zmin for b in bounds.values())
    fits = width <= 30.125 * INCH + EPS and depth <= 18 * INCH + EPS
    yield _check('vehicle-limits', 'Closed cabinet and side step',
                 'blocked' if not fits else 'warning' if abs(height - 33 * INCH) > EPS else 'pass',
                 f'Width {_in(width)} / 30.125 in, depth {_in(depth)} / 18 in, height {_in(height)} / 33 in target. '
                 'Include finish and projecting hardware in the final van measurement.',
                 'countertop', 'left_side', 'right_side', 'tank_access_door', 'toilet_drawer_front')

    foot = [p['c_pillar_foot_' + key] * INCH for key in ('width', 'depth', 'height')]
    clearance = p['c_pillar_foot_clearance'] * INCH
    blocked = _obstructions(cq.Solid.makeBox(*foot), shapes, bounds)
    tight = _obstructions(cq.Solid.makeBox(*(d + clearance for d in foot)), shapes, bounds)
    issue = 'Check interference at ' + ', '.join(tight) + '. ' if tight else ''
    left_rail = 'lower_structural_rail_left'
    footprint = cq.Solid.makeBox(foot[0] + clearance, bounds[left_rail].ymax, foot[2] + clearance)
    remnant = shapes[left_rail].intersect(footprint)
    notch_detail = 'No left lower rail stock spans the pillar notch. '
    if remnant.Solids():
        notch_detail = f'Minimum left lower rail thickness at the pillar notch: {_in(remnant.BoundingBox().ylen)}. '
    yield _check('pillar', 'Left rear C-pillar relief', 'blocked' if blocked else 'warning' if tight else 'pass',
                 f'Foot {" × ".join(map(_in, foot))}, plus {_in(clearance)} on each positive axis. '
                 f'{notch_detail}{issue}Verify the floor, wall plane, trim and foot location in the van.',
                 'left_side', 'tank_base', left_rail, *tight)

    yield _check('anchors', 'Vehicle attachment and load path', 'unknown',
                 f"Back starts {_in(bounds['back'].zmin)} above floor. Use long screws or bolts with large washers "
                 'through the back slots into wall structure. Both lower rails are structural only. '
                 'Drive floor screws vertically through the permanent tank base and right floor strip. '
                 'Pocket-screw the strip to the divider and right side. '
                 f"Strip to sled: {_in(bounds['toilet_sled'].zmin - bounds['right_floor_strip'].zmax)}. "
                 'Check joint strength, washer bearing, spacers, screw depth, concealed services and load capacity before drilling.',
                 'back', 'tank_base', 'right_floor_strip', 'divider', 'right_side', 'toilet_sled')
    extension = max(p['dog_travel'], p['toilet_travel']) * INCH
    yield _check('restraint', 'Aisle and travel restraint', 'unknown',
                 f'Allow {_in(extension)} beyond closed fronts plus operating space. Measure the bed, aisle and sliding door. '
                 'Verify positive latches, anti-lift stops, toilet hold-down and retention of the 19 L tank under braking.',
                 'dog_front', 'toilet_drawer_front', 'tank_access_door', 'drawer_1_front', 'drawer_2_front',
                 TANK, 'tank_carrier', TOILET)


def evaluate(p, parts, env):
    """Return JSON-ready findings without changing any geometry or placement."""
    records = parts + env
    shapes = {q['name']: q['shape'] for q in records}
    bounds = {name: shape.BoundingBox() for name, shape in shapes.items()}
    return [*_motion(p, records, shapes, bounds), *_plumbing(p, shapes, bounds),
            *_fabrication(p, parts, shapes, bounds), *_vehicle(p, shapes, bounds)]
