"""Clear the C-pillar foot at the left rear corner, starting at floor level."""
from .model import MM, VOLUME_TOLERANCE, box


def pillar_foot(model):
    return box(0, 0, 0, *model.layout.foot)


def cut_pillar_notch(model):
    width, depth, height = model.layout.notch
    notch = box(-.01, -.01, -.01, width + .01, depth + .01, height + .01)

    for part in model.panels:
        if part['moving']:
            continue

        before = part['shape'].Volume()
        part['shape'] = part['shape'].cut(notch)
        if (before - part['shape'].Volume()) / MM**3 > VOLUME_TOLERANCE:
            model.notched_parts.append(part['name'])
