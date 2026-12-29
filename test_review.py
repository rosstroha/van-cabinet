"""Review records must not suppress unresolved checks or survive changed assumptions."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from cabinet.parameters import ROOT, cad_inputs, load_parameters
from review import read_json, review
from review_scope import SCOPES


class ReviewTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ('parameters.json', 'decisions.json', 'COMPONENTS.md', 'build_concept.py', 'requirements-cad.txt'):
            (self.root / name).write_bytes((ROOT / name).read_bytes())

        (self.root / 'concept').mkdir()
        self.validation = self.root / 'concept/validation.json'
        self.report = read_json(ROOT / 'concept/validation.json')
        self.save_report()

    def save_report(self):
        parameters = load_parameters(self.root / 'parameters.json')
        self.report['review_inputs'] = cad_inputs(parameters, self.root)
        self.validation.write_text(json.dumps(self.report))

    def run_review(self, scope=None, note=None, expected=0):
        output = io.StringIO()
        with redirect_stdout(output):
            status = review(self.root, scope, note)
        self.assertEqual(status, expected, output.getvalue())
        return output.getvalue()

    def test_stale_cad_cannot_replace_a_review(self):
        self.run_review('drawers', 'Clip fit unresolved')
        self.run_review('door', 'Swing unverified')
        path = self.root / 'parameters.json'
        parameters = read_json(path)
        before = parameters['drawer_joint_depth']
        parameters['drawer_joint_depth'] += 0.01
        path.write_text(json.dumps(parameters))

        stale = self.run_review('drawers', 'Stale evidence', expected=1)
        self.assertIn('drawer_joint_depth', stale)
        self.assertIn('=> drawers', stale)

        self.save_report()
        result = self.run_review('drawers')
        self.assertIn(f'drawers: reopen (drawer_joint_depth: {before} ->', result)
        self.assertIn('Clip fit unresolved', result)
        self.assertIn('door: unchanged', result)
        self.assertIn('catch-1:', result)
        self.assertNotIn('sink-template:', result)

    def test_material_and_hardware_changes(self):
        for scope in SCOPES:
            self.run_review(scope, 'Review of provisional installation spaces')

        path = self.root / 'decisions.json'
        decisions = read_json(path)
        drawer = next(entry for entry in decisions if entry['title'] == 'Storage drawer construction')
        drawer['detail'] = 'Different runner and clip'
        path.write_text(json.dumps(decisions))
        result = self.run_review()
        self.assertIn('drawers: reopen', result)
        self.assertIn('plumbing: reopen', result)
        self.assertIn('door: unchanged', result)

        with (self.root / 'COMPONENTS.md').open('a') as stream:
            stream.write('Changed panel material')
        result = self.run_review()
        for scope in SCOPES:
            self.assertIn(f'{scope}: reopen', result)

    def test_failed_and_incomplete_reports_never_become_review_records(self):
        self.validation.unlink()
        self.run_review('door', 'No evidence', expected=1)

        check = self.report['engineering'].pop()
        self.save_report()
        self.assertIn(check['id'], self.run_review('door', 'Incomplete', expected=1))

        self.report['engineering'].append(check)
        self.report['engineering'].append(dict(id='new-hazard', status='blocked', detail='Rail interference'))
        self.save_report()
        self.assertIn('Rail interference', self.run_review('door', 'Blocked', expected=1))

        self.report = dict(status='failed', failures=['Invalid solid'], engineering=[])
        self.save_report()
        self.assertIn('Invalid solid', self.run_review('door', 'Invalid', expected=1))
        self.assertFalse((self.root / 'reviews/door.json').exists())

    def test_motion_conflicts_visible_outside_focus(self):
        self.report['status'] = 'failed'
        self.report['dog_motion_stowed_intersections'] = [dict(part='dog_deck', obstacle='test_obstruction', travel_inches=8)]
        self.save_report()
        result = self.run_review('plumbing', expected=1)
        self.assertIn('test_obstruction', result)
        self.assertIn('travel_inches=8', result)

    def test_changed_evidence_reopens_review_without_changing_dimensions(self):
        self.run_review('pullouts', 'Reviewed stowed geometry only')
        motion = next(item for item in self.report['engineering'] if item['id'] == 'motion')
        motion.update(status='unknown', detail='Recheck full stroke')
        self.save_report()
        result = self.run_review('pullouts')
        self.assertIn('pullouts: reopen', result)
        self.assertIn('Recheck full stroke', result)
