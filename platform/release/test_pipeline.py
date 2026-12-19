# SPDX-License-Identifier: MIT
"""Mock-only tests. Each check in pipeline.py has a test that fails without it."""
import base64
import copy
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

import pipeline as p

SHA = 'a'*40
COURSE = 'c'*40
TAG = 'v0.1.0-rc.7'
SOURCE = 'c-foundry-source.tar'
BUNDLE = 'c-foundry-offline.tar'
REPO = 'snowch-labs/course-and-lab-shared'
MANIFEST = dict(tag=TAG, title='Browser Linux v0.1.0-rc.7', notes='notes/next.md',
                course=dict(repository='snowch-labs/c-foundry', revision=COURSE),
                assets=dict(source=SOURCE, offline=BUNDLE))
NOTES = ('# {{title}}\n\n~~~text\n{{offline_sha256}}  {{offline_name}}\n{{source_sha256}}  {{source_name}}\n'
         '~~~\n\nInventory {{inventory_sha256}}. Sizes {{source_size}} and {{offline_size}}.\n\n'
         'Use trusted code only.\n\n[Shared]({{revision}}) [Course]({{course_repository}}/{{course}}) '
         '[Get]({{source_url}}) [Bundle]({{offline_url}}) {{tag}}\n')
ENV = dict(GITHUB_ACTIONS='true', GITHUB_REPOSITORY=REPO, GITHUB_REPOSITORY_ID='1497718558',
           GITHUB_REF='refs/heads/main', GITHUB_REF_PROTECTED='true',
           GITHUB_WORKFLOW_REF=REPO+'/.github/workflows/release.yml@refs/heads/main',
           GITHUB_EVENT_NAME='workflow_run', GITHUB_SHA=SHA, GITHUB_RUN_ID='77')
URL = f'https://github.com/{REPO}/releases/download/{TAG}/'
WORKFLOW = (Path(__file__).resolve().parents[2]/'.github/workflows/release.yml').read_text()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pair(root, source=b'source bytes', listing=b'0'*64+b'  c-foundry/index.html\n', home=True):
    """Write a small pair with the RC.6 layout: SHA256SUMS, source.tar and web/<course>/."""
    (root/'source.tar').write_bytes(source)
    (root/'SHA256SUMS').write_bytes(listing)
    members = [('source.tar', source), ('SHA256SUMS', listing)]
    if home:
        members.append(('web/c-foundry/index.html', b'<html>'))
    with tarfile.open(root/'offline.tar', 'w') as archive:
        for name, data in members:
            item = tarfile.TarInfo(name)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
    offline = (root/'offline.tar').read_bytes()
    return dict(inventory=sha(listing), files={SOURCE: [len(source), sha(source)],
                                               BUNDLE: [len(offline), sha(offline)]})


class Hub:
    """Just enough of the GitHub REST API, held in memory."""

    def __init__(self):
        self.main = SHA
        self.run = dict(head_sha=SHA, head_branch='main', event='push', path=p.CHECKS,
                        status='completed', conclusion='success', head_repository=dict(full_name=REPO))
        self.releases, self.tags, self.manifests, self.bytes = {}, {}, {SHA: MANIFEST}, {}
        self.next = 100
        self.lose_patch = False
        self.writes = []
        self.deleted = []

    def read(self, path):
        if path == 'commits/main':
            return dict(sha=self.main)
        if path == f'actions/workflows/release-checks.yml/runs?branch=main&event=push&head_sha={SHA}':
            return dict(workflow_runs=[self.run] if self.run else [])
        if path.startswith('releases?per_page=100&page='):
            page = int(path.rsplit('=', 1)[1])
            return copy.deepcopy(list(self.releases.values())[(page-1)*100:page*100])
        if path.startswith('releases/'):
            return copy.deepcopy(self.releases[int(path.split('/')[1])])
        if path.startswith('git/matching-refs/tags/'):
            prefix = path.split('/', 3)[3]
            return [dict(ref='refs/tags/'+t, object=dict(sha=s)) for t, s in self.tags.items()
                    if t.startswith(prefix)]
        if path.startswith('git/ref/tags/'):
            return dict(object=dict(type='commit', sha=self.tags[path.split('/', 3)[3]]))
        if path.startswith(f'contents/{p.MANIFEST}?ref='):
            data = json.dumps(self.manifests[path.rsplit('=', 1)[1]]).encode()
            return dict(content=base64.b64encode(data).decode())
        raise KeyError(path)

    def write(self, method, path, fields):
        self.writes.append((method, path, fields))
        if method == 'POST':
            rid, self.next = self.next, self.next+1
            self.releases[rid] = dict(id=rid, assets=[], **fields)
            return copy.deepcopy(self.releases[rid])
        row = self.releases[int(path.split('/')[1])]
        row.update(draft=fields['draft'], prerelease=fields['prerelease'], body=fields['body'])
        self.tags[row['tag_name']] = row['target_commitish']
        for a in row['assets']:
            a['browser_download_url'] = f"https://github.com/{REPO}/releases/download/{row['tag_name']}/{a['name']}"
        if self.lose_patch:
            raise OSError('connection reset')
        return copy.deepcopy(row)

    def upload(self, rid, path, size):
        data = path.read_bytes()
        assert len(data) == size
        self.releases[rid]['assets'].append(dict(
            id=self.next, name=path.name, size=size, state='uploaded', digest='sha256:'+sha(data),
            browser_download_url=f'https://github.com/{REPO}/releases/download/untagged-1/{path.name}'))
        self.next += 1
        self.bytes[path.name] = data

    def delete(self, command, check):
        assert command[:4] == ['gh', 'api', '-X', 'DELETE'] and check
        path = command[4].removeprefix(f'repos/{REPO}/')
        self.deleted.append(path)
        if path.startswith('releases/assets/'):
            ident = int(path.rsplit('/', 1)[1])
            for row in self.releases.values():
                row['assets'] = [a for a in row['assets'] if a['id'] != ident]
        else:
            del self.releases[int(path.rsplit('/', 1)[1])]

    def publish(self, c, assets=None, draft=False):
        """A complete earlier publication of the tag, or a leftover draft."""
        rid, self.next = self.next, self.next+1
        names = [SOURCE, BUNDLE] if assets is None else assets
        self.releases[rid] = dict(
            id=rid, tag_name=TAG, target_commitish=SHA, draft=draft, prerelease=True,
            name=MANIFEST['title'], body=f"{c['files'][SOURCE][1]} {c['files'][BUNDLE][1]}",
            assets=[dict(id=rid*10+i, name=n, size=c['files'][n][0], state='uploaded',
                         digest='sha256:'+c['files'][n][1], browser_download_url=URL+n)
                    for i, n in enumerate(names)])
        if not draft:
            self.tags[TAG] = SHA
        return rid


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.here = self.tmp/'release'
        (self.here/'notes').mkdir(parents=True)
        (self.here/'notes/next.md').write_text(NOTES)
        self.manifest(MANIFEST)
        self.root = self.tmp/'pair'
        self.root.mkdir()
        self.c = pair(self.root)
        self.env = dict(ENV, GITHUB_OUTPUT=str(self.tmp/'output'), GITHUB_STEP_SUMMARY=str(self.tmp/'summary'),
                        CANDIDATE=json.dumps(self.c))
        (self.tmp/'output').write_text('')
        (self.tmp/'summary').write_text('')
        self.hub = Hub()
        for target, value in [(p, dict(HERE=self.here, checkout=lambda: SHA, WAIT=0)),
                              (p.time, dict(sleep=lambda s: None))]:
            for name, new in value.items():
                patcher = patch.object(target, name, new)
                patcher.start()
                self.addCleanup(patcher.stop)

    def manifest(self, value):
        (self.here/'manifest.json').write_text(json.dumps(value))

    def outputs(self):
        return dict(row.split('=', 1) for row in (self.tmp/'output').read_text().splitlines())

    def run_publish(self, downloads=None):
        with patch.object(p.delivery, 'write', side_effect=self.hub.write), \
                patch.object(p.delivery, 'upload_asset', side_effect=self.hub.upload), \
                patch.object(p.subprocess, 'run', side_effect=self.hub.delete), \
                patch.object(p, 'anonymous', downloads or (lambda m, c: None)) as anonymous:
            p.publish(self.env, self.hub.read, self.root)
        return anonymous


class Manifest(Case):
    def test_null_and_valid(self):
        self.assertEqual(p.load(), MANIFEST)
        self.manifest(MANIFEST | dict(expect=dict(source_sha256='b'*64)))
        self.assertEqual(p.load()['expect'], dict(source_sha256='b'*64))
        self.manifest(None)
        self.assertIsNone(p.load())

    def test_rejects_each_bad_field(self):
        course, assets = MANIFEST['course'], MANIFEST['assets']
        bad = [dict(extra=1), dict(tag='v0.1.0'), dict(tag=7), dict(title=''), dict(title=' x'),
               dict(title='a\nb'), dict(title=None), dict(notes='next.md'), dict(notes='notes/missing.md'),
               dict(notes='notes/../manifest.json'), dict(notes=1),
               dict(course=course | dict(harness=SHA)), dict(course=course | dict(repository='other/c-foundry')),
               dict(course=course | dict(revision='c'*39)), dict(course=course | dict(revision=None)),
               dict(course=[]), dict(assets=dict(source=SOURCE, offline=SOURCE)),
               dict(assets=assets | dict(source='source.zip')), dict(assets=assets | dict(extra='x.tar')),
               dict(assets=[]), dict(expect=dict(other='b'*64)), dict(expect=dict(source_sha256='B'*64)),
               dict(expect=[])]
        for change in bad:
            with self.subTest(change=change):
                self.manifest(MANIFEST | change)
                with self.assertRaises(SystemExit):
                    p.load()
        for key in MANIFEST:
            with self.subTest(missing=key):
                self.manifest({k: v for k, v in MANIFEST.items() if k != key})
                with self.assertRaises(SystemExit):
                    p.load()
        for wrong in ([], list(MANIFEST), MANIFEST | dict(title=['x']),
                      MANIFEST | dict(course=['repository', 'revision']),
                      MANIFEST | dict(course=course | dict(repository=['snowch-labs/c-foundry'])),
                      MANIFEST | dict(assets=['source', 'offline'])):
            self.manifest(wrong)
            with self.subTest(wrong=wrong), self.assertRaises(SystemExit):
                p.load()

    def test_harness_revision(self):
        build = self.tmp/'build.py'
        build.write_text(f"SHARED = 1\nREV = '{SHA}'\nVERSION = 'x'\n")
        self.assertEqual(p.harness(build), SHA)
        for body in ("REV = 'abc'\n", f"REV = '{SHA}'\nREV = '{SHA}'\n", f"# REV = '{SHA}'\n", ''):
            build.write_text(body)
            with self.subTest(body=body), self.assertRaises(SystemExit):
                p.harness(build)


class Gates(Case):
    def test_identity(self):
        self.assertEqual(p.identity(ENV), SHA)
        self.assertEqual(p.identity(ENV | dict(GITHUB_EVENT_NAME='workflow_dispatch')), SHA)
        for key in ENV:
            if key == 'GITHUB_RUN_ID':
                continue
            for value in ('wrong', None):
                env = {k: v for k, v in ENV.items() if k != key} if value is None else ENV | {key: value}
                with self.subTest(key=key, value=value), self.assertRaises(SystemExit):
                    p.identity(env)
        for event in ('push', 'pull_request', 'pull_request_target', 'schedule'):
            with self.subTest(event=event), self.assertRaises(SystemExit):
                p.identity(ENV | dict(GITHUB_EVENT_NAME=event))
        with self.assertRaises(SystemExit):
            p.identity(ENV | dict(GITHUB_WORKFLOW_REF=REPO+'/.github/workflows/release.yml@refs/heads/dev'))

    def test_head_of_main_with_green_checks(self):
        self.assertEqual(p.checked(ENV, self.hub.read), SHA)
        with patch.object(p, 'checkout', lambda: 'b'*40), self.assertRaises(SystemExit):
            p.checked(ENV, self.hub.read)
        self.hub.main = 'b'*40
        with self.assertRaises(SystemExit):
            p.checked(ENV, self.hub.read)
        self.hub.main = SHA
        good = self.hub.run
        changes = [dict(head_sha='b'*40), dict(head_branch='dev'), dict(event='pull_request'),
                   dict(path='.github/workflows/other.yml'), dict(status='in_progress'),
                   dict(conclusion='failure'), dict(conclusion=None),
                   dict(head_repository=dict(full_name='someone/fork'))]
        for change in changes:
            self.hub.run = good | change
            with self.subTest(change=change), self.assertRaises(SystemExit):
                p.checked(ENV, self.hub.read)
        self.hub.run = None
        with self.assertRaises(SystemExit):
            p.checked(ENV, self.hub.read)
        with self.assertRaises(SystemExit):
            p.checked(ENV | dict(GITHUB_REF_PROTECTED='false'), self.hub.read)

    def test_output_rejects_newlines(self):
        p.emit(self.env, dict(a='1'))
        with self.assertRaises(SystemExit):
            p.emit(self.env, dict(a='1\nb=2'))
        self.assertEqual(self.outputs(), dict(a='1'))


class Pair(Case):
    def test_inspect(self):
        self.assertEqual(p.inspect(self.root, MANIFEST), self.c)
        pinned = MANIFEST | dict(expect=dict(source_sha256=self.c['files'][SOURCE][1]))
        self.assertEqual(p.inspect(self.root, pinned), self.c)
        with self.assertRaises(SystemExit):
            p.inspect(self.root, MANIFEST | dict(expect=dict(source_sha256='b'*64)))

    def test_inspect_rejects_changes(self):
        for name in ('source.tar', 'SHA256SUMS'):
            old = (self.root/name).read_bytes()
            (self.root/name).write_bytes(b'changed')
            with self.subTest(name=name), self.assertRaises(SystemExit):
                p.inspect(self.root, MANIFEST)
            (self.root/name).write_bytes(old)
        for name in ('source.tar', 'offline.tar', 'SHA256SUMS'):
            (self.root/name).rename(self.tmp/name)
            with self.subTest(missing=name), self.assertRaises(SystemExit):
                p.inspect(self.root, MANIFEST)
            (self.root/name).symlink_to(self.tmp/name)
            with self.subTest(symlink=name), self.assertRaises(SystemExit):
                p.inspect(self.root, MANIFEST)
            (self.root/name).unlink()
            (self.tmp/name).rename(self.root/name)
        self.assertEqual(p.inspect(self.root, MANIFEST), self.c)

    def test_bundle_layout(self):
        pair(self.root, home=False)
        with self.assertRaises(SystemExit):
            p.inspect(self.root, MANIFEST)
        pair(self.root)
        with tarfile.open(self.root/'offline.tar', 'w') as archive:
            for name in ('source.tar', 'web/c-foundry/index.html'):
                item = tarfile.TarInfo(name)
                item.size = 1
                archive.addfile(item, io.BytesIO(b'x'))
            link = tarfile.TarInfo('SHA256SUMS')
            link.type = tarfile.SYMTYPE
            link.linkname = 'source.tar'
            archive.addfile(link)
        with self.assertRaises(SystemExit):
            p.inspect(self.root, MANIFEST)

    def test_candidate(self):
        self.assertEqual(p.candidate(json.dumps(self.c), MANIFEST), self.c)
        bad = [None, '', 5, '[]', '["inventory", "files"]', json.dumps(self.c | dict(inventory=5)),
               json.dumps(self.c | dict(files=list(self.c['files']))),
               json.dumps(self.c | dict(extra=1)), json.dumps(self.c | dict(inventory='x')),
               json.dumps(self.c | dict(files={SOURCE: self.c['files'][SOURCE]})),
               json.dumps(self.c | dict(files=self.c['files'] | {SOURCE: [0, 'b'*64]})),
               json.dumps(self.c | dict(files=self.c['files'] | {SOURCE: ['1', 'b'*64]})),
               json.dumps(self.c | dict(files=self.c['files'] | {SOURCE: [1, 'B'*64]})),
               json.dumps(self.c | dict(files=self.c['files'] | {SOURCE: [1, 'b'*64, 2]}))]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(SystemExit):
                p.candidate(value, MANIFEST)

    def test_seal_records_the_pair(self):
        p.seal(self.env, self.root)
        self.assertEqual(json.loads(self.outputs()['candidate']), self.c)
        self.manifest(None)
        with self.assertRaises(SystemExit):
            p.seal(self.env, self.root)


class Notes(Case):
    def test_render(self):
        notes = p.render(MANIFEST, self.c, SHA)
        for value in (self.c['inventory'], *[pin for _, pin in self.c['files'].values()], SHA, COURSE,
                      URL+SOURCE, URL+BUNDLE, str(self.c['files'][BUNDLE][0]), TAG, MANIFEST['title']):
            self.assertIn(value, notes)
        self.assertNotIn('{{', notes)

    def test_rejects_unsafe_templates(self):
        for old, new in [('{{tag}}', '{{tga}}'), ('{{tag}}', 'x}}'), ('{{tag}}', 'x{{'), ('Use trusted code only.', ''),
                         ('{{offline_sha256}}', ''), ('{{source_sha256}}', ''),
                         ('Inventory {{inventory_sha256}}', '')]:
            (self.here/'notes/next.md').write_text(NOTES.replace(old, new))
            with self.subTest(old=old, new=new), self.assertRaises(SystemExit):
                p.render(MANIFEST, self.c, SHA)


class Validate(Case):
    def row(self, draft=True):
        rid = self.hub.publish(self.c)
        row = self.hub.releases[rid] | dict(draft=draft, body='body')
        return copy.deepcopy(row)

    def test_metadata(self):
        row = self.row()
        p.validate(row, MANIFEST, self.c, SHA, 'body', draft=True)
        p.validate(row | dict(body='other'), MANIFEST, self.c, SHA, None, draft=True)
        p.validate(row | dict(body='body\r\n'), MANIFEST, self.c, SHA, 'body', draft=True)
        for change in [dict(tag_name='v0.1.0-rc.4'), dict(target_commitish='b'*40), dict(draft=False),
                       dict(prerelease=False), dict(name='other'), dict(body='other')]:
            with self.subTest(change=change), self.assertRaises(SystemExit):
                p.validate(row | change, MANIFEST, self.c, SHA, 'body', draft=True)

    def test_assets(self):
        row = self.row(draft=False)
        p.validate(row, MANIFEST, self.c, SHA, 'body', draft=False)
        for change in [dict(name='other.tar'), dict(state='starter'), dict(size=1), dict(digest=None),
                       dict(digest='sha256:'+'b'*64), dict(browser_download_url=URL+'x')]:
            assets = [row['assets'][0], row['assets'][1] | change]
            with self.subTest(change=change), self.assertRaises(SystemExit):
                p.validate(row | dict(assets=assets), MANIFEST, self.c, SHA, 'body', draft=False)
        draft = self.row()
        draft['assets'][1]['browser_download_url'] = 'https://github.com/untagged/x'
        p.validate(draft, MANIFEST, self.c, SHA, 'body', draft=True)
        with self.assertRaises(SystemExit):
            p.validate(row | dict(assets=row['assets'][:1]), MANIFEST, self.c, SHA, 'body', draft=False)
        with self.assertRaises(SystemExit):
            p.validate(row | dict(assets=row['assets']+row['assets'][:1]), MANIFEST, self.c, SHA, 'body',
                       draft=False)
        source_only = row | dict(assets=row['assets'][:1])
        p.validate(source_only, MANIFEST, self.c, SHA, 'body', draft=False, suspended=True)
        with self.assertRaises(SystemExit):
            p.validate(row, MANIFEST, self.c, SHA, 'body', draft=False, suspended=True)


class Response:
    def __init__(self, data, status=200, cut=None):
        self.stream, self.status, self.reads = io.BytesIO(data[:cut]), status, 0

    def read(self, n):
        self.reads += 1
        return self.stream.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Downloads(Case):
    def opener(self, *responses):
        calls = []

        class Opener:
            def open(self, url, timeout):
                calls.append(url)
                item = responses[min(len(calls), len(responses))-1]
                if isinstance(item, Exception):
                    raise item
                return item
        return Opener(), calls

    def check(self, *responses):
        data = b'x'*10
        c = dict(files={SOURCE: [10, sha(data)]})
        opener, calls = self.opener(*responses)
        with patch.object(p.urllib.request, 'build_opener', return_value=opener):
            p.anonymous(MANIFEST, c)
        return calls

    def test_retries_missing_slow_and_cut_off(self):
        data = b'x'*10
        missing = urllib.error.HTTPError(URL+SOURCE, 404, 'Not Found', {}, None)
        calls = self.check(missing, TimeoutError(), p.http.client.IncompleteRead(b''),
                           Response(data, cut=4), Response(data))
        self.assertEqual(calls, [URL+SOURCE]*5)

    def test_gives_up_after_several_minutes(self):
        waits = []
        with patch.object(p, 'WAIT', 15), patch.object(p.time, 'sleep', waits.append), \
                self.assertRaises(SystemExit):
            self.check(TimeoutError())
        self.assertEqual(len(waits), p.ATTEMPTS-1)
        self.assertGreaterEqual(sum(waits), 300)

    def test_wrong_bytes_fail_at_once(self):
        c = dict(files={SOURCE: [10, sha(b'x'*10)]})
        for response in (Response(b'y'*10), Response(b'x'*10, status=203)):
            opener, calls = self.opener(response, Response(b'x'*10))
            with self.subTest(status=response.status), self.assertRaises(SystemExit), \
                    patch.object(p.urllib.request, 'build_opener', return_value=opener):
                p.anonymous(MANIFEST, c)
            self.assertEqual(len(calls), 1)

    def test_oversized_download_stops_early(self):
        response = Response(b'x'*(3*1024*1024))
        opener, calls = self.opener(response)
        with patch.object(p.urllib.request, 'build_opener', return_value=opener), \
                self.assertRaises(SystemExit):
            p.anonymous(MANIFEST, dict(files={SOURCE: [10, sha(b'x'*10)]}))
        self.assertEqual((len(calls), response.reads), (1, 1))

    def test_real_download_uses_trusted_redirects(self):
        with patch.object(p.urllib.request, 'build_opener') as build:
            build.return_value.open.return_value = Response(b'x'*10)
            p.anonymous(MANIFEST, dict(files={SOURCE: [10, sha(b'x'*10)]}))
        build.assert_called_once_with(p.delivery.TrustedRedirect)


class Withdraw(Case):
    def test_keeps_source(self):
        rid = self.hub.publish(self.c)
        bundle = self.hub.releases[rid]['assets'][1]['id']
        with patch.object(p.subprocess, 'run', side_effect=self.hub.delete):
            p.withdraw(self.hub.read, MANIFEST, rid)
            p.withdraw(self.hub.read, MANIFEST, rid)
        self.assertEqual(self.hub.deleted, [f'releases/assets/{bundle}'])
        self.assertEqual([a['name'] for a in self.hub.releases[rid]['assets']], [SOURCE])

    def test_draft_is_left_alone(self):
        rid = self.hub.publish(self.c)
        self.hub.releases[rid]['draft'] = True
        with patch.object(p.subprocess, 'run') as run:
            p.withdraw(self.hub.read, MANIFEST, rid)
        run.assert_not_called()

    def test_unconfirmed_removal_or_lost_source_fails(self):
        rid = self.hub.publish(self.c)
        with patch.object(p.subprocess, 'run'), self.assertRaises(SystemExit):
            p.withdraw(self.hub.read, MANIFEST, rid)
        self.hub.releases[rid]['assets'] = []
        with patch.object(p.subprocess, 'run'), self.assertRaises(SystemExit):
            p.withdraw(self.hub.read, MANIFEST, rid)

    def test_release_turned_back_into_a_draft_fails(self):
        rid = self.hub.publish(self.c)
        rows = [self.hub.read(f'releases/{rid}'),
                self.hub.read(f'releases/{rid}') | dict(draft=True, assets=self.hub.releases[rid]['assets'][:1])]
        with patch.object(p.subprocess, 'run'), self.assertRaises(SystemExit):
            p.withdraw(lambda path: rows.pop(0), MANIFEST, rid)

    def test_state_retries_reads(self):
        reads = [subprocess.CalledProcessError(1, 'gh'), OSError(), dict(id=1)]

        def read(path):
            item = reads.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        self.assertEqual(p.state(read, 1), dict(id=1))


class Plan(Case):
    def test_null_manifest_does_nothing(self):
        self.manifest(None)
        p.plan(self.env, lambda path: self.fail('no API call expected'))
        self.assertEqual(self.outputs(), dict(action='none'))
        with self.assertRaises(SystemExit):
            p.plan(self.env | dict(GITHUB_REF='refs/heads/dev'), self.hub.read)

    def test_build(self):
        p.plan(self.env, self.hub.read)
        self.assertEqual(self.outputs(), dict(
            action='build', repository='snowch-labs/c-foundry', revision=COURSE,
            site='https://snowch-labs.github.io/c-foundry/linux/site/', fixed='', profile='', source=''))

    def test_pins_reach_the_build(self):
        self.manifest(MANIFEST | dict(expect=dict(fixed_inventory_sha256='1'*64, profile_sha256='2'*64,
                                                  source_sha256='3'*64)))
        p.plan(self.env, self.hub.read)
        self.assertEqual([self.outputs()[k] for k in ('fixed', 'profile', 'source')], ['1'*64, '2'*64, '3'*64])

    def test_published_tag_is_only_verified(self):
        self.hub.publish(self.c)
        p.plan(self.env, self.hub.read)
        self.assertEqual(self.outputs()['action'], 'verify')

    def test_stops_early(self):
        self.hub.tags[TAG] = 'b'*40
        with self.assertRaises(SystemExit):
            p.plan(self.env, self.hub.read)
        self.hub.tags = {TAG+'0': 'b'*40}
        p.plan(self.env, self.hub.read)
        (self.here/'notes/next.md').write_text(NOTES.replace('Use trusted code only.', ''))
        with self.assertRaises(SystemExit):
            p.plan(self.env, self.hub.read)
        (self.here/'notes/next.md').write_text(NOTES)
        self.hub.main = 'b'*40
        with self.assertRaises(SystemExit):
            p.plan(self.env, self.hub.read)


class Publish(Case):
    def test_publishes_both_files_together(self):
        files = {}
        self.run_publish(lambda m, c: files.update(c['files']))
        (rid, row), = self.hub.releases.items()
        self.assertEqual([w[0] for w in self.hub.writes], ['POST', 'PATCH'])
        self.assertEqual(self.hub.writes[0][2], dict(
            tag_name=TAG, target_commitish=SHA, draft=True, prerelease=True, name=MANIFEST['title'],
            body=f"{p.MARK}. Run 77. Inventory SHA-256 {self.c['inventory']}"))
        self.assertEqual(self.hub.writes[1][2], dict(draft=False, prerelease=True, make_latest='false',
                                                     body=p.render(MANIFEST, self.c, SHA)))
        self.assertEqual(self.hub.tags, {TAG: SHA})
        self.assertEqual(files, self.c['files'])
        self.assertEqual({n: sha(b) for n, b in self.hub.bytes.items()},
                         {n: v[1] for n, v in self.c['files'].items()})
        self.assertFalse(row['draft'])
        summary = (self.tmp/'summary').read_text()
        for value in (TAG, self.c['inventory'], SHA, COURSE, *[str(v) for f in self.c['files'].values() for v in f]):
            self.assertIn(value, summary)
        self.assertEqual(self.hub.deleted, [])

    def test_gates_run_before_any_change(self):
        cases = [(lambda: setattr(self.hub, 'main', 'b'*40)), (lambda: setattr(self.hub, 'run', None)),
                 (lambda: self.env.update(GITHUB_REF_PROTECTED='false')),
                 (lambda: self.manifest(None)), (lambda: self.hub.tags.update({TAG: 'b'*40})),
                 (lambda: self.env.update(CANDIDATE=json.dumps(self.c | dict(inventory='b'*64)))),
                 (lambda: self.env.pop('CANDIDATE')),
                 (lambda: (self.here/'notes/next.md').write_text('{{title}}'))]
        for change in cases:
            self.setUp()
            change()
            with self.subTest(case=cases.index(change)), self.assertRaises(SystemExit):
                self.run_publish()
            self.assertEqual(self.hub.writes, [])
            self.assertEqual(self.hub.deleted, [])

    def test_pipeline_draft_is_replaced(self):
        old = self.hub.publish(self.c, draft=True)
        self.hub.releases[old] |= dict(body=p.MARK+'. Run 1. Inventory SHA-256 x')
        self.run_publish()
        self.assertEqual(self.hub.deleted, [f'releases/{old}'])
        self.assertEqual(len(self.hub.releases), 1)
        self.assertFalse(next(iter(self.hub.releases.values()))['draft'])

    def test_other_drafts_are_never_touched(self):
        rc6 = self.hub.publish(self.c, draft=True)
        self.hub.releases[rc6] |= dict(body='Reviewed notes')
        with self.assertRaises(SystemExit):
            self.run_publish()
        self.assertEqual((self.hub.writes, self.hub.deleted), ([], []))
        other = dict(id=5, tag_name='v0.1.0-rc.4', draft=False, prerelease=True, assets=[], body='')
        self.hub.releases = {5: other}
        self.run_publish()
        self.assertEqual(self.hub.releases[5], other)

    def test_more_than_one_published_release_fails(self):
        self.hub.publish(self.c)
        self.hub.publish(self.c)
        with self.assertRaises(SystemExit):
            self.run_publish()

    def test_bad_draft_id_or_assets_stop_before_publication(self):
        def broken(rid, path, size):
            self.hub.upload(rid, path, size)
            self.hub.releases[rid]['assets'][-1]['digest'] = 'sha256:'+'b'*64
        with patch.object(p.delivery, 'write', side_effect=self.hub.write), \
                patch.object(p.delivery, 'upload_asset', side_effect=broken), self.assertRaises(SystemExit):
            p.publish(self.env, self.hub.read, self.root)
        self.assertEqual([w[0] for w in self.hub.writes], ['POST'])
        for ident in ('5', 0):
            self.setUp()
            with patch.object(p.delivery, 'write', return_value=dict(id=ident)), \
                    patch.object(p.delivery, 'upload_asset') as upload, self.assertRaises(SystemExit):
                p.publish(self.env, self.hub.read, self.root)
            upload.assert_not_called()

    def test_lost_response_is_not_repeated(self):
        self.hub.lose_patch = True
        self.run_publish()
        self.assertEqual([w[0] for w in self.hub.writes], ['POST', 'PATCH'])
        self.assertEqual(self.hub.tags, {TAG: SHA})
        self.assertEqual(self.hub.deleted, [])

    def test_failed_publication_keeps_the_draft(self):
        def refuse(method, path, fields):
            if method == 'PATCH':
                raise subprocess.CalledProcessError(1, 'gh')
            return self.hub.write(method, path, fields)
        with patch.object(p.delivery, 'write', side_effect=refuse), \
                patch.object(p.delivery, 'upload_asset', side_effect=self.hub.upload), \
                patch.object(p.subprocess, 'run', side_effect=self.hub.delete), \
                self.assertRaises(subprocess.CalledProcessError):
            p.publish(self.env, self.hub.read, self.root)
        self.assertEqual(self.hub.deleted, [])
        self.assertTrue(next(iter(self.hub.releases.values()))['draft'])

    def test_failure_after_publication_withdraws_only_the_bundle(self):
        def fail(m, c):
            raise SystemExit('Public bytes differ')
        tag_moved = lambda: self.hub.tags.update({TAG: 'b'*40})

        def corrupt():
            row = next(iter(self.hub.releases.values()))
            row['assets'][1]['digest'] = 'sha256:'+'b'*64

        for name, after in [('download', None), ('tag', tag_moved), ('digest', corrupt)]:
            self.setUp()

            def downloads(m, c):
                if after is None:
                    fail(m, c)
            write = self.hub.write

            def publish(method, path, fields):
                row = write(method, path, fields)
                if method == 'PATCH' and after:
                    after()
                return row
            self.hub.write = publish
            with self.subTest(name=name), self.assertRaises(SystemExit):
                self.run_publish(downloads)
            row, = self.hub.releases.values()
            self.assertFalse(row['draft'])
            self.assertEqual([a['name'] for a in row['assets']], [SOURCE], name)
            self.assertEqual(len(self.hub.deleted), 1)
            self.assertTrue(self.hub.deleted[0].startswith('releases/assets/'))


class Recheck(Case):
    def setUp(self):
        super().setUp()
        self.rid = self.hub.publish(self.c)
        self.env.pop('CANDIDATE')

    def test_only_downloads_again(self):
        seen = []
        self.run_publish(lambda m, c: seen.append(c['files']))
        self.assertEqual(seen, [self.c['files']])
        self.assertEqual((self.hub.writes, self.hub.deleted), ([], []))
        self.assertIn('Verified '+TAG, (self.tmp/'summary').read_text())

    def test_failed_download_fails_without_changing_the_release(self):
        def fail(m, c):
            raise SystemExit('Public bytes differ')
        before = [a['name'] for a in self.hub.releases[self.rid]['assets']]
        with self.assertRaises(SystemExit):
            self.run_publish(fail)
        self.assertEqual([a['name'] for a in self.hub.releases[self.rid]['assets']], before)
        self.assertEqual(len(before), 2)
        self.assertEqual((self.hub.writes, self.hub.deleted), ([], []))

    def test_broken_contract_fails_without_changes(self):
        row = self.hub.releases[self.rid]
        changes = [lambda: row.update(assets=row['assets'][:1]),
                   lambda: row.update(assets=row['assets']+[row['assets'][0] | dict(name='x.tar')]),
                   lambda: row['assets'][0].update(digest=None),
                   lambda: (row['assets'][0].update(digest='sha256:'+'Z'*64), row.update(body=row['body']+'Z'*64)),
                   lambda: row['assets'][0].update(state='starter'),
                   lambda: row.update(body='no digests here'),
                   lambda: row.update(name='Other'),
                   lambda: self.hub.manifests.update({SHA: MANIFEST | dict(tag='v0.1.0-rc.8')}),
                   lambda: (self.manifest(MANIFEST | dict(expect=dict(source_sha256='b'*64))),
                            self.hub.manifests.update({SHA: MANIFEST | dict(expect=dict(source_sha256='b'*64))})),
                   lambda: self.hub.tags.update({TAG: 'short'})]
        original = copy.deepcopy(row)
        for change in changes:
            self.hub.releases[self.rid] = row = copy.deepcopy(original)
            self.hub.manifests = {SHA: MANIFEST}
            self.hub.tags = {TAG: SHA}
            self.manifest(MANIFEST)
            change()
            with self.subTest(case=changes.index(change)), self.assertRaises(SystemExit):
                self.run_publish()
            self.assertEqual((self.hub.writes, self.hub.deleted), ([], []))

    def test_tag_must_be_a_commit(self):
        read = self.hub.read

        def annotated(path):
            row = read(path)
            if path.startswith('git/ref/tags/'):
                row['object']['type'] = 'tag'
            return row
        self.hub.read = annotated
        with self.assertRaises(SystemExit):
            self.run_publish()


class Workflow(unittest.TestCase):
    def jobs(self):
        body = WORKFLOW.split('\njobs:\n', 1)[1]
        parts = re.split(r'^  ([a-z-]+):\n', body, flags=re.M)[1:]
        return dict(zip(parts[::2], parts[1::2]))

    def test_trigger(self):
        head = WORKFLOW.split('\njobs:\n', 1)[0]
        self.assertIn('on:\n  workflow_run:\n    workflows: [Verify v64 release inputs]\n'
                      '    types: [completed]\n    branches: [main]\n  workflow_dispatch:\n\npermissions: {}\n', head)
        self.assertNotIn('inputs:', head)
        checks = (Path(__file__).resolve().parents[2]/p.CHECKS).read_text()
        self.assertTrue(checks.startswith('name: Verify v64 release inputs\n'))
        self.assertIn('cancel-in-progress: false', head)
        plan = self.jobs()['plan']
        for condition in ("github.repository_id == '1497718558'", "github.ref == 'refs/heads/main'",
                          "github.event.workflow_run.event == 'push'",
                          "github.event.workflow_run.conclusion == 'success'",
                          'github.event.workflow_run.head_sha == github.sha'):
            self.assertIn(condition, plan)

    def test_least_privilege(self):
        jobs = self.jobs()
        self.assertEqual(list(jobs), ['plan', 'build', 'publish'])
        self.assertNotIn('environment:', WORKFLOW)
        self.assertIn('    permissions:\n      contents: read\n      actions: read\n', jobs['plan'])
        self.assertIn('    permissions:\n      contents: read\n    outputs:', jobs['build'])
        self.assertNotIn('token', jobs['build'])
        self.assertNotIn('write', jobs['build'])
        self.assertIn('    permissions:\n      contents: write\n      actions: read\n', jobs['publish'])
        self.assertEqual(WORKFLOW.count('write'), 1)
        self.assertIn('retention-days: 1', jobs['build'])
        runs = re.findall(r'^\s+(?:- )?run: (.*)$', jobs['publish'], re.M)
        self.assertEqual(runs, ['python3 -B platform/release/pipeline.py publish'])
        self.assertNotIn('needs.build.outputs.candidate', jobs['publish'].split('env:')[0])

    def test_actions_pinned_and_no_interpolation_in_scripts(self):
        uses = re.findall(r'uses: (\S+)', WORKFLOW)
        self.assertTrue(uses)
        for action in uses:
            self.assertRegex(action, r'^actions/[a-z-]+@[0-9a-f]{40}$')
        for line in re.findall(r'^\s+(?:- )?run: .*$', WORKFLOW, re.M):
            self.assertNotIn('${{', line)
        self.assertEqual(WORKFLOW.count('persist-credentials: false'), WORKFLOW.count('actions/checkout@'))


if __name__ == '__main__':
    unittest.main()
