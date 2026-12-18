# SPDX-License-Identifier: MIT
"""Extract numeric evidence only. All raw data stays in private scratch."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

PAIR = 'normal normal-4 normal-4 normal normal normal-4 normal-4 normal normal normal-4'
CAPACITY = 'compact-4 normal-4 normal-4 compact-4 compact-4 normal-4'
SCREEN = 'calls-0 calls-16 calls-64 verbose-0 normal normal-0 normal-4 normal-16 normal-0 normal'
PROMPTS = 'normal-4 normal normal normal-4 normal-4 normal normal normal-4 normal-4 normal normal normal-4'
BATCHES = {'pairs': PAIR, 'prompts': PROMPTS, 'capacity': CAPACITY, 'diagnose': SCREEN, 'diag4': 'calls-4'}
MARKS = ['loader', 'vm', 'serial', 'init', 'handoff', 'shell', 'interactive', 'ping']
HEADER = ['group', 'run', 'setting'] + [x+'_ms' for x in MARKS] + (
    'version_delta_ms first_ms repeat_delta_ms renderer_cpu_shell_ms peak_KiB '
    'shell_B first_B shell_requests final_requests init_counter shell_counter '
    'shell_compiled shell_walks shell_generated_B '
    'serial_to_init_ms init_to_shell_ms init_to_shell_generated_B').split()
INTERVALS = {
    'pty_init': ('calling  pty_init+', 'initcall pty_init+'),
    'slab_sysfs_init': ('calling  slab_sysfs_init+', 'initcall slab_sysfs_init+'),
    'chr_dev_init': ('calling  chr_dev_init+', 'initcall chr_dev_init+'),
    'param_sysfs_init': ('calling  param_sysfs_init+', 'initcall param_sysfs_init+'),
    'xstate_to_pid': ('x86/fpu: Enabled xstate features', 'pid_max: default:'),
}


def numeric(row):
    if not all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in row):
        raise ValueError('Invalid observation')
    return row


def intervals(data):
    for label, (start, end) in INTERVALS.items():
        a, = [line for line in data['phases'] if line[-1].startswith(start)]
        b, = [line for line in data['phases'] if line[-1].startswith(end)]
        if start.startswith('calling') and ' returned 0 ' not in b[-1]:
            raise ValueError('Failed initcall')
        yield [label] + numeric([b[i]-a[i] for i in range(5)])


def values(data, name, full):
    if (data['ok'] is not True or data['name'] != name or
            data['profile'] != ('full' if full else 'screen')):
        raise ValueError('Failed or mismatched trial')
    events = data['events']
    row = numeric([events[k] for k in MARKS])
    if row != sorted(row):
        raise ValueError('Unexpected event order')
    s = data['stats']['shell']
    if len(s) != 18 or s[2] or s[-1] <= data['stats']['init'][-1]:
        raise ValueError('Unexpected counters')
    extra = [events['version']-events['ping'], events['first'],
             events['repeat']-events['first']] if full else ['']*3
    if full:
        numeric(extra)
        if events['first'] < events['source'] or events['source'] < events['version']:
            raise ValueError('Unexpected compile order')
    body = numeric(data['bytes'])
    tail = numeric([data['shellCpuMs'], data['peakKiB'], body[0]])
    tail.append(body[1] if full else '')
    return row + extra + tail + numeric([data['shellBlocks'], len(data['blocks']),
                                         data['stats']['init'][-1], s[-1], s[0], s[7], s[13],
                                         events['init']-events['serial'], events['shell']-events['init'],
                                         s[13]-data['stats']['init'][13]])


def export(root, out):
    records, calls = [], []
    browser = None
    for group, labels in {**BATCHES, 'initial': 'calls verbose'}.items():
        for idx, name in enumerate(labels.split(), 1):
            path = root/group/f'{idx:02d}-{name}.json' if group != 'initial' else root/(name+'.json')
            data = json.loads(path.read_text())
            browser = browser or data['chromium']
            if data['chromium'] != browser:
                raise ValueError('Mixed browsers')
            records.append([group, idx, name] + values(data, name, group in ('pairs','capacity')))
            if name.startswith('calls'):
                calls.extend([name, *r] for r in intervals(data))
    summary = []
    for group in ('pairs', 'capacity', 'prompts'):
        for name in sorted(set(BATCHES[group].split())):
            trials = [r for r in records if (r[0], r[2]) == (group, name)]
            for field, col in zip(HEADER[3:], list(zip(*trials))[3:], strict=True):
                if col[0] == '':
                    continue
                summary.append([group, name, field, len(col), min(col), median(col), max(col)])
    for file, fields, rows in [
            ('timings', HEADER, records),
            ('intervals', 'setting interval ms counter compiled walks generated_B'.split(), calls),
            ('summary', 'group setting metric n min median max'.split(), summary)]:
        with (out/(file+'.csv')).open('w', newline='') as handle:
            csv.writer(handle, lineterminator='\n').writerows([fields, *rows])


if __name__ == '__main__':
    export(*map(Path, sys.argv[1:]))
