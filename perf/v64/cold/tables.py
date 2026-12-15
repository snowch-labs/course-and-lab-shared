"""Build numeric evidence with no guest content or private storage paths."""
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median, quantiles
import sys

STAGES = ('launch', 'page', 'loader', 'downloaded', 'verified', 'manifest', 'wasmStart',
          'wasmEnd', 'emulator-started', 'console', 'firstNonHeader', 'agent', 'shell',
          'minimal', 'install', 'courseShell', 'first', 'repeat', 'examples', 'part1', 'end')


def flatten(r):
    net = r.get('net', [])
    row = dict(variant=r['variant'], pair=r['pair'], cache=r['cache'],
               rtt=net[0] if net else 0, mbps=net[1] if net else 0,
               outcome='error' if r.get('error') else 'pass', peak=r['peak'],
               hostCPU=round(r.get('hostCpu', 0), 3), throttled=round(r.get('throttled', 0), 3))
    row.update(r.get('tick', {}))
    for stage in STAGES:
        m = r['marks'].get(stage)
        if m is None:
            continue
        row[stage] = m['t']
        if stage in ('shell','courseShell','first','repeat','end'):
            for key,value in m.get('jit',{}).items():
                row[stage+'_jit_'+key]=value
            for k in ('rss','cpu','generated','requests','hashes','hashMs'):
                row[stage+'_'+k] = m.get(k)
            complete = [x for x in r.get('files', []) if x[2] <= m['t']]
            row[stage+'_bytes'] = sum(x[3] for x in complete if x[4])
            row[stage+'_fetches'] = sum(bool(x[4]) for x in complete)
            row[stage+'_wait'] = sum(x[2]-x[1] for x in complete if x[0].startswith(('base/', 'c-dev/')))
    if 'part1' in r['marks']:
        row['passedExamples']=r['marks']['examples']['passed']
        row['passedExercises']=r['marks']['part1']['exercises']
        row['passedReferences']=r['marks']['part1']['passed']
    for a,b,name in [('first','repeat','again'),('verified','shell','restore'),
                     ('emulator-started','shell','toShell'),('loader','downloaded','stateFetch'),
                     ('downloaded','verified','stateCheck'),('wasmStart','wasmEnd','wasm'),
                     ('courseShell' if 'courseShell' in row else 'shell','first','compile')]:
        if a in row and b in row:
            row[name] = row[b] - row[a]
    return row


def write(out, name, rows):
    fields = dict.fromkeys(key for r in rows for key in r)
    with (out/name).open('w') as file:
        writer = csv.DictWriter(file,fields,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def tables(rows,out):
    write(out,'trials.csv',rows)
    groups = defaultdict(list)
    paired = defaultdict(dict)
    for r in rows:
        if r['outcome']=='pass' and not r['rtt'] and r['variant'] in ('minimal','resume'):
            groups[r['variant'],r['cache']].append(r)
            paired[r['cache'],r['pair']][r['variant']]=r
    summary = []
    for (condition,cache), runs in sorted(groups.items()):
        for metric in runs[0]:
            if metric=='pair' or not all(isinstance(x.get(metric), (int,float)) for x in runs):
                continue
            data = [x[metric] for x in runs]
            iqr = quantiles(data,n=4,method='inclusive') if len(data)>1 else data*3
            summary.append(dict(condition=condition,cache=cache,metric=metric,n=len(data),
                                low=min(data),q1=iqr[0],median=median(data),q3=iqr[2],high=max(data)))
    write(out,'summary.csv',summary)
    differences = []
    for (cache,pair), group in sorted(paired.items()):
        if len(group)!=2:
            continue
        values = dict(cache=cache,pair=pair)
        for key in ('shell','first','compile','again','peak','first_bytes','max'):
            a,b = group['minimal'][key],group['resume'][key]
            values[key+'_saved'] = a-b
            if a:
                values[key+'_pct'] = round(100*(a-b)/a,2)
        differences.append(values)
    write(out,'differences.csv',differences)


if __name__ == '__main__':
    source = Path(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=True)
    tables([flatten(json.loads(line)) for line in source.read_text().splitlines()],out)
