import tempfile
import unittest
from pathlib import Path
from hashlib import sha256

import assemble as a
import gate


class Review(unittest.TestCase):
    def test_kernel_and_header_pair(self):
        from refresh import KERNEL, HEADERS, VERSION, PINS, deb
        rows = {p['package']:p for p in a.packages()}
        self.assertNotIn('linux-image-6.1.0-58-amd64',rows)
        for name in (KERNEL, HEADERS):
            self.assertEqual(rows[name]['version'],VERSION)
            self.assertEqual(rows[name]['sha256'],PINS[deb(name)])
        self.assertEqual(rows[KERNEL]['incorporated'],{'Built-Using':'linux (= '+VERSION+')'})
        self.assertTrue(rows[HEADERS]['descriptor'].endswith('/linux_'+VERSION+'.dsc'))

    def test_untrusted_refresh_inputs(self):
        import refresh
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in [*refresh.PINS,'zstd.patch']:
                (root/name).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Unverified input'):
                refresh.inputs(root)
            for name in ('base','c-dev'):
                (root/(name+'.json')).write_text('{"files":{}}')
            (root/'v86.wasm').write_bytes(b'old')
            with self.assertRaises((ValueError,KeyError)):
                refresh.verify(root)

    def test_lock(self):
        gate.policy()
        self.assertRegex((a.HERE/'output.sha256').read_text().strip(),r'^[0-9a-f]{64}$')

    def test_coverage(self):
        rows = a.packages()
        self.assertEqual(len(rows),172)
        self.assertEqual(sum(r['disk']=='c-dev' for r in rows),89)
        self.assertFalse(any(r.get('static') or 'busybox' in r['package'] for r in rows))
        for pkg in ('busybox','busybox-static'):
            with self.assertRaisesRegex(ValueError,'Removed'):
                a.validate([dict(package=pkg)],{})

    def test_missing_or_substituted_part(self):
        dsc = b'Checksums-Sha256:\n '+sha256(b'original').hexdigest().encode()+b' 8 x.orig.tar.gz\n'
        for value in (None,b'modified'):
            data = {'x.dsc':dsc}
            if value:
                data['x.orig.tar.gz'] = value
            with self.assertRaises((KeyError,ValueError)):
                a.descriptor({},'x.dsc',data.__getitem__)

    def test_rehash_cannot_replace_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/'NOTICE.txt'
            path.write_text('reviewed')
            pin = a.digest(a.sums({'NOTICE.txt':path}))
            (root/'output.sha256').write_text(pin+'\n')
            path.write_text('changed')
            (root/'SHA256SUMS').write_bytes(a.sums({'NOTICE.txt':path}))
            with self.assertRaisesRegex(ValueError,'Unreviewed'):
                gate.verify(root,pin)

    def test_no_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'licences').symlink_to('missing')
            with self.assertRaises(ValueError):
                a.files(root)

    def test_original_profile_is_not_a_successor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'original').mkdir()
            (root/'original/profiles.mjs').write_text('no reviewed version')
            with self.assertRaisesRegex(ValueError,'loader'):
                a.promote(root/'original',root/'copy')

    def test_incomplete_attribution(self):
        # Test notice exclusion separately from source and inventory corruption.
        row = a.packages()[0]
        with self.assertRaisesRegex(ValueError, row['package']):
            a.validate([row],{row['descriptor']:b'present'})

    def test_historical_pin_cannot_be_a_supplement(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/'source'
            file.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Source input'):
                a.materials(file,file,file)

    def test_recipe_roundtrip(self):
        import tarfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'release.py'
            path.write_text('reviewed')
            archive = Path(tmp)/'example.tar'
            a.pack(archive, {'recipe/release.py':path})
            with tarfile.open(archive) as tar:
                gate.check_recipe(tar, {'release.py':path})
                with self.assertRaisesRegex(ValueError, 'Incomplete'):
                    gate.check_recipe(tar, {'release.py':path,'historic.json':path})
                path.write_text('substitution')
                with self.assertRaisesRegex(ValueError, 'release.py'):
                    gate.check_recipe(tar, {'release.py':path})

    def test_independent_review_and_publication_hold(self):
        import json
        record = json.loads((a.HERE/'obligations.json').read_bytes())
        for change in ({'approved':True}, {'open':[]}, {'review':{}},
                       {'review':dict(record['review'],technical='self')}):
            with self.assertRaises(ValueError):
                gate.hold(record | change)

    def test_anonymous_source_access(self):
        from browser import download
        from io import BytesIO
        for status,url,data,size in ((403,'asset',b'tar',3),(200,'login',b'tar',3),
                                     (200,'asset',b'bad',3),(200,'asset',b'tar',4)):
            response = BytesIO(data)
            response.status = status
            response.geturl = lambda: url
            response.headers = {'Content-Length':str(size)}
            with self.assertRaises(ValueError):
                download(response,'asset',3,a.digest(b'tar'))

    def test_library_version_follows_grant(self):
        grant = (b'License: LGPL-2+\n either version 2.1 of the License, or\n'
                 b' (at your option) any later version.')
        items = {'NOTICE.txt':(a.HERE/'NOTICE.txt').read_bytes(),
                 'notices/libacl1':grant, 'notices/libattr1':grant}
        a.library_terms(items)
        with self.assertRaisesRegex(ValueError, 'Incorrect library notice'):
            a.library_terms(items | {'NOTICE.txt':items['NOTICE.txt'].replace(b'LGPL 2.1',b'LGPL 2')})
        for key in ('notices/libacl1','notices/libattr1'):
            with self.assertRaisesRegex(ValueError, 'Review upstream grant'):
                a.library_terms(items | {key:grant.replace(b'2.1',b'2')})

    def test_detached_pin_cannot_be_derived_from_untrusted_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'output.sha256').write_text(a.digest(b'changed')+'\n')
            with self.assertRaisesRegex(ValueError,'detached digest'):
                gate.verify(root,a.digest(b'reviewed'))
