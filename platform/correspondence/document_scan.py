"""Audit documentation references in pinned package notices and original source archives."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
TERMS = re.compile(rb'GFDL|CC-BY|Creative Commons|Free Documentation License',re.I)
CC = re.compile(rb'creativecommons.org/licenses/|CC-BY|Creative Commons Attribution',re.I)
FDL = re.compile(rb'GFDL|Free Documentation License',re.I)
NO_INVARIANT = re.compile(rb'no\s+invariant\s+sections',re.I)
TARGETS = ('doc/nft.txt','docs/reference/gio/menu-model.png','README.md')
GFDL = {'1.2':'d8e94ae5fdb5433fcae2961aeb1a8cf17174d6f4a0465d24bf37dd8a038bd439',
        '1.3':'110535522396708cea37c72a802c5e7e81391139f5f7985631c93ef242b206a4'}
SUFFIX = ('.tar.xz','.tar.gz','.tar.bz2')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def scan(data, package, signals, prefix=''):
    with tarfile.open(fileobj=io.BytesIO(data),mode='r|*') as archive:
        for item in archive:
            if not item.isfile() or 'cuda' in item.name.lower():
                continue
            name = item.name.removeprefix('./').partition('/')[2]
            path = prefix+item.name
            if name=='gcc-12.2.0-dfsg.tar.xz' and package=='gcc-12' and not prefix:
                scan(archive.extractfile(item).read(),package,signals,path+'!')
                continue
            tags = []
            if (package,name) in {('nftables',TARGETS[0]),('glib2.0',TARGETS[1]),('libuv1',TARGETS[2])}:
                tags.append('named')
            if package=='libmaxminddb' and name.startswith('t/maxmind-db/'):
                tags.append('test-data')
            if not tags and not (re.search(r'(^|/)(doc|docs|manual|man|documentation)/',name,re.I)
                                 or name.lower().endswith(('.texi','.texinfo','.info','.tex','.rst','.md'))):
                continue
            body = archive.extractfile(item).read()
            if CC.search(body):
                tags.append('CC')
            if FDL.search(body):
                tags.append('GFDL')
                if NO_INVARIANT.search(body):
                    tags.append('no-invariant-wording')
            if tags:
                signals[path] = dict(sha256=sha(body),signals=tags)


def audit(archive):
    records = {}
    seen = {}
    with tarfile.open(archive,'r:') as bundle:
        raw = bundle.extractfile('SHA256SUMS').read()
        if sha(raw)!=(HERE/'archive-inventory.sha256').read_text().strip():
            raise ValueError('Wrong inventory')
        pins = {name:h for h,name in (line.split('  ',1) for line in raw.decode().splitlines())}
        def checked(name):
            body = bundle.extractfile(name).read()
            if sha(body)!=pins[name]:
                raise ValueError(name)
            return body
        for row in json.loads((HERE/'packages.json').read_text()):
            notice = row['notice']
            if not TERMS.search(checked(notice)):
                continue
            desc = row['descriptor']
            package = Path(desc).name.split('_')[0]
            item = records.setdefault(package,dict(notices={},sources={},signals={}))
            item['notices'][notice] = pins[notice]
            if desc in item['sources']:
                continue
            item['sources'][desc] = pins[desc]
            for digest,name in re.findall(rb'^ ([0-9a-f]{64}) +\d+ (\S+)$',checked(desc),re.M):
                part = str(Path(desc).with_name(name.decode()))
                if pins[part]!=digest.decode():
                    raise ValueError(part)
                item['sources'][part] = pins[part]
                if '.orig.' in part and part.endswith(SUFFIX) and pins[part] not in seen:
                    scan(checked(part),package,item['signals'])
                    seen[pins[part]] = package
    return records


def validate(files,layer):
    records = json.loads((HERE/'document-evidence.json').read_text())
    if layer=='supplement':
        # Requires the entire pinned original. Reconcile the union separately.
        return
    for entry in records.values():
        for group in ('sources','notices'):
            for name,pin in entry[group].items():
                dev = name.startswith('licences/c-dev/')
                if (dev and layer=='base') or (not dev and layer=='c-dev'):
                    continue
                if files.get(name)!=pin:
                    raise ValueError('Missing or altered documentation input '+name)
    for prefix in ('licences/','licences/c-dev/'):
        if (prefix=='licences/' and layer=='c-dev') or (prefix!='licences/' and layer=='base'):
            continue
        for version in ('1.2','1.3'):
            key = prefix+'common-licenses/GFDL-'+version
            if files.get(key)!=GFDL[version]:
                raise ValueError('Missing or altered licence '+key)


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True,indent=2))
