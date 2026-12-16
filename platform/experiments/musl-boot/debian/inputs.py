"""Resolve exact amd64 package and source inputs from signed snapshot indexes."""
from pathlib import Path
import json
import re
import sys
import tarfile
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'correspondence'))
import history

DATE = history.DATES['u14']
NAMES = 'bash dash toybox mawk coreutils gzip diffutils libacl1 libattr1'.split()
RELEASE = '7733619f41f413ed7a2d62cecdabd659dd4e597fffa8e00bbaca1b4d27b1ea23'


def resolve(root):
    index = history.signed(root,'u14',DATE)
    if index['InRelease'] != RELEASE:
        raise ValueError('Wrong Debian snapshot')
    packages = {}
    wanted = set()
    for row in history.paragraphs((root/'u14.Packages.xz').read_bytes()):
        name = row.get('Package')
        if name not in NAMES:
            continue
        if (name in packages or row['Architecture'] != 'amd64' or
                row.get('Built-Using') or row.get('Static-Built-Using')):
            raise ValueError('Review additional inputs for '+name)
        source,version = re.fullmatch(r'(\S+)(?: \(([^)]+)\))?',row.get('Source',name)).groups()
        version = version or row['Version']
        wanted.add((source,version))
        packages[name] = dict(version=row['Version'],source=source+' '+version,
                              path=row['Filename'],size=int(row['Size']),sha256=row['SHA256'])
    sources = history.sources(root,'u14',wanted)
    if set(packages)!=set(NAMES) or set(sources)!={' '.join(k) for k in wanted}:
        raise ValueError('Incomplete mappings')
    return dict(index=index,packages=packages,sources=sources)


def download(root, item):
    path = root/Path(item['path']).name
    for prefix in ('https://deb.debian.org/debian/', 'https://snapshot.debian.org/archive/debian/'+DATE+'/'):
        try:
            data = history.fetch(path,prefix+item['path'])
            break
        except Exception:
            if 'snapshot' in prefix:
                raise
    history.verify(data,item['sha256'])
    if len(data)!=item['size']:
        raise ValueError(path.name)


def bash_sources(upstream, packaging):
    # Debian includes Readline and generated parser code in the Bash executable.
    required = {'COPYING','configure','parse.y','y.tab.c','lib/readline/COPYING',
                'lib/readline/readline.c','lib/readline/history.c','lib/readline/complete.c'}
    with tarfile.open(upstream) as archive:
        files = {entry.name.removeprefix('bash-5.2.15/') for entry in archive if entry.isfile()}
        if not required <= files:
            raise ValueError('Missing Bash or Readline source and terms')
    with tarfile.open(packaging) as archive:
        if not {'debian/patches/series','debian/rules','debian/copyright'} <= set(archive.getnames()):
            raise ValueError('Incomplete Bash packaging')
        if b'with_installed_rl = no' not in archive.extractfile('debian/rules').read().splitlines():
            raise ValueError('Reassess Bash Readline linkage')


def descriptors(root, record):
    for name,items in record['sources'].items():
        pins = {Path(item['path']).name:(item['sha256'],item['size']) for item in items}
        if len(pins)!=len(items):
            raise ValueError('Duplicate source part')
        for filename,(pin,size) in pins.items():
            path = root/filename
            if not path.is_file() or path.stat().st_size != size:
                raise ValueError('Missing or incomplete source part '+filename)
            history.verify(path.read_bytes(),pin)
        descriptor, = (key for key in pins if key.endswith('.dsc'))
        pins.pop(descriptor)
        text = (root/descriptor).read_text()
        source,version = name.split()
        if (f'Source: {source}\n' not in text or f'Version: {version}\n' not in text or
                not any('.debian.tar.' in k for k in pins) or not any('.orig.tar.' in k for k in pins)):
            raise ValueError('Wrong source identity '+name)
        parts = {key:(pin,int(size)) for pin,size,key in
                 re.findall(r'^ ([0-9a-f]{64}) +(\d+) +(\S+)$',text,re.M)}
        if parts!=pins:
            raise ValueError('Descriptor mismatch '+name)
        if source == 'bash':
            bash_sources(root/next(k for k in pins if '.orig.tar.' in k),
                         root/next(k for k in pins if '.debian.tar.' in k))


def check(root):
    record = resolve(root)
    if json.loads((HERE/'inputs.json').read_text()) != record:
        raise ValueError('Unreviewed input')
    items = list(record['packages'].values())+sum(record['sources'].values(),[])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda x: download(root,x),items))
    descriptors(root, record)
    print('Verified',len(items),'Debian binary and source inputs',flush=True)
    return record


if __name__=='__main__':
    check(Path(sys.argv[1]))
