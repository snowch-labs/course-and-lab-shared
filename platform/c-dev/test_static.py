from pathlib import Path
import tempfile
import unittest
import json

from site_export import CHUNK, digest, runtime


class Static(unittest.TestCase):
    def test_web_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'static'
            sample = bytes(CHUNK) + b'short tail'
            pin = runtime(lambda name: sample if name.endswith('.sqfs') else name.encode(), dest)
            raw = (dest / 'manifest.json').read_bytes()
            self.assertEqual(pin, digest(raw))
            manifest = json.loads(raw)
            for disk in ('base', 'c-dev'):
                parts = [(dest / disk / f'{i}.bin').read_bytes() for i in range(2)]
                self.assertEqual(b''.join(parts), sample)
                self.assertEqual(manifest[disk]['parts'], list(map(digest, parts)))
            self.assertFalse(list(dest.glob('*.sqfs')))
            self.assertEqual(set(manifest['files']), {'libv86.mjs', 'v86.wasm', 'linux.bin',
                                                      'seabios.bin', 'vgabios.bin', 'boot.cpio'})
