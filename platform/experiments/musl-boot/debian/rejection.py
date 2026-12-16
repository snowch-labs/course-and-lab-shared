"""Exercise fail-closed checks on private copies of the experimental inputs."""
from pathlib import Path
import json
import shutil
import tarfile
import sys
import tempfile
import unittest

import inputs
from guest import normalize_modes
from verify_guest import HERE, scan, assemble, check_payload


class Reject(unittest.TestCase):
    def test_unpack_permissions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            for name in ('bin/mount','bin/su','bin/umount','sbin/unix_chkpwd','usr/lib/openssh/ssh-keysign'):
                path = root/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b'fixture')
                path.chmod(0o2755 if name=='sbin/unix_chkpwd' else 0o4755)
            normalize_modes(root)
            normalize_modes(root)
            for file in root.rglob('*'):
                if file.is_file():
                    self.assertEqual(file.stat().st_mode & 0o7777,0o755)
            path.chmod(0o777)
            with self.assertRaises(ValueError):
                normalize_modes(root)
            path.unlink()
            path.symlink_to(root/'bin/su')
            with self.assertRaises(ValueError):
                normalize_modes(root)

    def test_hidden_executable_and_links(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for target in ['busybox','/bin/busybox','../sbin/BusyBox']:
                (root/'sh').symlink_to(target)
                with self.assertRaises(ValueError):
                    scan(root,'base')
                (root/'sh').unlink()
            (root/'init').write_bytes(b'#!/bin/busybox sh')
            with self.assertRaises(ValueError):
                scan(root,'base')
            (root/'init').unlink()
            (root/'sh.nanorc').write_bytes(b'busybox')
            with self.assertRaises(ValueError):
                scan(root,'c-dev')

    def test_tampered_sources(self):
        meta = json.loads((HERE/'inputs.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for group in meta['sources'].values():
                for item in group:
                    name = Path(item['path']).name
                    shutil.copyfile(cache/name,root/name)
            inputs.descriptors(root,meta)
            for kind in ('*.dsc','*.orig.tar.*','*.debian.tar.*'):
                file = next(root.glob(kind))
                file.unlink()
                with self.assertRaises(ValueError):
                    inputs.descriptors(root,meta)
                shutil.copyfile(cache/file.name,file)
            file.write_bytes(bytes(file.stat().st_size))
            with self.assertRaises(ValueError):
                inputs.descriptors(root,meta)

    def test_bash_source_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            empty = Path(temp)/'empty.tar'
            with tarfile.open(empty,'w'):
                pass
            source = cache/'bash_5.2.15.orig.tar.gz'
            with self.assertRaisesRegex(ValueError,'Readline'):
                inputs.bash_sources(empty,empty)
            with self.assertRaisesRegex(ValueError,'packaging'):
                inputs.bash_sources(source,empty)

    def test_missing_or_changed_notice(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            tree = folder/'tree'
            shutil.copytree(dest/'root',tree,symlinks=True)
            text = tree/'usr/share/doc/bash/copyright'
            text.write_text('unreviewed')
            with self.assertRaisesRegex(ValueError,'copyright'):
                check_payload(tree,json.loads((dest/'packages.json').read_text()),cache,folder)

    def test_profile_damage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('base.json','c-dev.json'):
                shutil.copyfile(dest/'web'/name,root/name)
            (root/'base').mkdir()
            (root/'base/0.bin').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'chunk'):
                assemble(root,'base',root/'bad')


if __name__=='__main__':
    dest,cache = (Path(arg).resolve() for arg in sys.argv[1:])
    unittest.main(argv=sys.argv[:1])
