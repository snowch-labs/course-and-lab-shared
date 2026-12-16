"""Derive per-boot traffic, first-use times, medians and paired differences."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).parent


def metrics(row):
    points = row['marks']
    shell, first, repeat = (points[s] for s in ('shell','first','repeat'))
    out = {k:row[k] for k in ['pair','variant','cache','peak']}
    out['network'] = '/'.join(map(str,row['net'])) if 'net' in row else 'loopback'
    out.update(shell=shell['t'],first=first['t'],command=first['t']-shell['t'],
               repeat=repeat['t']-first['t'],shellRSS=shell['rss'],firstRSS=first['rss'],
               worstTick=row['tick']['max'])
    for label,point in [('shell',shell),('first',first)]:
        parts = point.get('parts',[])
        for key in ('body','disk','hashes','hashMs','cpu'):
            out[label+'_'+key] = point[key]
        for key in ('scheduled','unused','count','hits','used'):
            out[label+'_'+key] = sum(p[key] for p in parts)
    return out


def table(path,rows):
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def generate(rows,folder):
    if len(rows)!=22 or not all(r['passed'] for r in rows):
        raise ValueError('Review failed or missing trials')
    data = [metrics(r) for r in rows]
    summary = []
    for cache in ('cold','warm'):
        for arm in ('minimal','combined','paired-savings'):
            def select(label):
                group = sorted((r for r in data if r['cache']==cache and r['variant']==label),
                               key=lambda r:r['pair'])
                if [r['pair'] for r in group]!=[1,2,3,4,5]:
                    raise ValueError('Independent pairs missing')
                return group
            a,b = select('minimal'),select('combined')
            if [x['network'] for x in a]!=[x['network'] for x in b]:
                raise ValueError('Network mismatch')
            for metric in ('shell','first','command','repeat','peak','shellRSS','firstRSS',
                           'shell_body','first_body','shell_hashMs','first_hashMs','worstTick'):
                values = [x[metric]-y[metric] if arm=='paired-savings' else
                          (x if arm=='minimal' else y)[metric] for x,y in zip(a,b)]
                summary.append(dict(variant=arm,cache=cache,metric=metric,median=median(values),
                                    minimum=min(values),maximum=max(values)))
    table(folder/'runs.csv',data)
    table(folder/'summary.csv',summary)


if __name__=='__main__':
    generate(list(map(json.loads,(HERE/'matrix.jsonl').read_text().splitlines())),
             Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
