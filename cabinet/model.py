"""Named unmirrored CAD records shared by the builders and geometry checks."""
import cadquery as cq

from .parameters import Layout


MM = 25.4
VOLUME_TOLERANCE = .00001
COLORS = {
    'wood': (.77, .60, .38, 1),
    'top': (.14, .18, .18, 1),
    'hardware': (.35, .39, .42, 1),
    'toilet': (.76, .83, .87, .60),
    'tank': (.30, .61, .68, .40),
    'sink': (.56, .66, .72, .5),
}


def box(x, y, z, width, depth, height):
    return (
        cq.Workplane('XY')
        .box(width * MM, depth * MM, height * MM, centered=False)
        .translate((x * MM, y * MM, z * MM))
        .val()
    )


def _record(name, x, y, z, width, depth, height, kind, moving, panel):
    return dict(
        name=name,
        shape=box(x, y, z, width, depth, height),
        kind=kind,
        moving=moving,
        origin=(x, y, z),
        dims=(width, depth, height),
        panel=panel,
    )


class Cabinet:
    def __init__(self, parameters):
        self.p = parameters
        self.layout = Layout(parameters)
        self.parts = []
        self.env = []
        self.handles = {}
        self.vents = []
        self.service_cuts = []
        self.notched_parts = []

    def add(self, name, x, y, z, width, depth, height, kind='wood', moving='', panel=True):
        part = _record(name, x, y, z, width, depth, height, kind, moving, panel)
        self.parts.append(part)
        return part

    def envelope(self, name, x, y, z, width, depth, height, kind, moving=''):
        record = _record(name, x, y, z, width, depth, height, kind, moving, False)
        self.env.append(record)
        return record

    def part(self, name):
        return next(part for part in self.parts if part['name'] == name)

    @property
    def panels(self):
        return [part for part in self.parts if part['panel']]

    def positioned(self, record, deployed):
        """In Fusion, y increases from the closed front toward the wall."""
        shape = record['shape']
        if deployed and record['moving']:
            travel = self.p[record['moving'] + '_travel']
            shape = shape.translate((0, travel * MM, 0))

        return shape.mirror('XZ').translate((0, self.layout.depth * MM, 0))
