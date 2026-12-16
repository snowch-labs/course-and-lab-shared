"""Convert private trial records into a minimal timing table. No console logs."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

FIELDS = ('shell_ms', 'compile_ms', 'repeat_ms', 'paired_ms', 'elapsed_ms',
          'diagnostic_ms', 'version_ms', 'shell_bytes', 'shell_responses',
          'first_bytes', 'first_responses', 'peak_renderer_KiB')


def row(path):
    r = json.loads(path.read_text())
    if not r.get('ok'):
        raise ValueError(f'Incomplete run {path.name}. Retain separately.')
    shell, first = r['shell'], r['first']
    if r['kind'] == 'jslinux' and r.get('release') != '3.23.0':
        raise ValueError('Recheck live guest identity')
    return [path.stem, r['kind'], r['ram'], r['browser'], r['gcc'],
            shell['ms'], first['ms'], r['again']['ms'], shell['ms'] + first['ms'],
            r['pageToOutputMs'], r['diagnostic']['ms'], r['version']['ms'],
            shell['bytes'], shell['requests'], first['bytes'], first['requests'], r['peakKiB']]


def write(paths):
    data = [row(Path(path)) for path in paths]
    if len({r[0] for r in data}) != len(data):
        raise ValueError('Duplicate trial ID')
    if len({r[3] for r in data}) != 1:
        raise ValueError('Keep browser revisions separate')
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(('trial', 'kind', 'ram_MiB', 'chromium', 'gcc', *FIELDS))
    out.writerows(data)


def summarize(path):
    groups = {}
    with path.open() as stream:
        for r in csv.DictReader(stream):
            key = (r['kind'], r['ram_MiB'], r['chromium'], r['gcc'])
            groups.setdefault(key, []).append(r)
    for key, runs in groups.items():
        print(*key, 'n =', len(runs))
        for name in FIELDS:
            values = [int(r[name]) for r in runs]
            print(f'  {name} {median(values)} [{min(values)}, {max(values)}]')


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1].endswith('.csv'):
        summarize(Path(sys.argv[1]))
    else:
        write(sys.argv[1:])
