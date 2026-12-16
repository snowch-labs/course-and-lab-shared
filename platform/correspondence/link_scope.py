"""Trace non-archive startup objects and GCC includes in two exact local rebuilds."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

from rebuild import checked, digest

HERE = Path(__file__).resolve().parent
START = {
    'crt1.o':['sysdeps/x86_64/start.S','csu/init.c','csu/static-reloc.c',
              'sysdeps/x86/abi-note.c','csu/abi-note.c'],
    'crti.o':['sysdeps/x86_64/crti.S'],
    'crtn.o':['sysdeps/x86_64/crtn.S'],
    'crtbeginT.o':['libgcc/crtstuff.c'],
    'crtend.o':['libgcc/crtstuff.c'],
}
GCC = 'usr/lib/gcc/x86_64-linux-gnu/12/'


def sources(folder):
    gcc = checked(folder/'gcc-12_12.2.0.orig.tar.gz','b8298be16aeeb96a889c6afed0a8e2241b47452e89cc81fe65ea849d5c740fcb')
    libc = checked(folder/'glibc_2.36.orig.tar.xz','a543c02070d46ccaf866957efd13f10c924daa74c86a90a0254db09a92a708ee')
    wanted = {p for group in START.values() for p in group}
    with tarfile.open(gcc) as tar:
        nested = tar.extractfile('gcc-12-12.2.0/gcc-12.2.0-dfsg.tar.xz').read()
    result = {}
    for stream in (nested,libc.read_bytes()):
        with tarfile.open(fileobj=io.BytesIO(stream),mode='r|xz') as tar:
            for item in tar:
                name = item.name.partition('/')[2]
                if name not in wanted:
                    continue
                data = tar.extractfile(item).read()
                if name=='libgcc/crtstuff.c':
                    if b'GCC Runtime Library Exception' not in data or b'3.1, as published' not in data:
                        raise ValueError(name)
                    terms = 'GCC-exception-3.1'
                else:
                    if b'version 2.1 of the License' not in data:
                        raise ValueError(name)
                    terms = 'LGPL-2.1-or-later'
                    if b'permission to link the compiled version' in data:
                        terms += ' with linking permission'
                result[name] = dict(sha256=hashlib.sha256(data).hexdigest(),terms=terms)
    if set(result)!=wanted:
        raise ValueError('Incomplete startup source set')
    return result


def trace(root,program):
    evidence = json.loads((HERE/'historical-summary.json').read_text())[program]
    checked(root/'rebuilt',evidence['installed'])
    objects = {}
    for entry in re.findall(r'^LOAD (/.*?\.o)$',(root/'map').read_text(),re.M):
        path = Path(entry).resolve()
        if path.name not in START or path.name in objects:
            raise ValueError('Unexpected startup object '+path.name)
        relative = path.relative_to(root).as_posix()
        if relative not in (GCC+path.name,'usr/lib/x86_64-linux-gnu/'+path.name):
            raise ValueError('Unexpected startup path')
        objects[path.name] = dict(path=relative,sha256=digest(path),candidates=START[path.name])
    if objects.keys()!=START.keys():
        raise ValueError('Missing startup objects')
    # A dependency list may include headers whose code was optimized away.
    inputs = [root/'tini.d'] if program=='tini-static' else (root/'source/b/static').rglob('.*.o.cmd')
    headers = {}
    for dep in inputs:
        for name in re.findall(re.escape(str(root)+'/'+GCC)+r'include/([\w.-]+\.h)\b',dep.read_text()):
            if name in headers:
                continue
            path = root/GCC/'include'/name
            data = path.read_bytes()
            if b'GCC Runtime Library Exception' in data and b'3.1, as published' in data:
                terms = 'GCC-exception-3.1'
            elif name in ('stdint.h','syslimits.h') and b'include_next' in data:
                terms = 'forwarding header, retain GCC package terms'
            else:
                raise ValueError('Review header '+name)
            headers[name] = dict(sha256=digest(path),terms=terms)
    if not {'stdarg.h','stddef.h','stdbool.h'}<=headers.keys():
        raise ValueError('Incomplete dependency files')
    return dict(startup=objects,headers=headers)


if __name__=='__main__':
    folder,tini,busy = [Path(p).resolve() for p in sys.argv[1:]]
    print(json.dumps({'sources':sources(folder),'tini-static':trace(tini,'tini-static'),
                      'busybox':trace(busy,'busybox')},indent=2,sort_keys=True))
