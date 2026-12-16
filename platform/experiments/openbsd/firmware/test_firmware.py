"""Synthetic mutation tests for the private firmware evidence."""
import io
import tempfile
from pathlib import Path
import unittest

import check


class Fixture:
    def extractfile(self, name):
        return io.BytesIO(b'expected')


class FirmwareChecks(unittest.TestCase):
    def test_loader_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / 'profiles.mjs').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'profiles.mjs'):
                check.check_site(site, Fixture(), {})

    def test_untrusted_kit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('complete-offline-release.tar', 'complete-corresponding-source.tar'):
                (root / name).write_bytes(b'unreviewed')
            with self.assertRaisesRegex(ValueError, 'Unexpected rc.3 kit'):
                check.check(root, root)

    def test_table_integrity_and_offset(self):
        content = b'DSDT' + bytes(4400)
        table = content + bytes([-sum(content) % 256])
        header = ','.join(f'0x{b:02x}' for b in table).encode()
        check.verify_dsdt(bytes(90935) + table, header)
        with self.assertRaisesRegex(ValueError, 'absent or moved'):
            check.verify_dsdt(bytes(90934) + table, header)
        with self.assertRaisesRegex(ValueError, 'Unexpected DSDT'):
            check.verify_dsdt(bytes(90935) + table, header[:-5])
