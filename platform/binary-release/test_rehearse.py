"""Synthetic archives. No access to a release service or recovery store."""
import hashlib
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

# The historical verifier prepends distribution/ to the import path.
# Preserve discovery of the sibling test_release.py with the same module name.
with patch.object(sys, 'path', sys.path.copy()):
    import rehearse as check


def archive(entries):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w') as tar:
        for name, value in entries:
            item = tarfile.TarInfo(name)
            item.mode = 0o600
            if isinstance(value, str):
                item.type, item.linkname = tarfile.LNKTYPE, value
            else:
                item.size = len(value)
            tar.addfile(item, io.BytesIO(value) if isinstance(value, bytes) else None)
    buf.seek(0)
    return buf


class Recovery(unittest.TestCase):
    def test_exact_members(self):
        pin = hashlib.sha256(b'a').hexdigest()
        with patch.object(check.candidate, 'FILES', {'one': (1, pin)}):
            for entries in [[], [('one', b'x')], [('one', b'aa')], [('one', 'two')],
                            [('../one', b'a')], [('one', b'a')]*2, [('one', b'a')]]:
                with self.subTest(entries=entries), tempfile.TemporaryDirectory() as tmp:
                    if entries == [('one', b'a')]:
                        check.read_archive(archive(entries), Path(tmp))
                        self.assertEqual((Path(tmp)/'one').read_bytes(), b'a')
                    else:
                        with self.assertRaises(ValueError):
                            check.read_archive(archive(entries), Path(tmp))

    def test_readback(self):
        pin = hashlib.sha256(b'a').hexdigest()
        sums = ('SHA256SUMS', f'{pin}  one\n{pin}  two\n'.encode())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'sample.tar'
            for second in [[], [('two', b'b')], [('two', 'unknown')], [('one', b'a')]]:
                path.write_bytes(archive([sums, ('one', b'a')] + second).getvalue())
                with self.assertRaises(ValueError):
                    check.inventory(path)
            path.write_bytes(archive([sums, ('one', b'a'), ('two', 'one')]).getvalue())
            self.assertEqual(check.inventory(path), 2)

    def test_wrong_backup_rejected_before_decompression(self):
        with tempfile.TemporaryDirectory() as tmp, patch('subprocess.Popen') as process:
            path = Path(tmp)/'kit'
            path.write_bytes(b'wrong')
            with self.assertRaises(ValueError):
                check.restore(path, Path(tmp))
            process.assert_not_called()

    def test_communications(self):
        old = check.historical.BODY
        current = (check.candidate.HERE/'NOTICE.md').read_text().strip()
        check.wording(old, current)
        for before, after in [(old.replace('Bill Paul', ''), current),
                              (old, current.replace('db5.3', '')),
                              (old.replace(check.historical.recovery.TAR_SHA, ''), current)]:
            with self.assertRaises(ValueError):
                check.wording(before, after)
        with patch.object(check.release, 'url', return_value='https://example.invalid/wrong'):
            with self.assertRaises(ValueError):
                check.wording(old, current)
