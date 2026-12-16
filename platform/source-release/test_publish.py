"""Exercise the protected path without tokens, public downloads or release writes."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

import publish as p
import recovery as r

g = p.gate
SHA = 'd'*40
ENV = dict(GITHUB_ACTIONS='true', GITHUB_REPOSITORY=g.REPO,
           GITHUB_REPOSITORY_ID='1497718558', GITHUB_REF='refs/heads/main',
           GITHUB_REF_PROTECTED='true', GITHUB_ACTOR_ID=str(g.OWNER),
           GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_RUN_ATTEMPT='1',
           GITHUB_WORKFLOW_REF=f'{g.REPO}/{p.WORKFLOW}@refs/heads/main',
           GITHUB_RUN_ID='4', GITHUB_SHA=SHA, REQUESTED_REVISION=SHA,
           REQUESTED_DIGEST=r.TAR_SHA, RELEASE_REQUESTED='true')


class FakeHub:
    def __init__(self):
        self.release = None
        self.calls = []
        self.ref = []
        self.approvals = [dict(state='approved', user=dict(id=g.OWNER),
                               environments=[dict(id=g.ENVIRONMENT)])]
        self.env = dict(id=g.ENVIRONMENT, can_admins_bypass=False,
                        deployment_branch_policy=dict(custom_branch_policies=True,
                                                      protected_branches=False),
                        protection_rules=[dict(type='required_reviewers',
                                               reviewers=[dict(type='User', reviewer=dict(id=g.OWNER))])])
        self.ci = dict(head_sha=SHA, head_branch='main', event='push', conclusion='success')
        self.main = SHA

    def read(self, path):
        if path.startswith('actions/workflows/release-checks.yml/runs?'):
            return dict(workflow_runs=[self.ci])
        return {
            'commits/main': dict(sha=self.main),
            'actions/runs/4/approvals': self.approvals,
            'environments/release': self.env,
            'environments/release/deployment-branch-policies': dict(
                total_count=1, branch_policies=[dict(type='branch', name='main')]),
            'git/matching-refs/tags/'+p.TAG: self.ref,
            'releases?per_page=100&page=1': [self.release] if self.release else [],
            'releases/3': self.release,
            'git/ref/tags/'+p.TAG: dict(object=dict(type='commit', sha=SHA,
                url=f'https://api.github.com/repos/{g.REPO}/git/commits/{SHA}')),
        }[path]

    def write(self, method, endpoint, fields):
        self.calls.append((method, endpoint))
        if method == 'POST':
            self.release = dict(id=3, assets=[], **fields)
        else:
            self.release.update(fields)
        return self.release

    def send(self, rid, path):
        self.calls.append((rid, path.name))
        size, digest = r.FILES[path.name]
        self.release['assets'].append(dict(name=path.name, size=size, digest='sha256:'+digest,
                                           state='uploaded'))


class Publication(unittest.TestCase):
    def setUp(self):
        self.hub = FakeHub()
        self.decision = dict(status='approved', source_sha256=r.TAR_SHA, tag=p.TAG,
                             maintainer='test', reviewed_controls_sha256='fixture',
                             evidence_sha256={k:hashlib.sha256(k.encode()).hexdigest() for k in p.REASONS})

    def simulate(self, env=ENV, send=None):
        h = self.hub
        with patch.object(p, 'fingerprint', return_value='fixture'), \
             patch.object(Path, 'read_bytes', return_value=json.dumps(self.decision).encode()), \
             patch.object(r, 'verify'):
            p.publish(env, Path('/fake'), h.read, h.write, send or h.send, lambda: h.calls.append('verified'))

    def test_hold_and_reviewed_pins(self):
        decision = json.loads((p.HERE/'decision.json').read_text())
        if decision['status'] == 'hold':
            with self.assertRaisesRegex(SystemExit, 'on hold'):
                p.check(ENV)
        else:
            p.check(ENV)
        self.decision['status'] = 'hold'
        with self.assertRaisesRegex(SystemExit, 'on hold'):
            self.simulate()
        self.assertEqual(r.sha(p.HERE.parent/'corrections/expected.sha256'), r.FILES['SHA256SUMS'][1])
        self.assertIn(r.TAR_SHA, p.BODY)
        self.assertIn(r.NAME, p.BODY)
        self.assertRegex(p.fingerprint(), '^[a-f0-9]{64}$')

    def test_manual_only(self):
        workflow = (p.ROOT/p.WORKFLOW).read_text()
        self.assertEqual(workflow.split('on:\n', 1)[1].split('permissions:', 1)[0].splitlines()[0],
                         '  workflow_dispatch:')
        self.assertEqual(workflow.count('contents: write'), 1)
        self.assertIn('environment: release', workflow)
        self.assertIn('needs: [request, verify]', workflow)
        self.assertNotIn('upload-artifact', workflow)
        self.assertNotIn('contents: write', (p.ROOT/'.github/workflows/v64-release.yml').read_text())

    def test_only_two_uploads(self):
        self.simulate()
        self.assertEqual(self.hub.calls, [('POST','releases'), (3,r.NAME), (3,'SHA256SUMS'),
                                          ('PATCH','releases/3'), 'verified'])
        self.assertEqual(self.hub.release['make_latest'], 'false')

    def test_dispatch(self):
        for key in ENV.keys() - {'GITHUB_RUN_ID'}:
            with self.subTest(key=key), self.assertRaises(SystemExit):
                self.simulate(ENV | {key:'wrong'})
        self.assertFalse(self.hub.calls)

    def test_decision(self):
        for key in self.decision:
            old = self.decision[key]
            self.decision[key] = {} if key == 'evidence_sha256' else ''
            with self.subTest(key=key), self.assertRaises(SystemExit):
                self.simulate()
            self.decision[key] = old
        for key in p.REASONS:
            self.decision['evidence_sha256'][key] = '0'*64
            with self.subTest(key=key), self.assertRaises(SystemExit):
                self.simulate()
            self.decision['evidence_sha256'][key] = hashlib.sha256(key.encode()).hexdigest()
        self.assertFalse(self.hub.calls)

    def test_remote_denial(self):
        for key, value in [('ref',[{}]), ('approvals',[]), ('main','other'),
                           ('ci', self.hub.ci | dict(conclusion='failure')),
                           ('env',self.hub.env | dict(can_admins_bypass=True)),
                           ('release',dict(id=55, tag_name=p.TAG))]:
            self.hub = FakeHub()
            setattr(self.hub, key, value)
            with self.subTest(key=key), self.assertRaises(SystemExit):
                self.simulate()
            self.assertFalse(self.hub.calls)

    def test_changed_during_upload(self):
        h = self.hub
        for case in ['tag','sha','approval','notice','partial','extra','size','state','digest']:
            h = self.hub = FakeHub()
            def send(rid, path):
                h.send(rid,path)
                if path.name != 'SHA256SUMS':
                    return
                assets = h.release['assets']
                if case == 'tag':
                    h.ref = [1]
                elif case == 'sha':
                    h.main = 'other'
                elif case == 'approval':
                    h.approvals = []
                elif case == 'notice':
                    h.release['body'] = ''
                elif case == 'partial':
                    assets.pop()
                elif case == 'extra':
                    assets.append(dict(name='guest.bin'))
                else:
                    assets[0][case] = 'bad'
            with self.subTest(case=case), self.assertRaises(SystemExit):
                self.simulate(send=send)
            self.assertTrue(h.release['draft'])

    def test_redirects(self):
        req = Request('https://github.com/example')
        def follow(url):
            return p.TrustedRedirect().redirect_request(req,None,302,'',{},url)
        for url in ['http://github.com/', 'https://github.com.other/', 'https://u@github.com/',
                    'https://github.com:8443/', 'https://elsewhere/']:
            with self.assertRaises(SystemExit):
                follow(url)
        self.assertFalse(follow('https://release-assets.githubusercontent.com/path').has_header('Authorization'))


class Recovery(unittest.TestCase):
    def test_reject_damaged_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'backup'
            source.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'digest'):
                r.restore(source,root/'restored')
            self.assertFalse((root/'restored').exists())

    def test_file_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/r.NAME).write_bytes(b'bad')
            (root/'SHA256SUMS').write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'size'):
                r.verify(root)
            (root/'extra').touch()
            with self.assertRaisesRegex(ValueError,'exactly'):
                r.verify(root)
            (root/'extra').unlink()
            (root/r.NAME).unlink()
            (root/r.NAME).symlink_to(root/'SHA256SUMS')
            with self.assertRaisesRegex(ValueError,'file'):
                r.verify(root)

    def test_bad_hash(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(r.FILES, {r.NAME:(3,r.TAR_SHA)}):
            root = Path(tmp)
            (root/r.NAME).write_bytes(b'bad')
            (root/'SHA256SUMS').touch()
            with self.assertRaisesRegex(ValueError,'digest'):
                r.verify(root)
