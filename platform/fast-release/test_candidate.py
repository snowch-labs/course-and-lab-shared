# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import tempfile
import unittest

import candidate as c
import recovery
import verify


class CandidateTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)/'release'
        self.root.mkdir()
        self.backup = Path(d.name)/'backup.tar.zst'
        for n in recovery.ASSETS:
            (self.root/n).write_bytes(n.encode())
        data = c.sums({n:self.root/n for n in recovery.ASSETS})
        self.pin = c.sha(data)
        (self.root/'SHA256SUMS').write_bytes(data)
        (self.root/'output.sha256').write_text(self.pin+'\n')

    def test_notices_and_rust_provenance(self):
        notice = (c.HERE/'NOTICE.txt').read_bytes()
        web = {'NOTICE.txt':notice, 'index.html':notice}
        def provenance(text):
            web[c.EMULATOR] = c.encode({'toolchain':{'rust':{'checked':text}}})
        provenance('library/Cargo.lock')
        verify.check_notices(web)
        for name in ('index.html', 'NOTICE.txt'):
            for text in (b'Southern California', b'Berkeley', b'combined kmod', b'LGPLv3', b'soft-fp'):
                with self.subTest(name=name, text=text), self.assertRaisesRegex(ValueError,'Missing acknowledgement'):
                    verify.check_notices(dict(web, **{name:notice.replace(text,b'')}))
        provenance("v64's Cargo.lock")
        with self.assertRaisesRegex(ValueError,'Rust source provenance'):
            verify.check_notices(web)

    def test_kernel_backport_inputs(self):
        update = c.kernel_update
        update.check(c.HERE/'virtio-split.patch',update.PATCH)
        src = self.root/'linux'
        driver = src/update.DRIVER
        driver.parent.mkdir(parents=True)
        driver.write_bytes(b'other source')
        with self.assertRaisesRegex(ValueError,'Unexpected kernel input'):
            update.apply_fix(src)
        self.assertEqual(driver.read_bytes(),b'other source')
        with self.assertRaisesRegex(ValueError,'Unexpected kernel input'):
            c.install_kernel({},driver)

    def test_reject_unreviewed_config(self):
        for option in (b'CONFIG_IO_URING=y',b'CONFIG_IO_WQ=y',b'CONFIG_NET_9P_VIRTIO=n'):
            with self.subTest(option=option), self.assertRaises(ValueError):
                c.kernel_update.check_config(option)

    def test_wrong_parent(self):
        with self.assertRaisesRegex(ValueError,'Wrong parent'):
            c.materials(self.root/c.COMPLETE,None,{})

    def test_missing_descriptor_or_notice(self):
        for key in ['descriptor','notice']:
            items = {'packages.json':json.dumps([dict(disk='base',descriptor='d',notice='n')]),
                     'libraries.json':'{}','d':b'dsc','n':b'notice'}
            del items[{'descriptor':'d','notice':'n'}[key]]
            with self.assertRaises(ValueError):
                c.subset(items,'base')

    def test_wrong_release(self):
        with self.assertRaisesRegex(ValueError,'Release identity'):
            verify.checked(self.root,'0'*64)

    def test_extra_output(self):
        (self.root/'junk').touch()
        with self.assertRaisesRegex(ValueError,'Output inventory'):
            verify.checked(self.root,self.pin)

    def test_damaged_tar(self):
        p = self.root/c.COMPLETE
        c.pack(p,{'a':b'original','b':b'original'})
        p.write_bytes(p.read_bytes().replace(b'original',b'modified'))
        with self.assertRaisesRegex(ValueError,'Damaged archive'):
            c.check_archive(p)

    def test_unsafe_member(self):
        with self.assertRaisesRegex(ValueError,'Invalid member'):
            c.pack(self.root/c.COMPLETE,{'../bad':b'no'})

    def test_recovery(self):
        recovery.check(self.root,self.pin)
        recovery.create(self.root,self.backup)
        recovery.restore(self.root,self.backup)
        with self.assertRaises(FileExistsError):
            recovery.create(self.root,self.backup)
        (self.root/c.COMPLETE).write_bytes(b'X'*len(c.COMPLETE))
        with self.assertRaisesRegex(ValueError,'Unexpected inventory'):
            recovery.check(self.root,self.pin)
        with self.assertRaisesRegex(ValueError,'Recovery byte mismatch'):
            recovery.restore(self.root,self.backup)

    def test_truncated(self):
        recovery.create(self.root,self.backup)
        self.backup.write_bytes(self.backup.read_bytes()[:-2])
        with self.assertRaises((ValueError, c.tarfile.TarError)):
            recovery.restore(self.root,self.backup)

    def test_stale_emulator(self):
        names = ('v86.wasm','libv86.mjs','seabios.bin','vgabios.bin')
        web = {k:k.encode() for k in names}
        manifest = dict(outputs={k:c.record(v) for k,v in web.items()},firmware={})
        c.check_emulator(web,manifest)
        for field in ('sha256','bytes'):
            record = manifest['outputs']['v86.wasm']
            original = record[field]
            record[field] = 'invalid'
            with self.assertRaisesRegex(ValueError,'Stale emulator'):
                c.check_emulator(web,manifest)
            record[field] = original

    def test_replacement_driver_origin(self):
        self.assertEqual(Path(verify.replacement.__file__).resolve(),c.HERE/'fast_replacement.py')
        self.assertTrue(callable(verify.replacement.modified))
