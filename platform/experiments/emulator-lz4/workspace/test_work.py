# SPDX-License-Identifier: MIT
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

import audit
import cache
import study


def archive(names):
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w') as tar:
        for name in names:
            info = tarfile.TarInfo(name)
            info.mtime = 100
            info.size = 4
            tar.addfile(info, io.BytesIO(b'fake'))
    return raw.getvalue()


class Checks(unittest.TestCase):
    def test_archive(self):
        a = 'usr/lib/python3.11/abc.cpython-311.pyc'
        b = 'usr/lib/python3.11/encodings/__init__.cpython-311.pyc'
        self.assertEqual(cache.normalize(archive([a,b])), cache.normalize(archive([b,a])))
        for bad in [[a,a], ['../'+a], ['/tmp/'+a], [a+'.sh'], [], ['usr/lib/python3.11/../'+a]]:
            with self.assertRaises(ValueError):
                cache.normalize(archive(bad))

    def test_missing_source_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = 'a.cpython-311.pyc'
            with self.assertRaisesRegex(ValueError, 'Missing'):
                audit.check_source(root, name, b'bad')
            (root/'a.py').write_bytes(b'abc')
            with self.assertRaisesRegex(ValueError, 'metadata'):
                audit.check_source(root, name, b'bad')
            with self.assertRaises(ValueError):
                study.COURSE.checked(root/'a.py', study.CACHE_PIN)

    def test_profiles(self):
        for label in ('trace','baseline','cached','inflate'):
            script = study.driver(label)
            self.assertIn('Course input digest mismatch', script)
            self.assertIn('redirect:\'error\'', script)
            self.assertEqual('PYTHONPYCACHEPREFIX' in script, label == 'cached')
            self.assertEqual('expandCourse' in script, label == 'inflate')
            self.assertEqual('PHASE_' in script, label == 'trace')
        with self.assertRaises(ValueError):
            study.driver('other')

    def test_no_misleading_success(self):
        import results
        for bad in [False, 1, 'true']:
            with self.assertRaises(ValueError):
                results.extract(dict(name='cached',ok=bad), 'cached', 1)
        for bad in [-1, float('inf'), 'serial', False]:
            with self.assertRaises(ValueError):
                results.numeric([bad])

    def test_damaged_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'modules.tar'
            path.write_bytes(archive(['usr/lib/python3.11/abc.cpython-311.pyc']))
            with self.assertRaises(ValueError):
                study.COURSE.checked(path, study.CACHE_PIN)
