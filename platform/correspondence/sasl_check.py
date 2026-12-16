"""Probe the two shipped SASL libraries and the Debian-patched build rules."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def probe(root):
    records = json.loads((HERE/'attribution.json').read_text())['binaries']
    sources = root/'licences/c-dev/sources'
    result = {}
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        def command(*args):
            return subprocess.check_output(args,cwd=work)
        for key,row in records.items():
            if not re.search(r'/libsasl(2|db)\.so\.',key):
                continue
            data = command('unsquashfs','-cat',root/'runtime/guest/c-dev.sqfs',key.split('/',1)[1])
            if hashlib.sha256(data).hexdigest()!=row['sha256']:
                raise ValueError(key)
            (work/'library').write_bytes(data)
            dyn = command('readelf','-dW','library').decode()
            symbols = command('readelf','--dyn-syms','-W','library').decode()
            if re.search(r'lib(ssl|crypto)\.',dyn) or re.search(r'\b(EVP|OPENSSL|RSA|DSA|HMAC)_',symbols):
                raise ValueError('Check crypto linkage '+key)
            result[key] = sorted(re.findall(r'FUNC\s+GLOBAL\s+DEFAULT\s+\d+\s+(_sasl_MD5\w+)@',symbols))
        if len(result)!=2 or sorted(result.values())!=[[],['_sasl_MD5Final','_sasl_MD5Init','_sasl_MD5Update']]:
            raise ValueError('Unexpected SASL symbols')
        for suffix,pin in [('orig.tar.xz','a15886d7da5958bd27f35b7c871dd872f6dc5b9917c9b6b15e3de014c7dab3d9'),
                           ('dsc','088990ef19c88abfbf66321eba0d0c3566ee2a5ce135e165eff5b6c2716a2ff0'),
                           ('debian.tar.xz','390fa9435dc9e7de7c4fe18423cf04b5c2e54050ef0fd344972dab50980fb8b4')]:
            name = next(sources.glob('cyrus-sasl2_*.'+suffix))
            if hashlib.sha256(name.read_bytes()).hexdigest()!=pin:
                raise ValueError(name)
            if suffix=='dsc':
                dsc = name
        command('dpkg-source','--no-check','-x',dsc,'src')
        plugins = (work/'src/plugins/Makefile.am').read_text()
        targets = sorted(re.findall(r'^(\w+)_la_LIBADD\s*=.*?\$\(CRYPTO_COMPAT_OBJS\)',plugins,re.M))
        if targets!=['libntlm','libpassdss','libsrp']:
            raise ValueError('Check compatibility targets')
        result['compatibility_targets'] = targets
        for path,text in [('lib/Makefile.am','external.c md5.c saslutil.c'),
                          ('lib/md5.c','#include "md5global.h"'),
                          ('include/Makefile.am','md5global.h: makemd5'),
                          ('common/crypto-compat.c','defined(HAVE_OPENSSL) && (OPENSSL_VERSION_NUMBER < 0x10100000L)')]:
            if text not in (work/'src'/path).read_text(encoding='latin1'):
                raise ValueError(path)
        command('gcc','-O0','src/include/makemd5.c','-o','makemd5')
        command('./makemd5','md5global.h')
        result['generated_header'] = hashlib.sha256((work/'md5global.h').read_bytes()).hexdigest()
        # Exercise the version boundary, without depending on host OpenSSL headers.
        (work/'config.h').write_text('#define HAVE_OPENSSL 1\n')
        (work/'openssl').mkdir()
        for version in ('0x10100000L','0x30000000L'):
            (work/'openssl/opensslv.h').write_text('#define OPENSSL_VERSION_NUMBER '+version+'\n')
            if command('gcc','-I.','-E','-P','src/common/crypto-compat.c').strip():
                raise ValueError('Unexpected compatibility code at '+version)
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=='__main__':
    probe(Path(sys.argv[1]).resolve())
