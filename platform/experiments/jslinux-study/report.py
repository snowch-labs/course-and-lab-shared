"""Export selected timing fields only and keep failed attempts visible."""
# SPDX-License-Identifier: MIT
import csv
import json
from pathlib import Path
from statistics import median
import sys

FIELDS = """kind mode warm ok failure chromium release gcc dom text bootText
prompt.0 prompt.1 promptNet.bytes promptNet.complete promptNet.failed promptNet.workers
rendererMs groups.wasm.first groups.wasm.last groups.wasm.body groups.kernelLabel.last
events.vm events.emulator-started events.serial events.setup events.kernel events.disk
events.init events.handoff events.agent events.kernelGuestMs events.exec events.execGuestMs events.execCount events.maxGap events.serialCount events.setupCount
events.kernelCount events.diskCount events.initCount events.handoffCount events.promptCount
uptime uptimeValue usable first elapsed firstNet.ms firstNet.bytes firstNet.complete
firstNet.failed again timeEnd timeEndValue end build empty0 loop0 empty1 loop1
empty2 loop2 empty3 loop3""".split()


def field(row, path):
    for key in path.split('.'):
        if row is None:
            return None
        row = row[int(key)] if isinstance(row, list) else row.get(key)
    return row


def export(paths):
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['id', *FIELDS])
    for path in paths:
        lines = path.read_text().splitlines()
        if not lines:
            raise ValueError('No observations for '+path.name)
        for line in lines:
            row = json.loads(line)
            writer.writerow([path.stem, *(field(row, key) for key in FIELDS)])


def validate(rows):
    """Refuse to pool different guests, incomplete pairs or missing commands."""
    if len({r['chromium'] for r in rows}) != 1:
        raise ValueError('Browser mismatch')
    groups = {}
    for r in rows:
        key = (r['mode'], r['kind'], r['id'])
        groups.setdefault(key, []).append(r['warm'])
        if r['ok'] == 'False' and r['failure']:
            continue
        if r['ok'] != 'True' or not 0 <= int(r['prompt.0']) < int(r['prompt.1']) <= int(r['usable']):
            raise ValueError('Missing successful command or invalid prompt')
        if r['kind'] == 'public' and r['release'] != '3.23.0':
            raise ValueError('Alpine version changed')
        if r['mode'] == 'cold':
            gcc = '15.2.0' if r['kind'] == 'public' else '12.2.0'
            if r['gcc'] != gcc or not all(int(r[k]) > 0 for k in ('first','again','elapsed')):
                raise ValueError('Toolchain or command mismatch')
        if r['mode'] == 'cpu' and any(not r['loop'+str(i)] for i in range(4)):
            raise ValueError('Missing loop result')
    for (mode, _, _), visits in groups.items():
        wanted = ['False','True'] if mode in ('pair','cachepair') else ['False']
        if visits != wanted:
            raise ValueError('Duplicate or missing visit')


def stats(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    validate(rows)
    counts = [sum(r['kind'] == k and r['mode'] == 'cold' and r['ok'] == 'True'
                  for r in rows) for k in ('public','v256')]
    if counts[0] != counts[1] or counts[0] < 3:
        raise ValueError('Expected at least three complete matched cold trials')
    for kind in ('public', 'v256'):
        group = [r for r in rows if r['kind'] == kind and r['ok'] == 'True'
                 and r['mode'] == 'cold' and r['warm'] == 'False']
        if not group:
            raise ValueError('No successful cold measurements for '+kind)
        print(kind, len(group))
        for key in ('prompt.1','usable','rendererMs','promptNet.bytes','first','again',
                    'elapsed','firstNet.bytes','groups.wasm.last','events.serial',
                    'events.init','events.handoff','prompt.1-prompt.0','elapsed-first',
                    'events.serial-events.emulator-started','events.init-events.serial',
                    'events.handoff-events.init','prompt.1-events.handoff'):
            left, _, right = key.partition('-')
            if all(r[left] and (not right or r[right]) for r in group):
                values = [int(r[left]) - (int(r[right]) if right else 0) for r in group]
                print(key, median(values), min(values), max(values))
    print('Incomplete', [r['id'] for r in rows if r['ok'] != 'True'])


if __name__ == '__main__':
    files = list(map(Path, sys.argv[1:]))
    if len(files) == 1 and files[0].suffix == '.csv':
        stats(files[0])
    elif files:
        export(files)
    else:
        raise SystemExit('Expected measurement JSONL files or a study CSV')
