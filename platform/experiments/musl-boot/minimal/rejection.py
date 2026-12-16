"""Run against a completed private build. Never mutate the original files."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import audit
import image


class Rejection(unittest.TestCase):
    def test_original_and_replacement(self):
        for data,init in ((original[:-1],binary), (original,binary[:-1])):
            with self.assertRaises(ValueError):
                image.repack(data,init)

    def test_damaged_archive(self):
        packed = image.repack(original,binary)
        self.assertEqual(packed,(build/'boot.cpio').read_bytes())
        for bad in (packed+b'junk',packed.replace(b'modules/00-',b'modules/99-',1),
                    packed.replace(binary,b'x'*len(binary),1)):
            with self.assertRaises(ValueError):
                image.verify(bad,original,binary)

    def test_required_materials(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins = (audit.HERE/'outputs.sha256').read_text().splitlines()
            names = [line.split()[1] for line in pins]
            names += ['init.d','musl-1.2.3/src/stdlib/qsort.c',
                      'musl-1.2.3/src/thread/x86_64/__set_thread_area.s']
            for name in names:
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(build/name,root/name)
            audit.check(root)
            for name in names:
                with self.subTest(name=name):
                    target = root/name
                    target.write_bytes(b'changed')
                    with self.assertRaises((ValueError,subprocess.CalledProcessError)):
                        audit.check(root)
                    shutil.copyfile(build/name,target)


if __name__ == '__main__':
    build = Path(sys.argv[1]).resolve()
    binary = (build/'init').read_bytes()
    original = Path(sys.argv[2]).read_bytes()
    unittest.main(argv=sys.argv[:1])
