# SPDX-License-Identifier: MIT
"""Export benchmark counters only. Keep failed trial identifiers in order."""
import csv
import json
from pathlib import Path
import sys

EVENTS = 'inputs vm serial init handoff prompt agent install uploaded workspace first repeat'.split()
SIZE = ['shell','workspace','first']
EXTRA = ['library','examples','policy','entropy']


def report(root, output):
    out = csv.writer(output,lineterminator='\n')
    out.writerow(['id','name','mode','status',*EVENTS,'setup_ms','first_cmd_ms','repeat_ms',
                  'peak_KiB',*['bytes_'+k for k in SIZE],*EXTRA])
    versions = set()
    for path in sorted(root.glob('[0-9][0-9].json')):
        item = json.loads(path.read_bytes() or '{}')
        fields = [path.stem,item.get('name','unknown'),item.get('mode','unknown')]
        if not item.get('ok'):
            out.writerow([*fields,'failed'])
            continue
        versions.add(item['chromium'])
        times = item['events']
        sequence = EVENTS + (EXTRA if item['mode']=='extended' else [])
        if len(versions)!=1 or any(not isinstance(times[k],int) or times[k]<=0 for k in sequence):
            raise ValueError('Invalid timing or mixed browser versions')
        if times['install'] < max(times['agent'],times['prompt']):
            raise ValueError('Installation started too early')
        out.writerow([*fields,'passed',*[times[k] for k in EVENTS],
                      times['workspace']-times['install'],times['first']-times['workspace'],
                      times['repeat']-times['first'],item['peakKiB'],*[item['bytes'][k] for k in SIZE],
                      *[times.get(k,'') for k in EXTRA]])


if __name__ == '__main__':
    report(Path(sys.argv[1]),sys.stdout)
