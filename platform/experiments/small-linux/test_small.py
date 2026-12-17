# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import struct
import tempfile
import unittest

import collect
import compress
import images
import measure
import rebuild


class SmallKernel(unittest.TestCase):
    def test_config(self):
        conf = [f'CONFIG_{key}=y' for key in collect.REQUIRED]
        conf += ['# CONFIG_MODULES is not set', 'CONFIG_KERNEL_LZ4=y']
        def check(lines):
            collect.check_config('\n'.join(lines).encode(), 'lz4')
        check(conf)
        for flag in ('CONFIG_9P_FS=y', 'CONFIG_SATA_AHCI=y', 'CONFIG_OVERLAY_FS=y',
                     'CONFIG_STACKPROTECTOR_STRONG=y', '# CONFIG_MODULES is not set'):
            with self.assertRaises(ValueError):
                check([s for s in conf if s != flag])
        with self.assertRaises(ValueError):
            check(conf + ['CONFIG_KERNEL_XZ=y'])

    def test_header(self):
        boot = bytearray(1030)
        boot[0x1fe:0x200] = b'\x55\xaa'
        boot[0x202:0x206] = b'HdrS'
        boot[0x1f1] = 1
        struct.pack_into('<II',boot,0x248,1,5)
        boot[-5:] = b'abcde'
        self.assertEqual(collect.payload(boot),b'abcde')
        for bad in (boot[:-1], bytes(1030), b''):
            with self.assertRaises(ValueError):
                collect.payload(bad)

    def test_pins(self):
        self.assertEqual(sum(map(len,compress.TRIALS.values())),20)
        self.assertEqual(set(compress.TRIALS),set(collect.CODECS)-{'lzo'})
        pins = json.loads((measure.HERE/'kernels.json').read_text())
        self.assertEqual(set(pins),set(collect.CODECS))
        self.assertEqual(len({row['raw'] for row in pins.values()}),1)
        self.assertEqual(len({row['config'] for row in pins.values()}),7)
        self.assertEqual(len({row['kernel'] for row in pins.values()}),7)
        for name in ('missing','lzo','gzip+invalid'):
            with self.assertRaises(ValueError):
                measure.loader(Path('.'),name,{})

    def test_reviewed_materials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'COPYING').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                rebuild.verify(root,rebuild.PROVENANCE)
            (root/'COPYING').unlink()
            with self.assertRaises(ValueError):
                rebuild.verify(root,rebuild.PROVENANCE)
        with self.assertRaises(ValueError):
            images.archive(b'changed',b'')

    def test_rebind(self):
        files = {'/'+kind+'.json':json.dumps({'profile':kind,'files':{}}).encode()
                 for kind in ['base','c-dev']}
        text = ' '.join(map(measure.stage.sha,files.values()))
        pin = measure.stage.sha(b'trial')
        with self.assertRaises(ValueError):
            measure.bind(text,files,{'linux.bin':(b'wrong',pin)})
        result = measure.bind(text, files, {'linux.bin':(b'trial',pin)})
        self.assertNotEqual(result,text)
        for key in ('/base.json','/c-dev.json'):
            self.assertIn(measure.stage.sha(files[key]),result)
            self.assertEqual(json.loads(files[key])['files']['linux.bin'],pin)


if __name__ == '__main__':
    unittest.main()
