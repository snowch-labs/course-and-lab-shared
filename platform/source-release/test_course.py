"""The course source publisher against a fake GitHub: no token, no network, no release writes."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import course as c

REPO = 'snowch-labs/example-course'
SHA = 'a' * 40
TARGET = 'b' * 40
TAG = 'source-2026-12-30'
FILES = {'one.tar': b'first source file\n', 'two.tar': b'second source file, a little longer\n'}


def pins(files):
    return {name: dict(size=len(data), sha256=hashlib.sha256(data).hexdigest()) for name, data in files.items()}


class FakeHub:
    """Releases, tags and the asset listing, as GitHub's REST API gives them, in memory."""

    def __init__(self):
        self.releases = {}      # id: row
        self.assets = {}        # id: [asset rows]
        self.tags = {}          # tag: commit
        self.calls = []
        self.next = 10
        self.public = {}        # name: bytes served without signing in; default the uploaded bytes
        self.statuses = []      # on TARGET, newest first
        self.skip_upload = set()

    def add(self, draft, files, tag=TAG, digest=None):
        rid = self.next
        self.next += 1
        self.releases[rid] = dict(id=rid, tag_name=tag, name='Source', body='The source.\n', draft=draft)
        self.assets[rid] = [dict(name=n, size=len(d), state='uploaded',
                                 digest=digest or 'sha256:' + hashlib.sha256(d).hexdigest()) for n, d in files.items()]
        if not draft:
            self.tags[tag] = TARGET
            self.public.update(files)
        return rid

    def mark(self, state='success', login='github-actions[bot]', tag=TAG):
        self.statuses.insert(0, dict(context=c.CONTEXT + tag, state=state, creator=dict(login=login)))

    def get(self, path):
        base, _, query = path.partition('?')
        page = int(dict(p.split('=') for p in query.split('&')).get('page', 1)) if query else 1
        if base == f'commits/{TARGET}/statuses':
            return self.statuses[(page - 1) * 100:page * 100]
        if base == f'compare/{TARGET}...{SHA}':
            return dict(status='ahead')
        if base.startswith('releases/tags/'):
            tag = base.split('/', 2)[2]
            return next((r for r in self.releases.values() if r['tag_name'] == tag and not r['draft']), None)
        if base == 'releases':
            rows = list(self.releases.values())
            return rows[(page - 1) * 100:page * 100]
        if base.startswith('releases/') and base.endswith('/assets'):
            rows = self.assets[int(base.split('/')[1])]
            return rows[(page - 1) * 100:page * 100]
        if base.startswith('releases/'):
            return self.releases.get(int(base.split('/')[1]))
        if base.startswith('git/matching-refs/tags/'):
            tag = base.split('/', 3)[3]
            return [dict(ref=f'refs/tags/{t}', object=dict(type='commit', sha=s))
                    for t, s in self.tags.items() if t.startswith(tag)]
        raise AssertionError(path)

    def write(self, method, path, fields):
        self.calls.append((method, path))
        if method == 'POST' and path == f'statuses/{TARGET}':
            self.statuses.insert(0, dict(fields, creator=dict(login='github-actions[bot]')))
            return fields
        if method == 'POST':
            rid = self.next
            self.next += 1
            self.releases[rid] = dict(id=rid, tag_name=fields['tag_name'], name=fields['name'], draft=fields['draft'],
                                      body=fields['body'], target=fields['target_commitish'])
            self.assets[rid] = []
            return self.releases[rid]
        rid = int(path.split('/')[1])
        self.releases[rid].update(draft=fields['draft'])
        if not fields['draft']:
            self.tags[self.releases[rid]['tag_name']] = self.releases[rid]['target']
        return self.releases[rid]

    def delete(self, path):
        self.calls.append(('DELETE', path))
        rid = int(path.split('/')[1])
        del self.releases[rid], self.assets[rid]

    def upload(self, rid, path, size):
        self.calls.append(('UPLOAD', path.name))
        if path.name in self.skip_upload:
            return
        data = path.read_bytes()
        assert len(data) == size
        self.assets[rid].append(dict(name=path.name, size=size, state='uploaded',
                                     digest='sha256:' + hashlib.sha256(data).hexdigest()))
        self.public.setdefault(path.name, data)

    def download(self, url, size, pin):
        self.calls.append(('DOWNLOAD', url.rsplit('/', 1)[1]))
        data = self.public[url.rsplit('/', 1)[1]]
        c.require(len(data) == size and hashlib.sha256(data).hexdigest() == pin, 'Public bytes differ: ' + url)

    def wait(self, seconds):
        pass

    def writes(self):
        return [call for call in self.calls if call[0] not in ('DOWNLOAD',)]


class Course(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.course = root / 'course'
        self.course.mkdir()
        inventory = dict(release=dict(repository=REPO, tag=TAG, title='Source', target=TARGET),
                         assets=pins(FILES), other='ignored')
        (self.course / 'sources.json').write_text(json.dumps(inventory))
        (self.course / 'notes.md').write_text('The source.\n')
        self.fetched = root / 'fetched'
        self.fetched.mkdir()
        for name, data in FILES.items():
            (self.fetched / name).write_bytes(data)
        (self.fetched / 'extra.dsc').write_bytes(b'left by the fetch')
        self.staged = root / 'staged'
        self.env = dict(GITHUB_REPOSITORY=REPO, GITHUB_SHA=SHA, GITHUB_REF='refs/heads/main', GITHUB_EVENT_NAME='push',
                        COURSE=str(self.course), INVENTORY='sources.json', NOTES='notes.md',
                        GITHUB_OUTPUT=str(root / 'output'))
        self.hub = FakeHub()

    def tearDown(self):
        self.tmp.cleanup()

    def staged_ok(self):
        c.stage(self.env, self.fetched, self.staged)
        return self.staged

    def test_not_published_publishes_and_checks_downloads(self):
        self.assertEqual(c.plan(self.env, self.hub), 'publish')
        self.assertIn('action=publish', Path(self.env['GITHUB_OUTPUT']).read_text())
        self.assertEqual(sorted(p.name for p in self.staged_ok().iterdir()), sorted(FILES))
        self.assertEqual(c.publish(self.env, self.staged, self.hub), 'published')
        row = next(iter(self.hub.releases.values()))
        self.assertFalse(row['draft'])
        self.assertEqual(self.hub.tags[TAG], TARGET)
        self.assertEqual([x for x in self.hub.calls if x[0] == 'DOWNLOAD'], [('DOWNLOAD', n) for n in sorted(FILES)])
        # A draft first, every upload, one change to publish, then the download status.
        self.assertEqual(self.hub.writes(), [('POST', 'releases'), ('UPLOAD', 'one.tar'), ('UPLOAD', 'two.tar'),
                                             ('PATCH', 'releases/10'), ('POST', f'statuses/{TARGET}')])
        self.assertEqual(self.hub.statuses[0]['context'], c.CONTEXT + TAG)
        self.assertEqual(c.plan(self.env, self.hub), 'none')

    def test_published_and_matching_changes_nothing(self):
        self.hub.add(False, FILES)
        self.hub.mark()
        self.assertEqual(c.plan(self.env, self.hub), 'none')
        self.assertIn('action=none', Path(self.env['GITHUB_OUTPUT']).read_text())
        self.assertEqual(c.publish(self.env, self.fetched, self.hub), 'none')
        self.assertEqual(self.hub.calls, [])

    def test_published_with_other_files_is_refused(self):
        for files in ({'one.tar': FILES['one.tar']},                          # one missing
                      {**FILES, 'three.tar': b'more'},                        # one more
                      {'one.tar': FILES['one.tar'], 'two.tar': b'changed'}):  # other bytes
            self.hub = FakeHub()
            self.hub.add(False, files)
            with self.assertRaisesRegex(SystemExit, 'does not match the inventory'):
                c.plan(self.env, self.hub)
            with self.assertRaisesRegex(SystemExit, 'does not match the inventory'):
                c.publish(self.env, self.fetched, self.hub)
            self.assertEqual(self.hub.calls, [])

    def test_published_from_another_commit_is_refused(self):
        self.hub.add(False, FILES)
        self.hub.tags[TAG] = 'c' * 40
        with self.assertRaisesRegex(SystemExit, 'the tag names c'):
            c.plan(self.env, self.hub)

    def test_tag_without_release_is_refused(self):
        self.hub.tags[TAG] = TARGET
        with self.assertRaisesRegex(SystemExit, 'exists without a published release'):
            c.plan(self.env, self.hub)
        self.assertEqual(self.hub.calls, [])

    def test_leftover_draft_is_deleted_and_a_published_release_is_never_touched(self):
        old = self.hub.add(True, {'one.tar': b'half'})
        other = self.hub.add(False, {'x.tar': b'x'}, tag='source-older')
        c.publish(self.env, self.staged_ok(), self.hub)
        self.assertIn(('DELETE', f'releases/{old}'), self.hub.calls)
        self.assertNotIn(old, self.hub.releases)
        self.assertIn(other, self.hub.releases)
        self.assertEqual([x for x in self.hub.calls if x[0] == 'DELETE'], [('DELETE', f'releases/{old}')])

    def test_changed_file_after_fetch_publishes_nothing(self):
        (self.fetched / 'two.tar').write_bytes(b'second source file, a little longex\n')   # same size
        with self.assertRaisesRegex(SystemExit, 'two.tar: fetched with another SHA-256'):
            c.stage(self.env, self.fetched, self.staged)
        (self.fetched / 'two.tar').write_bytes(b'short')
        with self.assertRaisesRegex(SystemExit, 'two.tar: fetched with size 5'):
            c.stage(self.env, self.fetched, self.staged)
        (self.fetched / 'two.tar').unlink()
        with self.assertRaisesRegex(SystemExit, 'two.tar: not fetched'):
            c.stage(self.env, self.fetched, self.staged)
        # publish checks the staged files again before it writes anything.
        with self.assertRaisesRegex(SystemExit, 'not the pinned ones'):
            c.publish(self.env, self.fetched, self.hub)
        self.assertEqual(self.hub.calls, [])

    def test_incomplete_draft_is_not_published(self):
        self.hub.skip_upload = {'two.tar'}
        with self.assertRaisesRegex(SystemExit, 'two.tar: not on the release'):
            c.publish(self.env, self.staged_ok(), self.hub)
        self.assertNotIn('PATCH', [x[0] for x in self.hub.calls])
        self.assertTrue(all(r['draft'] for r in self.hub.releases.values()))
        # The next run deletes that draft and publishes.
        self.hub.skip_upload = set()
        self.assertEqual(c.publish(self.env, self.staged, self.hub), 'published')
        self.assertEqual(len(self.hub.releases), 1)

    def test_wrong_digest_on_the_draft_is_not_published(self):
        hub = self.hub
        upload = hub.upload

        def corrupt(rid, path, size):
            upload(rid, path, size)
            hub.assets[rid][-1]['digest'] = 'sha256:' + 'f' * 64
        hub.upload = corrupt
        with self.assertRaisesRegex(SystemExit, 'does not hold the inventory'):
            c.publish(self.env, self.staged_ok(), hub)
        self.assertNotIn('PATCH', [x[0] for x in hub.calls])

    def test_anonymous_download_mismatch_fails_loudly_and_deletes_nothing(self):
        self.hub.public['two.tar'] = b'something else served'
        with self.assertRaises(c.Public) as caught:
            c.publish(self.env, self.staged_ok(), self.hub)
        self.assertIn('two.tar downloads without signing in with other bytes', str(caught.exception.code))
        self.assertIn('Nothing was deleted', str(caught.exception.code))
        self.assertNotIn('DELETE', [x[0] for x in self.hub.calls])
        self.assertFalse(next(iter(self.hub.releases.values()))['draft'])

    def test_download_outage_after_publishing_asks_for_a_rerun(self):
        def outage(url, size, pin):
            raise c.pipeline.Unsure('no answer')
        download = self.hub.download
        self.hub.download = outage
        with self.assertRaisesRegex(SystemExit, 'Re-run the job'):
            c.publish(self.env, self.staged_ok(), self.hub)
        self.assertNotIn('DELETE', [x[0] for x in self.hub.calls])
        self.assertEqual(self.hub.statuses, [])
        # The re-run, of all jobs or of publish only, cannot pass without downloading every file.
        self.assertEqual(c.plan(self.env, self.hub), 'verify')
        self.assertIn('action=verify', Path(self.env['GITHUB_OUTPUT']).read_text())
        with self.assertRaisesRegex(SystemExit, 'did not finish'):
            c.publish(self.env, self.staged, self.hub)
        self.hub.download = download
        self.hub.calls.clear()
        self.assertEqual(c.publish(self.env, self.staged, self.hub), 'verified')
        self.assertEqual(self.hub.writes(), [('POST', f'statuses/{TARGET}')])
        self.assertEqual([x for x in self.hub.calls if x[0] == 'DOWNLOAD'], [('DOWNLOAD', n) for n in sorted(FILES)])
        self.assertEqual(c.plan(self.env, self.hub), 'none')

    def test_published_without_a_download_status_is_downloaded_once(self):
        for state, login in ((None, None), ('failure', 'github-actions[bot]'), ('success', 'someone')):
            self.hub = FakeHub()
            self.hub.add(False, FILES)
            if state:
                self.hub.mark()                  # an older success does not count once a newer status says otherwise
                self.hub.mark(state, login)
            self.assertEqual(c.plan(self.env, self.hub), 'verify', (state, login))
            self.assertEqual(c.publish(self.env, self.fetched, self.hub), 'verified')
            self.assertEqual(self.hub.writes(), [('POST', f'statuses/{TARGET}')])
            self.assertEqual(c.plan(self.env, self.hub), 'none')
        # A status for another tag does not count.
        self.hub = FakeHub()
        self.hub.add(False, FILES)
        self.hub.mark(tag='source-older')
        self.assertEqual(c.plan(self.env, self.hub), 'verify')

    def test_published_with_wrong_public_bytes_fails_and_sets_no_status(self):
        self.hub.add(False, FILES)
        self.hub.public['one.tar'] = b'other'
        with self.assertRaises(c.Public):
            c.publish(self.env, self.fetched, self.hub)
        self.assertEqual(self.hub.statuses, [])
        self.assertEqual(self.hub.writes(), [])

    def test_many_assets_are_read_page_by_page(self):
        many = {f'f{i:03}.tar': f'{i}'.encode() for i in range(205)}
        inventory = json.loads((self.course / 'sources.json').read_text())
        inventory['assets'] = pins(many)
        (self.course / 'sources.json').write_text(json.dumps(inventory))
        self.hub.add(False, many)
        self.hub.mark()
        self.assertEqual(c.plan(self.env, self.hub), 'none')
        self.hub.assets[min(self.hub.assets)].pop()
        with self.assertRaisesRegex(SystemExit, 'f204.tar: not on the release'):
            c.plan(self.env, self.hub)

    def test_inventory_and_event_gates(self):
        for key, value in (('GITHUB_REF', 'refs/pull/1/merge'), ('GITHUB_EVENT_NAME', 'pull_request')):
            with self.assertRaisesRegex(SystemExit, 'only from main'):
                c.publish({**self.env, key: value}, self.fetched, self.hub)
        with self.assertRaisesRegex(SystemExit, 'The inventory is for'):
            c.plan({**self.env, 'GITHUB_REPOSITORY': 'snowch-labs/other'}, self.hub)
        inventory = json.loads((self.course / 'sources.json').read_text())
        for change, words in ((dict(target='main'), 'release.target'), (dict(tag='a b'), 'Bad tag')):
            bad = json.loads(json.dumps(inventory))
            bad['release'].update(change)
            (self.course / 'sources.json').write_text(json.dumps(bad))
            with self.assertRaisesRegex(SystemExit, words):
                c.plan(self.env, self.hub)
        self.assertEqual(self.hub.calls, [])

    def test_pull_request_plan_reads_only_and_says_what_the_merge_does(self):
        pr = {**self.env, 'GITHUB_REF': 'refs/pull/7/merge', 'GITHUB_EVENT_NAME': 'pull_request'}
        self.assertEqual(c.plan(pr, self.hub), 'publish')
        self.hub.add(False, FILES)
        self.assertEqual(c.plan(pr, self.hub), 'verify')
        self.hub.mark()
        self.assertEqual(c.plan(pr, self.hub), 'none')
        self.hub.assets[min(self.hub.assets)].pop()
        with self.assertRaisesRegex(SystemExit, 'does not match'):
            c.plan(pr, self.hub)
        self.hub = FakeHub()
        self.hub.tags[TAG] = TARGET
        with self.assertRaisesRegex(SystemExit, 'without a published release'):
            c.plan(pr, self.hub)
        self.assertEqual(self.hub.calls, [])

    def test_target_must_be_on_main(self):
        self.hub.get = (lambda get: lambda path: dict(status='diverged') if path.startswith('compare/') else get(path))(
            self.hub.get)
        with self.assertRaisesRegex(SystemExit, 'not an ancestor'):
            c.plan(self.env, self.hub)


class RealHub(unittest.TestCase):
    def test_not_found_is_none_and_other_errors_raise(self):
        from unittest.mock import patch
        import subprocess
        hub = c.Hub(REPO)
        answer = subprocess.CompletedProcess([], 1, '', 'gh: Not Found (HTTP 404)')
        with patch.object(c.subprocess, 'run', return_value=answer) as run:
            self.assertIsNone(hub.get(f'releases/tags/{TAG}'))
            self.assertEqual(run.call_args.args[0], ['gh', 'api', f'repos/{REPO}/releases/tags/{TAG}'])
        answer = subprocess.CompletedProcess([], 1, '', 'gh: Server Error (HTTP 502)')
        with patch.object(c.subprocess, 'run', return_value=answer), self.assertRaises(OSError):
            hub.get(f'releases/tags/{TAG}')


if __name__ == '__main__':
    unittest.main()
