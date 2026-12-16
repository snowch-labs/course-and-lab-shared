"""Validate historical header inputs and BusyBox debug evidence against Debian archive metadata."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zlib

from history import BUILD, KEYS, fetch, paragraphs, verify
from rebuild import checked, run

HERE = Path(__file__).resolve().parent
BUSY = 'https://buildinfos.debian.net/buildinfo-pool/b/busybox/busybox_1.35.0-4+deb12u1+b1_amd64.buildinfo'
PINS = {'20250606T000000Z':'919b6d130d8afa68a8680a24db6a09a9ccdc9226188b42079cd3a3d6fad028de',
        '20260508T000000Z':'b5c149281c1fe8ff18b1385d9fcbc3bc6663f33f0baa027de49c48da73b5ea7f',
        '20260801T000000Z':'b9c92629b9816d06f89a0a30b404cf1b950f4ec4de0efc1b3aee85d2f98f6dd0'}


def obtain(root,date,package,filename):
    suffix = '-debug' if package=='busybox-static-dbgsym' else ''
    base = f'https://snapshot.debian.org/archive/debian{suffix}/{date}/'
    url = base+'dists/bookworm'+suffix+'/'
    path = root/(date+'.sig')
    verify(fetch(path,url+'InRelease'),PINS[date])
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/'verified'
        subprocess.run(['sqv','--keyring',KEYS,'--cleartext',path,'--output',out],check=True,
                       stdout=subprocess.DEVNULL)
        text = out.read_text()
    if f'Codename: bookworm{suffix}\n' not in text:
        raise ValueError('Wrong suite')
    index = 'main/binary-amd64/Packages.xz'
    pin = re.search(r'^ ([0-9a-f]{64}) +\d+ '+re.escape(index)+'$',text,re.M)[1]
    data = fetch(root/(date+'.xz'),url+index)
    verify(data,pin)
    record = next(p for p in paragraphs(data) if p.get('Package')==package)
    source = base+record['Filename']
    verify(fetch(root/filename,source),record['SHA256'])
    return dict(url=source,version=record['Version'],sha256=record['SHA256'],index=pin,InRelease=PINS[date])


def read_toolchain(raw,package,runtime,headers,debug=None):
    blob = raw.decode()
    def match(pin,name):
        if not re.search(r'^ '+pin+r' +\d+ '+re.escape(name)+r'_\S+_amd64\.deb$',blob,re.M):
            raise ValueError('Build output mismatch '+name)
    match(runtime,package)
    if debug:
        match(debug,'busybox-static-dbgsym')
    deps = dict(re.findall(r'^ ([\w.+-]+) \(= ([^)]+)\),?$',blob,re.M))
    versions = {k:deps[k] for k in ('gcc-12','libgcc-12-dev','libc6-dev','binutils-x86-64-linux-gnu','linux-libc-dev')}
    if versions['linux-libc-dev']!=headers or any(k.startswith(('clang','llvm','gcc-12-plugin-dev')) for k in deps):
        raise ValueError('Review builder tools')
    return versions


def symbols(work,original):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['dpkg-deb','-x',work/'debug.deb',tmp],check=True)
        ident = re.search(rb'Build ID: (\w+)',subprocess.check_output(['readelf','-n',original]))[1].decode()
        obj = Path(tmp)/'usr/lib/debug/.build-id'/ident[:2]/(ident[2:]+'.debug')
        if ('Build ID: '+ident) not in subprocess.check_output(['readelf','-n',obj],text=True):
            raise ValueError('Debug build ID')
        link = Path(tmp)/'link'
        subprocess.run(['objcopy','--dump-section','.gnu_debuglink='+str(link),original,Path(tmp)/'copy'],check=True)
        raw = link.read_bytes()
        crc = zlib.crc32(obj.read_bytes())
        if raw.split(b'\0')[0]!=obj.name.encode() or crc!=int.from_bytes(raw[-4:],'little'):
            raise ValueError('Debug link mismatch')
        rows = subprocess.check_output(['readelf','-wi',obj],text=True,errors='replace')
        flags = re.findall(r'DW_AT_producer\s+: .*?\): (.+)',rows)
        if len(flags)!=rows.count('DW_AT_producer') or len(set(flags))!=1 or not flags[0].startswith('GNU C99 12.2.0 '):
            raise ValueError('Unexpected compiler evidence')
        return dict(sha256=sha256(obj.read_bytes()).hexdigest(),build_id=ident,crc32=f'{crc:08x}',producer=flags[0],producer_records=len(flags))


def audit(work):
    records = {p['package']:p for p in json.loads((HERE/'packages.json').read_text())}
    deb = obtain(work,'20260801T000000Z','busybox-static-dbgsym','debug.deb')
    dwz = obtain(work,'20260508T000000Z','dwz','dwz.deb')
    result = dict(dwz=dwz,debug=deb,symbols=symbols(work,checked(work/'busybox',records['busybox-static']['elf'])))
    for name,url,pin,date,label in [
        ('tini',BUILD,json.loads((HERE/'historic.json').read_text())['buildinfo']['sha256'],'20250606T000000Z','137'),
        ('busybox-static',BUSY,'9d845c24f1ad4f9815e24b439df22bc30d57600f6c664a357391a8127da6ac5e','20260508T000000Z','159')]:
        headers = obtain(work,date,'linux-libc-dev',label+'.deb')
        info = fetch(work/(name.split('-')[0]+'.buildinfo'),url)
        verify(info,pin)
        tools = read_toolchain(info,name,records[name]['sha256'],headers['version'],
                               deb['sha256'] if name=='busybox-static' else None)
        for k in ('gcc-12','libgcc-12-dev','binutils-x86-64-linux-gnu'):
            if tools[k]!=records[k]['version']:
                raise ValueError(k)
        result[name] = dict(headers=headers,buildinfo=url,sha256=pin,tools=tools)
    return result


def summary(path):
    current = json.loads(path.read_text())
    baseline = json.loads((HERE/'rebuild.json').read_text())
    for program,row in current.items():
        if row.pop('archive_members')!=baseline[program]['archive_members']:
            raise ValueError('Static link member drift '+program)
    return current


if __name__=='__main__':
    if len(sys.argv) not in (2,4):
        raise SystemExit('builder_evidence.py WORK [SOURCES CACHE]')
    root = Path(sys.argv[1]).resolve()
    data = audit(root)
    (root/'builder-evidence.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
    if len(sys.argv)>2:
        run(root,Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve(),historical=True)
        result = summary(root/'historical-rebuild.json')
        (root/'historical-summary.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
