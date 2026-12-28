"""Provisional mounts and fixed slide installation envelopes."""
import cadquery as cq

from .model import MM


SLIDE_CANDIDATE = 'KV 8908-16'
# Blum Concealed Hinges, pp. 2, 24 and 50. The 9 mm plate is a fit candidate.
HINGE = 'Blum CLIP top 110° 71T3550'
CUP_DIAMETER_MM = 35
CUP_DEPTH_MM = 13
CUP_EDGE_MM = 3
PLATE_HEIGHT_MM = 9
NOMINAL_OVERLAY_MM = 11 + CUP_EDGE_MM - PLATE_HEIGHT_MM


def hinge_cup_layout(p, height_mm):
    """Inside face up, top away from the operator. Origin: lower hinge-side corner."""
    lower = p['hinge_lower_from_bottom_mm']
    upper = height_mm - p['hinge_upper_from_top_mm']
    return dict(
        diameter_mm=CUP_DIAMETER_MM,
        depth_mm=CUP_DEPTH_MM,
        x_from_hinge_edge_mm=CUP_EDGE_MM + CUP_DIAMETER_MM / 2,
        y_from_bottom_mm=[lower, round(upper, 6)],
    )


def cut_hinge_cups(model, door):
    x, y, z = door['origin']
    width, thickness, height = door['dims']
    layout = hinge_cup_layout(model.p, height * MM)
    lower, upper = layout['y_from_bottom_mm']
    radius = CUP_DIAMETER_MM / 2
    if thickness * MM <= CUP_DEPTH_MM:
        raise ValueError('Hinge cup would pierce the outside of the door')
    if min(lower, height * MM - upper) <= radius or upper - lower <= width * MM:
        raise ValueError('Keep cups inside the door and spaced farther apart than the door width')

    # Before STEP mirroring the inside face is at minimum Y, with the hinges at maximum X.
    center_x = (x + width) * MM - layout['x_from_hinge_edge_mm']
    for offset in layout['y_from_bottom_mm']:
        start = (center_x, y * MM, z * MM + offset)
        tool = cq.Solid.makeCylinder(radius, CUP_DEPTH_MM, start, (0, 1, 0))
        if abs(tool.intersect(door['shape']).Volume() - tool.Volume()) > 1e-5:
            raise ValueError('Hinge pocket breaks through an edge, vent or pull')
        door['shape'] = door['shape'].cut(tool)


def export_hinge_cups(layout, path):
    """Export just the two pocket boundaries, never a through-cut or a toolpath."""
    drawing = cq.exporters.DxfDocument()
    layer = f'INSIDE_POCKET_{layout["depth_mm"]}MM_DEEP'
    drawing.add_layer(layer)
    for offset in layout['y_from_bottom_mm']:
        center = (layout['x_from_hinge_edge_mm'], offset, 0)
        drawing.msp.add_circle(center, layout['diameter_mm'] / 2, dxfattribs={'layer': layer})
    drawing.document.saveas(str(path))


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
