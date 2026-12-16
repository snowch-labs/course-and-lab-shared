"""Deterministic local review archives. No network or writing to the original release."""
import hashlib
import io
import json
import rust_terms
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import rights
import document_scan
from inventory import PIN, fingerprint

HERE = Path(__file__).resolve().parent
REV = '0937c5bde65f49e890de740040a76f2d5d80faea'
LAYERS = ['base','c-dev','complete','offline','supplement']
FOLLOWUP = ['link_scope.py','link-scope.json','builder_evidence.py','builder-evidence.json','disk_replacement.cjs','disk_replacement.py',
            'document_scan.py','document-evidence.json','historical-summary.json',
            'boot_replacement.py','boot_replacement.cjs']
REVIEW = FOLLOWUP + ['sasl_check.py','sasl-evidence.json','rust_terms.py','rust-terms.json','object_terms.py','object-terms.json',
          'replacement.py','replacement.cjs','closure_check.py','closure-evidence.json',
          'scan_notices.py','scan_dependencies.py','upstream-notices.json','dependencies.json','ASSESSMENT.md',
          'compare.sh','rebuild.py','rebuild.json','archive-inventory.sha256','rights.py','copyright-lock.json','static-evidence.json','go-evidence.json',
          'wasm-evidence.json','attribution.json','RETENTION.md','historic.json','extra.json','dev.json','history.py','dev.py','extras.py','relink.sh','busybox.sh',
          'packages.json','obligations.json','elf.json','inventory.py','scan.py','assets.py','NOTICE.txt','BUILD.txt','delivery.py','launch.mjs']
STATIC_TERMS = {
    'licences/common-licenses/GPL-2': '8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643',
    'licences/common-licenses/GPL-3': '3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986',
    'licences/common-licenses/LGPL-2.1': 'dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551',
    'licences/notices/libc6': '40c7e1f2118531f038ca22999bd976901254e1bc5cd1b0f0211bdd064c599987',
    'licences/notices/tini': '9ca2a5573a28634de8972806ef43634c8718d17eb58fb2d820c1f29f8c5a4267',
    'licences/notices/libgcc-s1': 'da8191658b3452ce9caf31638ba61dab31a38c619fa39df119812e050f592fd3',
    'licences/notices/busybox-static': '336d995e819d3a7a3fdbf3f5041c07094f75ee849acb3bb742b7503d45786329',
}
ACK = ('BusyBox in boot.cpio uses static glibc 2.36-9+deb12u14.',
       'tini-static uses static glibc 2.36-9+deb12u12.',
       'The GNU C Library and its use are covered by GNU LGPL 2.1 or later',
       'GCC Runtime Library Exception 3.1 appear',
       'derived from the RSA Data Security, Inc. MD5 Message-Digest Algorithm.',
       'Kungliga Tekniska Högskolan and its contributors.',
       'NetBSD Foundation, Inc. and its contributors.', 'developed by Bill Paul.',
       'Computing Services at Carnegie Mellon University (http://www.cmu.edu/computing/).')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def source_tree(repo):
    dirs = ['.cargo','Cargo.toml','LICENSE','LICENSE.MIT','Makefile','Readme.md','package-lock.json',
            'package.json','src','lib','gen','third_party','tests/devices/acpi_tables.js','tools','tsconfig.json','v86.d.ts']
    names = subprocess.check_output(['git','-C',repo,'ls-tree','-r','--name-only',REV,'--',*dirs],text=True)
    if any('cuda' in name.lower() for name in names.splitlines()):
        raise ValueError('Excluded path')
    return subprocess.check_output(['git','-C',repo,'archive','--format=tar',REV,'--',*dirs])


def validate(files, data, layer):
    def require(name):
        if name not in files:
            raise ValueError('Missing '+name)
    for name in ('review/obligations.json','review/packages.json','review/NOTICE.txt','build/LICENSE'):
        require(name)
    if any(s.encode() not in data('review/NOTICE.txt') for s in ACK):
        raise ValueError('Required acknowledgement missing')
    for label in FOLLOWUP:
        path = 'review/'+label
        if files.get(path)!=digest((HERE/label).read_bytes()):
            raise ValueError('Missing or altered review material '+path)
    document_scan.validate(files,layer)
    if layer!='c-dev':
        rights.validate(files)
        for name,pin in STATIC_TERMS.items():
            if files.get(name)!=pin:
                raise ValueError('Missing or altered static licence '+name)
        for path,pin in rust_terms.pins().items():
            if files.get(path)!=pin:
                raise ValueError('Missing or changed Rust terms '+path)
        for name,(_,_,pin) in rights.notices().items():
            if files.get(name)!=pin:
                raise ValueError('Missing or changed upstream NOTICE '+name)
        for record in ('dependencies.json','upstream-notices.json','ASSESSMENT.md'):
            require('review/'+record)
        for name in ('review/replacement.py','review/replacement.cjs','review/object-terms.json',
                     'review/closure-evidence.json','review/rust-terms.json','review/compare.sh','review/rebuild.py','review/rebuild.json','review/archive-inventory.sha256',
                     'review/rights.py','review/copyright-lock.json','review/go-evidence.json',
                     'review/static-evidence.json','review/wasm-evidence.json','review/attribution.json',
                     'review/relink.sh','review/busybox.sh','review/dev.py','review/history.py','review/BUILD.txt','review/v64-source.tar',
                     'licences/emulator/seabios/seabios.config','licences/emulator/seabios/seabios-debug.config',
                     'build/firmware.py','licences/common-licenses/LGPL-2.1','licences/common-licenses/GPL-2'):
            require(name)
        for revision in ('12','14'):
            require(f'licences/sources/glibc_2.36-9+deb12u{revision}.dsc')
    if layer in ('complete','offline','c-dev'):
        require('licences/c-dev/packages.csv')
    if layer!='supplement':
        for row in json.loads(data('review/packages.json')):
            if (layer=='base' and row['disk']=='c-dev') or (layer=='c-dev' and row['disk']!='c-dev'):
                continue
            require(row['descriptor'])
            require(row['notice'])
    if layer!='c-dev':
        for record in ('historic.json','extra.json'):
            doc = json.loads((HERE/record).read_text())
            records = doc.get('files',doc)
            for parts in records.values():
                for item in parts:
                    key = 'licences/sources/'+Path(item['path']).name
                    if files.get(key)!=item['sha256']:
                        raise ValueError('Missing or altered historical component '+key)
    if layer in ('complete','base','offline'):
        require('licences/sources/linux_6.1.194-1.dsc')
        require('licences/sources/gcc-12_12.2.0-14+deb12u1.dsc')
    for name in list(files):
        if not name.endswith('.dsc'):
            continue
        block = data(name).decode().split('Checksums-Sha256:\n')[-1]
        items = re.findall(r'^ ([0-9a-f]{64}) +\d+ (\S+)$',block,re.M)
        if not items:
            raise ValueError('Missing descriptor parts '+name)
        for pin, filename in items:
            key = str(Path(name).with_name(filename))
            if files.get(key)!=pin:
                raise ValueError('Source part mismatch '+key)


def build(archive, work, repo, out, layers=LAYERS):
    if fingerprint(archive)!=PIN:
        raise ValueError('Unexpected archive')
    out.mkdir(exist_ok=True)
    addition = {'review/'+p:(HERE/p).read_bytes() for p in REVIEW}
    addition.update(rights.collect(work))
    addition.update(rust_terms.collect(work/'rust-src-1.97.0.tar.xz'))
    addition['review/v64-source.tar'] = source_tree(repo)
    if digest(addition['review/v64-source.tar']) != '598bba2e87ab53733704e8b672c33e20f8554c6f38c69767f4359f73cc756a83':
        raise ValueError('Unrecognised source export')
    for name in ['profiles/stage.py','profiles/rc2.lock.json','c-dev/site_export.py','distribution/rc2/SHA256SUMS']:
        addition['review/'+name] = (HERE.parent/name).read_bytes()
    for lock in ['historic.json','extra.json']:
        records = json.loads(addition['review/'+lock])
        if lock=='historic.json':
            records = records['files']
        for parts in records.values():
            for part in parts:
                name = Path(part['path']).name
                value = (work/name).read_bytes()
                if len(value)!=part['size'] or digest(value)!=part['sha256']:
                    raise ValueError(name)
                addition['licences/sources/'+name] = value
    with tarfile.open(archive,'r:') as tar:
        original = {name:pin for pin,name in (line.split('  ',1) for line in
                    tar.extractfile('SHA256SUMS').read().decode().splitlines())}
        def data(name):
            return addition[name] if name in addition else tar.extractfile(name).read()
        addition.update(rights.upstream(data))
        for name in addition.keys() & original.keys():
            if digest(addition[name])!=original[name]:
                raise ValueError('Conflicting source '+name)
        for layer in layers:
            if layer not in LAYERS:
                raise ValueError(layer)
            entries = {}
            for name,pin in original.items():
                if name.startswith('runtime/') and layer!='offline':
                    continue
                if name=='index.html' and layer!='offline':
                    continue
                if layer in ('supplement','base') and name.startswith('licences/c-dev/'):
                    continue
                if layer=='supplement' and name.startswith('licences/sources/'):
                    continue
                if layer=='c-dev' and name.startswith('licences/') and not name.startswith('licences/c-dev/'):
                    continue
                entries[name] = pin
            for name,value in addition.items():
                if layer!='c-dev' or name.startswith('review/'):
                    entries[name] = digest(value)
            validate(entries,data,layer)
            filename = 'complete-offline-release.tar' if layer=='offline' else layer+'-corresponding-source.tar'
            path = out/filename
            seen = {}
            def append(name,value,mode=0o644):
                item = tarfile.TarInfo(name)
                item.mode = mode
                ident = (digest(value),mode)
                if ident in seen:
                    item.type = tarfile.LNKTYPE
                    item.linkname = seen[ident]
                    dest.addfile(item)
                else:
                    item.size = len(value)
                    dest.addfile(item,io.BytesIO(value))
                    seen[ident] = name
            with tarfile.open(path,'x:',format=tarfile.PAX_FORMAT) as dest:
                for name,pin in sorted(entries.items()):
                    raw = data(name)
                    if digest(raw)!=pin:
                        raise ValueError(name)
                    mode = 0o755 if name.endswith('.sh') else 0o644
                    append(name,raw,mode)
                lines = ''.join(f'{pin}  {name}\n' for name,pin in sorted(entries.items()))
                append('SHA256SUMS',lines.encode())
            print(filename,path.stat().st_size,fingerprint(path),len(entries),len(seen)-1,flush=True)
            (out/(filename+'.inventory')).write_text(lines)
    sums = ''.join(f'{fingerprint(p)}  {p.name}\n' for p in sorted(out.glob('*.tar')))
    (out/'SHA256SUMS').write_text(sums)


if __name__=='__main__':
    build(*map(Path,sys.argv[1:5]),layers=sys.argv[5:] or LAYERS)
