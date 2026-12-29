"""Compact CAD evidence from concept/validation.json, without loading CadQuery."""


_OVERVIEW = {'motion', 'running-clearance', 'seated-load', 'dog-load', 'anchors', 'restraint'}
BLOCKERS = {'blocked', 'failed', 'fail'}


def _dimensions(report):
    if 'outer_inches' in report:
        outer = ' × '.join(f'{n:g}' for n in report['outer_inches'])
        yield f'W × D × H: {outer} in'
    if 'width_margin_inches' in report:
        yield f"width margin {report['width_margin_inches']:g} in"
    if 'max_width_inches' in report:
        yield f"width limit {report['max_width_inches']:g} in"
    for key, label in (('front_gap_inches', 'front gap'), ('rear_gap_inches', 'rear gap')):
        if key in report:
            yield f'{label} {report[key]:g} in'
    foot = report.get('c_pillar_foot', {})
    if 'clearance_inches' in foot:
        yield f"C-pillar allowance {foot['clearance_inches']:g} in"


def _intersections(report):
    # Sampled motion, part pairs and the pillar have different travel/part fields.
    groups = {key.removesuffix('_intersections'): rows for key, rows in report.items()
              if key.endswith('_intersections')}
    foot = report.get('c_pillar_foot', {})
    if 'intersections' in foot:
        groups['C-pillar'] = foot['intersections']
    if groups:
        yield f'Intersection checks: {sum(map(len, groups.values()))} clashes in {len(groups)} groups'
    for name, rows in groups.items():
        for row in rows:
            evidence = ', '.join(f'{key}={value}' for key, value in row.items())
            yield f"Clash ({name.replace('_', ' ')}): {evidence}"


def summarize(report, ids=None) -> str:
    """Return newline-separated evidence, always including failures and clashes."""
    overview = ids is None
    selected = _OVERVIEW if overview else set(ids)
    lines = [f"CAD: {report['status'].replace('_', ' ')}"]
    lines.extend(f'Failure: {failure}' for failure in report.get('failures', ()))
    if overview:
        dimensions = '; '.join(_dimensions(report))
        if dimensions:
            lines.append(dimensions)
    lines.extend(_intersections(report))

    checks = report.get('engineering', ())
    if not checks:
        # Invalid solids stop validation before any engineering or motion checks.
        lines.append('Engineering: no results reported')
        lines.extend(report.get('caveats', ()))
        return '\n'.join(lines)

    if overview:
        by_status = {}
        for check in checks:
            by_status.setdefault(check['status'], []).append(check['id'])
        lines.append('Engineering: ' + ', '.join(f'{len(keys)} {status}' for status, keys in by_status.items()))
        for status, keys in by_status.items():
            if status != 'pass' and status not in BLOCKERS:
                lines.append(f"{status}: {', '.join(keys)}")
    else:
        missing = selected.difference(check['id'] for check in checks)
        if missing:
            lines.append('Not reported: ' + ', '.join(sorted(missing)))

    parts = {}
    for check in checks:
        key, status = check['id'], check['status']
        if key not in selected and status not in BLOCKERS:
            continue
        lines.append(f"[{status}] {key}: {check['detail']}")
        if not overview:
            for name in check.get('parts', ()):
                parts[name] = None
    if parts:
        lines.append('Parts: ' + ', '.join(parts))
    return '\n'.join(lines)
