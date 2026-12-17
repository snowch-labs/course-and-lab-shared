# SPDX-License-Identifier: MIT
"""Export an allowlist of numbers from successful private trials."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

from experiment import CASES

PHASES = ('init', 'handoff', 'shell', 'first', 'repeat')
COUNTERS = ('compiled', 'invalidated', 'failed', 'recompiled', 'instructions', 'evicted',
            'misses', 'walks', 'hot', 'fills', 'conflicts')
TIMES = ('loader', 'vm', 'serial', 'init', 'handoff', 'shell', 'interactive', 'ping')
FIELDS = ['group', 'run', 'case', *TIMES, 'first', 'compile', 'repeat', 'shellCpuMs',
          'firstCpuMs', 'peakKiB', 'shellBytes', 'firstBytes', 'blocks']


def check(value):
    if type(value) is not int or value < 0:
        raise ValueError('Missing or invalid measurement')
    return value


def parse(path, group):
    data = json.loads(path.read_text())
    number, name = path.stem.split('-')
    if (name not in CASES or name != data['name'] or data['ok'] is not True
            or data['profile'] != ('c-dev' if group in ('pairs', 'mix') else 'screen')):
        raise ValueError('Failed or misidentified run')
    events = data['events']
    times = [check(events[k]) for k in TIMES]
    if times != sorted(times) or not times[0]:
        raise ValueError('Out of order')
    first = compile_ms = repeat = cpu = traffic = ''
    if group in ('pairs', 'mix'):
        first = check(events['first'])
        compile_ms = check(first - events['source'])
        repeat = check(events['repeat'] - first)
        cpu, traffic = check(data['firstCpuMs']), check(data['bytes'][1])
        if not (events['ping'] <= events['source'] < first < events['repeat']):
            raise ValueError('Invalid command ordering')
    key = [group, int(number), name]
    row = [*key, *times, first, compile_ms, repeat, check(data['shellCpuMs']), cpu,
           check(data['peakKiB']), check(data['bytes'][0]), traffic, check(data['blocks'])]
    stats = []
    for phase in PHASES if first else PHASES[:3]:
        values = data['stats'][phase]
        if len(values) != len(COUNTERS) or values[2] or not values[0]:
            raise ValueError('Missing counters or JIT failure')
        stats.append([*key, phase, *map(check, values)])
    return row, stats


def write(path, header, rows):
    with path.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


ORDERS = {
    'heat': 'stock control t04 t01 t06 t03 t07 t02 t05 stock',
    'jit': 't08 t09 t10 t04 t11 t12 t13 t14 t15 stock stock',
    'mix': 'stock t17 t10 t18 t19 t16 t20',
    'pairs': 'stock t10 t16 t10 t16 stock t16 stock t10 t10 stock t16 stock t16 t10',
}


def report(root, out):
    rows, stats = [], []
    browsers = set()
    for group in ORDERS:
        paths = sorted((root/group).glob('*.json'))
        if [p.stem for p in paths] != [
                f'{i:02}-{name}' for i,name in enumerate(ORDERS[group].split(), 1)]:
            raise ValueError('Incomplete screen or trial order changed')
        for path in paths:
            browsers.add(json.loads(path.read_text())['chromium'])
            row, counts = parse(path, group)
            rows.append(row)
            stats.extend(counts)
    if len(browsers) != 1:
        raise ValueError('Mixed Chromium versions')
    if {r[2] for r in rows if r[0] != 'pairs'} != set(CASES):
        raise ValueError('Missing screen')
    pairs = [dict(zip(FIELDS, row, strict=True)) for row in rows if row[0] == 'pairs']
    summary = []
    for key in FIELDS[3:]:
        values = {name: [r[key] for r in pairs if r['case'] == name]
                  for name in ('stock', 't10', 't16')}
        for case in ('t10', 't16'):
            values['stock-minus-'+case] = [
                a-b for a,b in zip(values['stock'], values[case], strict=True)]
        for group, xs in values.items():
            summary.append([key, group, median(xs), min(xs), max(xs)])
    write(out/'results.csv', FIELDS, rows)
    write(out/'counters.csv', ['group', 'run', 'case', 'phase', *COUNTERS], stats)
    write(out/'summary.csv', ['metric', 'group', 'median', 'min', 'max'], summary)


if __name__ == '__main__':
    report(*map(Path, sys.argv[1:]))
