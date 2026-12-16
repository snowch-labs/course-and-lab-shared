"""Audit official rc.2, pinned input caches and selected installed ELF payloads."""
import csv
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

PIN = 'd4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a'


def cpio(data):
    pos = 0
    while data[pos:pos+6]==b'070701':
        length = int(data[pos+54:pos+62],16)
        namesize = int(data[pos+94:pos+102],16)
        pos += 110
        name = data[pos:pos+namesize-1].decode().lstrip('./')
        pos = (pos+namesize+3)&~3
        if name.endswith('/busybox'):
            return data[pos:pos+length]
        pos = (pos+length+3)&~3
    raise ValueError('BusyBox absent')


def fingerprint(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def audit(archive, work, caches):
    if fingerprint(archive)!=PIN:
        raise ValueError('Wrong archive')
    targets = {'tini':('base','usr/bin/tini-static'),'busybox-static':('boot','bin/busybox'),
               'runc':('gpu-infra','usr/sbin/runc')}
    output = []
    with tarfile.open(archive,'r:') as tar:
        def read(name):
            return tar.extractfile(name).read()
        entries = {name:digest for digest,name in (line.split('  ',1) for line in read('SHA256SUMS').decode().splitlines())}
        if set(tar.getnames())!=set(entries)|{'SHA256SUMS'} or len(tar.getmembers())!=len(entries)+1:
            raise ValueError('Archive membership')
        for item in tar:
            if not item.isfile() or item.name.startswith('/') or '..' in Path(item.name).parts:
                raise ValueError(item.name)
            if item.name!='SHA256SUMS' and file_digest(tar.extractfile(item),'sha256').hexdigest()!=entries[item.name]:
                raise ValueError(item.name)
        for folder,table in [('licences/','package-inventory.csv'),('licences/c-dev/','packages.csv')]:
            for row in csv.DictReader(io.StringIO(read(folder+table).decode())):
                digest = row.get('Package SHA256') or row['Binary SHA256']
                package = next(p/digest for p in caches if (p/digest).is_file())
                if fingerprint(package)!=digest or entries[folder+row['Notice']]!=row['Notice SHA256']:
                    raise ValueError(row['Package'])
                raw = subprocess.check_output(['dpkg-deb','-f',package,'Package','Version','Built-Using',
                                               'Static-Built-Using'],text=True)
                fields = dict(re.findall(r'^([\w-]+): (.*)',raw,re.M))
                name = fields['Package']
                if (name,fields['Version'])!=(row['Package'],row['Version']):
                    raise ValueError(name)
                descriptor = folder+'sources/'+Path(row['Source descriptor']).name
                if descriptor not in entries:
                    raise ValueError(descriptor)
                info = dict(package=name,version=row['Version'],disk=row.get('Disk','c-dev'),sha256=digest,
                            descriptor=descriptor,notice=folder+row['Notice'],
                            incorporated={k:v for k,v in fields.items() if k.endswith('Built-Using')})
                if name in targets:
                    layer, path = targets[name]
                    if layer=='boot':
                        binary = cpio(read('runtime/guest/boot.cpio'))
                    else:
                        image = work/(layer+'.sqfs')
                        image.write_bytes(read('runtime/guest/'+image.name))
                        binary = subprocess.check_output(['unsquashfs','-cat',image,path])
                    stream = subprocess.check_output(['dpkg-deb','--fsys-tarfile',package])
                    with tarfile.open(fileobj=io.BytesIO(stream)) as data:
                        if binary != data.extractfile('./'+path).read():
                            raise ValueError(path)
                    dest = work/Path(path).name
                    dest.write_bytes(binary)
                    result = subprocess.check_output(['readelf','-lW',dest],text=True)
                    dynamic = subprocess.check_output(['readelf','-dW',dest],text=True)
                    info.update(installed=path,elf=sha256(binary).hexdigest(),
                                static='INTERP' not in result and 'NEEDED' not in dynamic)
                    if name=='runc':
                        modules = subprocess.check_output(['strings',dest],text=True,errors='replace')
                        info['go'] = [s.strip() for s in modules.splitlines() if s.startswith(('dep\t','mod\t','path\t'))]
                output.append(info)
    print(len(entries),len(output),len([r for r in output if r['incorporated']]))
    (work/'packages.json').write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    audit(Path(sys.argv[1]),Path(sys.argv[2]),list(map(Path,sys.argv[3:])))
