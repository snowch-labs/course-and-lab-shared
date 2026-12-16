"""Authenticate immutable historical Debian records. Never configure apt from these old suites."""
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DATES = {'u12':'20251001T000000Z', 'u14':'20260615T000000Z'}
BUILD = 'https://buildinfos.debian.net/buildinfo-pool/t/tini/tini_0.19.0-1+b3_amd64.buildinfo'
KEYS = '/usr/share/keyrings/debian-archive-keyring.pgp'


def fetch(path, url):
    if not path.exists():
        tmp = path.with_suffix(path.suffix+'.part')
        subprocess.run(['curl','-fsSL','--proto','=https','--proto-redir','=https','--retry','2',
                        '--max-time','180',url,'-o',tmp],check=True)
        tmp.replace(path)
    return path.read_bytes()


def verify(value, pin):
    if sha256(value).hexdigest() != pin:
        raise ValueError('Digest mismatch '+pin)


def paragraphs(data):
    for entry in lzma.decompress(data).decode().split('\n\n'):
        yield dict(re.findall(r'^([\w-]+): *(.*(?:\n .*)*)',entry,re.M))


def signed(root, label, date, suite='bookworm'):
    url = f'https://snapshot.debian.org/archive/debian/{date}/dists/{suite}/'
    path = root/(label+'.InRelease')
    signed = fetch(path,url+'InRelease')
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/'Release'
        subprocess.run(['sqv','--keyring',KEYS,'--cleartext',path,'--output',out],check=True)
        release = out.read_text()
    if f'Codename: {suite}\n' not in release:
        raise ValueError('Unexpected codename')
    pins = {}
    for item in ['main/source/Sources.xz','main/binary-amd64/Packages.xz']:
        digest = re.search(r'^ ([0-9a-f]{64}) +[0-9]+ '+re.escape(item)+'$',release,re.M)[1]
        value = fetch(root/(label+'.'+Path(item).name),url+item)
        verify(value,digest)
        pins[item] = digest
    return dict(url=url,InRelease=sha256(signed).hexdigest(),pins=pins)


def sources(root, label, wanted):
    found = {}
    for row in paragraphs((root/(label+'.Sources.xz')).read_bytes()):
        key = (row.get('Package'),row.get('Version'))
        if key not in wanted:
            continue
        items = []
        for line in row['Checksums-Sha256'].splitlines():
            if not line.strip():
                continue
            pin,size,name = line.split()
            if Path(name).name != name:
                raise ValueError(name)
            items.append(dict(path=row['Directory']+'/'+name,sha256=pin,size=int(size)))
        found[' '.join(key)] = items
    return found


if __name__ == '__main__':
    root = Path(sys.argv[1])
    records = {k:signed(root,k,v) for k,v in DATES.items()}
    entries = {}
    for k in DATES:
        entries.update(sources(root,k,{('glibc','2.36-9+deb12'+k)}))
    if len(entries)!=2:
        raise ValueError('Missing glibc')
    for key,parts in entries.items():
        for item in parts:
            p = root/Path(item['path']).name
            for base in ['https://deb.debian.org/debian/',
                         'https://snapshot.debian.org/archive/debian/'+DATES[key[-3:]]+'/']:
                try:
                    verify(fetch(p,base+item['path']),item['sha256'])
                    break
                except subprocess.CalledProcessError:
                    if 'snapshot' in base:
                        raise
    build = fetch(root/'tini.buildinfo',BUILD)
    evidence = dict(releases=records,files=entries,buildinfo=dict(url=BUILD,sha256=sha256(build).hexdigest()))
    (root/'historic.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
