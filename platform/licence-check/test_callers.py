# SPDX-License-Identifier: MIT
"""Tests of callers.py (LC-27): how a course's workflows must call the licence check, and its reader."""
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
DEPLOY = '''\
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
CALLER_ONLY = CALLER[:CALLER.index('  deploy:')]


class CallersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, files, shared_git=None):
        for path in self.folder.iterdir():
            path.unlink()
        for name, text in files.items():
            (self.folder / name).write_text(textwrap.dedent(text))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            problems = callers.check(self.folder, shared_git)
        return problems, out.getvalue()

    def assertProblem(self, files, fragment):
        problems, _ = self.run_check(files)
        self.assertTrue(any(fragment in p for p in problems), problems)

    def test_caller_that_waits(self):
        self.assertEqual(self.run_check({'pages.yml': CALLER})[0], [])

    def test_no_caller(self):
        self.assertProblem({'pages.yml': CALLER.replace('course-licence-check.yml', 'other.yml')},
                           'calls snowch-labs/course-and-lab-shared/.github/workflows/course-licence-check.yml')

    def test_pin_must_be_a_full_commit(self):
        self.assertProblem({'pages.yml': CALLER.replace(PIN, 'main')}, 'calls the licence check at "main". Pin a full')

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

    # Triggers (S1).

    def test_must_run_on_every_pull_request_and_push_to_main(self):
        cases = {
            ('  pull_request:\n', ''): 'does not run on pull_request',
            ('  push:\n    branches: [main]\n', ''): 'does not run on push',
            ('branches: [main]', 'branches: [dev]'): 'push branches leave out main',
            ('  pull_request:\n', '  pull_request:\n    branches: [main]\n'): 'pull_request trigger has branches',
            ('  pull_request:\n', '  pull_request:\n    paths: [site/**]\n'): 'pull_request trigger has paths',
            ('  pull_request:\n', '  pull_request:\n    paths-ignore: [docs/**]\n'): 'pull_request trigger has paths-ignore',
            ('  pull_request:\n', '  pull_request:\n    types: [labeled]\n'): 'types leave out opened',
            ('    branches: [main]\n', '    tags: [v*]\n'): 'push trigger takes only tags',
            ('    branches: [main]\n', '    branches: [main]\n    paths: [site/**]\n'): 'push trigger has paths',
            ('    branches: [main]\n', '    branches-ignore: [dev]\n'): 'push trigger has branches-ignore',
        }
        for change, fragment in cases.items():
            with self.subTest(change=change):
                self.assertProblem({'pages.yml': CALLER.replace(*change)}, fragment)

    def test_triggers_that_cover_everything(self):
        for change in (('  pull_request:\n', '  pull_request:\n    types: [opened, synchronize, reopened, ready_for_review]\n'),
                       ('    branches: [main]\n', '    branches: [main]\n    tags: [v*]\n'),
                       ('on:\n  pull_request:\n  push:\n    branches: [main]\n', 'on: [pull_request, push]\n')):
            with self.subTest(change=change):
                self.assertEqual(self.run_check({'pages.yml': CALLER.replace(*change)})[0], [])

    # The job that calls the check (S1).

    def test_calling_job_has_no_if_or_continue_on_error(self):
        for line in ("    if: github.event_name == 'push'\n", '    continue-on-error: true\n'):
            with self.subTest(line=line):
                self.assertProblem({'pages.yml': CALLER.replace('  licence:\n', '  licence:\n' + line)},
                                   'job licence calls the licence check with')

    # Waiting (S1).

    def test_deploy_must_wait(self):
        self.assertProblem({'pages.yml': CALLER.replace('needs: [build, licence]', 'needs: [build]')},
                           'job deploy deploys, but does not wait for the licence check')

    def test_conditions_that_do_not_wait(self):
        tested = "!cancelled() && needs.build.result == 'success' &&\n      needs.licence.result == 'success'"
        for cond in ("!cancelled() && needs.build.result == 'success'",
                     "always()",
                     "success() || github.event_name == 'push'",
                     "always() && (needs.licence.result == 'success' || true)",
                     "needs.licence.result == 'success' || always()",
                     "${{ always() }}",
                     "failure() || needs.licence.result == 'success'",
                     # && binds tighter than ||: each of these is "x || (always() && ...)".
                     "true || always() && needs.licence.result == 'success'",
                     "github.event_name == 'push' || always() && needs.licence.result == 'success'",
                     "always() && needs.licence.result == 'success' || github.event_name == 'push'",
                     # Function names ignore case, and may have spaces before or in the brackets.
                     "Always()", "ALWAYS() && true", "Success() || true", "'!Cancelled()'", "always ( )",
                     # GitHub reads an if with ${{ }} around only part of it as a string: always true.
                     "${{ always() }} && needs.licence.result == 'success'",
                     "needs.licence.result == 'success' && ${{ always() }}",
                     "${{ success() }} && needs.licence.result == 'success'",
                     "${{ needs.licence.result == 'success' }} && ${{ success() }}",
                     "${{ needs.licence.result == 'success' }} || false",
                     "!${{ cancelled() }} && needs.licence.result == 'success'",
                     "(${{ needs.licence.result == 'success' }})",
                     "'${{ needs.licence.result == 'success' }}'"):
            with self.subTest(cond=cond):
                self.assertProblem({'pages.yml': CALLER.replace(tested, cond)},
                                   'job deploy deploys, but does not wait for the licence check')

    def test_conditions_that_wait(self):
        tested = "!cancelled() && needs.build.result == 'success' &&\n      needs.licence.result == 'success'"
        for cond in ("success() && github.event_name == 'push'",
                     "github.event_name == 'push' || github.ref == 'refs/heads/main'",
                     '${{ !cancelled() && needs.licence.result == "success" }}',
                     "(always() && needs.licence.result == 'success')",
                     "always() && (needs.licence.result == 'success' && needs.build.result == 'success')",
                     "always() && needs.licence.result == 'success' || "
                     "success() && github.event_name == 'push'",
                     "Always() && NEEDS.Licence.Result == 'SUCCESS'",
                     "${{ always() && needs.licence.result == 'success' }}",
                     "${{needs.licence.result == 'success'}}"):
            with self.subTest(cond=cond):
                self.assertEqual(self.run_check({'pages.yml': CALLER.replace(tested, cond)})[0], [])

    def test_deploy_with_its_own_if(self):
        for cond in ('always()', "'!Cancelled()'", '"Always ( )"', "'${{ ALWAYS() }}'"):
            with self.subTest(cond=cond):
                deploy_if = f'  deploy:\n    if: {cond}\n'
                self.assertProblem({'pages.yml': CALLER.replace('  deploy:\n', deploy_if)},
                                   'job deploy deploys, but does not wait')

    # A deploy in another workflow (S1).

    def test_deploy_in_another_workflow(self):
        problems, notes = self.run_check({'verify.yml': CALLER_ONLY, 'deploy.yml': DEPLOY})
        self.assertEqual(problems, [])
        self.assertIn('also deploys on schedule', notes)

    def test_deploy_in_another_workflow_must_require_success(self):
        cases = {
            (" || github.event.workflow_run.conclusion == 'success'", ''): 'without requiring',
            ("github.event_name != 'workflow_run' || github.event.workflow_run.conclusion == 'success'",
             "github.event.workflow_run.conclusion == 'success' || always()"): 'without requiring',
            ('    needs: plan\n', '    needs: plan\n    if: always()\n'): 'without requiring',
            ('[Course site]', '[Other]'): 'neither waits for the licence check nor runs after',
            ("github.event_name != 'workflow_run' || github.event.workflow_run.conclusion == 'success'",
             "true || github.event_name == 'x' && github.event.workflow_run.conclusion == 'success'"):
                'without requiring',
        }
        for change, fragment in cases.items():
            with self.subTest(change=change):
                self.assertProblem({'verify.yml': CALLER_ONLY, 'deploy.yml': DEPLOY.replace(*change)}, fragment)

    def test_jobs_the_check_needs_have_no_if(self):
        caller = CALLER.replace('  licence:\n', '  licence:\n    needs: build\n').replace(
            '  build:\n', "  build:\n    if: github.event_name == 'push'\n")
        self.assertProblem({'pages.yml': caller}, 'job build has an if, and the licence check needs it')
        caller = CALLER.replace('  licence:\n', '  licence:\n    needs: missing\n')
        self.assertProblem({'pages.yml': caller}, 'the licence check needs missing, which is not a job')

    def test_other_deploys_are_recognised(self):
        plain = '''\
        name: Pages
        on:
          push:
            branches: [main]
        permissions:
          contents: read
        jobs:
          deploy:
        '''
        cases = {
            'external reusable workflow': '    uses: someone/else/.github/workflows/pages.yml@' + 'b' * 40 + '\n',
            'environment in another case': '    runs-on: x\n    environment: GitHub-Pages\n    steps:\n      - uses: ./act\n',
            'environment from an expression': '    runs-on: x\n    environment:\n      name: ${{ vars.ENV }}\n'
                                              '    steps:\n      - run: x\n',
            'pages write': '    runs-on: x\n    permissions:\n      pages: write\n    steps:\n      - uses: ./act\n',
            'local reusable workflow': '    uses: ./.github/workflows/publish.yml\n',
        }
        publish = '''\
        on: workflow_call
        jobs:
          go:
            runs-on: x
            environment: github-pages
            steps:
              - run: x
        '''
        for what, job in cases.items():
            with self.subTest(what=what):
                text = textwrap.dedent(plain) + job
                if what == 'external reusable workflow':
                    text = text.replace('permissions:\n  contents: read\n', '')
                self.assertProblem({'pages.yml': CALLER, 'other.yml': text,
                                    'publish.yml': publish}, 'other.yml: job deploy deploys')

    def test_local_reusable_deploy_that_waits(self):
        caller = CALLER.replace('''    runs-on: ubuntu-24.04
    environment:
      name: github-pages
    steps:
      - uses: actions/deploy-pages@368f82528645a54fb793d4d04e342629a3f51346 # v5.0.1
''', '    uses: ./.github/workflows/publish.yml\n')
        publish = 'on: workflow_call\njobs:\n  go:\n    runs-on: x\n    environment: github-pages\n    steps:\n      - run: x\n'
        self.assertEqual(self.run_check({'pages.yml': caller, 'publish.yml': publish})[0], [])
        self.assertProblem({'pages.yml': caller.replace('    needs: tested\n', ''), 'publish.yml': publish},
                           'job deploy deploys, but does not wait')

    def test_unreadable_workflow(self):
        self.assertProblem({'pages.yml': CALLER, 'bad.yml': 'jobs:\n  a: [\n    b\n'}, 'bad.yml: cannot read it')


class ReaderTest(unittest.TestCase):
    def test_reads_what_workflows_use(self):
        data = callers.load(CALLER)
        self.assertEqual(data['on'], {'pull_request': None, 'push': {'branches': ['main']}})
        self.assertEqual(data['jobs']['tested']['needs'], ['build', 'licence'])
        self.assertIn("needs.licence.result == 'success'", data['jobs']['tested']['if'])
        self.assertEqual(data['jobs']['licence']['with'], {'site': '.work/web', 'build': 'python3 -B build.py'})
        self.assertEqual(data['jobs']['build']['steps'][0]['run'], 'python3 build.py\n# a comment inside a block\n')
        self.assertEqual(callers.load("""a: "x # y"\nb: 'it''s'\nc: {d: 1, e: [f, g]}\n---x: y\n"""[:-9]),
                         {'a': 'x # y', 'b': "it's", 'c': {'d': '1', 'e': ['f', 'g']}})
        self.assertEqual(callers.load('---\na: 1\n'), {'a': '1'})

    def test_block_scalars_as_yaml_reads_them(self):
        text = 'a: >-\n  one\n  two\n\n  three\n    kept\n  four\nb: |\n  x\n    y\n\n  z\nc: d\n'
        self.assertEqual(callers.load(text), {'a': 'one two\nthree\n  kept\nfour', 'b': 'x\n  y\n\nz\n', 'c': 'd'})

    def test_fails_on_what_it_does_not_read(self):
        cases = {
            'quoted key': 'jobs:\n  a:\n    steps:\n      - "uses": actions/deploy-pages@x\n',
            'single-quoted key': "jobs:\n  a:\n    steps:\n      - 'uses': actions/deploy-pages@x\n",
            'quoted key in a map': 'jobs:\n  "a":\n    runs-on: x\n',
            'anchor': 'env:\n  C: &c "${{ always() }}"\njobs:\n  a:\n    if: *c\n',
            'alias': 'jobs:\n  a:\n    if: *c\n',
            'merge key': 'jobs:\n  a:\n    <<: {b: 1}\n',
            'tag': 'jobs:\n  a: !!str x\n',
            'duplicate key': 'jobs:\n  a:\n    if: x\n    if: always()\n',
            'duplicate key in a flow map': 'a: {b: 1, b: 2}\n',
            'second document': 'a: 1\n---\nb: 2\n',
            'document end': 'a: 1\n...\n',
            'directive': '%YAML 1.2\n---\na: 1\n',
            'tab indent': 'a:\n\tb: 1\n',
            'quoted value over lines': 'a: "one\n  two"\n',
            'complex key': '? a\n: 1\n',
            'colon in a plain value': 'a: b: c\n',
            'nested list on one line': 'a:\n  - - b\n',
            'unclosed flow list': 'a: [b\n',
            'keep chomping': 'a: |+\n  b\n',
            'indentation indicator': 'a: |2\n   b\n',
            'block scalar from an empty line': 'a: >\n\n  b\n',
            'plain value over an empty line': 'a: b\n\n  c\n',
            'plain value over a comment': 'a: b # x\n  c\n',
            'carriage return': 'a: b\rc: d\n',
        }
        for what, text in cases.items():
            with self.subTest(what=what), self.assertRaises(callers.YamlError):
                callers.load(text)


if __name__ == '__main__':
    unittest.main()
