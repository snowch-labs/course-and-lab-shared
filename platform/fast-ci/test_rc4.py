# SPDX-License-Identifier: MIT
"""Verify request identity, workflow wiring and source-only staging."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import rc4_guard as guard

ROOT = guard.ROOT
WORKFLOWS = ROOT/'.github/workflows'
FLOW = (WORKFLOWS/'rc4-verify.yml').read_text()
CHECKS = (WORKFLOWS/'release-checks.yml').read_text()
HEAD = 'a'*40


def run_script(script, **env):
    return subprocess.run(['bash','-eo','pipefail','-c',script],
                          env=dict(os.environ,**env),capture_output=True).returncode


class PrivateVerification(unittest.TestCase):
    def setUp(self):
        self.env = dict(GITHUB_REPOSITORY=guard.REPO,GITHUB_REPOSITORY_ID='1497718558',
                        GITHUB_SHA=HEAD,GITHUB_EVENT_NAME='workflow_dispatch',
                        GITHUB_REF='refs/heads/main',GITHUB_REF_PROTECTED='true',
                        GITHUB_RUN_ATTEMPT='1',GITHUB_ACTOR_ID='147713',
                        REVIEWED_REVISION=HEAD,REVIEWED_INVENTORY=guard.PIN)

    def check(self, head=HEAD, pin=guard.PIN+'\n', current=HEAD, **overrides):
        guard.check(dict(self.env,**overrides),head,pin,current)

    def test_owner_request(self):
        self.check()
        for key in self.env:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(**{key:'wrong'})

    def test_moving_tip_changed_checkout_or_wrong_inventory(self):
        for kw in [dict(current='f'*40),dict(head='f'*40),dict(pin='f'*64+'\n'),
                   dict(pin=guard.PIN+'\n\n'),dict(GITHUB_EVENT_NAME='pull_request_target')]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                self.check(**kw)

    def test_pr_merge_only(self):
        self.check(GITHUB_EVENT_NAME='pull_request',GITHUB_REF='refs/pull/27/merge')
        with self.assertRaises(ValueError):
            self.check(GITHUB_EVENT_NAME='pull_request',GITHUB_REF='refs/pull/27/head')

    def test_no_credential_or_upload_path(self):
        for prohibited in ['write','secrets','upload-artifact','pull_request_target','self-hosted']:
            self.assertNotIn(prohibited,FLOW)
        self.assertEqual(FLOW.count('persist-credentials: false'),2)
        self.assertEqual(FLOW.count('environment: release'),1)
        pr,manual = FLOW.split('\n  protected:')
        self.assertNotIn('environment:',pr)
        self.assertIn('github.event.pull_request.head.repo.full_name == github.repository',pr)
        self.assertIn('github.ref_protected',manual)
        self.assertIn('github.run_attempt == 1',manual)
        self.assertIn('contents: read',FLOW)
        run = (Path(__file__).parent/'run.sh').read_text()
        self.assertEqual(run.count('python3 -B "$ci/rc4_guard.py"'),2)
        self.assertTrue(all(':ro"' in line for line in run.splitlines() if '-v "' in line))

    def test_required_check_rejects_skips(self):
        self.assertIn('uses: ./.github/workflows/rc4-verify.yml',CHECKS)
        self.assertIn('needs: [scope, production, fast]',CHECKS)
        self.assertIn('FAST: ${{ needs.fast.result }}',CHECKS)
        body = CHECKS[CHECKS.index('test "$SCOPE"'):].split('\n      - name:',1)[0]
        for scope in ('failure','success'):
            for needed in ('true','false',''):
                for prod in ('success','failure','skipped'):
                    for fast in ('success','failure','skipped','cancelled'):
                        ok = scope=='success' and (needed=='false' or
                            (needed=='true' and prod==fast=='success'))
                        self.assertEqual(run_script(body,SCOPE=scope,REQUIRED=needed,
                                                    VERIFIED=prod,FAST=fast)==0,ok)

    def test_path_selection(self):
        body = CHECKS[CHECKS.index('case "$path"'):].split('esac',1)[0]+'esac'
        for key in [*guard.candidate.inputs(), 'fast/platform/fast-ci/build.sh',
                    'fast/.github/workflows/rc4-verify.yml','fast/platform/distribution/rc3/recipe.py']:
            self.assertEqual(run_script(body+'\ntest "$production" = true',path=key[5:],production='false'),0,key)

    def test_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            guard.stage(work)
            overlay = work/'fast'
            for key,original in guard.candidate.inputs().items():
                self.assertEqual((work/key).read_bytes(),original.read_bytes())
            self.assertFalse((overlay/'.git').exists())
            self.assertFalse((work/'recipient/platform/fast-release').exists())
            self.assertEqual((overlay/'platform/fast-release/output.sha256').read_text(),guard.PIN+'\n')
            self.assertTrue((overlay/'platform/fast-release/recovery.py').is_file())
            with self.assertRaises(FileExistsError):
                guard.stage(work)
