# SPDX-License-Identifier: MIT
import gzip
import io
import tarfile
import unittest

from chapters import selected, subset


def archive(paths):
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w') as dest:
        for name in paths:
            entry = tarfile.TarInfo('c-foundry/native/' + name)
            entry.size = 1
            dest.addfile(entry, io.BytesIO(b'x'))
    return gzip.compress(raw.getvalue())


class ChapterTests(unittest.TestCase):
    def test_deterministic_subset_with_shared_manifests(self):
        keep = ['course.json', 'examples/tests.json', 'chapters/first-program/README.md',
                'examples/first-program-1.c']
        data = archive(keep + ['examples/building-libraries-6/main.c'])
        result = subset(data, 'first-program')
        self.assertEqual(result, subset(data, 'first-program'))
        with tarfile.open(fileobj=io.BytesIO(result)) as pack:
            self.assertEqual(pack.getnames(), ['c-foundry/native/'+name for name in keep])

    def test_library_dependencies(self):
        for path in ['tools/check_examples.py', 'Makefile', 'LICENSE',
                     'native/examples/building-libraries-6/main.c', 'native/libraries/src/demo.c']:
            self.assertTrue(selected('c-foundry/'+path, 'building-libraries'))

    def test_missing_duplicate_and_unsafe(self):
        item = 'chapters/first-program/README.md'
        for paths in [['course.json'], [item, item], [item, '../escape']]:
            with self.assertRaises(ValueError):
                subset(archive(paths), 'first-program')
        with self.assertRaises(ValueError):
            subset(archive([item]), 'other')


class StagingTests(unittest.TestCase):
    def test_join_verified_blocks_and_pack_order(self):
        import json
        from prepare_trial import HERE, components
        web = {key: b'x' for key in ['linux.bin', 'libv86.mjs', 'v86.wasm',
                                     'boot.cpio', 'seabios.bin', 'vgabios.bin']}
        web.update({'base/0.bin': b'b', 'c-dev/0.bin': b'x', 'c-dev/1.bin': b'y',
                    'c-dev.json': b'{"base":{"parts":["a"]},"c-dev":{"parts":["c","d"]}}'})
        pins = json.loads((HERE.parent/'emulator-lz4/ceiling/pins.json').read_text())
        for group in ('boot', 'gcc'):
            for i, pin in enumerate(pins[group]):
                web['packs/'+pin['sha256']+'.gz'] = bytes([i])
        output = dict(components(web))
        self.assertEqual(output['base.sqfs'], b'b')
        self.assertEqual(output['lz44.sqfs'], b'xy')
        self.assertEqual(output['gcc3.gz'], bytes([3]))
        del web['c-dev/0.bin']
        with self.assertRaises(KeyError):
            dict(components(web))
