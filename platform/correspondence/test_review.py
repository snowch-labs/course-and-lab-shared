"""Negative release gates. No network access or uploads."""
import copy
import io
import json
import os
from pathlib import Path
from unittest import TestCase, mock
from urllib.request import Request

import assets
import delivery


class Response(io.BytesIO):
    status = 200


class Delivery(TestCase):
    def setUp(self):
        self.record = json.loads(Path('review-lock.json').read_text())

    def test_wrong_release(self):
        delivery.check(self.record)
        for key in ['release','runtime']:
            changed = copy.deepcopy(self.record)
            changed[key] = 'other'
            with self.assertRaises(ValueError):
                delivery.check(changed)
        for key in ['url','sha256','bytes']:
            changed = copy.deepcopy(self.record)
            item = changed['assets']['complete']
            item[key] = item[key]+1 if key=='bytes' else '0'*64
            with self.assertRaises(ValueError):
                delivery.check(changed)

    def test_redirects(self):
        handler = delivery.Redirects()
        req = Request(self.record['assets']['base']['url'])
        allowed = 'https://release-assets.githubusercontent.com/path?temporary=1'
        self.assertEqual(handler.redirect_request(req,None,302,'',{},allowed).full_url,allowed)
        for url in ['https://github.com.example.org/a','http://github.com/a','https://user@github.com/a']:
            with self.assertRaises(ValueError):
                handler.redirect_request(req,None,302,'',{},url)

    def test_simulated_anonymous(self):
        payload = b'local archive fixture'
        for entry in self.record['assets'].values():
            entry.update(bytes=len(payload),sha256=assets.digest(payload))
        with mock.patch.object(delivery,'check') as guard:
            opener = mock.Mock()
            opener.open.side_effect = lambda url,timeout:Response(payload)
            delivery.anonymous(self.record,opener)
            guard.assert_called_once_with(self.record)
            self.assertEqual(opener.open.call_count,5)
            for code in [401,403,404,200]:
                bad = Response(b'login page')
                bad.status = code
                opener.open.side_effect = [Response(payload),bad]
                with self.assertRaises(ValueError):
                    delivery.anonymous(self.record,opener)

    def test_coverage(self):
        root = Path('inventories')
        files = {name:pin for pin,name in (line.split('  ',1) for line in
                 (root/'complete-corresponding-source.tar.inventory').read_text().splitlines())}
        def read(name):
            if name.startswith('review/'):
                return Path(name[7:]).read_bytes()
            return b'Checksums-Sha256:\n '+b'0'*64+b' 1 part.tar.xz\n'
        changes = ['review/compare.sh','review/rebuild.py','review/rebuild.json',
                   'licences/sources/gcc-12_12.2.0-14+deb12u1.dsc',
                   'licences/sources/linux_6.1.194-1.dsc','review/relink.sh','review/busybox.sh','build/firmware.py','review/obligations.json',
                   'licences/common-licenses/LGPL-2.1','licences/notices/tini',
                   'licences/sources/glibc_2.36-9+deb12u12.dsc',
                   'licences/sources/glibc_2.36-9+deb12u14.debian.tar.xz']
        for key in changes:
            damaged = files.copy()
            del damaged[key]
            with self.assertRaisesRegex(ValueError, 'Missing'):
                assets.validate(damaged,read,'complete')
        for key in changes[-2:]:
            damaged = files.copy()
            damaged[key] = files['licences/sources/glibc_2.36-9+deb12u15.dsc']
            with self.assertRaisesRegex(ValueError,'historical component'):
                assets.validate(damaged,read,'complete')
        with self.assertRaisesRegex(ValueError,'Source part mismatch'):
            assets.validate(files,read,'complete')
        with self.assertRaisesRegex(ValueError,'acknowledgement'):
            assets.validate(files,lambda _:b'','complete')

    def test_real_archives(self):
        if not os.environ.get('ASSETS'):
            self.skipTest('Set ASSETS for full local readback')
        root = Path(os.environ['ASSETS'])
        delivery.check(delivery.describe(root))
        for layer,filename in delivery.names().items():
            with assets.tarfile.open(root/filename,'r:') as bundle:
                index = (Path('inventories')/(filename+'.inventory')).read_bytes()
                self.assertEqual(bundle.extractfile('SHA256SUMS').read(),index)
                files = {name:pin for pin,name in (line.split('  ',1) for line in index.decode().splitlines())}
                self.assertEqual(set(bundle.getnames()),set(files)|{'SHA256SUMS'})
                self.assertEqual(len(bundle.getnames()),len(files)+1)
                if layer!='offline':
                    self.assertFalse(any(key.startswith('runtime/') for key in files))
                for name,pin in files.items():
                    info = bundle.getmember(name)
                    if info.islnk():
                        self.assertEqual(files[info.linkname],pin)
                    else:
                        self.assertTrue(info.isfile())
                        self.assertEqual(assets.hashlib.file_digest(bundle.extractfile(info),'sha256').hexdigest(),pin)
                assets.validate(files,lambda n:bundle.extractfile(n).read(),layer)

    def test_profile_scope_and_retention(self):
        import guard
        guard.check_profile('base','base',self.record)
        guard.check_profile('c-dev','complete',self.record)
        for pair in [('c-dev','c-dev'),('c-dev','base'),('base','supplement'),('x','complete')]:
            with self.assertRaisesRegex(ValueError,'coverage'):
                guard.check_profile(*pair,self.record)
        with self.assertRaisesRegex(ValueError,'hold'):
            guard.release_gate(self.record)
        with self.assertRaises(ValueError):
            guard.retained([])
        verifier = mock.Mock(side_effect=[None,ValueError('old asset lost')])
        with self.assertRaisesRegex(ValueError,'lost'):
            guard.retained([self.record,copy.deepcopy(self.record)],verifier)
        self.assertEqual(verifier.call_count,2)

    def test_incorporated_input_evidence(self):
        def load(name):
            return json.loads(Path(name+'.json').read_text())
        installed = load('elf')
        archive = load('static-evidence')
        self.assertEqual({r['path']:r['sha256'] for r in installed if r['kind']=='archive'},
                         {path:v['sha256'] for path,v in archive.items()})
        self.assertEqual(len(archive),34)
        self.assertEqual(sum(len(v['members']) for v in archive.values()),4843)
        packages = {p['package']:p for p in load('packages')}
        for v in archive.values():
            p = packages[v['package']]
            self.assertEqual((v['source'],v['version'],v['notice']),
                             (p['descriptor'],p['version'],p['notice']))
        go = load('go-evidence')
        self.assertEqual(go['binary_sha256'],packages['runc']['elf'])
        self.assertEqual(set(go['inputs']),set(load('extra')))
        self.assertEqual(sum(bool(v['matching_strings']) for v in go['inputs'].values()),18)
        for v in go['inputs'].values():
            self.assertRegex(v['copyright_sha256'],r'^[0-9a-f]{64}$')

    def test_wasm_notice_and_supplement_scope(self):
        record = json.loads(Path('wasm-evidence.json').read_text())
        for layer in ('base','complete','supplement','offline'):
            inventory = (Path('inventories')/(delivery.names()[layer]+'.inventory')).read_text()
            self.assertIn(record['notice']+'  licences/emulator/rust/COPYRIGHT-library.html\n',inventory)
            if layer=='offline':
                self.assertIn(record['wasm']+'  runtime/v64/v86.wasm\n',inventory)

    def test_private_site(self):
        import guard
        import shutil
        import tempfile
        if not os.environ.get('PREVIEW'):
            self.skipTest('Set PREVIEW to verify a private generated website')
        original = Path(os.environ['PREVIEW'])
        guard.check_site(original)
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)/'copy'
            shutil.copytree(original,site)
            for key in ('base/0.bin','launch.mjs','NOTICE.txt','licences.html','packages.json'):
                file = site/key
                data = file.read_bytes()
                file.write_bytes(b'invalid')
                with self.assertRaisesRegex(ValueError,'Runtime inventory'):
                    guard.check_site(site)
                # Even a regenerated inventory must not approve different site content.
                sums = site/'SHA256SUMS'
                sums.write_text(guard.stage.inventory(site))
                with self.assertRaisesRegex(ValueError,'Unreviewed site'):
                    guard.check_site(site)
                file.write_bytes(data)
                sums.write_bytes((original/'SHA256SUMS').read_bytes())

    def test_projection_damage(self):
        import reconcile
        original = {'runtime/linux':'binary','licences/gpl':'terms'}
        base = {'licences/gpl':'terms','static':'u14'}
        dev = {'tool':'gcc'}
        complete = base | dev
        offline = original | complete
        supplement = {'static':'u14','tool':'gcc'}
        layers = [base,dev,complete,offline,supplement]
        self.assertEqual(reconcile.compare(original,layers),4)
        for i,broken in enumerate([{}, {}, {}, {}, {'tool':'gcc'}]):
            changed = layers.copy()
            changed[i] = broken
            with self.assertRaises(ValueError):
                reconcile.compare(original,changed)
        with self.assertRaisesRegex(ValueError,'Binary'):
            reconcile.compare(original,[offline,*layers[1:]])

    def test_transitive_notices(self):
        import rights
        records = json.loads(Path('copyright-lock.json').read_text())
        rights.validate(records)
        self.assertEqual(len(records),23)
        for name in records:
            damaged = records.copy()
            del damaged[name]
            with self.assertRaisesRegex(ValueError,'copyright'):
                rights.validate(damaged)
            with self.assertRaisesRegex(ValueError,'copyright'):
                rights.validate({**records,name:'0'*64})

    def test_static_rebuild_evidence(self):
        rows = json.loads(Path('rebuild.json').read_text())
        packages = {p['package']:p for p in json.loads(Path('packages.json').read_text())}
        libraries = json.loads(Path('dev.json').read_text())
        for program,package,key in [('busybox','busybox-static','u14'),('tini-static','tini','proposed')]:
            self.assertEqual(rows[program]['installed'],packages[package]['elf'])
            self.assertEqual(rows[program]['libc_dev'],libraries[key]['sha256'])
            members = rows[program]['archive_members']
            self.assertTrue(all(members[a] for a in ('libgcc.a','libgcc_eh.a','libc.a')))
        self.assertEqual(rows['tini-static']['installed'],rows['tini-static']['rebuilt'])
        self.assertNotEqual(rows['busybox']['installed'],rows['busybox']['rebuilt'])
        self.assertEqual(rows['busybox']['excluding_build_id_and_debuglink'],
                         '5501f0fada31cad04f8f9ffff481dbc54a423e58d2f36527d6e193f2202cc266')

    def test_register_scope(self):
        import guard
        rows = json.loads(Path('obligations.json').read_text())
        guard.validate_register(rows)
        for last in ([], [rows[0]], [rows[-1][:4]], [rows[-1][:4]+['opne: pending']]):
            with self.assertRaisesRegex(ValueError,'register'):
                guard.validate_register(rows[:-1]+last)
        with mock.patch.object(guard,'check'):
            with self.assertRaisesRegex(ValueError,'pending independent'):
                guard.release_gate(dict(self.record,approved=True))

    def test_dependency_coverage(self):
        from reconcile import inventory
        def load(key):
            return json.loads(Path(key+'.json').read_text())
        def projection(key):
            return inventory(Path('inventories',key+'-corresponding-source.tar.inventory').read_text())
        layers = {key:projection(key) for key in ('base','c-dev')}
        packages = {(disk,r['package']):r for r in load('packages') for disk in r['disk'].split(' + ')}
        info = load('dependencies')
        files = info['files']
        self.assertEqual(set(files),{r['layer']+'/'+r['path'] for r in load('elf')
                                     if r['kind']=='dynamic' or '.so.' in r['path']})
        providers = {(path.split('/')[0],soname) for path,row in files.items() for soname in row['soname']}
        clients = set()
        for path,row in files.items():
            disk = path.split('/')[0]
            self.assertEqual(len(row['owners']),1,path)
            owner = row['owners'][0]
            package = packages[disk,owner]
            for key in ('descriptor','notice'):
                self.assertIn(package[key],layers['c-dev' if disk=='c-dev' else 'base'])
            for dep in row['needed']:
                self.assertTrue((disk,dep) in providers or ('base',dep) in providers,(path,dep))
                if dep=='libdb-5.3.so':
                    clients.add(owner)
        self.assertEqual(clients,{'libpython3.11-stdlib','libsasl2-modules-db'})
        notices = {pin for name,pin in projection('complete').items()
                   if name.startswith(('licences/notices/','licences/c-dev/notices/'))}
        self.assertEqual(len(info['documentation']),179)
        for path,pin in info['documentation'].items():
            self.assertTrue(path.endswith('/copyright'))
            self.assertIn(pin,notices)

    def test_upstream_notices(self):
        import rights
        from reconcile import inventory
        results = json.loads(Path('upstream-notices.json').read_text())
        self.assertEqual(len(results),44)
        self.assertEqual({(name,path,pin) for name,entries in results.items() for path,pin in entries.items()},
                         set(rights.notices().values()))
        self.assertEqual(len(rights.notices()),2)
        files = inventory(Path('inventories/complete-corresponding-source.tar.inventory').read_text())
        for key in rights.notices():
            for replacement in (None,'0'*64):
                damaged = files.copy()
                if replacement:
                    damaged[key] = replacement
                else:
                    del damaged[key]
                with self.assertRaisesRegex(ValueError,'upstream NOTICE'):
                    assets.validate(damaged,lambda name:Path(name[7:]).read_bytes(),'complete')

    def test_rust_materials(self):
        import rust_terms
        import tempfile
        from reconcile import inventory
        pins = rust_terms.pins()
        self.assertEqual(set(pins),{rust_terms.PREFIX+n+'.txt'
                                   for n in [*rust_terms.FILES.values(),'file-credits']})
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder)/'wrong.tar.xz'
            archive.write_bytes(b'untrusted')
            with self.assertRaisesRegex(ValueError,'Wrong rust-src'):
                rust_terms.collect(archive)
        for prefix in ('base-corresponding-source','complete-corresponding-source',
                       'complete-offline-release','supplement-corresponding-source'):
            files = inventory(Path('inventories',prefix+'.tar.inventory').read_text())
            for key,pin in pins.items():
                self.assertEqual(files[key],pin)
                for value in (None,'0'*64):
                    bad = files.copy()
                    if value:
                        bad[key] = value
                    else:
                        del bad[key]
                    with self.assertRaisesRegex(ValueError,'Rust terms'):
                        assets.validate(bad,lambda name:Path(name[7:]).read_bytes(),'offline' if 'offline' in prefix else prefix.split('-')[0])

    def test_linked_members(self):
        import object_terms
        expected = object_terms.sources()
        entries = json.loads(Path('object-terms.json').read_text())
        self.assertEqual(set(entries),set(expected))
        self.assertEqual(len(entries),8)
        for name,row in entries.items():
            for key,value in expected[name].items():
                self.assertEqual(row[key],value)
            self.assertRegex(row['sha256'],r'^[0-9a-f]{64}$')
            if name.startswith('libgcc/soft-fp/'):
                self.assertIn('LGPL-2.1-or-later',row['terms'])
            else:
                self.assertIn('GCC-exception-3.1',row['terms'])

    def test_scoped_evidence(self):
        from reconcile import inventory
        files = inventory(Path('inventories/complete-corresponding-source.tar.inventory').read_text())
        for name in ('replacement.py','replacement.cjs','closure-evidence.json','rust-terms.json',
                     'object-terms.json','sasl-evidence.json','obligations.json','NOTICE.txt','BUILD.txt'):
            self.assertEqual(files['review/'+name],assets.digest(Path(name).read_bytes()))
        links = json.loads(Path('closure-evidence.json').read_text())
        self.assertEqual(len(links),4)
        offline = inventory(Path('inventories/complete-offline-release.tar.inventory').read_text())
        self.assertEqual(links,{'build/'+Path(k).name:v for k,v in offline.items()
                                if k.startswith('runtime/v64/') and k.endswith(('.js','.mjs'))})
        sasl = json.loads(Path('sasl-evidence.json').read_text())
        self.assertEqual(sasl['compatibility_targets'],['libntlm','libpassdss','libsrp'])
        self.assertEqual(sasl['c-dev/usr/lib/x86_64-linux-gnu/libsasl2.so.2.0.25'],
                         ['_sasl_MD5Final','_sasl_MD5Init','_sasl_MD5Update'])

    def test_private_boot_rejection(self):
        from boot_replacement import repack
        with self.assertRaisesRegex(ValueError,'Missing BusyBox'):
            repack(b'',b'')
        if os.environ.get('PREVIEW'):
            image = (Path(os.environ['PREVIEW'])/'boot.cpio').read_bytes()
            with self.assertRaisesRegex(ValueError,'private relink'):
                repack(image,b'unrelated')
            offset = image.index(b'\x7fELF')
            damaged = image[:offset]+b'!'+image[offset+1:]
            with self.assertRaisesRegex(ValueError,'Wrong original BusyBox'):
                repack(damaged,b'')

    def test_historical_reproduction(self):
        import builder_evidence as builder
        evidence = json.loads(Path('builder-evidence.json').read_text())
        exact = json.loads(Path('historical-summary.json').read_text())
        baseline = json.loads(Path('rebuild.json').read_text())
        tools = {r['package']:r['version'] for r in json.loads(Path('packages.json').read_text())}
        for package,program,revision in [('busybox-static','busybox','14'),('tini','tini-static','12')]:
            record = evidence[package]
            self.assertEqual(exact[program]['installed'],baseline[program]['installed'])
            self.assertEqual(exact[program]['rebuilt'],baseline[program]['installed'])
            self.assertEqual(exact[program]['linux-libc-dev'],record['headers']['sha256'])
            self.assertEqual(record['tools']['libc6-dev'],'2.36-9+deb12u'+revision)
            self.assertEqual(record['tools']['linux-libc-dev'],record['headers']['version'])
            for key in ('binutils-x86-64-linux-gnu','gcc-12','libgcc-12-dev'):
                self.assertEqual(record['tools'][key],tools[key])
        self.assertEqual(exact['busybox']['debug'],evidence['symbols']['sha256'])
        self.assertEqual(evidence['symbols']['producer_records'],456)
        self.assertTrue(evidence['symbols']['producer'].startswith('GNU C99 12.2.0 '))
        with self.assertRaisesRegex(ValueError,'output mismatch'):
            builder.read_toolchain(b'','tini','0'*64,'unknown')

    def test_document_preservation(self):
        import document_scan
        from reconcile import inventory
        data = json.loads(Path('document-evidence.json').read_text())
        self.assertEqual(len(data),17)
        self.assertEqual(sum(len(r['notices']) for r in data.values()),50)
        self.assertEqual(sum(len(r['signals']) for r in data.values()),264)
        for package,name in zip(('nftables','glib2.0','libuv1'),document_scan.TARGETS):
            self.assertTrue(any(k.endswith('/'+name) and 'named' in v['signals']
                                for k,v in data[package]['signals'].items()))
        for profile in ('base','c-dev','complete'):
            files = inventory(Path('inventories',profile+'-corresponding-source.tar.inventory').read_text())
            document_scan.validate(files,profile)
            for key in list(files):
                if key.endswith(('/GFDL-1.2','/GFDL-1.3','/libuv1','/libglib2.0-0')) or '/nftables_' in key:
                    with self.assertRaisesRegex(ValueError,'Missing or altered'):
                        document_scan.validate(dict(files,**{key:'0'*64}),profile)

    def test_replacement_input_checks(self):
        import disk_replacement
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            lib = root/'file'
            lib.write_bytes(b'original')
            (root/'link').symlink_to(lib)
            pin = assets.digest(lib.read_bytes())
            for path,h,data in [('file','0'*64,b'\x7fELF'),('file',pin,b'wrong'),('link',pin,b'\x7fELF')]:
                with self.assertRaisesRegex(ValueError,'Unexpected'):
                    disk_replacement.install(root,path,h,data)
            self.assertEqual(lib.read_bytes(),b'original')

    def test_tracked_projections_and_publication(self):
        import guard
        import reconcile
        count = reconcile.preflight()
        self.assertEqual(count,len(Path('inventories/complete-offline-release.tar.inventory').read_text().splitlines()))
        with self.assertRaisesRegex(ValueError,'hold pending independent review'):
            guard.publication()
        # Approving a future source correction must never authorize the published rc.2 tar.
        with mock.patch.object(guard,'release_gate'):
            with self.assertRaisesRegex(ValueError,'outside the reviewed'):
                guard.publication()

    def test_static_licence_materials(self):
        from reconcile import inventory
        files = inventory(Path('inventories/base-corresponding-source.tar.inventory').read_text())
        def read(name):
            return Path(name.removeprefix('review/')).read_bytes()
        for name,pin in assets.STATIC_TERMS.items():
            self.assertEqual(files[name],pin)
            bad = files.copy()
            bad[name] = '0'*64
            with self.assertRaisesRegex(ValueError,'(static licence|documentation input) '+name):
                assets.validate(bad,read,'base')
        notice = read('review/NOTICE.txt')
        for credit in assets.ACK:
            with self.assertRaisesRegex(ValueError,'acknowledgement'):
                assets.validate(files,lambda _:notice.replace(credit.encode(),b''),'base')

    def test_non_archive_link_scope(self):
        import link_scope
        report = json.loads(Path('link-scope.json').read_text())
        self.assertEqual(set(report['sources']),{v for row in link_scope.START.values() for v in row})
        for program in ('busybox','tini-static'):
            row = report[program]
            self.assertEqual(set(row['startup']),{'crt1.o','crti.o','crtn.o','crtbeginT.o','crtend.o'})
            for key,entry in row['startup'].items():
                self.assertEqual(entry['candidates'],link_scope.START[key])
                self.assertRegex(entry['sha256'],r'^[0-9a-f]{64}$')
            self.assertEqual({k for k,v in row['headers'].items() if v['terms']=='GCC-exception-3.1'},
                             {'stdarg.h','stdbool.h','stddef.h'} | ({'limits.h'} if program=='busybox' else set()))
        self.assertEqual(report['sources']['libgcc/crtstuff.c']['terms'],'GCC-exception-3.1')
        for p in ('csu/init.c','csu/static-reloc.c'):
            self.assertEqual(report['sources'][p]['terms'],'LGPL-2.1-or-later')
