# SPDX-License-Identifier: MIT
"""Tests of courses.py (LC-27 from shared): the registry, pending and adopted courses, discovery,
and API errors, with a fake API."""
import base64
import contextlib
import datetime
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import courses  # noqa: E402
from test_callers import CALLER  # noqa: E402

ORG = 'acme'


def encoded(text):
    return {'type': 'file', 'encoding': 'base64', 'content': base64.b64encode(text.encode()).decode()}


class FakeApi:
    """Answers GET paths from a map. A missing path is a 404; an Exception value is raised."""

    def __init__(self, answers):
        self.answers = answers

    def get(self, path, missing_ok=False):
        path = path.replace('?ref=main', '')
        if path not in self.answers:
            if missing_ok:
                return None
            raise courses.ApiError(f'GET {path}: HTTP 404')
        value = self.answers[path]
        if isinstance(value, Exception):
            raise value
        return value


def course(repo, workflow=CALLER, issue_state='open', conformance=None, pages=True):
    answers = {
        f'repos/{repo}': {'default_branch': 'main', 'archived': False},
        f'repos/{repo}/contents/.github/workflows': [{'name': 'pages.yml', 'type': 'file'}],
        f'repos/{repo}/contents/.github/workflows/pages.yml': encoded(workflow),
        f'repos/{repo}/issues/7': {'state': issue_state},
    }
    if conformance is not None:
        answers[f'repos/{repo}/contents/CONFORMANCE.json'] = encoded(json.dumps(conformance))
    return answers


class CoursesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registry = {
            'schema': 1, 'org': ORG, 'home': f'{ORG}/{ORG}.github.io:site/index.html',
            'courses': {f'{ORG}/one': {'status': 'adopted'},
                        f'{ORG}/two': {'status': 'pending', 'issue': f'https://github.com/{ORG}/two/issues/7'}},
            'not_courses': {f'{ORG}/{ORG}.github.io': 'The home page, which only links the courses'},
        }
        self.answers = {
            **course(f'{ORG}/one'),
            **course(f'{ORG}/two', workflow='on: push\njobs:\n  a:\n    runs-on: x\n    steps:\n      - run: x\n'),
            f'orgs/{ORG}/repos?type=public&per_page=100': [
                {'full_name': f'{ORG}/one', 'has_pages': True}, {'full_name': f'{ORG}/two', 'has_pages': True},
                {'full_name': f'{ORG}/{ORG}.github.io', 'has_pages': True},
                {'full_name': f'{ORG}/tools', 'has_pages': False, 'default_branch': 'main'}],
            f'repos/{ORG}/{ORG}.github.io': {'default_branch': 'main'},
            f'repos/{ORG}/{ORG}.github.io/contents/site/index.html':
                encoded('<a href="/one/">One</a> <a href="/two/">Two</a> <a href="/">Home</a>'),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def run_courses(self, today=None):
        path = Path(self.tmp.name) / 'courses.json'
        path.write_text(json.dumps(self.registry))
        return courses.run(FakeApi(self.answers), path, today=today)

    def assertProblem(self, fragment):
        problems, _, _ = self.run_courses()
        self.assertTrue(any(fragment in p for p in problems), problems)

    def test_adopted_and_pending_pass(self):
        problems, notes, lines = self.run_courses()
        self.assertEqual(problems, [])
        self.assertIn(f'{ORG}/one (adopted): ok', lines)
        self.assertIn(f'{ORG}/two (pending): pending, no date set, 1 problem(s) to fix to adopt', lines)
        self.assertTrue(any('pending (https://github.com/acme/two/issues/7)' in n for n in notes), notes)

    def test_adopted_course_whose_caller_breaks(self):
        self.answers.update(course(f'{ORG}/one', workflow=CALLER.replace('needs: [build, licence]', 'needs: [build]')))
        self.assertProblem('acme/one: pages.yml: job deploy deploys, but does not wait for the licence check')

    def test_adopted_course_with_no_caller(self):
        self.answers[f'repos/{ORG}/one/contents/.github/workflows'] = []
        self.assertProblem('acme/one: no workflow in')

    def test_pending_course_needs_an_open_issue(self):
        self.answers[f'repos/{ORG}/two/issues/7'] = {'state': 'closed'}
        self.assertProblem('acme/two: pending, but its adoption issue https://github.com/acme/two/issues/7 is closed')
        self.answers[f'repos/{ORG}/two/issues/7'] = {'state': 'open', 'pull_request': {}}
        self.assertProblem('is not an issue')
        del self.answers[f'repos/{ORG}/two/issues/7']
        self.assertProblem('acme/two: could not read it, so it fails')

    def test_pending_course_without_issue_in_registry(self):
        del self.registry['courses'][f'{ORG}/two']['issue']
        self.assertProblem('registry: acme/two is pending, so it needs "issue"')
        self.registry['courses'][f'{ORG}/two']['issue'] = 'https://github.com/acme/other/issues/7'
        self.assertProblem('registry: acme/two is pending, so it needs "issue"')

    def test_pending_course_until_a_date(self):
        self.registry['courses'][f'{ORG}/two']['until'] = '2027-03-31'
        problems, _, lines = self.run_courses(today=datetime.date(2027, 3, 31))
        self.assertEqual(problems, [])
        self.assertIn(f'{ORG}/two (pending): pending until 2027-03-31, 1 problem(s) to fix to adopt', lines)
        problems, _, lines = self.run_courses(today=datetime.date(2027, 4, 1))
        self.assertTrue(any('acme/two: pending until 2027-03-31, which has passed' in p for p in problems), problems)
        self.assertIn(f'{ORG}/two (pending): FAIL', lines)
        self.answers.update(course(f'{ORG}/two'))
        self.assertEqual(self.run_courses(today=datetime.date(2027, 4, 1))[0], [])

    def test_until_must_be_a_date_on_a_pending_course(self):
        for owner, value in ((f'{ORG}/two', '31/03/2027'), (f'{ORG}/two', '2027-02-30'), (f'{ORG}/one', '2027-03-31')):
            with self.subTest(value=value):
                self.setUp()
                self.registry['courses'][owner]['until'] = value
                self.assertProblem(f'registry: {owner}: "until" is for a pending course')

    def test_pending_course_that_claims_the_rule(self):
        self.answers[f'repos/{ORG}/two/contents/CONFORMANCE.json'] = encoded(json.dumps(
            {'answers': {'LC-27': {'verdict': 'meets'}}}))
        self.assertProblem('acme/two: CONFORMANCE.json answers LC-27 "meets", but its workflows fail it')

    def test_pending_course_that_now_calls_the_check(self):
        self.answers.update(course(f'{ORG}/two'))
        problems, notes, _ = self.run_courses()
        self.assertEqual(problems, [])
        self.assertTrue(any('Mark it adopted' in n for n in notes), notes)

    def test_unregistered_repositories(self):
        self.answers[f'orgs/{ORG}/repos?type=public&per_page=100'].append({'full_name': f'{ORG}/three', 'has_pages': True})
        self.assertProblem('acme/three: serves GitHub Pages but is not in courses.json')
        self.answers[f'orgs/{ORG}/repos?type=public&per_page=100'][-1] = {
            'full_name': f'{ORG}/three', 'has_pages': False, 'default_branch': 'main'}
        self.answers[f'repos/{ORG}/three/contents/CONFORMANCE.json'] = encoded('{}')
        self.assertProblem('acme/three: has a CONFORMANCE.json but is not in courses.json')

    def test_course_linked_from_the_home_page(self):
        self.answers[f'repos/{ORG}/{ORG}.github.io/contents/site/index.html'] = encoded('<a href="/four/">Four</a>')
        self.assertProblem('acme/four: the home page')

    def test_archived_and_forked_repositories_are_skipped(self):
        self.answers[f'orgs/{ORG}/repos?type=public&per_page=100'] += [
            {'full_name': f'{ORG}/old', 'has_pages': True, 'archived': True},
            {'full_name': f'{ORG}/copy', 'has_pages': True, 'fork': True}]
        self.assertEqual(self.run_courses()[0], [])

    def test_api_errors_fail_closed(self):
        cases = {
            f'repos/{ORG}/one': courses.ApiError('GET repos/acme/one: HTTP 500'),
            f'repos/{ORG}/one/contents/.github/workflows/pages.yml': {'type': 'file', 'encoding': 'none'},
            f'repos/{ORG}/one/contents/.github/workflows': {'type': 'file'},
        }
        for path, answer in cases.items():
            with self.subTest(path=path):
                saved = self.answers[path]
                self.answers[path] = answer
                self.assertProblem('acme/one: could not read it, so it fails')
                self.answers[path] = saved
        self.answers[f'orgs/{ORG}/repos?type=public&per_page=100'] = courses.ApiError('HTTP 403')
        self.assertProblem("could not list the organisation's repositories, so the run fails")

    def test_registry_problems(self):
        for change, fragment in (
                (lambda r: r.update(schema=2), 'must be an object with "schema": 1'),
                (lambda r: r['courses'][f'{ORG}/one'].update(status='later'), 'needs "status": adopted or pending'),
                (lambda r: r['not_courses'].update({f'{ORG}/one': 'it is the first course of all'}),
                 'is both a course and not a course'),
                (lambda r: r['not_courses'].update({f'{ORG}/x': 'docs'}), 'give the reason, in at least six words'),
                (lambda r: r.update(home='nonsense'), '"home" must be')):
            with self.subTest(fragment=fragment):
                self.setUp()
                change(self.registry)
                self.assertProblem(fragment)

    def test_shipped_registry_is_valid(self):
        registry, problems = courses.load_registry(Path(courses.__file__).with_name('courses.json'))
        self.assertEqual(problems, [])
        self.assertIn('snowch-labs/network-lab', registry['courses'])

    def test_main_writes_a_report_and_exits_1(self):
        path = Path(self.tmp.name) / 'courses.json'
        self.registry['courses'][f'{ORG}/two']['issue'] = 'nope'
        path.write_text(json.dumps(self.registry))
        report = Path(self.tmp.name) / 'report.md'
        original = courses.Api
        courses.Api = lambda token, base: FakeApi(self.answers)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(courses.main(['--registry', str(path), '--report', str(report)]), 1)
        finally:
            courses.Api = original
        self.assertIn('needs "issue"', errors.getvalue())
        self.assertIn('problem(s)', report.read_text())


if __name__ == '__main__':
    unittest.main()
