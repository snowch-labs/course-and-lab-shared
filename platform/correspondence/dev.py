"""Recover development archives through authenticated historical indexes."""
from history import DATES, fetch, json, paragraphs, Path, signed, sys, verify
root = Path(sys.argv[1])
records = {}
for label,date in [('proposed','20250620T000000Z'),('u14',DATES['u14'])]:
    evidence = signed(root,label,date,'bookworm-proposed-updates' if label=='proposed' else 'bookworm')
    package = next(p for p in paragraphs((root/(label+'.Packages.xz')).read_bytes())
                   if p.get('Package')=='libc6-dev')
    print(package['Version'],flush=True)
    if package['Version'] != '2.36-9+deb12'+('u12' if label=='proposed' else 'u14'):
        raise ValueError('Wrong development package')
    url = 'https://snapshot.debian.org/archive/debian/'+date+'/'+package['Filename']
    verify(fetch(root/Path(url).name,url),package['SHA256'])
    records[label] = dict(index=evidence,url=url,sha256=package['SHA256'])
(root/'dev.json').write_text(json.dumps(records,indent=2,sort_keys=True)+'\n')
