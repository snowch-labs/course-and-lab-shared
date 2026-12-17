"""Extract non-sensitive aggregate counters from private trials, retaining failed IDs."""
import csv
import json
from pathlib import Path
import sys

FIELDS = 'loader vm serial init handoff agent shell interactive ping source first'.split()


def extract(folder, target):
    out = csv.writer(target, lineterminator='\n')
    out.writerow(['id','variant','profile',*FIELDS,'repeat_duration','bytes_prompt',
                  'bytes_first','peak_KiB'])
    expected = None
    for file in sorted(folder.glob('[0-9][0-9].json')):
        r = json.loads(file.read_bytes() or b'{}')
        if not r.get('ok'):
            out.writerow([file.stem,r.get('name','unknown'),r.get('profile','unknown'),'failed'])
            continue
        if expected is None:
            expected = r['chromium']
        if expected != r['chromium']:
            raise ValueError('Keep browser versions separate')
        e = r['events']
        c = r['profile']=='c-dev'
        for field in FIELDS if c else FIELDS[:-2]:
            if not isinstance(e[field],int) or e[field]<=0:
                raise ValueError(field)
        out.writerow([file.stem,r['name'],r['profile'],*[e.get(k,'') for k in FIELDS],
                      e['repeat']-e['first'] if c else '',r['bytes'][0],
                      r['bytes'][1] if c else '',r['peakKiB']])


if __name__=='__main__':
    extract(Path(sys.argv[1]), sys.stdout)
