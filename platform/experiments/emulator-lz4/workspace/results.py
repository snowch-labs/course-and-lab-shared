# SPDX-License-Identifier: MIT
"""Publish no raw output. Emit only reviewed labels and numeric fields."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

ORDER = [
    ('control/01-normal', 'normal', 0),
    ('trace5/01-trace', 'trace', 0),
    ('gzip/01-inflate', 'inflate', 0),
    ('pair/01-cached', 'cached', 1),
    ('pair/02-baseline', 'baseline', 1),
    ('pair/03-baseline', 'baseline', 2),
    ('pair/04-cached', 'cached', 2),
    ('third/01-baseline', 'baseline', 3),
    ('functional/01-cached', 'cached', 3),
]
EVENTS = 'inputs vm serial init handoff prompt install uploaded workspace first repeat'.split()
FIELDS = ['variant', 'pair'] + [k+'_ms' for k in EVENTS] + (
    'setup_ms command_ms repeat_command_ms peak_KiB shell_B workspace_B first_B '
    'setup_counter command_counter repeat_counter setup_blocks command_blocks repeat_blocks').split()
TRACE = [('uploaded','support_start'), ('support_start','support_end'),
         ('archive_start','archive_end'), ('copy_start','copy_end'),
         ('workspace','python_start'), ('python_start','gcc_start'),
         ('gcc_start','gcc_end'), ('gcc_end','first'), ('first','repeat')]


def numeric(numbers):
    if not all(type(v) is int and v >= 0 for v in numbers):
        raise ValueError('Invalid measurement')
    return numbers


def span(data, start, end):
    t = data['events']
    a, b = data['counters'][start], data['counters'][end]
    count = sum(t[start] <= req[1] < t[end] for req in data['blocks'])
    return numeric([t[end]-t[start], (b[0]-a[0]) % 2**32, b[1]-a[1], b[2]-a[2], b[3]-a[3], count])


def extract(data, name, pair):
    extended = name == 'cached' and pair == 3
    if (data['name'] != name or data['ok'] is not True
            or data['mode'] != ('extended' if extended else 'lesson')):
        raise ValueError('Incomplete or mismatched run')
    e = data['events']
    if extended:
        numeric([e[k] for k in ['cacheRead','library','examples','policy','entropy']])
    times = numeric([e[k] for k in EVENTS])
    if times != sorted(times):
        raise ValueError('Unexpected milestone order')
    values = times + numeric([e['workspace']-e['install'], e['first']-e['workspace'],
                              e['repeat']-e['first'], data['peakKiB'],
                              *[data['bytes'][k] for k in ('shell','workspace','first')]])
    if name != 'normal':
        # Include transfer from the start of installation.
        spans = [span(data, 'install', 'workspace'), span(data,'workspace','first'),
                 span(data,'first','repeat')]
        values.extend(part[i] for i in (1,5) for part in spans)
    else:
        values.extend(['']*6)
    return [name, pair, *values]


def export(root, out):
    trials, detail = [], []
    browser = None
    for file, name, pair in ORDER:
        data = json.loads((root/(file+'.json')).read_text())
        browser = browser or data['chromium']
        if browser != data['chromium']:
            raise ValueError('Browser mismatch')
        trials.append(extract(data, name, pair))
        if name == 'trace':
            detail = [[a,b,*span(data,a,b)] for a,b in TRACE]
    summary = []
    for i, field in enumerate(FIELDS[2:], 2):
        rows = []
        for name in ('baseline','cached'):
            rows.append([t[i] for t in trials if t[0]==name and t[1] and
                         (field != 'peak_KiB' or t[1] != 3)])
        changes = [b-a for a,b in zip(*rows, strict=True)]
        summary.append([field, len(changes),
                        *[x for seq in rows for x in (min(seq), median(seq), max(seq))],
                        median(changes)])
    for file, headings, rows in [
        ('timings', FIELDS, trials),
        ('trace', 'start end ms counter compiled generated_B resource_B disk_starts'.split(), detail),
        ('summary', ('metric n base_min base_median base_max cached_min cached_median '
                     'cached_max paired_change').split(), summary)
    ]:
        with (out/(file+'.csv')).open('w', newline='') as stream:
            csv.writer(stream, lineterminator='\n').writerows([headings,*rows])


if __name__ == '__main__':
    export(*map(Path, sys.argv[1:]))
