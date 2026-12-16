"""Assemble and read back both production profiles. No upload path."""
import hashlib
import html
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile

import libraries
import recipe
import refresh

HERE = Path(__file__).resolve().parent
PLATFORM = HERE.parents[1]
GUEST = PLATFORM/'experiments/musl-boot/debian'
REVIEW = PLATFORM/'correspondence'
VERSION = '0.1.0-rc.3'
OLD = '0.1.0-rc.2'
SOURCE = 'ae3a7ceffeb1a70bf0828da0d6e9c87d7a98b9f3c986d64a24cc417d63043dca'
SUPPLEMENT = '0187cf5e34312c6d944f2559d9a13bbfa850eda4b37fa14c53b854a3c6357971'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    if isinstance(value, bytes):
        return hashlib.sha256(value).hexdigest()
    with value.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()


def files(root):
    result = {}
    for path in sorted(root.rglob('*')):
        require(not path.is_symlink(), str(path))
        if path.is_file():
            result[path.relative_to(root).as_posix()] = path
    return result


def sums(entries):
    return ''.join(f'{digest(v)}  {k}\n' for k,v in sorted(entries.items())).encode()


def pack(path, items):
    # Only ever use backward hard links to files with the same full digest.
    pins = {k:digest(v) for k,v in items.items()}
    entries = dict(items, SHA256SUMS=''.join(f'{v}  {k}\n' for k,v in sorted(pins.items())).encode())
    links = {}
    with tarfile.open(path,'x',format=tarfile.GNU_FORMAT) as out:
        for name,value in sorted(entries.items()):
            item = tarfile.TarInfo(name)
            pin = pins[name] if name in pins else digest(value)
            if pin in links and len(links[pin].encode()) <= 100:
                item.type = tarfile.LNKTYPE
                item.linkname = links[pin]
                out.addfile(item)
            else:
                links[pin] = name
                item.size = len(value) if isinstance(value,bytes) else value.stat().st_size
                with io.BytesIO(value) if isinstance(value,bytes) else value.open('rb') as stream:
                    out.addfile(item,stream)
    pins['SHA256SUMS'] = digest(entries['SHA256SUMS'])
    with tarfile.open(path,'r:') as archive:
        seen = {}
        for item in archive:
            require(item.name in pins and item.name not in seen, item.name)
            if item.islnk():
                require(seen.get(item.linkname)==pins[item.name], item.name)
            else:
                require(item.isfile() and hashlib.file_digest(archive.extractfile(item),'sha256').hexdigest()
                        ==pins[item.name], item.name)
            seen[item.name] = pins[item.name]
        require(seen==pins, 'Incomplete archive')
    print(path.name, path.stat().st_size, digest(path), flush=True)


def descriptor(items, name, read):
    data = read(name)
    items[name] = data
    parts = re.findall(rb'^ ([0-9a-f]{64}) +(\d+) +(\S+)$',data,re.M)
    require(parts and any(b'.orig.' in p or b'.tar.' in p for _,_,p in parts), name)
    for pin,size,part in parts:
        path = str(Path(name).with_name(part.decode()))
        value = read(path)
        require(len(value)==int(size) and digest(value)==pin.decode(), path)
        items[path] = value


def packages():
    rows = []
    for row in json.loads((REVIEW/'packages.json').read_bytes()):
        if row['disk'] not in ('kernel','base','c-dev') or row['package']=='busybox':
            continue
        if row['package']=='tini':
            for key in ('static','elf','installed'):
                del row[key]
            row['installed'] = 'usr/bin/tini'
        refresh.update_record(row)
        rows.append(row)
    lock = json.loads((GUEST/'inputs.json').read_bytes())
    for name,entry in lock['packages'].items():
        dsc, = [Path(p['path']).name for p in lock['sources'][entry['source']] if p['path'].endswith('.dsc')]
        rows.append(dict(entry, disk='base', package=name, descriptor='sources/'+dsc,
                         notice='notices/'+name))
    return rows


def library_terms(items):
    # The short labels in these Debian notices omit the minor version.
    require(b'libacl and libattr (LGPL 2.1 or later for applicable library files)'
            in items['NOTICE.txt'], 'Incorrect library notice')
    for name in ('libacl1','libattr1'):
        grant = items['notices/'+name]
        require(b'either version 2.1 of the License, or' in grant and
                b'(at your option) any later version.' in grant, 'Review upstream grant '+name)


def validate(rows, items):
    checked = set()
    for row in rows:
        require('busybox' not in row['package'] and 'tini-static' not in row.get('installed',''),
                'Removed component')
        require(row['notice'] in items and row['descriptor'] in items, row['package'])
        if row['descriptor'] not in checked:
            descriptor({},row['descriptor'],items.__getitem__)
            checked.add(row['descriptor'])
    require(rows==packages(), 'Wrong package coverage')
    library_terms(items)
    for name in ['sources/musl_1.2.3.orig.tar.gz','INIT-NOTICES.txt','review/v64-source.tar',
                 'licences/sources/linux_6.1.195-1.dsc','licences/common-licenses/GPL-2',
                 'sources/zstd.patch','licences/emulator/Zstandard-LICENSE',
                 'licences/common-licenses/LGPL-2.1','licences/common-licenses/GPL-3',
                 'licences/emulator/seabios/seabios-rel-1.16.2.tar.gz','NOTICE.txt','BUILD.txt']:
        require(name in items, name)


def materials(original, supplement, rust, disk=None, cache=None):
    require(digest(original)==SOURCE and digest(supplement)==SUPPLEMENT,'Source input mismatch')
    rows = packages()
    items = {}
    with tarfile.open(original,'r:') as archive:
        def read(name):
            return archive.extractfile(name).read()
        for name in archive.getnames():
            if name.startswith(('build/','licences/common-licenses/','licences/emulator/',
                                'licences/incorporated/rust-')) or name in (
                    'review/v64-source.tar','review/object-terms.json','review/rust-terms.json',
                    'review/static-evidence.json','review/wasm-evidence.json'):
                items[name] = read(name)
        for row in rows:
            if row['package'] in (refresh.KERNEL,refresh.HEADERS):
                items[row['notice']] = (disk/row['package']).read_bytes()
                require(digest(items[row['notice']])==refresh.NOTICE,'Changed Linux terms')
                descriptor(items,row['descriptor'],lambda key: (cache/Path(key).name).read_bytes())
            elif row['descriptor'].startswith('licences/'):
                items[row['notice']] = read(row['notice'])
                if row['descriptor'] not in items:
                    descriptor(items,row['descriptor'],read)
    # Both standalone and supplemental archives retain conventional .dsc layout.
    descriptor(items,'licences/sources/linux_6.1.195-1.dsc',lambda key: (cache/Path(key).name).read_bytes())
    for filename,pin in refresh.PINS.items():
        if filename.endswith('.deb'):
            continue
        require(digest(items['licences/sources/'+filename])==pin,filename)
    items['sources/zstd.patch'] = (cache/'zstd.patch').read_bytes()
    require(digest(items['sources/zstd.patch'])==refresh.FIX,'Changed Zstandard fix')
    with tarfile.open(fileobj=io.BytesIO(items['review/v64-source.tar'])) as tar:
        require(items['licences/emulator/Zstandard-LICENSE']==tar.extractfile('lib/zstd/LICENSE').read(),
                'Changed Zstandard licence')
    key = 'licences/emulator/manifest.json'
    manifest = json.loads(items[key])
    manifest['outputs']['v86.wasm'] = dict(sha256=refresh.WASM,bytes=(disk/'refreshed/v86.wasm').stat().st_size)
    manifest['patches']['zstd.patch'] = refresh.FIX
    manifest['toolchain']['node'] = json.loads((HERE/'node.json').read_text())
    items[key] = encode(manifest)
    evidence = 'review/wasm-evidence.json'
    items[evidence] = encode(dict(json.loads(items[evidence]),wasm=refresh.WASM))
    with tarfile.open(supplement,'r:') as archive:
        for name in archive.getnames():
            if name=='SHA256SUMS':
                continue
            key = 'recipe/'+name if name.startswith('platform/') else name
            items[key] = archive.extractfile(name).read()
    require(digest(rust)=='f2530acd6b4da25a21151e3560d908b31f082edd6968f96d2682c8c2c15c66b7',
            'Unverified Rust source')
    items['sources/rust-src-1.97.0.tar.xz'] = rust
    items['INIT-NOTICES.txt'] = items['notices/INIT-NOTICES.txt']
    for name in ('NOTICE.txt','BUILD.txt','obligations.json'):
        items[name] = (HERE/name).read_bytes()
    for name,path in recipe.inputs().items():
        key = 'recipe/'+name
        data = path.read_bytes()
        require(items.get(key,data)==data, 'Conflicting build recipe '+name)
        items[key] = data
    require(items['recipe/LICENSE']==items['LICENSE'], 'Project licence mismatch')
    validate(rows,items)
    return items,rows


def promote(web, site):
    shutil.copytree(web,site)
    loader = (site/'profiles.mjs').read_text()
    require(loader.count(OLD)==1,'Unexpected loader')
    for name in ('base','c-dev'):
        path = site/(name+'.json')
        pin = digest(path)
        manifest = json.loads(path.read_bytes())
        require(manifest['version']==OLD and loader.count(pin)==1,'Unexpected manifest')
        manifest['version'] = VERSION
        path.write_bytes(encode(manifest))
        loader = loader.replace(pin,digest(path))
    (site/'profiles.mjs').write_text(loader.replace(OLD,VERSION))


def build(original, disk, rust, out, cache):
    out.mkdir()
    site = out/'site'
    refresh.inputs(cache)
    refresh.verify(disk/'refreshed')
    promote(disk/'refreshed',site)
    items,rows = materials(original,disk/'new-sources.tar',rust,disk,cache)
    for key,value in items.items():
        if key.startswith(('licences/common-licenses/','licences/emulator/','licences/incorporated/',
                           'licences/notices/','licences/c-dev/notices/','notices/','common-licenses/')) or key in (
                               'NOTICE.txt','BUILD.txt','LICENSE','obligations.json'):
            if key.endswith(('.tar.gz','.tar.xz')):
                continue
            path = site/key
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(value)
    sys.path.insert(0,str(REVIEW))
    import wasm_trace
    require(wasm_trace.evidence(site)==json.loads(items['review/wasm-evidence.json']),
            'Changed Rust library or notice coverage')
    (site/'packages.json').write_bytes(encode(rows))
    clients = libraries.records(site)
    (site/'libraries.json').write_bytes(encode(clients))
    terms = ''.join(f'<li><a href="{name}">{name}</a></li>' for name in files(site)
                    if name.startswith(('licences/','notices/','common-licenses/')))
    (site/'terms.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8">'
        '<title>Copyright and licence texts</title><h1>Copyright and licence texts</h1>'
        '<a href="BUILD.txt">Build and extraction instructions</a> · '
        '<a href="index.html">Corresponding source downloads</a> · '
        '<a href="NOTICE.txt">Acknowledgements</a> · <a href="LICENSE">Project MIT licence</a>'
        '<ul>'+terms+'</ul></html>')
    (site/'terms.sha256').write_bytes(sums({k:v for k,v in files(site).items()
                                           if k.startswith(('licences/','notices/','common-licenses/'))}))
    sources = out/'sources'
    sources.mkdir()
    links = []
    for profile in ('base','c-dev','complete'):
        subset = {k:v for k,v in items.items() if (profile=='complete' or
                  (profile=='c-dev')==k.startswith('licences/c-dev/'))}
        selected = [r for r in rows if profile=='complete' or (profile=='c-dev')==(r['disk']=='c-dev')]
        subset['packages.json'] = encode(selected)
        subset['libraries.json'] = encode({k:v for k,v in clients.items()
                                           if profile in ('complete',k)})
        if profile=='c-dev':
            subset.update({k:items[k] for k in ('NOTICE.txt','BUILD.txt')})
            subset['REQUIRES-BASE.txt'] = b'Also obtain base-corresponding-source.tar for this version.\n'
        path = sources/(profile+'-corresponding-source.tar')
        pack(path,subset)
        label = {'base':'Base Linux','c-dev':'C supplement (requires base)','complete':'Complete C and base'}[profile]
        links.append(f'<p><a download href="../sources/{path.name}">{label} source</a> '
                     f'{path.stat().st_size} bytes, SHA-256 <code>{digest(path)}</code></p>')
    external = ('<p><a href="../SHA256SUMS">Outer release inventory</a> · '
                '<a href="../output.sha256">Inventory SHA-256</a>. '
                'Compare with the independently reviewed release record before use.</p>')
    (site/'index.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8">'
        f'<title>Browser Linux {VERSION}</title><h1>Browser Linux {VERSION} • private review</h1>'
        '<a href="terms.html">Licences, build instructions and corresponding source</a> · '
        '<a href="BUILD.txt">Build and extraction</a> · <a href="packages.json">Packages</a> · '
        '<a href="libraries.json">Library use by program</a> · '
        '<a href="terms.sha256">Terms inventory</a> · '
        '<a href="mailto:chsnow123@gmail.com">Report a licence concern or request source</a>'
        +external+''.join(links)+
        '<pre>'+html.escape(items['NOTICE.txt'].decode())+'</pre></html>\n')
    (site/'SHA256SUMS').write_bytes(sums(files(site)))
    # Include one standalone source tar, never a second copy of its subsets.
    offline = {'site/'+k:v for k,v in files(site).items() if k!='SHA256SUMS'}
    offline['site/index.html'] = (site/'index.html').read_text().replace(
        ''.join(links),links[-1]).replace(external,
        '<p>Use the separate outer inventory and digest supplied with the offline download. '
        'See BUILD.txt before rebuilding.</p>').encode()
    offline['site/SHA256SUMS'] = sums({k[5:]:v for k,v in offline.items()})
    offline['sources/complete-corresponding-source.tar'] = sources/'complete-corresponding-source.tar'
    pack(out/'complete-offline-release.tar',offline)
    (out/'SHA256SUMS').write_bytes(sums(files(out)))
    # Detached trust anchor. The gate checks both files against the reviewed pin.
    (out/'output.sha256').write_bytes((HERE/'output.sha256').read_bytes())


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
