# SPDX-License-Identifier: MIT
import unittest
from unittest.mock import patch
import publisher as p


class Tests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id=489187822, target_commitish=p.TARGET, tag_name=p.TAG,
                        draft=True, prerelease=True, name='Browser Linux v0.1.0-rc.6 · C Foundry first program',
                        body='reviewed', assets=[])
        for name, (size, pin) in p.FILES.items():
            self.row['assets'].append(dict(id=len(self.row["assets"])+1, name=name, size=size, digest='sha256:'+pin,
                                           state='uploaded', browser_download_url=p.BASE+name))
        change = patch.object(p, 'BODY', p.hashlib.sha256(b'reviewed').hexdigest())
        notes = patch.object(p, 'NOTES', 'published')
        notes.start()
        self.addCleanup(notes.stop)
        change.start()
        self.addCleanup(change.stop)

    def test_metadata(self):
        self.assertEqual(p.validate(self.row), set(p.FILES))
        for key in self.row:
            if key != 'assets':
                with self.subTest(key=key), self.assertRaises(SystemExit):
                    p.validate(self.row | {key: ''})
        for key in ('name', 'size', 'digest', 'state'):
            with self.subTest(key=key), self.assertRaises(SystemExit):
                p.validate(self.row | dict(assets=[self.row['assets'][0] | {key: ''}]))
        with self.assertRaises(SystemExit):
            p.validate(self.row | dict(assets=self.row['assets']*2))

    def test_public_requires_both_files(self):
        public = self.row | dict(draft=False, body='published')
        p.validate(public, False)
        with self.assertRaises(SystemExit):
            p.validate(public | dict(assets=public['assets'][:1]), False)

    def test_incomplete_draft(self):
        with patch.object(p, 'local'), patch.object(p, 'authorize', return_value={p.SOURCE}), \
                patch.object(p.delivery, 'upload_asset') as send, patch.object(p.delivery, 'write') as write:
            with self.assertRaises(SystemExit):
                p.publish(p.Path('.'))
            self.assertEqual(send.call_count, 1)
            write.assert_not_called()

    def test_owner_and_main(self):
        env = dict(GITHUB_SHA='a'*40, GITHUB_REF_PROTECTED='true', GITHUB_ACTOR_ID='147713',
                   REVIEWED_REVISION='a'*40, REVIEWED_INVENTORY=p.PIN,
                   GITHUB_WORKFLOW_REF=p.gate.REPO+'/.github/workflows/rc6-publish.yml@refs/heads/main')
        for key in env:
            with patch.dict(p.os.environ, env | {key:'wrong'}), self.assertRaises(SystemExit):
                p.authorize()
        with patch.dict(p.os.environ, env), patch.object(p.gate, 'verify', side_effect=SystemExit), \
                self.assertRaises(SystemExit):
            p.authorize()

    def test_lost_publication_response(self):
        public = self.row | dict(draft=False, body='published')
        with patch.object(p.delivery, 'write', side_effect=OSError) as write, \
                patch.object(p, 'state', side_effect=[self.row, public, public]), \
                patch.object(p.gate, 'api', return_value={'object':{'sha':p.TARGET}}), \
                patch.object(p, 'anonymous') as downloads:
            p.transition()
            write.assert_called_once()
            downloads.assert_called_once()

    def test_failed_transition_preserves_draft(self):
        with patch.object(p.delivery, 'write', side_effect=OSError), \
                patch.object(p, 'state', return_value=self.row), \
                patch.object(p.subprocess, 'run') as remove, self.assertRaises(OSError):
            p.transition()
        remove.assert_not_called()

    def test_failed_download_suspends_only_bundle(self):
        public = self.row | dict(draft=False, body='published')
        broken = public | dict(assets=[public['assets'][0], public['assets'][1] | dict(digest=None)])
        retained = public | dict(assets=public['assets'][:1])
        with patch.object(p.delivery, 'write') as write, patch.object(p.subprocess, 'run') as remove, \
                patch.object(p, 'state', side_effect=[self.row, public, broken, retained]), \
                patch.object(p.gate, 'api', return_value={'object':{'sha':p.TARGET}}), \
                patch.object(p, 'anonymous', side_effect=OSError), self.assertRaises(OSError):
            p.transition()
        write.assert_called_once()
        remove.assert_called_once()
        self.assertTrue(remove.call_args.args[0][-1].endswith('/assets/2'))

    def test_unconfirmed_removal_or_lost_source_fails(self):
        public = self.row | dict(draft=False, body='published')
        for assets in (public['assets'], []):
            with patch.object(p, 'state', side_effect=[public, public | dict(assets=assets)]), \
                    patch.object(p.subprocess, 'run'), self.assertRaises(SystemExit):
                p.suspend(2)

    def test_private_review_pair(self):
        run = dict(conclusion='success', event='workflow_dispatch', run_attempt=1,
                   actor={'id': p.gate.OWNER}, head_sha='dd7df4dbd6650982b901dea9a7b82c0524bba018')
        row = self.row | dict(id=int(p.REVIEW.split('/')[1]), tag_name=f'rc6-review-{p.RUN}',
                              body='Do not publish. Inventory SHA-256 ' + p.PIN)
        with patch.object(p.gate, 'api', side_effect=[run, row]):
            self.assertEqual(set(p.review_assets()), set(p.FILES))
        for change in [dict(assets=[]), dict(draft=False), dict(body='wrong')]:
            with patch.object(p.gate, 'api', side_effect=[run, row | change]), self.assertRaises(SystemExit):
                p.review_assets()

    def test_empty_draft_upload_order(self):
        with patch.object(p, 'local'), patch.object(p, 'authorize',
                side_effect=[set(), {p.SOURCE}, set(p.FILES)]), \
                patch.object(p.delivery, 'upload_asset') as send, patch.object(p, 'transition') as publish:
            p.publish(p.Path('.'))
            self.assertEqual([call.args[1].name for call in send.call_args_list], [p.SOURCE, p.BUNDLE])
            publish.assert_called_once()

    def test_recover_source_and_reject_changes(self):
        import io
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = p.Path(tmp)
            bundle = root/p.BUNDLE
            with p.tarfile.open(bundle, 'w') as archive:
                for name, data in [('SHA256SUMS', b'abc'), ('source.tar', b'def')]:
                    entry = p.tarfile.TarInfo(name)
                    entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
            files = {p.BUNDLE: (bundle.stat().st_size, p.digest(io.BytesIO(bundle.read_bytes()))),
                     p.SOURCE: (3, p.digest(io.BytesIO(b'def')))}
            with patch.object(p, 'FILES', files), patch.object(p, 'PIN', p.digest(io.BytesIO(b'abc'))):
                p.local(root)
                source = root/p.SOURCE
                self.assertEqual(source.read_bytes(), b'def')
                source.write_bytes(b'bad')
                with self.assertRaises(SystemExit):
                    p.local(root)
                source.unlink()
                with patch.object(p, 'PIN', 'wrong'), self.assertRaises(SystemExit):
                    p.local(root)
                bundle.write_bytes(b'bad')
                with self.assertRaises(SystemExit):
                    p.local(root)
