# SPDX-License-Identifier: MIT
"""Compare only the preselected confirmation pairs and separate stock controls."""
import csv
from pathlib import Path
from statistics import median
import sys


def groups(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    kept = {}
    for row in rows:
        n = int(row['id'])
        if n in (2,10) or 11 <= n <= 20:
            if n in kept or row['profile'] != 'c-dev' or row['loader'] == 'failed':
                raise ValueError('Invalid comparison row ' + str(n))
            kept[n] = row
    controls = [kept[i] for i in (2,10)]
    xz = [kept[i] for i in (11,14,15,18,19)]
    lz4 = [kept[i] for i in (12,13,16,17,20)]
    for variant, group in [('control',controls),('xz',xz),('lz4',lz4)]:
        for row in group:
            if row['variant'] != variant:
                raise ValueError('Changed comparison order')
            row['build'] = int(row['first'])-int(row['source'])
    return controls, xz, lz4


def show(path):
    print('metric,group,n,median,min,max')
    control, xz, lz4 = groups(path)
    for field in ('vm serial init handoff shell interactive agent ping source first '
                  'build repeat_duration bytes_prompt bytes_first peak_KiB').split():
        for group in (control,xz,lz4):
            values = [int(row[field]) for row in group]
            print(field,group[0]['variant'],len(values),median(values),min(values),max(values),sep=',')
        deltas = [int(a[field])-int(b[field]) for a,b in zip(xz,lz4,strict=True)]
        print(field,'paired_xz_minus_lz4',len(deltas),median(deltas),min(deltas),max(deltas),sep=',')


if __name__ == '__main__':
    show(Path(sys.argv[1]))
