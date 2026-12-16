"""Private experiment only. Never serve this directory outside loopback."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

PLATFORM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLATFORM/'profiles'))
import stage

PINS = json.loads((PLATFORM/'correspondence/rebuild.json').read_text())
APPLET = 'a75afdecb583ac096540a91e139bb76963d6fc0101505c395bc2b624dcfe775e'


def repack(data, binary):
    # musl getopt stops at the first operand. Move -o before the mount source.
    original = b'mount -t overlay overlay -o "lowerdir=$lower,upperdir=/rw/upper,workdir=/rw/work" /newroot'
    portable = b'mount -t overlay -o "lowerdir=$lower,upperdir=/rw/upper,workdir=/rw/work" overlay /newroot'
    if len(original) != len(portable) or data.count(original) != 1:
        raise ValueError('Unexpected overlay invocation')
    data = data.replace(original, portable)
    pos = 0
    while data[pos:pos+6] == b'070701':
        size = int(data[pos+54:pos+62], 16)
        length = int(data[pos+94:pos+102], 16)
        name = data[pos+110:pos+109+length]
        start = (pos+110+length+3) & ~3
        end = (start+size+3) & ~3
        if name == b'bin/busybox':
            if hashlib.sha256(data[start:start+size]).hexdigest() != PINS['busybox']['installed']:
                raise ValueError('Original BusyBox changed')
            if hashlib.sha256(binary).hexdigest() != APPLET:
                raise ValueError('Unexpected experimental BusyBox')
            return (data[:pos+54]+f'{len(binary):08X}'.encode()+data[pos+62:start]
                    +binary+bytes(-len(binary)%4)+data[end:])
        pos = end
    raise ValueError('No boot BusyBox')


def prepare(site, binary, tmp, pack=repack, edit=None):
    stage.verify(site)
    manifest = json.loads((site/'c-dev.json').read_text())
    image = tmp/'original'
    with image.open('xb') as stream:
        for i in range(len(manifest['base']['parts'])):
            stream.write((site/'base'/f'{i}.bin').read_bytes())
    tree = tmp/'root'
    subprocess.run(['unsquashfs','-no-progress','-processors','2','-no-xattrs',
                    '-d',tree,image], check=True)
    target = tree/'usr/bin/tini-static'
    if (not target.resolve().is_relative_to(tree) or target.is_symlink() or
            stage.digest(target) != PINS['tini-static']['installed']):
        raise ValueError('Unexpected static tini')
    target.unlink()
    if edit:
        edit(tree)
    output = tmp/'modified'
    subprocess.run(['mksquashfs',tree,output,'-comp','xz','-Xbcj','x86','-noappend',
                    '-no-xattrs','-no-exports','-always-use-fragments','-all-root',
                    '-mkfs-time','0','-all-time','0','-processors','2','-no-progress'],check=True)
    root = tmp/'web'
    (root/'base').mkdir(parents=True)
    shutil.copytree(site/'c-dev',root/'c-dev')
    parts = []
    with output.open('rb') as stream:
        while block := stream.read(manifest['chunk']):
            (root/'base'/f'{len(parts)}.bin').write_bytes(block)
            parts.append(hashlib.sha256(block).hexdigest())
    manifest['base'] = dict(parts=parts,size=output.stat().st_size)
    for name in manifest['files']:
        if name == 'boot.cpio':
            (root/name).write_bytes(pack((site/name).read_bytes(),binary.read_bytes()))
            manifest['files'][name] = stage.digest(root/name)
        else:
            shutil.copyfile(site/name,root/name)
    loader = (site/'profiles.mjs').read_text()
    for profile in ('base','c-dev'):
        record = manifest.copy()
        if profile == 'base':
            del record['c-dev']
        name = profile+'.json'
        (root/name).write_text(json.dumps(record,sort_keys=True)+'\n')
        pin = stage.digest(site/name)
        if loader.count(pin) != 1:
            raise ValueError('Unexpected loader')
        loader = loader.replace(pin,stage.digest(root/name))
    (root/'profiles.mjs').write_text(loader)
    (root/'index.html').write_text('<title>Private boot experiment</title>')
    for name in ('boot.cpio','base'):
        old,new = (image,output) if name=='base' else (site/name,root/name)
        print(name,old.stat().st_size,new.stat().st_size,stage.digest(new),flush=True)
    return root


def run(site,binary,prepare_site=prepare,tests=None):
    with tempfile.TemporaryDirectory() as scratch:
        root = prepare_site(site,binary,Path(scratch).resolve())
        handler = partial(SimpleHTTPRequestHandler,directory=str(root))
        with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                url = f'http://127.0.0.1:{server.server_port}/'
                for test in tests or (Path(__file__).with_name('namespace.cjs'), PLATFORM/'profiles/browser.cjs'):
                    subprocess.run(['node',test,url],check=True)
            finally:
                server.shutdown()


if __name__ == '__main__':
    run(*map(Path,sys.argv[1:]))
