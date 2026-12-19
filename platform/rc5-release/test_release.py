# SPDX-License-Identifier: MIT
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import build
import publisher as p


class Checks(unittest.TestCase):
    def setUp(self):
        self.assets = [dict(name=k, size=n, state='uploaded', digest='sha256:'+p.PINS[k],
                            id=i+1, browser_download_url=p.BASE+k)
                       for i, (k, n) in enumerate(p.SIZES.items())]
        self.row = dict(name=p.TITLE, target_commitish='abc', tag_name=p.TAG,
                        body=p.BODY, prerelease=True, draft=False, assets=self.assets)

    def test_metadata(self):
        self.assertEqual(set(p.validate(self.row, 'abc', False)), set(p.PINS))
        for key in self.row:
            with self.subTest(key=key), self.assertRaises(SystemExit):
                p.validate(self.row | {key: ''}, 'abc', False)
        for key in ('size','state','digest','name','browser_download_url'):
            with self.subTest(key=key), self.assertRaises(SystemExit):
                p.validate(self.row | {'assets':[self.assets[0] | {key:''},self.assets[1]]}, 'abc', False)
        for assets in (self.assets[:1], self.assets*2):
            with self.assertRaises(SystemExit):
                p.validate(self.row | {'assets':assets}, 'abc', False)

    def test_changed_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/build.SOURCE).write_bytes(b'incorrect')
            with self.assertRaisesRegex(ValueError, 'Wrong RC.4'):
                build.build(root,root/'out')
            self.assertFalse((root/'out').exists())

    def test_no_release_on_changed_inventory(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(p.delivery,'write') as write:
            root = Path(temp)
            (root/'SHA256SUMS').write_bytes(b'changed')
            with self.assertRaises(SystemExit):
                p.publish(root)
            write.assert_not_called()

    def test_only_withdraw_this_binary(self):
        draft = self.row | {'draft':True, 'id':42}
        with tempfile.TemporaryDirectory() as temp, patch.object(p,'verify'), \
                patch.object(p,'authorize',return_value='abc'), patch.object(p.delivery,'upload_asset'), \
                patch.object(p.delivery,'write',return_value=draft), patch.object(p.gate,'api',
                side_effect=[draft,self.row,{'object':{'sha':'abc'}},self.row,
                             {'assets':self.assets[:1]}]), patch.object(p,'anonymous',side_effect=OSError), \
                patch.object(p.subprocess,'run') as run:
            root = Path(temp)
            (root/'SHA256SUMS').write_bytes(p.SUMS.read_bytes())
            with self.assertRaises(OSError):
                p.publish(root)
            run.assert_called_once_with(['gh','api','-X','DELETE',
                                         f'repos/{p.gate.REPO}/releases/assets/2'],check=True)
