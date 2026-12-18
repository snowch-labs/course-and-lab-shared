# SPDX-License-Identifier: MIT
"""Report paired differences separately from the historical configuration controls."""
import csv
from pathlib import Path
from statistics import median
import sys

PAIRS = [('01','02'),('05','04'),('06','07'),('10','09'),('11','12')]
FIELDS = ['vm','serial','init','handoff','prompt','agent','install','uploaded','setup_ms',
          'workspace','first_cmd_ms','first','repeat_ms','bytes_shell','bytes_workspace','bytes_first']


def samples(rows):
    by_id = {row['id']:row for row in rows}
    def extract(ids,kind):
        group = []
        for i in ids:
            row = by_id[i]
            mode = 'extended' if i in ('11','12') else 'lesson'
            if (row['name'],row['status'],row['mode']) != (kind,'passed',mode):
                raise ValueError('Incomplete or changed trial '+i)
            group.append(row)
        return group
    if len(rows) != 12 or len(by_id) != len(rows):
        raise ValueError('Unexpected or duplicated trial')
    return {
        'control':extract(['03','08'],'control'),
        'lz4':extract([l for l,g in PAIRS],'lz4'),
        'gzip':extract([g for l,g in PAIRS],'gzip'),
    }


def summarize(rows,output):
    groups = samples(rows)
    out = csv.writer(output,lineterminator='\n')
    out.writerow(['metric','group','n','median','min','max'])
    for metric in FIELDS+['peak_KiB']:
        values = {name:[int(row[metric]) for row in group
                        if metric != 'peak_KiB' or row['mode']=='lesson']
                  for name,group in groups.items()}
        values['gzip_minus_lz4'] = [g-l for g,l in zip(values['gzip'],values['lz4'],strict=True)]
        for key,series in values.items():
            out.writerow([metric,key,len(series),median(series),min(series),max(series)])


if __name__ == '__main__':
    with Path(sys.argv[1]).open() as stream:
        summarize(list(csv.DictReader(stream)),sys.stdout)
