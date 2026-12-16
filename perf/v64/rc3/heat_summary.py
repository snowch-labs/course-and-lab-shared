"""Check and summarise paired, cold, fresh C boots. SPDX-License-Identifier: MIT"""
from pathlib import Path
from statistics import median
import json
import sys


def read(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    order = [(i, mode) for i in range(1, 6)
             for mode in (('default', 'early') if i % 2 else ('early', 'default'))]
    if [(r['pair'], r['mode']) for r in rows] != order:
        raise ValueError('Expected five complete, alternating pairs')
    for r in rows:
        if 'error' in r or r['profile'] != 'c-dev' or r['cache'] != 'cold':
            raise ValueError('Failed trial or wrong profile')
        if not (0 < r['launch'] <= r['setup'] and
                0 < r['vm'] <= r['serial'] <= r['prompt'] <= r['ready'] < r['first'] and
                0 < r['agent'] <= r['first'] and r['repeat'] > 0 and r['peakKiB'] > 0):
            raise ValueError('Missing or inconsistent milestones')
    return rows


def metrics(r):
    return {
        'setup s': r['setup'] / 1000,
        'first serial s': (r['setup'] + r['serial']) / 1000,
        'agent s': (r['setup'] + r['agent']) / 1000,
        'shell s': (r['setup'] + r['ready']) / 1000,
        'first program s': (r['setup'] + r['first']) / 1000,
        'repeat s': r['repeat'] / 1000,
        'peak MiB': r['peakKiB'] / 1024,
        'shell transfer MiB': r['shellNet'][0] / 2**20,
        'program transfer MiB': r['firstNet'][0] / 2**20,
    }


def summary(values):
    return f'{median(values):.2f} [{min(values):.2f}, {max(values):.2f}]'


if __name__ == '__main__':
    rows = read(Path(sys.argv[1]))
    for label in metrics(rows[0]):
        a, b = [[metrics(r)[label] for r in rows if r['mode'] == mode]
                for mode in ('default', 'early')]
        changes = [y - x for x, y in zip(a, b)]
        print(f'| {label} | {summary(a)} | {summary(b)} | {summary(changes)} |')
