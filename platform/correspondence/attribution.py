"""Trace candidate advertising terms to exact upstream paths and shipped ELF imports."""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tarfile

HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audit(archive, work):
    result = {'sources': {}, 'binaries': {}}
    lock = json.loads((HERE/'review-lock.json').read_text())['assets']['complete']
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=lock['sha256']:
            raise ValueError('Unexpected review source')
    signals = {
        'advertising': rb'all\s+advertising\s+materials',
        'USC': rb'university of southern california',
        'generator': rb'noinst_PROGRAMS\s*=\s*makemd5',
        'compatibility': rb'crypto.compat',
        'database': rb'libsasldb_la_(?:LIBADD|SOURCES)',
        'historic SSL': rb'SSLeay|Eric Young|Tim Hudson',
        'NetBSD': rb'NetBSD Foundation',
        'KTH': rb'Kungliga Tekniska',
    }
    with tarfile.open(archive) as t:
        for n in t.getnames():
            if not re.search(r'/(krb5|cyrus-sasl2|libbsd|tcp-wrappers|pkgconf)_.*orig.tar.(gz|xz)$',n):
                continue
            with tarfile.open(fileobj=io.BytesIO(t.extractfile(n).read())) as z:
                for u in z:
                    if not u.isfile() or not u.name.endswith(('.c','.h','.3bsd','Makefile.am','.defs')):
                        continue
                    data = z.extractfile(u).read()
                    tags = [k for k,v in signals.items() if re.search(v,data,re.I)]
                    if tags:
                        result['sources'][u.name] = dict(sha256=sha(data),signals=tags)
    pattern = r'/(libkrb5|libkrb5support|libsasl2|libsasldb|libwrap|libbsd)\.so\.'
    for item in json.loads((HERE/'elf.json').read_text()):
        name = item['path']
        if not re.search(pattern,name):
            continue
        layer = item['layer']
        file = work/('runtime/guest/c-dev.sqfs' if layer=='c-dev' else layer+'.sqfs')
        data = subprocess.check_output(['unsquashfs','-processors','1','-cat',file,name])
        if sha(data)!=item['sha256']:
            raise ValueError(name)
        with tempfile.NamedTemporaryFile() as tmp:
            tmp.write(data)
            tmp.flush()
            dyn = subprocess.check_output(['readelf','-dW',tmp.name],text=True)
            symbols = subprocess.check_output(['readelf','--dyn-syms','-W',tmp.name],text=True)
        result['binaries'][layer+'/'+name] = dict(sha256=sha(data),
            needed=re.findall(r'Shared library: \[(.*?)\]',dyn),
            imports=re.findall(r'UND\s+((?:getsubopt|strcasecmp|mkstemp|strptime|getopt\w*)@\S+)',symbols))
    return result


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,sort_keys=True))
