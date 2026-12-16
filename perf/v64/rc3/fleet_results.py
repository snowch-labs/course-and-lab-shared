"""Export numeric counters only, including failed attempts without browser messages."""
import json
from pathlib import Path
import sys


def extract(folder):
    names = ['initial-stall','fleet-2-cycle-shared','fleet-2-concurrent-separate',
             'fleet-2-concurrent-shared','fleet-4-concurrent-shared']
    for name in names:
        if name=="initial-stall" and not (folder/"initial-stall.json").exists():
            continue
        trial = json.loads((folder/(name+'.json')).read_text())
        row = {k:trial[k] for k in ['count','strategy','shared','fresh','browser','peak','freshStats',
               'records','duplicateIds','duplicateRandom','clockError','worst','requests','bytes','events']
               if k in trial}
        row.update(case=name,passed='error' not in trial)
        if not row['passed']:
            row['failure'] = ('operator stopped after no guest progress' if name=='initial-stall'
                              else 'timeout' if 'timeout' in trial['error'].lower() else 'probe failure')
        yield row


if __name__=='__main__':
    for result in extract(Path(sys.argv[1])):
        print(json.dumps(result,separators=(',',':')))
