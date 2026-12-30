# SPDX-License-Identifier: MIT
"""Tests of callers.py (LC-27): how a course's workflows must call the licence check."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import callers  # noqa: E402

PIN = 'a' * 40
CALLER = f'''\
name: Course site
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - run: |
          python3 build.py
          # a comment inside a block
  licence:
    permissions:
      contents: read
    uses: snowch-labs/course-and-lab-shared/.github/workflows/course-licence-check.yml@{PIN}
    with:
      site: .work/web   # the built site
      build: python3 -B build.py
  tested:
    needs: [build, licence]
    if: >-
      !cancelled() && needs.build.result == 'success' &&
      needs.licence.result == 'success'
    runs-on: ubuntu-24.04
    steps:
      - run: echo ok
  deploy:
    needs: tested
    runs-on: ubuntu-24.04
    environment:
      name: github-pages
    steps:
      - uses: actions/deploy-pages@368f82528645a54fb793d4d04e342629a3f51346 # v5.0.1
'''


class CallersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, files, shared_git=None):
        for name, text in files.items():
            (self.folder / name).write_text(textwrap.dedent(text))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            problems = callers.check(self.folder, shared_git)
        return problems, out.getvalue()

    def test_caller_that_waits(self):
        self.assertEqual(self.run_check({'pages.yml': CALLER})[0], [])

    def test_no_caller(self):
        problems, _ = self.run_check({'pages.yml': CALLER.replace('course-licence-check.yml', 'other.yml')})
        self.assertIn('calls snowch-labs/course-and-lab-shared/.github/workflows/course-licence-check.yml', problems[0])

    def test_pin_must_be_a_full_commit(self):
        problems, _ = self.run_check({'pages.yml': CALLER.replace(PIN, 'main')})
        self.assertIn('calls the licence check at "main". Pin a full commit', problems[0])

    def test_pin_must_be_on_shared_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = ['git', '-C', tmp, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid']
            subprocess.run(['git', 'init', '-q', '-b', 'main', tmp], check=True)
            subprocess.run([*git, 'commit', '-q', '--allow-empty', '-m', 'one'], check=True)
            subprocess.run([*git, 'update-ref', 'refs/remotes/origin/main', 'HEAD'], check=True)
            on_main = subprocess.run([*git, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
            subprocess.run([*git, 'checkout', '-q', '-b', 'side'], check=True)
            subprocess.run([*git, 'commit', '-q', '--allow-empty', '-m', 'two'], check=True)
            side = subprocess.run([*git, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
            self.assertEqual(self.run_check({'pages.yml': CALLER.replace(PIN, on_main)}, Path(tmp))[0], [])
            problems, _ = self.run_check({'pages.yml': CALLER.replace(PIN, side)}, Path(tmp))
            self.assertIn("which is not on shared's main", problems[0])

    def test_must_run_on_pull_request_and_push_to_main(self):
        for change in (('  pull_request:\n', ''), ('branches: [main]', 'branches: [dev]'),
                       ('  push:\n    branches: [main]\n', '')):
            with self.subTest(change=change):
                problems, _ = self.run_check({'pages.yml': CALLER.replace(*change)})
                self.assertTrue(any('does not run on pull_request and on push to main' in p for p in problems), problems)

    def test_deploy_must_wait(self):
        problems, _ = self.run_check({'pages.yml': CALLER.replace('needs: [build, licence]', 'needs: [build]')})
        self.assertIn('job deploy deploys, but does not wait for the licence check', problems[0])

    def test_job_that_ignores_the_result(self):
        problems, _ = self.run_check({'pages.yml': CALLER.replace(
            "&&\n      needs.licence.result == 'success'", '')})
        self.assertIn("job tested runs whatever licence's result", problems[0])

    def test_deploy_in_another_workflow(self):
        deploy = '''\
        name: Deploy
        on:
          workflow_run:
            workflows: [Course site]
            types: [completed]
          schedule:
            - cron: '1 2 * * 3'
        jobs:
          plan:
            if: github.event_name != 'workflow_run' || github.event.workflow_run.conclusion == 'success'
            runs-on: ubuntu-24.04
            steps:
              - run: echo plan
          pages:
            needs: plan
            runs-on: ubuntu-24.04
            environment:
              name: github-pages
            steps:
              - uses: actions/deploy-pages@368f82528645a54fb793d4d04e342629a3f51346
        '''
        caller = CALLER[:CALLER.index('  deploy:')]
        problems, notes = self.run_check({'verify.yml': caller, 'deploy.yml': deploy})
        self.assertEqual(problems, [])
        self.assertIn('also deploys on schedule', notes)
        problems, _ = self.run_check({'deploy.yml': deploy.replace(
            " || github.event.workflow_run.conclusion == 'success'", '')})
        self.assertIn("without requiring github.event.workflow_run.conclusion == 'success'", problems[0])
        problems, _ = self.run_check({'deploy.yml': deploy.replace('[Course site]', '[Other]')})
        self.assertIn('neither waits for the licence check nor runs after a workflow that calls it', problems[0])

    def test_unreadable_workflow(self):
        problems, _ = self.run_check({'pages.yml': CALLER, 'bad.yml': 'jobs:\n  a: [\n    b\n'})
        self.assertTrue(any(p.startswith('bad.yml: cannot read it') for p in problems), problems)


class ReaderTest(unittest.TestCase):
    def test_reads_what_workflows_use(self):
        data = callers.load(CALLER)
        self.assertEqual(data['on'], {'pull_request': None, 'push': {'branches': ['main']}})
        self.assertEqual(data['jobs']['tested']['needs'], ['build', 'licence'])
        self.assertIn("needs.licence.result == 'success'", data['jobs']['tested']['if'])
        self.assertEqual(data['jobs']['licence']['with'], {'site': '.work/web', 'build': 'python3 -B build.py'})
        self.assertEqual(data['jobs']['build']['steps'][0]['run'], 'python3 build.py\n# a comment inside a block')
        self.assertEqual(callers.load("""a: "x # y"\nb: 'it''s'\nc: {d: 1, e: [f, g]}\n"""),
                         {'a': 'x # y', 'b': "it's", 'c': {'d': '1', 'e': ['f', 'g']}})


if __name__ == '__main__':
    unittest.main()
