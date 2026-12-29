"""Compare cabinet review evidence without loading CadQuery or rebuilding the model."""
import argparse
import hashlib
import json

from cabinet.parameters import ROOT, cad_inputs, load_parameters
from review_findings import BLOCKERS, summarize
from review_scope import SCOPES, affected_scopes, check_ids


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def assumptions(root):
    inputs = {'COMPONENTS.md': hashlib.sha256((root / 'COMPONENTS.md').read_bytes()).hexdigest()}
    for entry in read_json(root / 'decisions.json'):
        key = 'decision:' + entry['title']
        if key in inputs:
            raise ValueError(f'Duplicate decision title: {entry["title"]}')
        inputs[key] = fingerprint(entry)

    return inputs


def changes(previous, current):
    for key in sorted(previous.keys() | current.keys()):
        if key not in previous:
            yield key, f'{key} added'
        elif key not in current:
            yield key, f'{key} removed'
        elif previous[key] != current[key]:
            if isinstance(current[key], (int, float)):
                yield key, f'{key}: {previous[key]} -> {current[key]}'
            else:
                yield key, key


def review(root, scope=None, note=None):
    path = root / 'concept/validation.json'
    report = read_json(path) if path.exists() else {}
    cad = cad_inputs(load_parameters(root / 'parameters.json'), root)
    baseline = report.get('review_inputs')
    if not baseline:
        print('Missing CAD input snapshot. Run npm --prefix viewer run rebuild before review.')
        return 1

    pending = list(changes(baseline, cad))
    if pending:
        print('STALE CAD. Run npm --prefix viewer run rebuild after approval.')
        for key, detail in pending:
            print(f'  {detail} => {", ".join(affected_scopes(key))}')
        return 1

    findings = report['engineering']
    expected = set().union(*(check_ids(name) for name in SCOPES))
    missing = expected.difference(item['id'] for item in findings)
    ids = check_ids(scope) if scope else None
    if report['status'] == 'failed' or any(item['status'] in BLOCKERS for item in findings):
        print(summarize(report, ids))
        print('Review blocked. Resolve failures before recording.')
        return 1
    if missing:
        print('Incomplete validation. Missing checks:', ', '.join(sorted(missing)))
        return 1

    inputs = cad | assumptions(root)
    reviews = root / 'reviews'
    for name in SCOPES:
        selected = check_ids(name)
        snapshot = {key: value for key, value in inputs.items() if name in affected_scopes(key)}
        snapshot['findings'] = fingerprint([item for item in findings if item['id'] in selected])
        record = reviews / f'{name}.json'
        if name == scope and note is not None:
            reviews.mkdir(exist_ok=True)
            data = {'note': note, 'inputs': snapshot}
            record.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
            print(f'Recorded {name} in reviews/{name}.json. No approval implied.')
            continue

        if not record.exists():
            print(f'{name}: unreviewed')
            continue

        previous = read_json(record)
        delta = [detail for _, detail in changes(previous['inputs'], snapshot)]
        if delta:
            print(f'{name}: reopen ({", ".join(delta)})')
        else:
            print(f'{name}: unchanged')
        if name == scope:
            print('  Previous review:', previous['note'])

    if note is None:
        print(summarize(report, ids))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope', choices=SCOPES, nargs='?', help='show interface details and prior review')
    parser.add_argument('--record', type=str.strip, metavar='NOTE', help='save evidence, assumptions and open issues for this scope')
    args = parser.parse_args()
    if args.record is not None and (not args.scope or not args.record):
        parser.error('--record requires a scope and a nonempty review note')

    return review(ROOT, args.scope, args.record)


if __name__ == '__main__':
    raise SystemExit(main())
