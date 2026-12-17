# SPDX-License-Identifier: MIT
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import build
import course
import stats


class Study(unittest.TestCase):
    def test_policy(self):
        keys = set(build.REQUIRED + build.collect.REQUIRED + ['KERNEL_GZIP'])
        def config(omit=None,extra=''):
            return ('# CONFIG_MODULES is not set\n' + '\n'.join(
                'CONFIG_'+key+'=y' for key in keys if key != omit)+'\n'+extra).encode()
        build.validate(config(),'gzip')
        for name in build.REQUIRED:
            with self.subTest(name=name), self.assertRaises(ValueError):
                build.validate(config(omit=name),'gzip')
        for name in ['RANDOM_TRUST_CPU','RANDOM_TRUST_BOOTLOADER','SLOB']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                build.validate(config(extra='CONFIG_'+name+'=y'),'gzip')
        with self.assertRaises(ValueError):
            build.validate(config(),'lz4')

    def test_manifest(self):
        info = json.loads((course.HERE/'course.json').read_text())
        self.assertEqual(set(info['files']),{'LICENSE',course.BUNDLE,course.LAB+'start.sh',*course.ORDER})
        self.assertEqual(set(info['exchange']),{'start.sh','course.tgz','support.tar'})
        self.assertEqual(info['exchange']['course.tgz'],info['files'][course.BUNDLE])
        self.assertEqual(info['exchange']['start.sh'],info['files'][course.LAB+'start.sh'])
        self.assertEqual(len(course.ORDER),len(set(Path(k).name for k in course.ORDER)))

    def test_inputs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                course.exchange(root)
            path = root/'LICENSE'
            path.write_text('test')
            with self.assertRaises(ValueError):
                course.exchange(root)
            pin = course.sha256(b'test').hexdigest()
            link = root/'link'
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                course.checked(link,pin)
            with self.assertRaises(ValueError):
                course.checked(path, '0'*64)
        with self.assertRaises(ValueError):
            course.exchange(build.HERE)

    def test_sample_integrity(self):
        rows = []
        for i in range(1,13):
            codec = 'control' if i in (3,8) else ('gzip' if i in (2,4,7,9,12) else 'lz4')
            rows.append(dict(id=f'{i:02}',name=codec,mode='extended' if i>10 else 'lesson',
                             status='passed'))
        groups = stats.samples(rows)
        self.assertEqual(len(groups['control']),2)
        self.assertEqual([r['id'] for r in groups['gzip']],['02','04','07','09','12'])
        for bad in [rows[:-1],rows + [rows[-1]],rows[:-1]+[dict(rows[-1],status='failed')],
                    rows[:-1]+[dict(rows[-1],name='lz4')]]:
            with self.assertRaises(ValueError):
                stats.samples(bad)

    def test_kernel_selection(self):
        pins = json.loads((build.HERE/'pins.json').read_text())
        self.assertEqual(set(pins),{'gzip','lz4'})
        self.assertEqual(pins['gzip']['raw'],pins['lz4']['raw'])
        self.assertNotEqual(pins['gzip']['kernel'],pins['lz4']['kernel'])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'gzip.json').write_text('{}')
            (root/'lz4.json').write_text('{}')
            with self.assertRaises(ValueError):
                build.verify(root)


if __name__ == '__main__':
    unittest.main()
