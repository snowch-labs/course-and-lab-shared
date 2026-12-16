"""Print median [minimum, maximum] and paired changes for complete trials."""
from pathlib import Path
from statistics import median
import json
import sys


def read(root):
    for n in range(1,6):
        for name in ('dash','bash'):
            path = root/f'{name}-{n}.jsonl'
            for line in path.read_text().splitlines():
                yield dict(pair=n,console=name,**json.loads(line))


def describe(values):
    return f'{median(values):.2f} [{min(values):.2f}, {max(values):.2f}]'


def report(rows):
    for row in rows:
        if 'error' in row:
            print('Failed trial',row)
    table = {(r['cache'],r['console'],r['pair']):r for r in rows}
    if len(rows)!=20 or len(table)!=20 or any('error' in r or r['profile']!='c-dev' for r in rows):
        raise ValueError('Require five complete C development pairs per cache condition')
    metrics = {
        'VM returned (s)': lambda r:r['vm']/1000,
        'First serial byte (s)':lambda r:r['serial']/1000,
        'Prompt (s)':lambda r:r['prompt']/1000,
        'Root confirmed (s)':lambda r:r['ready']/1000,
        'Agent (s)':lambda r:r['agent']/1000,
        'First program (s)':lambda r:r['first']/1000,
        'Repeat (s)':lambda r:r['repeat']/1000,
        'Renderer RSS (MiB)':lambda r:r['peakKiB']/1024,
        'Prompt transfer (MB)':lambda r:r['shellNet'][0]/1e6,
        'First transfer (MB)':lambda r:r['firstNet'][0]/1e6,
    }
    for cache in ('cold','warm'):
        print(cache)
        for k,fn in metrics.items():
            a,b=([fn(table[cache,name,n]) for n in range(1,6)] for name in ('dash','bash'))
            print('|',k,'|',describe(a),'|',describe(b),'|',describe([y-x for x,y in zip(a,b)]),'|')


if __name__=='__main__':
    path = Path(sys.argv[1])
    if path.is_dir():
        rows=list(read(path))
        print(json.dumps(rows,indent=2))
    else:
        report(json.loads(path.read_text()))
