# SPDX-License-Identifier: MIT
"""Compare the two uninstrumented pairs. Do not pool verbose diagnostics."""
import csv
from statistics import median
import sys


def metrics(row):
    shell = int(row['shell'])
    first = int(row['first'])
    source = int(row['source'])
    if row['profile'] != 'c-dev' or not 0 < shell < source < first:
        raise ValueError('Missing compilation')
    return dict(prompt=shell, interactive=int(row['interactive']), ping=int(row['ping']),
                first=first, command=first-source, repeat=int(row['repeat_duration']),
                peak_MiB=int(row['peak_KiB'])/1024, bytes=int(row['bytes_first']))


def compare(rows):
    named = {int(row['id']): row for row in rows}
    if len(named) != len(rows):
        raise ValueError('Duplicate trial')
    groups = []
    for variant, ids in [('heat2000', (17,19)), ('heat16000', (16,20))]:
        if any(named.get(i, {}).get('variant') != variant for i in ids):
            raise ValueError('Missing or unexpected comparison')
        groups.append([metrics(named[i]) for i in ids])
    before, after = groups
    for key in before[0]:
        left = [r[key] for r in before]
        right = [r[key] for r in after]
        a, b = median(left), median(right)
        yield [key, *left, *right, a, b, round((a-b)/a*100, 2)]


if __name__ == '__main__':
    with open(sys.argv[1]) as stream:
        records = list(csv.DictReader(stream))
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['metric','17','19','16','20','median_2000','median_16000','reduction_pct'])
    out.writerows(compare(records))
