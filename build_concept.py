"""Rebuild the preliminary cabinet, STEP assemblies, panel list and review views."""
import csv
import json

import cadquery as cq

from cabinet.assembly import build_cabinet
from cabinet.drawings import render_drawings
from cabinet.hardware import export_hinge_cups
from cabinet.model import COLORS
from cabinet.parameters import PARAMETERS, ROOT, cad_inputs, load_parameters
from cabinet.validation import clash_failures, validate


OUT = ROOT / 'concept'


def export_steps(model, output):
    for deployed, label in ((False, 'stowed'), (True, 'deployed')):
        for suffix, records in (('', model.parts), ('_clearance', model.parts + model.env)):
            assembly = cq.Assembly(name='van_cabinet_' + label + suffix)
            for part in records:
                assembly.add(
                    model.positioned(part, deployed),
                    name=part['name'],
                    color=cq.Color(*COLORS[part['kind']]),
                )
            assembly.export(str(output / f'cabinet_{label}{suffix}.step'))


def export_panels(model, output):
    with (output / 'panel_list.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['part', 'length_in', 'width_in', 'thickness_in', 'status'])
        for panel in model.panels:
            dimensions = sorted(panel['dims'], reverse=True)
            status = 'blank_only_see_STEP_for_joinery' if panel['name'].startswith('drawer_') else 'concept_only_no_joinery'
            writer.writerow([panel['name'], *dimensions, status])


def build(output=OUT, parameter_file=PARAMETERS):
    from cabinet.checks import evaluate

    p = load_parameters(parameter_file)
    inputs = cad_inputs(p)
    model = build_cabinet(p)
    parts, env = model.parts, model.env
    report = validate(model)
    report['review_inputs'] = inputs
    if report['status'] != 'failed':
        report['engineering'] = evaluate(p, parts, env)
        failures = clash_failures(report)
        if failures:
            report.update(status='failed', failures=failures)

    output.mkdir(exist_ok=True)
    validation = output / 'validation.json'
    validation.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if report['status'] == 'failed':
        raise ValueError(f'Export refused: {"; ".join(report["failures"])}. See {validation}')

    export_steps(model, output)
    export_panels(model, output)
    export_hinge_cups(report['access_door']['cups'], output / 'door_cups_mm.dxf')
    render_drawings(model, output)
    return model, report


def main():
    _, report = build()
    keys = (
        'outer_inches', 'dog_deck_inches', 'parts_fit_48_in_stock',
        'stowed_part_intersections', 'component_intersections',
    )
    print(json.dumps({key: report[key] for key in keys}, indent=2))
    print('Saved STEP assemblies, door_cups_mm.dxf, drawings, panel_list.csv and validation.json to concept/.')


if __name__ == '__main__':
    main()
