"""Rebuild the cabinet concept and export actual CAD geometry for the browser."""
import hashlib
import json
import math
from pathlib import Path
import sys


VIEWER = Path(__file__).resolve().parent
OUTPUT = VIEWER / 'dist' / 'model.json'

# npm runs this script from viewer/, outside the import path of the CAD package.
if __name__ == '__main__' and not __package__:
    sys.path.insert(0, str(VIEWER.parent))

from build_concept import build
from cabinet.model import MM
from cabinet.parameters import PARAMETERS, ROOT
from cabinet.vehicle import pillar_foot


def point(v):
    return [round(a / MM, 6) for a in (v.x, v.y, v.z)]


def mesh_record(record, positioned):
    shape = positioned(record, False)
    # Measure the solid before tessellation adds mesh deflection to its bounds.
    bounds = shape.BoundingBox()
    vertices, triangles = shape.tessellate(0.3, 0.1)
    positions = [v for vertex in vertices for v in point(vertex)]
    indices = [int(i) for tri in triangles for i in tri]
    if not positions or not indices or not all(math.isfinite(v) for v in positions):
        raise ValueError('Invalid geometry: ' + record['name'])
    if min(indices) < 0 or max(indices) >= len(vertices):
        raise ValueError('Invalid indices: ' + record['name'])

    edges = []
    for edge in shape.Edges():
        points, _ = edge.sample(2 if edge.geomType() == 'LINE' else 0.2)
        if edge.IsClosed() and points:
            points.append(points[0])
        for a, b in zip(points, points[1:]):
            edges.extend(point(a))
            edges.extend(point(b))

    lo = [bounds.xmin, bounds.ymin, bounds.zmin]
    hi = [bounds.xmax, bounds.ymax, bounds.zmax]
    return dict(
        name=record['name'], kind=record['kind'], panel=bool(record['panel']),
        moving=record['moving'], positions=positions, indices=indices, edges=edges,
        center=[round((a + b) / (2 * MM), 6) for a, b in zip(lo, hi)],
        size=[round((b - a) / MM, 6) for a, b in zip(lo, hi)],
        volumeIn3=record['shape'].Volume() / MM**3,
    )


def model_revision():
    inputs = [
        ROOT / 'build_concept.py', PARAMETERS, ROOT / 'requirements-cad.txt', Path(__file__).resolve(),
        *sorted((ROOT / 'cabinet').rglob('*.py')),
    ]
    digest = hashlib.sha256()
    for path in inputs:
        digest.update(path.relative_to(ROOT).as_posix().encode('utf-8'))
        digest.update(b'\0')
        digest.update(path.read_bytes())
        digest.update(b'\0')
    return digest.hexdigest()[:12]


def viewer_payload(model, report):
    records = [mesh_record(part, model.positioned) for part in model.parts + model.env]
    foot = dict(
        name='c_pillar_foot_illustrative', kind='pillar', panel=False, moving='',
        shape=pillar_foot(model),
    )
    records.append(mesh_record(foot, model.positioned))
    if any(v <= 0 for part in records for v in part['size']):
        raise ValueError('Invalid part bounds')

    return dict(
        schemaVersion=1, modelRevision=model_revision(), units='inches',
        dimensions=list(model.layout.outer), parameters=model.p, engineering=report['engineering'],
        storageDrawers=report['storage_drawers'],
        coordinates=dict(x='right', y='front toward wall', z='up', frontY=0), parts=records,
    )


def main():
    model, report = build()
    payload = viewer_payload(model, report)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, separators=(',', ':'), allow_nan=False) + '\n', encoding='utf-8')
    records = payload['parts']
    print(json.dumps(dict(
        output=str(OUTPUT.relative_to(ROOT)), revision=payload['modelRevision'], parts=len(records),
        triangles=sum(len(part['indices']) // 3 for part in records), bytes=OUTPUT.stat().st_size,
    ), indent=2))


if __name__ == '__main__':
    main()
