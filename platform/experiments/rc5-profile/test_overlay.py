# SPDX-License-Identifier: MIT
from pathlib import Path
import os
import unittest
import overlay


class OverlayTest(unittest.TestCase):
    def test_records(self):
        for n in range(1, 9):
            name = 'a'*n
            member = overlay.record(6, name, 0o100755, bytes(n))
            self.assertEqual(len(member) % 4, 0)
            self.assertEqual(list(overlay.entries(member)), [(name, (0o100755, bytes(n)), member)])
            for invalid in [member+member, member[:-4], b'bad']:
                with self.assertRaises(ValueError):
                    list(overlay.entries(invalid))

    def test_unknown_inputs(self):
        with self.assertRaises(ValueError):
            overlay.image(b'bad', b'', {})
        with self.assertRaises(ValueError):
            overlay.helper(b'bad', Path('.'))

    @unittest.skipUnless(os.getenv('B'), 'requires pinned private machine input')
    def test_layer(self):
        boot = (Path(os.environ['B'])/'boot.cpio').read_bytes()
        for name in ['../x', '/root', 'a//b', 'root/.', 'x\0y']:
            with self.assertRaises(ValueError):
                overlay.image(boot, b'init', {name: (b'x', 0o644)})
        with self.assertRaises(ValueError):
            overlay.image(boot, b'init', {'a': (b'', 0o644), 'a/b': (b'x', 0o644)})
        with self.assertRaises(ValueError):
            overlay.image(boot, b'init', {'bin/a': (b'x', 0o4755)})
        image = overlay.image(boot, b'init', {'root/a': (b'content', 0o644)})
        files = {key: item for key,item,_ in overlay.entries(image)}
        self.assertEqual(files['init'], (0o100755, b'init'))
        self.assertEqual(files['overlay/root'], (0o40700, b''))
        self.assertEqual(files['overlay/root/a'], (0o100644, b'content'))
        self.assertEqual(list(files)[-1], 'TRAILER!!!')
        for name, item, _ in overlay.entries(boot):
            if name != 'init':
                self.assertEqual(files[name], item)
