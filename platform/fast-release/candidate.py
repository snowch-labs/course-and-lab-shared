# SPDX-License-Identifier: MIT
"""Private Fast candidate. No publisher or remote operations."""
import hashlib
import html
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import kernel_update
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"correspondence"))
import wasm_trace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAST = HERE.parent/'experiments/emulator-lz4/fast'
sys.path[:0] = [str(FAST), str(HERE.parent/'distribution')]
import assemble
import session
from source_check import screen

VERSION = '0.1.0-rc.4'
PREVIOUS = '0.1.0-rc.3'
PARENT = '69132ba410db854f4237ced83b5ba0e3f8487fc088f7a28378bbe668409f878a'
COMPLETE = 'complete-corresponding-source.tar'
OFFLINE = 'complete-offline-release.tar'
PROFILES = ('base', 'c-dev', 'complete')


def require(test, why):
    if not test:
        raise ValueError(why)


def sha(data):
    if isinstance(data, bytes):
        return hashlib.sha256(data).hexdigest()
    with data.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True)+'\n').encode()


def sums(entries):
    return ''.join(f'{sha(v)}  {k}\n' for k, v in sorted(entries.items())).encode()


def replace(data, old, new):
    require(data.count(old) == 1, 'Ambiguous input '+old[:40])
    return data.replace(old, new)


def runtime(site):
    # Verify the entire parent and experimental images before changing identity.
    staged = assemble.verified(site)
    script = session.loader(staged['/profiles.mjs']).decode()
    inventory = json.loads((FAST/'inventory.json').read_bytes())
    original = json.dumps(inventory, sort_keys=True)
    del inventory['/profiles.mjs']
    for group in ('base', 'c-dev'):
        path = '/'+group+'.json'
        m = json.loads(staged[path])
        require(m['version'] == PREVIOUS, 'Wrong intermediate')
        m['version'] = VERSION
        staged[path] = encode(m)
        inventory[path] = dict(sha256=sha(staged[path]), bytes=len(staged[path]))
    script = replace(script, original, json.dumps(inventory, sort_keys=True))
    script = replace(script, PREVIOUS, VERSION)
    staged['/profiles.mjs'] = script.encode()
    web = {p.relative_to(site).as_posix():p for p in site.rglob('*') if p.is_file()}
    web = {k:v for k,v in web.items() if not k.startswith('base/')}
    web.update({k[1:]:v for k,v in staged.items()})
    install_kernel(web, Path(os.environ['RC4_KERNEL'])/'lz4.bin')
    return web


def install_kernel(web, image):
    """Rebind just the kernel and the two profile records in the pinned Fast loader."""
    kernel_update.check(image, kernel_update.IMAGE)
    inventory = json.loads((FAST/'inventory.json').read_bytes())
    del inventory['/profiles.mjs']
    for group in ('base', 'c-dev'):
        name = group+'.json'
        inventory['/'+name] = record(web[name])
    original = json.dumps(inventory, sort_keys=True)
    previous = inventory['/linux.bin']['sha256']
    require(sha(web['linux.bin']) == previous, 'Unexpected intermediate kernel')
    web['linux.bin'] = image.read_bytes()
    inventory['/linux.bin'] = record(web['linux.bin'])
    for group in ('base', 'c-dev'):
        name = group+'.json'
        profile = json.loads(web[name])
        require(profile['files']['linux.bin'] == previous, 'Unexpected profile kernel')
        profile['files']['linux.bin'] = kernel_update.IMAGE
        web[name] = encode(profile)
        inventory['/'+name] = record(web[name])
    web['profiles.mjs'] = replace(web['profiles.mjs'].decode(), original,
                                  json.dumps(inventory, sort_keys=True)).encode()
    verify_runtime(web)


def verify_runtime(web):
    def read(k):
        value = web[k]
        return value if isinstance(value, bytes) else value.read_bytes()
    inventory = json.loads((FAST/'inventory.json').read_bytes())
    script = read('profiles.mjs').decode()
    require(sha(web['linux.bin']) == kernel_update.IMAGE, 'Kernel image drift')
    expected = dict(inventory)
    del expected['/profiles.mjs']
    for filename in ('base.json','c-dev.json','linux.bin'):
        expected['/'+filename] = record(web[filename])
    require(json.dumps(expected, sort_keys=True) in script, 'Loader inventory drift')
    for group in ('base','c-dev'):
        name = group+'.json'
        m = json.loads(read(name))
        require(m['version'] == VERSION and ('c-dev' in m) == (group=='c-dev'), name)
        require(sha(web[name]) in script, 'Unbound profile')
        for asset, pin in m['files'].items():
            require(sha(web[asset]) == pin, asset)
        # All other profile fields must reproduce the original measured inventory.
        require(m['files']['linux.bin'] == kernel_update.IMAGE, 'Wrong profile kernel')
        m['files']['linux.bin'] = inventory['/linux.bin']['sha256']
        m['version'] = PREVIOUS
        require(sha(encode(m)) == inventory['/'+name]['sha256'], 'Profile drift')
        disk = m[group]
        keys = {k for k in web if k.startswith(group+'/')}
        require(keys == {f'{group}/{i}.bin' for i in range(len(disk['parts']))}, 'Disk layout')
        for i, pin in enumerate(disk['parts']):
            part = read(f'{group}/{i}.bin')
            require(sha(part) == pin and len(part) == min(m['chunk'],disk['size']-i*m['chunk']), 'Disk block')
    packs = {k[1:]:v['sha256'] for k,v in inventory.items() if k.startswith('/packs/')}
    require(packs == {k:sha(v) for k,v in web.items() if k.startswith('packs/')}, 'Pack drift')


def inputs():
    paths = (HERE/'files.txt').read_text().splitlines()
    require(paths == sorted(set(paths)), 'Duplicate or unsorted inputs')
    for k in paths:
        require(k.startswith(('platform/experiments/', 'platform/fast-release/')) and
                (ROOT/k).resolve() == ROOT/k and '..' not in Path(k).parts, k)
    screen(ROOT, paths)
    return {'fast/'+k:ROOT/k for k in paths}


EMULATOR = 'licences/emulator/manifest.json'
RUST_NOTICE = 'licences/emulator/rust/COPYRIGHT-library.html'
CONTACT = 'chsnow123@gmail.com'


def record(data):
    return dict(bytes=len(data) if isinstance(data,bytes) else data.stat().st_size,sha256=sha(data))


def check_emulator(web, manifest):
    names = {'v86.wasm','libv86.mjs','seabios.bin','vgabios.bin'}
    require(manifest['outputs']=={k:record(web[k]) for k in names}, 'Stale emulator output')
    for name, value in manifest['firmware'].items():
        require(sha(web[name])==value['sha256'], 'Firmware drift')


def emulator(items, web):
    before = items['parent/'+EMULATOR] = items[EMULATOR]
    require(sha(before)==sha(web[EMULATOR]), 'Parent emulator mismatch')
    m = json.loads(before)
    m['toolchain']['rust']['checked'] = (
        'build.sh checks the Rust version. The supplied rust-src archive contains '
        'library/Cargo.lock and vendored sources for the standard library dependencies.'
    )
    for k in ('v86-bochs-vga.js','v86-e1000.js','v86-ne2k.js'):
        require(k not in web, 'Unexpected peripheral output')
        del m['outputs'][k]
    m['outputs']['v86.wasm'] = record(web['v86.wasm'])
    m['outputs_note'] = ('Browser Linux '+VERSION+' distributed emulator files. Parent build outputs '
                         'and unused peripheral records are preserved under parent/ in source. '
                         'Apply kernel-startup/threshold.py and emulator-lz4/opcode/index.py index '
                         'after the parent patches. See BUILD.txt.')
    check_emulator(web,m)
    items[EMULATOR] = web[EMULATOR] = encode(m)
    web['terms.sha256'] = replace(web['terms.sha256'].read_text(),sha(before)+'  '+EMULATOR,
                                  sha(web[EMULATOR])+'  '+EMULATOR).encode()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for k in (EMULATOR, RUST_NOTICE, 'v86.wasm'):
            (root/k).parent.mkdir(parents=True,exist_ok=True)
            data = web[k]
            (root/k).write_bytes(data if isinstance(data,bytes) else data.read_bytes())
        current = wasm_trace.evidence(root)
    parent = json.loads(items['review/wasm-evidence.json'])
    require(current==dict(parent, wasm=sha(web['v86.wasm'])), 'Unexpected Wasm linkage')
    items['fast-evidence/wasm-evidence.json'] = encode(current)


def materials(parent, helpers, web):
    require(sha(parent) == PARENT, 'Wrong parent complete source')
    with tarfile.open(parent,'r:') as tar:
        items = {m.name:tar.extractfile(m).read() for m in tar}
    require(items.pop('SHA256SUMS') == sums(items), 'Parent inventory')
    items.update(inputs())
    emulator(items,web)
    items['parent/BUILD.txt'] = items['BUILD.txt']
    items['parent/NOTICE.txt'] = items['NOTICE.txt']
    items['parent/INIT-NOTICES.txt'] = items['INIT-NOTICES.txt']
    items['parent/obligations.json'] = items['obligations.json']
    items['parent/packages.json'] = items['packages.json']
    notice = (HERE/'NOTICE.txt').read_bytes() + b'\n'
    parent_notice = items['NOTICE.txt'].decode()
    notice += parent_notice[parent_notice.index('Interactive Bash'):].encode()
    from images import PINS
    for kind in ('init','setup'):
        path = helpers/kind
        for name, pin in zip(('helper','members.txt','NOTICE'), PINS[kind], strict=True):
            require(sha(path/name) == pin, 'Modified helper '+kind)
        for name in ('helper.c','init.map','init.d','NOTICE','members.txt'):
            items['fast-evidence/'+kind+'/'+name] = (path/name).read_bytes()
    for record in (HERE/'evidence.sha256').read_text().splitlines():
        expected, name = record.split('  ')
        require(sha(items['fast-evidence/'+name]) == expected, name)
    kernel = Path(os.environ['RC4_KERNEL'])/'lz4.config'
    items['fast-evidence/linux.config'] = kernel.read_bytes()
    kernel_update.check_config(items['fast-evidence/linux.config'])
    items['fast-evidence/profile-pins.json'] = encode({k:sha(web[k]) for k in
        ('profiles.mjs','base.json','c-dev.json','linux.bin','boot.cpio','v86.wasm')})
    rows = json.loads(items['packages.json'])
    previous, = [row for row in rows if row['disk']=='kernel']
    previous.update(package='linux (custom bzImage)', descriptor='licences/sources/linux_6.1.195-1.dsc',
                    sha256=sha(web['linux.bin']), config='fast-evidence/linux.config',
                    patch='fast/platform/fast-release/virtio-split.patch')
    previous.pop('incorporated')
    obligations = json.loads(items['obligations.json'])
    obligations.update(version=VERSION, approved=False)
    obligations['materials'].update({
        'kmod':'GPLv3 combined tools and LGPLv3 internal library and helpers. Preserve OpenSSL 3 Apache-2.0 terms. See NOTICE.txt and the relink script.',
        'compiler runtime':'Use source-backed GPLv3 for compatible combinations. Preserve component-specific GCC, soft-fp and LLVM permissions. See NOTICE.txt.',
        'kernel':'Linux 6.1.195-1, GPL-2.0-only with file exceptions. LZ4, no modules or io_uring. Include virtio-split.patch and kernel_update.py.',
        'init and supervisor':'MIT and musl 1.2.3. Retain INIT-NOTICES.txt, SETUP-NOTICES.txt and all build inputs.',
        'emulator changes':'Indexed opcode lookup and threshold overrides. Retain the patches, source export and build scripts.'
    })
    for k, v in {
        'NOTICE.txt':notice, 'BUILD.txt':(HERE/'BUILD.txt').read_bytes(),
        'packages.json':encode(rows), 'obligations.json':encode(obligations),
        'INIT-NOTICES.txt':items['fast-evidence/init/NOTICE']+b'\n'+items['parent/INIT-NOTICES.txt'],
        'SETUP-NOTICES.txt':items['fast-evidence/setup/NOTICE'],
    }.items():
        web[k] = items[k] = v
    return items


def subset(items, profile):
    require(profile in PROFILES, profile)
    chosen = {k:v for k,v in items.items() if profile=='complete' or
              (profile=='c-dev') == k.startswith('licences/c-dev/')}
    rows = [r for r in json.loads(items['packages.json']) if profile=='complete' or
            (profile=='c-dev') == (r['disk']=='c-dev')]
    chosen['packages.json'] = encode(rows)
    chosen['libraries.json'] = encode({k:v for k,v in json.loads(items['libraries.json']).items()
                                      if profile in (k,'complete')})
    if profile=='c-dev':
        chosen.update({k:items[k] for k in ('NOTICE.txt','BUILD.txt','LICENSE')})
        chosen['REQUIRES-BASE.txt'] = ('Requires base-corresponding-source.tar '+VERSION+' in a separate directory.\n').encode()
    for row in rows:
        for key in ('descriptor','notice'):
            require(row[key] in chosen or (profile=='c-dev' and row[key] in items), row[key])
    return chosen


def page(web, sources, offline):
    links = []
    for k,path in sorted(sources.items()):
        if offline and k != COMPLETE:
            continue
        label = {'base':'Base','c-dev':'C supplement (requires base)','complete':'Complete (both profiles)'}[k.split('-corresponding')[0]]
        links.append(f'<p><a download href="../sources/{k}">{label} source</a> · {path.stat().st_size} bytes · SHA-256 <code>{sha(path)}</code></p>')
    web['index.html'] = (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Browser Linux {VERSION}</title>'
        f'<h1>Browser Linux {VERSION} · offline release candidate</h1>'
        '<a href="terms.html">Licences, build instructions and corresponding source</a>'
        ' · <a href="packages.json">Packages</a> · <a href="BUILD.txt">Build and extraction</a>'
        ' · <a href="INIT-NOTICES.txt">Init</a> · <a href="SETUP-NOTICES.txt">Setup</a>'
        + ''.join(links) + '<pre>' + html.escape(web['NOTICE.txt'].decode()) + '</pre></html>').encode()
    require(CONTACT.encode() in web['NOTICE.txt'] and CONTACT.encode() in web['index.html'],
            'Missing reporting route')
    web.pop('SHA256SUMS',None)
    web['SHA256SUMS'] = sums(web)


def pack(path, entries):
    """Use deterministic GNU tar and backward links only to byte-identical files."""
    files = dict(entries, SHA256SUMS=sums(entries))
    seen = {}
    with path.open('wb') as sink, tarfile.open(fileobj=sink, mode='w', format=tarfile.GNU_FORMAT) as tar:
        for key, value in sorted(files.items()):
            member = tarfile.TarInfo(key)
            pin = sha(value)
            if pin in seen and len(seen[pin].encode()) <= 100:
                member.type = tarfile.LNKTYPE
                member.linkname = seen[pin]
                tar.addfile(member)
            else:
                seen[pin] = key
                member.size = len(value) if isinstance(value,bytes) else value.stat().st_size
                with io.BytesIO(value) if isinstance(value,bytes) else value.open('rb') as stream:
                    tar.addfile(member,stream)
    check_archive(path)


def check_archive(path):
    seen = {}
    with tarfile.open(path,'r:') as tar:
        for m in tar:
            require(m.name not in seen and not Path(m.name).is_absolute() and
                    '..' not in Path(m.name).parts and (m.isfile() or
                    (m.islnk() and m.linkname in seen)), 'Invalid member '+m.name)
            seen[m.name] = hashlib.file_digest(tar.extractfile(m),'sha256').hexdigest()
        seen.pop('SHA256SUMS')
        expected = ''.join(f'{v}  {k}\n' for k,v in sorted(seen.items()))
        require(tar.extractfile('SHA256SUMS').read() == expected.encode(), 'Damaged archive')
    return seen


def build(site, parent, helpers, output):
    web = runtime(site)
    items = materials(parent, helpers, web)
    sources = {}
    for profile in PROFILES:
        name = profile+'-corresponding-source.tar'
        path = sources[name] = output(name)
        pack(path, subset(items, profile))
        print(name,path.stat().st_size,sha(path),flush=True)
    del items
    offline = web.copy()
    page(offline, sources, True)
    contents = {'site/'+k:v for k,v in offline.items()}
    contents['sources/'+COMPLETE] = sources[COMPLETE]
    archive = output(OFFLINE)
    pack(archive,contents)
    print(OFFLINE,archive.stat().st_size,sha(archive),flush=True)
    inventory = sums(dict(sources, **{OFFLINE:archive}))
    output('SHA256SUMS').write_bytes(inventory)
    pin = sha(inventory)
    output('output.sha256').write_text(pin+'\n')
    page(web, sources, False)
    print('Candidate inventory',pin,flush=True)
    return web,sources,pin


if __name__ == '__main__':
    os.umask(0o077)
    dest = Path(sys.argv[1]).resolve()
    require(not dest.is_relative_to(ROOT), 'Use private scratch outside the checkout')
    dest.mkdir(mode=0o700)
    def allocate(name):
        path = dest/name
        path.touch(exist_ok=False)
        return path
    _,_,actual = build(*(Path(os.environ[k]) for k in ('SITE','PARENT','HELPERS')),allocate)
    require(actual == (HERE/'output.sha256').read_text().strip(), 'Unreviewed candidate')
