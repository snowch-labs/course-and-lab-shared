"""Rebuild personal base and C disks with explicit replacements. Never publish this test tree."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'profiles' if (HERE/'profiles').is_dir() else HERE.parent/'profiles'))
import stage

EXAMPLES = {
    'base': ('usr/lib/x86_64-linux-gnu/libgmp.so.10.4.1', b'6.2.1\0', b'6.2.X\0'),
    'c-dev': ('usr/lib/python3.11/lib-dynload/_lzma.cpython-311-x86_64-linux-gnu.so',
              b'Invalid container format: %d', b'Private container format: %d'),
}


def install(tree, name, expected, data):
    target = tree/name
    if (not target.resolve().is_relative_to(tree.resolve()) or target.is_symlink()
            or not target.is_file() or target.stat().st_nlink!=1 or 'cuda' in name.lower()):
        raise ValueError('Unexpected path')
    if stage.digest(target)!=expected or not data.startswith(b'\x7fELF') or sha256(data).hexdigest()==expected:
        raise ValueError('Unexpected library input')
    target.write_bytes(data)


def rebuild(site, dest, layer, manifest):
    settings = {'base':['xz','-Xbcj','x86'], 'c-dev':['lz4','-Xhc']}
    name,old,new = EXAMPLES[layer]
    expected = next(r['sha256'] for r in json.loads((HERE/'elf.json').read_text())
                    if r['layer']==layer and r['path']==name)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tree = Path(tmp)/'tree'
        image = Path(tmp)/'image'
        with image.open('wb') as stream:
            for i,pin in enumerate(manifest[layer]['parts']):
                data = (site/layer/f'{i}.bin').read_bytes()
                if sha256(data).hexdigest()!=pin:
                    raise ValueError('Original disk changed')
                stream.write(data)
        if image.stat().st_size!=manifest[layer]['size']:
            raise ValueError('Wrong disk size')
        subprocess.run(['unsquashfs','-processors','2','-no-xattrs','-no-progress',
                        '-d',tree,image],check=True,stdout=subprocess.DEVNULL)
        original = (tree/name).read_bytes()
        if original.count(old)!=1 or len(old)!=len(new):
            raise ValueError('Unexpected marker in '+name)
        install(tree,name,expected,original.replace(old,new))
        output = Path(tmp)/'modified'
        subprocess.run(['mksquashfs',tree,output,'-comp',*settings[layer],'-noappend',
                        '-no-xattrs','-no-exports','-always-use-fragments','-all-root',
                        '-mkfs-time','0','-all-time','0','-processors','2','-no-progress'],
                       check=True,stdout=subprocess.DEVNULL)
        if subprocess.check_output(['unsquashfs','-cat',output,name])!=original.replace(old,new):
            raise ValueError('Replacement readback failed')
        (dest/layer).mkdir()
        parts = []
        with output.open('rb') as stream:
            while data:=stream.read(manifest['chunk']):
                (dest/layer/f'{len(parts)}.bin').write_bytes(data)
                parts.append(sha256(data).hexdigest())
        manifest[layer] = dict(parts=parts,size=output.stat().st_size)
        print(layer,stage.digest(output),output.stat().st_size,flush=True)


def build(site, dest):
    stage.verify(site)
    manifest = json.loads((site/'c-dev.json').read_text())
    dest.mkdir(mode=0o700)
    for name in manifest['files']:
        shutil.copyfile(site/name,dest/name)
    for layer in EXAMPLES:
        rebuild(site,dest,layer,manifest)
    loader = (site/'profiles.mjs').read_text()
    for profile in EXAMPLES:
        record = manifest.copy()
        if profile=='base':
            del record['c-dev']
        name = profile+'.json'
        (dest/name).write_text(json.dumps(record,sort_keys=True,separators=(',',':'))+'\n')
        old = stage.digest(site/name)
        if loader.count(old)!=1:
            raise ValueError('Missing profile pin')
        loader = loader.replace(old,stage.digest(dest/name))
    (dest/'profiles.mjs').write_text(loader)
    (dest/'index.html').write_text('<title>Private disk test only</title>')


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
