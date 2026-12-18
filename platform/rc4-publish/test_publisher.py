# SPDX-License-Identifier: MIT
import unittest
from unittest.mock import patch
import publisher as p


class Tests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id=487841526, target_commitish=p.TARGET, tag_name=p.TAG,
                        draft=True, prerelease=True, name='Browser Linux v64 0.1.0-rc.4',
                        body='reviewed', assets=[])
        for name, (size, pin) in p.FILES.items():
            self.row['assets'].append(dict(id=len(self.row["assets"])+1, name=name, size=size, digest='sha256:'+pin,
                                           state='uploaded', browser_download_url=p.BASE+name))
        change = patch.object(p, 'BODY', p.hashlib.sha256(b'reviewed').hexdigest())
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
        public = self.row | dict(draft=False)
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
                   GITHUB_WORKFLOW_REF=p.gate.REPO+'/.github/workflows/rc4-publish.yml@refs/heads/main')
        for key in env:
            with patch.dict(p.os.environ, env | {key:'wrong'}), self.assertRaises(SystemExit):
                p.authorize()
        with patch.dict(p.os.environ, env), patch.object(p.gate, 'verify', side_effect=SystemExit), \
                self.assertRaises(SystemExit):
            p.authorize()

    def test_lost_publication_response(self):
        public = self.row | dict(draft=False)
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
        public = self.row | dict(draft=False)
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
        public = self.row | dict(draft=False)
        for assets in (public['assets'], []):
            with patch.object(p, 'state', side_effect=[public, public | dict(assets=assets)]), \
                    patch.object(p.subprocess, 'run'), self.assertRaises(SystemExit):
                p.suspend(2)
