"""Rebuild two scratch disks and adapt a pinned v64 loader only in private storage."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = '6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89'
CPIO = '5eea6bc1298ea0ad9d520625ed14724469adc2b6624a0772bc5af288f5aef8a6'
TOOL = 'ea9ac9b6697186082d68b88cb20a747bc981bfbb6cf383233eb22532bf53d0ec'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(path, pin):
    if not path.is_file() or path.is_symlink() or sha(path.read_bytes()) != pin:
        raise ValueError('Unexpected input ' + path.name)


def inventory_matches(root, expected):
    actual = set()
    for path in root.rglob('*'):
        if path.is_symlink():
            raise ValueError('Unexpected link')
        if not path.is_dir():
            actual.add(str(path.relative_to(root)))
    if actual != expected:
        raise ValueError('Unexpected file inventory')


def verify(site):
    inventory = site.parent / 'SHA256SUMS'
    check(inventory, BASE)
    expected = set()
    for line in inventory.read_text().splitlines():
        digest, file = line.split('  ')
        if file.startswith('site/'):
            check(site / file[5:], digest)
            expected.add(file[5:])
    inventory_matches(site, expected)


def disk_hash(kind):
    if kind == 'musl':
        return 'e3e4b8fdfa6ab6e8f9594a64c31fc57a87fdfcf26709cac9ce694dbd412b134f'
    return '000a644974371a6379a3507c7fcd9c457c3ecef4422623bd49dceac9f80a4ed5'


def verify_trial(root, kind, ram):
    key = f'{kind}-{ram}'
    pins = json.loads((HERE/'profiles.json').read_bytes()).get(key)
    if not pins:
        raise ValueError('Unknown guest or RAM')
    for name, digest in pins.items():
        check(root/name, digest)
    check(root/'index.html', sha(b'<!doctype html><title>Private trial</title>'))
    spec = json.loads((root/'c-dev.json').read_bytes())
    expected = set(pins) | set(spec['files']) | {'index.html'}
    expected.update(f'base/{i}.bin' for i in range(len(spec['base']['parts'])))
    inventory_matches(root, expected)
    for name, digest in spec['files'].items():
        check(root/name, digest)
    disk = hashlib.sha256()
    size = 0
    for i, digest in enumerate(spec['base']['parts']):
        block = root/'base'/f'{i}.bin'
        check(block, digest)
        data = block.read_bytes()
        disk.update(data)
        size += len(data)
    if size != spec['base']['size'] or disk.hexdigest() != disk_hash(kind):
        raise ValueError('Disk drift')


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected loader')
    return text.replace(old, new)


def disk(root, small, work):
    tree = work / 'tree'
    shutil.copytree(root, tree, symlinks=True, copy_function=os.link)
    for name in ('tmp','dev','proc','sys'):
        (tree / name).mkdir(exist_ok=True)
    if small:
        for n in ('bin/busybox','etc/busybox-paths.d/busybox','etc/logrotate.d/acpid',
                  'etc/network/if-up.d/dad','etc/securetty','etc/udhcpc/udhcpc.conf',
                  'usr/share/udhcpc/default.script','usr/bin/lto-dump',
                  'usr/libexec/gcc/x86_64-alpine-linux-musl/15.2.0/lto1'):
            (tree / n).unlink()
        shutil.rmtree(tree / 'usr/lib/gcc/x86_64-alpine-linux-musl/15.2.0/plugin/include')
        for path in (tree / 'usr/lib').glob('lib*san.a'):
            path.unlink()
    else:
        (tree / 'bin/ash').symlink_to('busybox')
    (tree / 'bin/sh').symlink_to('bash' if small else 'busybox')
    output = work / 'root.sqfs'
    tool = Path(shutil.which('mksquashfs')).resolve()
    check(tool, TOOL)
    subprocess.run([tool,tree,output,'-all-root','-noappend','-no-progress','-quiet',
                    '-comp','lz4','-processors','1','-all-time','0','-mkfs-time','0'],
                   check=True, env={k:v for k,v in os.environ.items() if k!='SOURCE_DATE_EPOCH'})
    return output.read_bytes()


def stage(site, init, root, dest, kind, ram):
    if dest.resolve().is_relative_to(HERE.parents[2]):
        raise ValueError('Private outputs only')
    if f'{kind}-{ram}' not in json.loads((HERE/'profiles.json').read_bytes()):
        raise ValueError('Unknown trial')
    verify(site)
    check(init, CPIO)
    dest.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        data = disk(root, kind == 'musl', Path(tmp))
    digest = sha(data)
    print(kind, len(data), digest, flush=True)
    if digest != disk_hash(kind):
        raise ValueError('Disk drift')
    (dest/'base').mkdir()
    manifest = json.loads((site/'c-dev.json').read_bytes())
    del manifest['c-dev']
    chunk = manifest['chunk']
    parts = []
    for start in range(0,len(data),chunk):
        block = data[start:start+chunk]
        (dest/'base'/f'{len(parts)}.bin').write_bytes(block)
        parts.append(sha(block))
    manifest['base'] = dict(parts=parts,size=len(data))
    manifest['files']['boot.cpio'] = CPIO
    for name, pin in manifest['files'].items():
        shutil.copyfile(init if name=='boot.cpio' else site/name,dest/name)
        check(dest/name,pin)
    manifest['version'] = 'private-' + kind
    raw = (json.dumps(manifest,sort_keys=True)+'\n').encode()
    (dest/'c-dev.json').write_bytes(raw)
    loader = (site/'profiles.mjs').read_text()
    loader = once(loader,'0.1.0-rc.3',manifest['version'])
    loader = once(loader,sha((site/'c-dev.json').read_bytes()),sha(raw))
    loader = once(loader,'768 * 1024',f'{ram} * 1024')
    shell = 'ash' if kind=='alpine' else 'bash'
    loader = once(loader,"v64_profile=' + (manifest['c-dev'] ? 'c-dev' : 'base')",f"lab_shell=/bin/{shell}'")
    (dest/'profiles.mjs').write_text(loader)
    (dest/'index.html').write_text('<!doctype html><title>Private trial</title>')
    verify_trial(dest,kind,ram)
    print('loader',sha(loader.encode()),'manifest',sha(raw),flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    stage(*(Path(x).resolve() for x in sys.argv[1:5]), sys.argv[5], int(sys.argv[6]))
