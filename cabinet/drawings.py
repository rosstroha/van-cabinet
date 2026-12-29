"""Review drawings of the STEP solids with an illustrative sink cavity."""
import cadquery as cq
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.transforms import Affine2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

from .hardware import CUP_DEPTH_MM, CUP_DIAMETER_MM, SLIDE_CANDIDATE
from .model import COLORS, MM, box


BACKGROUND = '#f5f3ec'
FRONT = {
    'countertop', 'tank_access_door', 'toilet_drawer_front',
    'drawer_1_front', 'drawer_2_front', 'upper_fixed_front', 'toe_kick', 'dog_front',
}
INTERIOR = {
    'divider', 'left_side', 'right_side', 'tank_base', 'right_floor_strip',
    'toilet_sled', 'dog_deck', 'countertop',
}


def _preview_shape(model, part, deployed):
    if part['kind'] != 'sink':
        return model.positioned(part, deployed)

    x, y, z = part['origin']
    width, depth, height = part['dims']
    inner_width = model.p['sink_cutout_width_mm'] / MM - .12
    inner_depth = model.p['sink_cutout_depth_mm'] / MM - .12
    cavity = box(x + (width - inner_width) / 2, y + (depth - inner_depth) / 2,
                 z + .06, inner_width, inner_depth, height + .1)
    bowl = part['shape'].cut(cavity)
    return model.positioned(dict(part, shape=bowl), deployed)


def _shaded_mesh(shape, rgba):
    vertices, triangles = shape.tessellate(.7, .2)
    coords = np.asarray([(v.x / MM, v.y / MM, v.z / MM) for v in vertices])
    faces = coords[triangles]
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    normals = normals / np.maximum(lengths[:, None], 1e-12)
    light = np.array([-.35, .5, .85])
    light = light / np.linalg.norm(light)
    brightness = .58 + .42 * np.maximum(0, normals @ light)
    facecolors = brightness[:, None] * np.asarray(rgba[:3])[None, :]
    return Poly3DCollection(
        faces, facecolor=facecolors, alpha=rgba[3], edgecolor='none', linewidth=0, antialiased=False,
    )


def _foot_section(fig, layout):
    width, depth, height = layout.foot
    notch_width, notch_depth, notch_height = layout.notch
    section = fig.add_axes([.15, .12, .25, .18], facecolor=BACKGROUND)
    section.add_patch(Rectangle((0, 0), depth, height, facecolor='#6a9da5', edgecolor='#31565a'))
    section.axvline(0, color='#344446', linewidth=2)
    section.axhline(0, color='#344446', linewidth=2)
    section.set_xlim(-.15, 1.65)
    section.set_ylim(-.45, 6.3)
    section.set_xlabel('Distance from wall (inches)', fontsize=9)
    section.set_ylabel('Height (inches)', fontsize=9)
    section.set_title('C-PILLAR FOOT | SIDE SECTION', fontsize=11)
    section.tick_params(labelsize=8)
    section.text(depth / 2, height / 2, 'Foot', ha='center', va='center', fontsize=9, rotation=90)
    fig.text(.46, .25, f'Foot: {width:g} W x {height:g} H x {depth:g} D in', fontsize=11)
    fig.text(.46, .205, f'Notch: {notch_width:g} W x {notch_height:g} H x {notch_depth:g} D in', fontsize=11)
    fig.text(.46, .16, 'Section assumes the foot starts at the wall and finished floor.', fontsize=10)
    fig.text(.46, .12, 'Foot and notch at left rear; verify the shape and fit in the van.', fontsize=10)


def _perspective(model, output):
    width, depth, height = model.layout.outer
    travel = model.p['toilet_travel']
    sink = next(part for part in model.env if part['kind'] == 'sink')
    fig = Figure(figsize=(16, 8), facecolor=BACKGROUND)
    for index, deployed in enumerate((False, True), start=1):
        ax = fig.add_subplot(1, 2, index, projection='3d', facecolor=BACKGROUND)
        hidden = {'back', 'left_side', 'tank_access_door'} if deployed else set()
        for part in model.parts + (model.env if deployed else [sink]):
            if part['name'] in hidden:
                continue
            shape = _preview_shape(model, part, deployed)
            ax.add_collection3d(_shaded_mesh(shape, COLORS[part['kind']]))

        ax.set(
            xlim=(0, width + 1), ylim=(-travel - 1, depth), zlim=(0, height + 1),
            xlabel='Width (in)', ylabel='Depth / extension (in)', zlabel='Height (in)',
        )
        ax.set_box_aspect((width, depth + travel, height))
        ax.view_init(elev=24, azim=-65)
        title = 'EXTENDED | door, left side and back hidden' if deployed else 'STOWED | sink left, toilet right'
        ax.set_title(title, fontsize=13, pad=15)

    fig.suptitle(f'VAN CABINET CONCEPT 01 | {width:g} W x {depth:g} D x {height:g} H inches', fontsize=17)
    fig.subplots_adjust(bottom=.35, top=.87)
    _foot_section(fig, model.layout)
    fig.text(
        .5, .015,
        'Structural countertop with provisional sink opening. Confirm the template and joints before fabrication. No validated load rating.',
        ha='center', fontsize=10,
    )
    fig.savefig(output / 'review.png', dpi=160, bbox_inches='tight')


def _front_svg(model, output):
    p = model.p
    layout = model.layout
    width, depth, height = layout.outer
    scale = 14
    ox, oy = 70, 540
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="660" viewBox="0 0 1000 660">',
        '<rect width="1000" height="660" fill="#f5f3ec"/>',
        '<g font-family="sans-serif" fill="#243337">',
        f'<text x="50" y="38" font-size="22">Cabinet concept | {width:g} W x {depth:g} D x {height:g} H inches</text>',
    ]
    for part in model.parts:
        if part['name'] not in FRONT and part['name'] != 'dog_deck':
            continue
        x, _, z = part['origin']
        w, _, h = part['dims']
        fill = '#334446' if part['kind'] == 'top' else '#d8bc91'
        if part['moving'] == 'dog':
            fill = '#72999a'
        svg.append(
            f'<rect x="{ox + x * scale}" y="{oy - (z + h) * scale}" width="{w * scale}" '
            f'height="{h * scale}" fill="{fill}" stroke="#6c604f"/>'
        )
    for x, z, w, h in model.handles.values():
        svg.append(
            f'<rect x="{ox + x * scale}" y="{oy - (z + h) * scale}" width="{w * scale}" '
            f'height="{h * scale}" fill="#293537"/>'
        )
    for part in model.env:
        x, _, z = part['origin']
        w, _, h = part['dims']
        svg.append(
            f'<rect x="{ox + x * scale}" y="{oy - (z + h) * scale}" width="{w * scale}" '
            f'height="{h * scale}" fill="none" stroke="#26758a" stroke-dasharray="5 4"/>'
        )

    travel = f'Both pull-outs: {p["dog_travel"]:g} in modeled travel'
    if p['toilet_travel'] != p['dog_travel']:
        travel = f'Travel: toilet {p["toilet_travel"]:g} in, dog {p["dog_travel"]:g} in'
    notes = [
        'LEFT DOOR: hinges on right at divider',
        f'Left clear bay: {p["left_clear"]:g} in',
        f'Right clear bay: {layout.right_clear:g} in',
        f'Dog platform: {layout.deck_width:g} W x {layout.deck_depth:g} D in',
        'Dog platform face covers slide clearance',
        'Storage: TANDEM 563H3050B + Southco C3-805',
        'Toilet drawer front travels with sled',
        f'{SLIDE_CANDIDATE} envelopes: {p["slide_side_clearance"]:g} in sides, {p["slide_length"]:g} in length',
        travel,
        'Slide geometry and seated support unverified',
        f'Toe kick: {p["toe_kick_height"]:g} H x {p["toe_kick_recess"] - p["front_overhang"]:g} recess',
        'Water entry: RIGHT, beside bed',
        'C-pillar notch: left rear corner',
        f'{depth:g} in depth includes {p["front_overhang"]:g} in front overhang',
        f'Case: {layout.thickness:g} in; faces: {layout.front_thickness:g} in; top: {p["top_thickness"]:g} in',
        f'Inside door: 2 cups, dia {CUP_DIAMETER_MM} x {CUP_DEPTH_MM} mm deep',
        'Verify joints and hardware before cutting',
    ]
    for index, line in enumerate(notes):
        svg.append(f'<text x="555" y="{100 + index * 28}" font-size="17">{line}</text>')
    svg.extend([
        '<text x="65" y="602" font-size="16">Dashed outlines reserve component space. '
        f'Load targets: dog {p["dog_weight_lb"]:g} lb; seated person {p["person_weight_lb"]:g} lb.</text>',
        '<text x="65" y="630" font-size="16">Geometry checks do not establish physical fit, safe load capacity or mounting strength.</text>',
        '</g></svg>',
    ])
    (output / 'review.svg').write_text('\n'.join(svg), encoding='utf-8')


def _interior_labels(ax, model):
    labels = {
        'tank': '19 L greywater\ncandidate',
        'toilet': 'Toilet envelope\non floor sled',
        'sink': 'Sink envelope',
    }
    for part in model.env:
        x, _, z = part['origin']
        width, _, height = part['dims']
        if part['name'].startswith('drawer_'):
            if '_tandem_' in part['name']:
                ax.add_patch(Rectangle((x, z), width, 14 / MM, facecolor='#6aa8b2', edgecolor='#2d6773'))
            continue
        ax.add_patch(Rectangle((x, z), width, height, facecolor='#6aa8b2', edgecolor='#2d6773', alpha=.5))
        if part['kind'] == 'hardware':
            mechanism = part['moving'] or part['name'].split('_')[0]
            ax.text(x + width / 2, z + height / 2, f'{mechanism.title()} slide',
                    ha='center', va='center', rotation=90, fontsize=7)
        else:
            ax.text(x + width / 2, z + height / 2, labels[part['kind']], ha='center', va='center', fontsize=10)

    layout = model.layout
    ax.text(
        layout.right_center, model.p['dog_deck_z'] + 1.5,
        f'{layout.deck_width:g} x {layout.deck_depth:g} in dog deck', ha='center', fontsize=10,
    )
    for index in (1, 2):
        side = model.part(f'drawer_{index}_left')
        ax.text(layout.right_center, side['origin'][2] + 1, 'TANDEM undermounts', ha='center', fontsize=9)


def _front_details(ax, model):
    for x, z, length, width, angle in model.vents:
        slot = FancyBboxPatch(
            (x - length / 2, z - width / 2), length, width,
            boxstyle=f'round,pad=0,rounding_size={width / 2}', facecolor='#293537', edgecolor='none',
        )
        slot.set_transform(Affine2D().rotate_deg_around(x, z, angle) + ax.transData)
        ax.add_patch(slot)

    center = model.layout.right_center
    labels = [(6.5, 15, 'Sink and greywater\nHinges on right'), (center, 7.5, 'Toilet access')]
    for index, label in enumerate(('Lower drawer', 'Upper drawer'), start=1):
        front = model.part(f'drawer_{index}_front')
        labels.append((center, front['origin'][2] + front['dims'][2] / 2, label))
    for x, z, label in labels:
        ax.text(x, z, label, ha='center', va='center', fontsize=10)


def _layout(model, output):
    p = model.p
    width, depth, height = model.layout.outer
    toe_height = p['toe_kick_height']
    fig = Figure(figsize=(13, 8), facecolor=BACKGROUND)
    for ax, inside in zip(fig.subplots(1, 2), (False, True)):
        ax.set_facecolor(BACKGROUND)
        ax.set_aspect('equal')
        ax.set_xlim(-1, width + 1)
        ax.set_ylim(-1, height + 2)
        ax.set_xlabel('Width (inches)')
        ax.set_ylabel('Height (inches)')
        ax.set_title('INTERIOR | front panels removed' if inside else 'FRONT | sink left, toilet right', fontsize=14)
        ax.add_patch(Rectangle(
            (0, toe_height), width, model.layout.top_z - toe_height, facecolor='#e4d1ae', edgecolor='#786b55',
        ))
        for part in model.parts:
            name = part['name']
            if name not in (INTERIOR if inside else FRONT) and name != 'dog_deck':
                continue
            x, _, z = part['origin']
            w, _, h = part['dims']
            fill = '#b79561' if inside or name == 'dog_deck' else '#cfb080'
            if part['kind'] == 'top':
                fill = '#263638'
            ax.add_patch(Rectangle((x, z), w, h, facecolor=fill, edgecolor='#69583e', linewidth=.7))
            if not inside and name in model.handles:
                hx, hz, hw, hh = model.handles[name]
                ax.add_patch(Rectangle((hx, hz), hw, hh, facecolor='#293537', edgecolor='none'))

        if inside:
            _interior_labels(ax, model)
        else:
            _front_details(ax, model)
        ax.grid(False)

    fig.suptitle(f'VAN CABINET | {width:g} W x {depth:g} D x {height:g} H inches', fontsize=19)
    fig.text(
        .5, .035, f'Concept 01: {depth:g} inch depth and components provisional. '
        f'Load targets: {p["dog_weight_lb"]:g} lb dog, {p["person_weight_lb"]:g} lb seated person. Structure unvalidated.',
        ha='center', fontsize=10,
    )
    fig.tight_layout(rect=(0, .13, 1, .94))
    fig.savefig(output / 'layout.png', dpi=180, bbox_inches='tight')


def render_drawings(model, output):
    _perspective(model, output)
    _front_svg(model, output)
    _layout(model, output)
    compound = cq.Compound.makeCompound([model.positioned(part, False) for part in model.parts])
    cq.exporters.export(
        compound, str(output / 'isometric.svg'),
        opt={'projectionDir': (1, -2, 1.3), 'showHidden': False, 'width': 1000, 'height': 1000},
    )
