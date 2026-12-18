# SPDX-License-Identifier: MIT
"""Read back exact private archives, verify source and exercise both final profiles."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from threading import Thread
from urllib.request import build_opener, ProxyHandler
import candidate as c
import fast_replacement as replacement
from candidate import HERE, COMPLETE, OFFLINE, PROFILES, VERSION, require, sha


def check_notices(web):
    for term in (b'University of Southern California', b'University of California, Berkeley and its contributors',
                 b'GPLv3 for the combined kmod tools', b'LGPLv3 option', b'soft-fp linking permissions'):
        for name in ('index.html', 'NOTICE.txt'):
            require(term in web[name], 'Missing acknowledgement in '+name)
    rust = json.loads(web[c.EMULATOR])['toolchain']['rust']['checked']
    require('library/Cargo.lock' in rust and "v64's Cargo.lock" not in rust, 'Rust source provenance')


def checked(root, expected):
    names = [k+'-corresponding-source.tar' for k in PROFILES]
    require(set(root.iterdir()) == {root/n for n in names+[OFFLINE,'SHA256SUMS','output.sha256']}, 'Output inventory')
    require(all(p.is_file() and not p.is_symlink() for p in root.iterdir()), 'Non-regular output')
    pins = c.sums({k:root/k for k in names+[OFFLINE]})
    require((root/'SHA256SUMS').read_bytes()==pins and sha(pins)==expected and
            (root/'output.sha256').read_bytes()==(expected+'\n').encode(), 'Release identity')
    indices = {name:c.check_archive(root/name) for name in names+[OFFLINE]}
    complete = indices[COMPLETE]
    parts = [indices[name] for name in names[:2]]
    for k,v in complete.items():
        if k not in ('packages.json','libraries.json'):
            require(any(p.get(k)==v for p in parts), 'Uncovered file '+k)
    for name,path in c.inputs().items():
        require(complete[name] == parts[0][name] == sha(path), name)
    with tarfile.open(root/COMPLETE) as src:
        rows = json.load(src.extractfile('packages.json'))
        for row in rows:
            for k in ('descriptor','notice'):
                require(row[k] in complete and (row['disk']=='c-dev' or row[k] in parts[0]),row[k])
            require('busybox' not in row['package'] and 'tini-static' not in row.get('installed',''), row['package'])
        for key in (k for k in complete if k.endswith('.dsc')):
            refs = re.findall(rb'^ ([0-9a-f]{64}) +(\d+) +(\S+)$',src.extractfile(key).read(),re.M)
            require(refs,key)
            for digest,size,filename in refs:
                path = str(Path(key).with_name(filename.decode()))
                require(complete[path]==digest.decode() and len(src.extractfile(path).read())==int(size),path)
        require(len(rows)==172, 'Package count')
        require(not json.load(src.extractfile('obligations.json'))['approved'],'Publication hold')
        c.kernel_update.check_config(src.extractfile('fast-evidence/linux.config').read())
        kernel, = [row for row in rows if row['disk']=='kernel']
        require(kernel['sha256']==c.kernel_update.IMAGE and
                kernel['patch']=='fast/platform/fast-release/virtio-split.patch' and
                complete[kernel['patch']]==c.kernel_update.PATCH, 'Kernel source correspondence')
        for name in ('sources/musl_1.2.3.orig.tar.gz','review/v64-source.tar',
                     'licences/emulator/seabios/seabios-rel-1.16.2.tar.gz',
                     'sources/rust-src-1.97.0.tar.xz','sources/zstd.patch','licences/common-licenses/GPL-2',
                     'licences/common-licenses/LGPL-2.1','licences/common-licenses/GPL-3',
                     'licences/common-licenses/LGPL-3','licences/common-licenses/Apache-2.0',
                     'recipe/platform/distribution/rc3/relink-kmod.sh','INIT-NOTICES.txt','SETUP-NOTICES.txt'):
            require(name in parts[0], name)
    offline = indices[OFFLINE]
    require(offline['sources/'+COMPLETE]==sha(root/COMPLETE),'Offline source mismatch')
    with tarfile.open(root/OFFLINE) as tar:
        web = {k[5:]:tar.extractfile(k).read() for k in offline if k.startswith('site/')}
    for key in ('packages.json','obligations.json','libraries.json','INIT-NOTICES.txt','SETUP-NOTICES.txt','BUILD.txt','NOTICE.txt'):
        require(sha(web[key])==complete[key], key)
    require(web.pop('SHA256SUMS') == c.sums(web), 'Site inventory')
    check_notices(web)
    c.verify_runtime(web)
    c.check_emulator(web,json.loads(web[c.EMULATOR]))
    require(sha(web[c.EMULATOR])==complete[c.EMULATOR]==parts[0][c.EMULATOR], 'Emulator metadata')
    for line in web['terms.sha256'].decode().splitlines():
        digest,name = line.split('  ')
        require(sha(web[name])==digest, 'Term mismatch '+name)
    for k in ('index.html','NOTICE.txt','BUILD.txt'):
        require(c.CONTACT.encode() in web[k], 'Missing private reporting route')
    with tarfile.open(root/COMPLETE) as src:
        evidence = json.load(src.extractfile('fast-evidence/wasm-evidence.json'))
        require(evidence['wasm']==sha(web['v86.wasm']) and
                evidence['notice']==sha(web[c.RUST_NOTICE]), 'Wasm evidence')
    require(sha(root/COMPLETE).encode() in web['index.html'], 'Offline source pin')
    print('Verified four archive inventories, recipe, descriptors, 172 package records and offline site',flush=True)
    return web, {k:root/k for k in names}


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        if self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port) or self.path not in self.server.routes:
            return self.send_error(404)
        value = self.server.routes[self.path]
        data = isinstance(value,bytes)
        self.send_response(200)
        self.send_header('Content-Length',str(len(value) if data else value.stat().st_size))
        self.send_header('Cache-Control','private, no-store')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Type','text/javascript' if self.path.endswith('.mjs') else
                         'text/html' if self.path.endswith(('.html','/')) else 'application/octet-stream')
        self.end_headers()
        if data:
            self.wfile.write(value)
        else:
            with value.open('rb') as f:
                shutil.copyfileobj(f,self.wfile,1024*1024)


def browser(web, sources):
    c.page(web, sources, False)
    with ThreadingHTTPServer(('127.0.0.1',0), Handler) as server, tempfile.TemporaryDirectory() as tmp:
        routes = {'/site/'+k:v for k,v in web.items()}
        routes.update({'/sources/'+k:v for k,v in sources.items()})
        routes['/site/'] = web['index.html']
        routes['/site/favicon.ico'] = b''
        routes['/favicon.ico'] = b''
        # Broken demand fixture served over HTTP. Keep every candidate byte intact.
        routes.update({'/site/fault/'+k:v for k,v in web.items()})
        routes['/site/fault/base/0.bin'] = bytes(len(web['base/0.bin']))
        server.routes = routes
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            url = f'http://127.0.0.1:{server.server_port}'
            client = build_opener(ProxyHandler({}))
            for name,path in sources.items():
                link = '/sources/'+name
                require(('..'+link).encode() in web['index.html'] and
                        sha(path).encode() in web['index.html'], 'Absent source link')
                with client.open(url+link, timeout=120) as r:
                    require(r.status==200 and r.url==url+link and hashlib.file_digest(r,'sha256').hexdigest()==sha(path),name)
            print('Verified all three anonymous source downloads on loopback',flush=True)
            parent = HERE.parent/'experiments/musl-boot/debian'
            test = parent/'browser.cjs'
            require(sha(test)=='625b45afe96569370c66a3c56121e842734d91196bb1d90e46f7c54b5720404f','Browser driver drift')
            text = test.read_text()
            # Fast keeps disks inside bootProfile. Exercise a corrupt real disk through that API.
            begin = text.index('      const {bootProfile,disk}')
            end = text.index('      let serial',begin)
            text = text[:begin]+"""      const {bootProfile}=await import('./profiles.mjs');
      const fault=await new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error('Missed corrupt disk')),90000);
        bootProfile('base','./fault/',err=>{clearTimeout(timer);resolve(err.message)}).catch(reject);
      });
      if(!fault.includes('SHA-256 mismatch'))throw Error(fault);
""" + text[end:]
            text = c.replace(text,"await ask('P hello','P hello');",
                             "await ask('P hello','P hello'); if(profile==='c-dev') await vm.prepareCompiler();")
            text = c.replace(text,"await run('timeout',", """await run('rc.4 kernel',
          'read version </proc/sys/kernel/osrelease && test "$version" = 6.1.195-lab-rc4 && echo "$version"');
        await run('timeout',""")
            text = c.replace(text,"assert(count('base')>1);",
                             "assert(count('base')>0);assert.equal(count('packs'),profile==='base'?0:5);")
            script = Path(tmp)/'browser.cjs'
            script.write_text(text)
            (script.parent/'ux').symlink_to(parent/'ux')
            subprocess.run(['node',script,url+'/site/'],check=True,timeout=900)
            local = replacement.modified(web)
            routes.update({'/modified/'+k:v for k,v in local.items()})
            routes['/modified/'] = local['index.html']
            # No stale packs or release trust roots in the local development fixture.
            text = text[:text.index('      const fault=')] + text[text.index('      let serial'):]
            text = c.replace(text,"await ask('P hello','P hello');", """await ask('P hello','P hello');
        await run('modified libc',"/lib/x86_64-linux-gnu/libc.so.6 | grep '^LAB C Library'");""")
            script.write_text(text)
            subprocess.run(['node',script,url+'/modified/'],check=True,timeout=900)
        finally:
            server.shutdown()


if __name__ == '__main__':
    web,sources = checked(Path(sys.argv[1]),(HERE/'output.sha256').read_text().strip())
    browser(web,sources)
