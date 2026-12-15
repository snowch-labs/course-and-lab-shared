"""Convert raw, content-free resource traces into per-run and aggregate evidence."""
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median
import sys


def metrics(row):
    marks = row['marks']
    files = row.get('files', [])
    values = {'peak_MiB': row['peak']}
    for key in ('launch', 'page', 'loader', 'manifest', 'wasmStart', 'constructed', 'wasmEnd',
                'emulator-ready', 'pci', 'clock', 'userspace', 'disk',
                'emulator-started', 'console', 'kernel', 'init', 'squash', 'firstNonHeader', 'agent', 'install',
                'worker', 'workerReady', 'workspace', 'prompt', 'shell', 'minimal', 'first', 'repeat', 'end',
                'deadline', 'afterReset', 'retained', 'courseStart', 'courseShell', 'initScript',
                'moduleStart', 'moduleEnd', 'mountStart', 'mountEnd', 'overlayStart', 'overlayEnd',
                'switchRoot', 'copied', 'extracted', 'duplicated', 'expanded', 'plain',
                'compressedAgain', 'capture', 'packed', 'restoreStart', 'unpacked', 'restored', 'resume'):
        if key not in marks:
            continue
        point = marks[key]
        t = point['t']
        values[key] = t/1000
        for field in ('bytes', 'clearedBytes'):
            if field in point:
                values[key + '_' + field] = point[field]
        if key in ('launch', 'emulator-started', 'firstNonHeader', 'agent', 'install', 'shell', 'first', 'repeat',
                   'end', 'resume', 'packed', 'courseShell'):
            resources = [r for r in files if r[2] <= t]
            disks = [r for r in resources if r[0].startswith(('base/', 'c-dev/'))]
            values[key+'_rss'] = point.get('rss')
            values[key+'_cpu'] = point.get('cpu')
            values[key+'_disk'] = len(disks)
            values[key+'_diskNet'] = sum(1 for r in disks if r[4])
            values[key+'_diskWait'] = sum(r[2]-r[1] for r in disks)/1000
            values[key+'_body'] = sum(r[3] for r in resources if r[4])
            values[key+'_sha'] = point.get('hashMs', 0)/1000
            values[key+'_wasmCalls'] = point.get('generated')
    for name, a, b in (
        ('modules', 'moduleStart', 'moduleEnd'), ('layers', 'mountStart', 'mountEnd'),
        ('overlay', 'overlayStart', 'overlayEnd'), ('rootToAgent', 'switchRoot', 'agent'),
        ('load', 'launch', 'wasmStart'), ('toManifest', 'loader', 'manifest'),
        ('importWorkers','worker','workerReady'), ('resetFirst','restoreStart','afterReset'),
        ('assets', 'manifest', 'wasmStart'), ('toConsole', 'emulator-started', 'console'),
        ('tar','copied','extracted'), ('copy','extracted','duplicated'),
        ('expand','duplicated','expanded'), ('plainTar','expanded','plain'),
        ('secondTar','plain','compressedAgain'), ('wasm','wasmStart','wasmEnd'),
        ('devices','wasmEnd','emulator-started'), ('early','emulator-started','firstNonHeader'),
        ('late','firstNonHeader','agent'), ('shared','launch','agent'),
        ('support','install','worker'), ('unpackWorkers','worker','workspace'),
        ('course','agent','prompt'), ('roundtrip','prompt','shell'), ('compile','shell','first'),
        ('again','first','repeat'), ('preparation','shell','restoreStart'),
        ('resumeCost','restoreStart','resume'), ('resumeFirst','restoreStart','first'),
        ('compileAfterResume','resume','first'), ('readyAfterRestore','restoreStart','courseShell'),
        ('compileAfterInstall','courseShell','first')):
        if a in values and b in values:
            values[name] = values[b]-values[a]
    if row['variant'] == 'prefetch':
        # Speculation makes the first non-header request a host event, not a guest event.
        values.pop('early', None)
        values.pop('late', None)
    if row['variant'] in ('handoff','sparseHandoff'):
        values.pop('compileAfterResume', None)
    if row['variant'] in ('reuse','snapshot','handoff','sparse','sparseHandoff'):
        # First-result intervals here include deliberate capture or reset work.
        values.pop('compile', None)
    if row['variant'] in ('reuse','sparse'):
        values.pop('resumeFirst', None)
        values.pop('compileAfterResume', None)
    return values


def main(files):
    data = [json.loads(line) for file in files for line in Path(file).read_text().splitlines()]
    rows = []
    groups = defaultdict(list)
    for trial in data:
        label = 'reference' if trial['variant'] == 'baseline' and trial['pair'] > 1 else trial['variant']
        group = label + '-' + trial['cache']
        values = metrics(trial)
        rows.append(dict(group=group, pair=trial['pair'], error=trial.get('error'), **values))
        if not trial.get('error'):
            groups[group].append(values)
    fields = dict.fromkeys(field for row in rows for field in row)
    with open('runs.csv', 'w') as output:
        writer = csv.DictWriter(output, fields, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,4) if isinstance(v,float) else v for k,v in row.items()})
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('group','metric','n','median','min','max'))
    for group, values in groups.items():
        for name in fields:
            numbers = [r[name] for r in values if r.get(name) is not None]
            if numbers:
                writer.writerow([group,name,len(numbers),*(round(fn(numbers),4) for fn in (median,min,max))])


if __name__ == '__main__':
    main(sys.argv[1:])
