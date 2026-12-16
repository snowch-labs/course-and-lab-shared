"""Identify all runc Built-Using sources, including build tools pending classification."""
from concurrent.futures import ThreadPoolExecutor
from history import DATES, fetch, json, paragraphs, Path, re, signed, sources, subprocess, sys, verify
import csv

root, runtime, cache = map(Path,sys.argv[1:])
runc = next(x for x in csv.DictReader((runtime/'licences/package-inventory.csv').open()) if x['Package']=='runc')
pkg = cache/runc['Package SHA256']
verify(pkg.read_bytes(), pkg.name)
items = subprocess.check_output(['dpkg-deb','-f',pkg,'Built-Using'],text=True)
wanted = set(re.findall(r'([\w.+-]+) \(= ([^)]+)\)',items))
if len(wanted)!=21:
    raise ValueError(items)
signed(root,'u14',DATES['u14'])
entries = sources(root,'u14',wanted)
missing = wanted-{tuple(k.split()) for k in entries}
print('Missing',missing,flush=True)
if missing:
    signed(root,'u12',DATES['u12'])
    entries.update(sources(root,'u12',missing))
(root/'extra.json').write_text(json.dumps(entries,indent=2,sort_keys=True)+'\n')


def download(item):
    dest = root/Path(item['path']).name
    for base in ['https://deb.debian.org/debian/',
                 'https://snapshot.debian.org/archive/debian/'+DATES['u14']+'/']:
        try:
            verify(fetch(dest,base+item['path']),item['sha256'])
            return
        except subprocess.CalledProcessError:
            if 'snapshot' in base:
                raise


with ThreadPoolExecutor(3) as pool:
    list(pool.map(download,[v for parts in entries.values() for v in parts]))
print('Verified',len(entries))
