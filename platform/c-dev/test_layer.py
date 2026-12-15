import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import layer


class LayerTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(layer.checked(layer.LOCK, layer.LOCK_SHA).read_text())

    def test_require_pkgconf_and_source(self):
        for name in ('pkgconf-bin', 'pkgconf', 'libpkgconf3'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Missing C toolchain'):
                layer.validate(dict(self.data, packages=[p for p in self.data['packages']
                                                         if p['name'] != name]))
        self.data['sources'] = [p for p in self.data['sources'] if p['source'] != 'pkgconf']
        with self.assertRaisesRegex(ValueError, 'Source coverage'):
            layer.validate(self.data)

    def test_pinned_coverage(self):
        groups = layer.validate(self.data)
        self.assertEqual((len(self.data['packages']), len(groups), len(self.data['sources'])),
                         (89, 49, 156))
        pins = layer.bundle.pins()
        for path in ('build.py', 'packages.amd64.lock.json'):
            layer.checked(layer.GUEST / path, pins['build/platform/guest/' + path])

    def test_unmatched_version(self):
        self.data['packages'][0]['source_version'] += '+test'
        with self.assertRaisesRegex(ValueError, 'coverage'):
            layer.validate(self.data)

    def test_missing_notice(self):
        self.data['packages'][0]['copyright'] = ''
        with self.assertRaises(ValueError):
            layer.validate(self.data)

    def test_no_cross_layer_override(self):
        self.data['packages'][0]['name'] = 'libc6'
        with self.assertRaisesRegex(ValueError, 'libc6'):
            layer.validate(self.data)

    def test_source_descriptor(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            descriptor = directory / 'sample.dsc'
            digest = 'a' * 64
            descriptor.write_text(f'Source: sample\nVersion: 1\nChecksums-Sha256:\n {digest} 9 archive.tar\n')
            parts = [dict(path='sample.dsc', sha256='b' * 64, size=1),
                     dict(path='archive.tar', sha256=digest, size=9)]
            self.assertEqual(layer.check_descriptor(directory, ('sample', '1'), parts), 'sample.dsc')
            parts[1]['size'] = 8
            with self.assertRaises(ValueError):
                layer.check_descriptor(directory, ('sample', '1'), parts)

    def test_guest_file_policy(self):
        for name in ('usr/include/stdio.h', 'usr/share/gdb/python/gdb/__init__.py',
                     'usr/lib/x86_64-linux-gnu/libicudata.so.72', 'usr/share/doc/clang-14/copyright'):
            self.assertTrue(layer.keep(name), name)
        for name in ('usr/lib/clang/14/include/__clang_cuda_runtime_wrapper.h',
                     'usr/include/cuda.h', 'usr/lib/nvidia', 'usr/share/locale/unused'):
            self.assertFalse(layer.keep(name), name)

    def test_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'notice'
            file.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Unverified'):
                layer.checked(file, '0' * 64)

    def test_complete_inventory_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            notice = folder / 'notice'
            notice.write_text('licence')
            manifest = folder / 'SHA256SUMS'
            manifest.write_bytes(layer.bundle.checksums({'notice': layer.build.sha256(notice)}))
            with patch.object(layer, 'INVENTORY_SHA', layer.build.sha256(manifest)):
                layer.verify(folder)
                extra = folder / 'unreviewed'
                extra.write_text('extra')
                with self.assertRaisesRegex(ValueError, 'inventory'):
                    layer.verify(folder)
                extra.unlink()
                notice.unlink()
                with self.assertRaisesRegex(ValueError, 'inventory'):
                    layer.verify(folder)
                notice.write_text('changed')
                with self.assertRaisesRegex(ValueError, 'Unverified'):
                    layer.verify(folder)
                manifest.write_bytes(layer.bundle.checksums({'notice': layer.build.sha256(notice)}))
                with self.assertRaisesRegex(ValueError, 'Unverified'):
                    layer.verify(folder)
