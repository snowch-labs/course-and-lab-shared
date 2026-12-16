from pathlib import Path
import tempfile
import unittest

import prepare as p


class Correction(unittest.TestCase):
    def test_original_inventory(self):
        first = (p.HERE/'rc1.sha256').read_bytes()
        self.assertEqual(len(p.ledger(first, p.LEDGERS[0])), 769)
        with self.assertRaisesRegex(ValueError, 'inventory'):
            p.ledger(first, p.LEDGERS[1])

    def test_affected_disk_changed(self):
        before = dict.fromkeys(p.SHARED, 'same')
        for name in p.SHARED:
            with self.assertRaisesRegex(ValueError, 'Different affected'):
                p.shared(before, before | {name:'other'})

    def test_no_runtime_or_traversal(self):
        for name in ('runtime/guest/base.sqfs','index.html','build/guest.cpio',
                     'review/../secret','/build/file','licences/old.wasm'):
            with self.assertRaises(ValueError):
                p.source_path(name)

    def test_missing_or_replaced_original(self):
        pins = {'build/assemble.py':p.digest(b'original')}
        for files in ({}, {'build/assemble.py':b'new'}):
            with self.assertRaisesRegex(ValueError, 'Missing original'):
                p.match(files,pins)

    def test_rehash_and_extra_assets_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/p.NAME).write_bytes(b'unreviewed')
            (root/'SHA256SUMS').write_bytes(p.sums({p.NAME:root/p.NAME}))
            with self.assertRaisesRegex(ValueError, 'Unreviewed'):
                p.check(root)
            (root/'runtime.tar').touch()
            with self.assertRaisesRegex(ValueError, 'Unexpected'):
                p.check(root)
