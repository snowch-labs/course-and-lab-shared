# SPDX-License-Identifier: MIT
"""Export only numeric observations and approved trial labels from private records."""
import csv
import json
from pathlib import Path
import sys

BATCHES = {
    'cpu': ('train-full-0 large-screen-0 t10-screen-0 stock-screen-0 simple-screen-0 '
            'eager-screen-0 small-screen-0 t10-screen-0 large-screen-0 large-full-0'),
    'link': ('ahead-full-290 t10-full-290 start-screen-290 t10-screen-290 '
             't10-full-290 ahead-full-290'),
    'warm': 'plain-double-0 t10-double-0 reuse-double-0 reuse-double-0 t10-double-0',
    'intent': 'intent-full-290 intent-screen-290 intent-full-290',
}
HEADER = ('batch run setting mode delay_ms guest vm serial init handoff prompt bash ping '
          'version_ms first repeat_ms module_hit compile_module_ms instantiate_ms '
          'cpu_prompt_ms cpu_first_ms peak_KiB prompt_body_B prompt_blocks final_blocks '
          'transfer_B cache_hits prefetched unused_B retries').split()
FIELDS = ('compiled invalidated failed recompiled translated evicted misses walks hot fills '
          'conflicts retired steps generated_B cr0 cr3 cr4 counter').split()


def measurements(data, key):
    _, _, setting, mode, _ = key
    if (data['name'] != setting or data['profile'] != mode or data['ok'] is not True
            or ('again' in data) != (mode == 'double')):
        raise ValueError('Failed or misidentified guest')
    for guest, r in enumerate([data, data['again']] if mode == 'double' else [data], 1):
        e = r['events']
        times = [e[k] for k in ('vm','serial','init','handoff','shell','interactive','ping')]
        if times != sorted(times):
            raise ValueError('Unordered markers')
        hit, build, instance = r['module']
        if hit != (guest == 2 and setting == 'reuse'):
            raise ValueError('Unexpected module state')
        blocks = [item[0] for item in r['blocks']]
        if len(blocks) != len(set(blocks)):
            raise ValueError('Duplicate disk fetch')
        version = first = repeat = ''
        if mode == 'full':
            version = e['version']-e['ping']
            first = e['first']
            repeat = e['repeat']-first
            if not (e['ping'] < e['version'] <= e['source'] < first < e['repeat']):
                raise ValueError('Invalid compiler sequence')
        pre = r.get('prefetch', {})
        if (setting in ('ahead','start','intent')) != bool(pre):
            raise ValueError('Missing scheduler data')
        row = [*key, guest, *times, version, first, repeat, int(hit), round(build,2),
               round(instance,2), r.get('shellCpuMs',''), r.get('firstCpuMs',''),
               r.get('peakKiB',''), r['bytes'][0], r['shellBlocks'], len(blocks),
               r['transferred'], r['cacheHits'], pre.get('completed',0),
               pre.get('unused',0), pre.get('retries',0)]
        if len(row) != len(HEADER) or not all(x == '' or type(x) in (int,float) and x>=0 for x in row[5:]):
            raise ValueError('Invalid observation')
        samples = []
        for phase in ['init','handoff','shell'] + (['first','repeat'] if first else []):
            values = r['stats'][phase]
            if (len(values) != len(FIELDS) or values[2] or
                    any(type(x) is not int or x < 0 for x in values)):
                raise ValueError('Missing or failed translation')
            samples.append([*key, guest, phase, *values])
        yield row, samples


def report(root, out):
    versions, rows, counters = set(), [], []
    for batch, order in BATCHES.items():
        files = sorted((root/batch).glob('*.json'))
        if len(files) != len(order.split()):
            raise ValueError('Incomplete batch '+batch)
        for n, (path, spec) in enumerate(zip(files, order.split(), strict=True), 1):
            if path.stem != f'{n:02}-{spec}':
                raise ValueError('Trial order drift')
            data = json.loads(path.read_text())
            versions.add(data['chromium'])
            for row, samples in measurements(data,[batch,n,*spec.split('-')]):
                rows.append(row)
                counters.extend(samples)
    if len(versions) != 1:
        raise ValueError('Mixed browsers')
    for name, header, records in [('timings',HEADER,rows),('tiers',HEADER[:6]+['phase']+FIELDS,counters)]:
        with (out/(name+'.csv')).open('w',newline='') as stream:
            writer = csv.writer(stream,lineterminator='\n')
            writer.writerow(header)
            writer.writerows(records)


if __name__ == '__main__':
    report(*map(Path,sys.argv[1:]))
