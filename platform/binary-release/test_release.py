"""Synthetic GitHub responses only. Production CI separately verifies real staged bytes."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

import candidate as c
import release as r
sys.path.insert(0, str(c.HERE.parent/"source-release"))
from test_publish import ENV, FakeHub, SHA


def env(stage='binary'):
    return ENV | dict(GITHUB_WORKFLOW_REF=f'{r.gate.REPO}/{r.WORKFLOW}@refs/heads/main',
                      REQUESTED_DIGEST=c.PIN, RC3_STAGE=stage)


def pin(text):
    return hashlib.sha256(text.encode()).hexdigest()


def approved():
    doc = json.loads((c.HERE/'decision.json').read_bytes())
    doc.update(maintainer='fixture', reviewed_controls_sha256='reviewed')
    doc['resolutions'] = dict.fromkeys(doc['resolutions'], 'resolved')
    for name in doc['evidence_sha256']:
        doc['evidence_sha256'][name] = pin(name)
    for stage in r.TAGS:
        doc[stage].update(status='approved', owner_authorisation_sha256=pin(stage))
    doc['binary'].update(source_release_commit=SHA, anonymous_source_access_review_sha256=pin('read'))
    return doc


def asset(stage, name):
    size, digest = r.ASSETS[stage][name]
    return dict(name=name, size=size, digest='sha256:'+digest, state='uploaded',
                browser_download_url=r.url(stage, name))


class Hub(FakeHub):
    def __init__(self, stage):
        super().__init__()
        self.stage = stage
        self.sources = None
        if stage == 'binary':
            self.sources = r.metadata('sources', SHA) | dict(
                id=2, draft=False, assets=[asset('sources', n) for n in c.SOURCES])

    def read(self, path):
        if path == 'releases?per_page=100&page=1':
            return [row for row in (self.sources, self.release) if row]
        if path.startswith('git/matching-refs/'):
            return self.ref + ([{'ref':'refs/tags/'+r.TAGS['sources']}] if self.sources else [])
        if path.startswith('git/ref/tags/'):
            return {'object':dict(type='commit', sha=SHA)}
        if path.startswith('releases/tags/'):
            return self.sources if path.endswith('-sources') and self.sources else self.release
        return super().read(path)

    def upload(self, rid, path, size):
        self.calls.append(('upload', path.name))
        self.release['assets'].append(asset(self.stage, path.name))

    def download(self, stage):
        self.calls.append(('download', stage))


class Review(unittest.TestCase):
    def test_both_held(self):
        record = r.load_decision()
        for stage in r.TAGS:
            if record[stage]['status'] == 'hold':
                with self.assertRaisesRegex(ValueError, 'on hold'):
                    r.decision(stage)
            else:
                r.decision(stage)
            with patch.object(r,'load_decision',return_value=approved() | {stage:{'status':'hold'}}):
                with self.assertRaisesRegex(ValueError,'on hold'):
                    r.decision(stage)
        self.assertRegex(r.fingerprint(), '^[0-9a-f]{64}$')

    def test_private_recipe_is_independently_held(self):
        record = json.loads((c.RC3/'obligations.json').read_bytes())
        self.assertIs(record['approved'], False)
        self.assertTrue(record['open'])
        for key in record['open']:
            doc = approved()
            doc['resolutions'][key] = 'pending'
            with self.assertRaisesRegex(ValueError, 'licence hold'):
                r.clearance(doc)
        with self.assertRaisesRegex(ValueError, 'assembly obligations'):
            r.clearance(approved() | {'assembly_obligations_sha256':pin('different')})
        r.clearance(approved())

    def test_dispatch(self):
        for key in env().keys() - {'GITHUB_RUN_ID'}:
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.dispatch(env() | {key:'wrong'})
        with self.assertRaises((KeyError, ValueError)):
            r.dispatch(ENV)

    def test_decision_evidence_and_separate_approvals(self):
        def check(doc, stage='binary'):
            with patch.object(r, 'load_decision', return_value=doc), \
                 patch.object(r, 'fingerprint', return_value='reviewed'):
                return r.decision(stage)
        doc = approved()
        self.assertEqual(check(doc), SHA)
        for section in ('evidence_sha256','sources','binary'):
            for key in doc[section]:
                damaged = deepcopy(doc)
                damaged[section][key] = None
                with self.subTest(key=key), self.assertRaises(ValueError):
                    check(damaged)
        for field in ('version','profiles','inventory_sha256','input_sha256','reviewed_controls_sha256','maintainer'):
            with self.assertRaises(ValueError):
                check(doc | {field:None})
        doc['binary']['owner_authorisation_sha256'] = pin('sources')
        with self.assertRaises(ValueError):
            check(doc)
        doc['binary']['status'] = 'hold'
        self.assertEqual(check(doc, 'sources'), SHA)
        with self.assertRaises(ValueError):
            check(doc)

    def test_manual_protection(self):
        wf = (r.ROOT/r.WORKFLOW).read_text()
        self.assertEqual(wf.split('on:\n',1)[1].split('permissions:',1)[0].splitlines()[0],
                         '  workflow_dispatch:')
        self.assertEqual(wf.count('contents: write'), 1)
        self.assertEqual(wf.count('GH_TOKEN:'), 1)
        self.assertLess(wf.index('build.sh --stage-rc3'), wf.index('GH_TOKEN:'))
        for expected in ('default: false','environment: release','needs: [request, verify]',
                         'uses: ./.github/workflows/v64-release.yml','persist-credentials: false'):
            self.assertIn(expected, wf)
        self.assertNotIn('upload-artifact', wf)
        self.assertNotIn('deploy-pages', wf)

    def test_public_body(self):
        for stage in r.TAGS:
            text = r.metadata(stage, SHA)['body']
            for name, (_, digest) in c.SOURCES.items():
                self.assertIn(r.url('sources', name), text)
                self.assertIn(digest, text)
            self.assertEqual(c.OFFLINE in text, stage == 'binary')
            for line in (c.RC3/'NOTICE.txt').read_text().splitlines():
                if line.startswith(('This product includes', 'The library contains')):
                    self.assertIn(line, text)


class Lifecycle(unittest.TestCase):
    def run_fake(self, hub):
        with patch.object(r,'verify'), patch.object(r,'load_decision',return_value=approved()), \
             patch.object(r,'fingerprint',return_value='reviewed'):
            r.publish(env(hub.stage), Path('/fixture'), hub.read, hub.write, hub.upload, hub.download)

    def test_two_separately_approved_releases(self):
        for stage in r.TAGS:
            h = Hub(stage)
            self.run_fake(h)
            self.assertEqual([v for k,v in h.calls if k == 'upload'], list(r.ASSETS[stage]))
            self.assertEqual([v for k,v in h.calls if k == 'download'],
                             ['sources','sources','binary'] if stage=='binary' else ['sources'])
            self.assertEqual(h.calls[-2:], [('PATCH','releases/3'), ('download',stage)])
            self.assertEqual(h.release['make_latest'],'false')

    def test_blocked_before_draft(self):
        for key, val in [('ref',[dict(ref='refs/tags/'+r.TAGS['binary'])]), ('approvals',[]),
                         ('main','moved'), ('env',FakeHub().env | dict(can_admins_bypass=True)),
                         ('ci',FakeHub().ci | dict(conclusion='failed')),
                         ('release',dict(id=37,tag_name=r.TAGS['binary']))]:
            h = Hub('binary')
            setattr(h,key,val)
            with self.subTest(key=key), self.assertRaises((ValueError,SystemExit)):
                self.run_fake(h)
            self.assertFalse(h.calls)

    def test_bad_existing_sources(self):
        for key, value in [('tag_name','v0.1.0-rc.2'), ('draft',True), ('body','modified'),
                           ('assets',[]), ('target_commitish','other')]:
            h = Hub('binary')
            h.sources[key] = value
            with self.assertRaises(ValueError):
                self.run_fake(h)
            self.assertFalse(h.calls)
        h = Hub('binary')
        h.sources['assets'][0]['browser_download_url'] = 'https://example.org/wrong'
        with self.assertRaises(ValueError):
            self.run_fake(h)
        self.assertFalse(h.calls)

    def test_source_outage(self):
        for failure in (1,2):
            h = Hub('binary')
            with patch.object(h, 'download', side_effect=[None]*(failure-1)+[ValueError('outage')]):
                with self.assertRaisesRegex(ValueError,'outage'):
                    self.run_fake(h)
            self.assertTrue(h.release is None if failure == 1 else h.release['draft'])

    def test_drift_before_patch(self):
        for case in ['main','approval','digest','size','extra','state','source']:
            h = Hub('binary')
            def send(rid, path, size):
                Hub.upload(h,rid,path,size)
                if path.name == c.OFFLINE:
                    if case == 'main':
                        h.main = 'moved'
                    elif case == 'approval':
                        h.approvals.clear()
                    elif case == 'extra':
                        h.release['assets'].append(dict(name='rc2.tar'))
                    elif case == 'source':
                        h.sources['assets'].pop()
                    else:
                        h.release['assets'][0][case] = 'bad'
            h.upload = send
            with self.subTest(case=case), self.assertRaises((SystemExit,ValueError)):
                self.run_fake(h)
            self.assertTrue(h.release['draft'])

    def test_post_publication_failure_is_visible(self):
        h = Hub('sources')
        with patch.object(h, 'download', side_effect=ValueError('public check failed')):
            with self.assertRaisesRegex(ValueError, 'public check failed'):
                self.run_fake(h)
        self.assertFalse(h.release['draft'])
        self.assertEqual(h.calls[-1], ('PATCH','releases/3'))


class Access(unittest.TestCase):
    def test_private_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in c.FILES:
                (root/name).touch()
            bad = root/'rc2.tar'
            bad.touch()
            with self.assertRaisesRegex(ValueError,'missing'):
                c.verify(root)
            bad.unlink()
            with self.assertRaisesRegex(ValueError,'size'):
                c.verify(root)
            first = next(iter(c.SOURCES))
            (root/first).unlink()
            (root/first).symlink_to(root/'SHA256SUMS')
            with self.assertRaisesRegex(ValueError,'type'):
                c.verify(root)
            (root/first).unlink()
            (root/first).touch()
            with patch.dict(c.FILES,{first:(0,c.FILES[first][1])}):
                with self.assertRaisesRegex(ValueError,'digest'):
                    c.verify(root)

    def test_anonymous_monitor(self):
        with patch.dict(r.ASSETS, {'sources': {'example.tar': (3,pin('abc'))}}), \
             patch.object(r.urllib.request,'build_opener') as builder:
            client = builder.return_value
            for status, data in [(200,b'abc'), (200,b'xyz'), (200,b'ab'), (200,b'abcd'), (403,b'abc')]:
                response = io.BytesIO(data)
                response.status = status
                client.open.return_value = response
                if data == b'abc' and status == 200:
                    r.monitor('sources')
                    client.open.assert_called_with(r.url('sources','example.tar'), timeout=120)
                else:
                    with self.assertRaises(ValueError):
                        r.monitor('sources')
            for code in (401,403,404):
                client.open.side_effect = urllib.error.HTTPError('url',code,'missing',{},None)
                with patch.object(r.time,'sleep'), self.assertRaises(SystemExit):
                    r.monitor('sources')
