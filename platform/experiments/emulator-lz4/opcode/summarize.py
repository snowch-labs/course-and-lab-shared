# SPDX-License-Identifier: MIT
"""Create the descriptive tables from the checked exports."""
from collections import defaultdict
from csv import DictReader
from pathlib import Path
from statistics import median
import sys

LABELS = [
    'Original t10 control','Full offset table','Seven-bank offset table',
    'First translation at 8,000','First translation at 24,000',
    'Recompile after 1,024 misses','Recompile after 8,192 misses',
    'Disable miss runs','Hot threshold 65,536','Page chaining',
    'Disable bucket dispatch','Disable outlining','Span crossings 1,024',
    'Disable page clusters','4,096 access entries','1,024 access entries',
    '1,024 translation slots','1,024 slots and 4,096 access entries',
    '64 KiB blocks','Store cc1 uncompressed','Store five tools uncompressed',
]


def read_csv(file):
    with file.open() as handle:
        return list(DictReader(handle))


def interval(items, digits=2):
    def value(n):
        return f'{n:.{digits}f}'
    return f'{value(median(items))} ({value(min(items))}–{value(max(items))})'


def tables(root):
    groups=defaultdict(lambda:defaultdict(list))
    for row in read_csv(root/'results.csv'):
        groups[row['batch']][int(row['case'])].append(row)
    yield '# Trial results'
    yield ''
    yield 'All elapsed times are seconds. RSS is sampled renderer MiB.'
    yield 'Full and compact refer to the lookup table. Every run uses the complete C profile.'
    yield 'See the [report](README.md) for method, limits and decisions.'
    yield ''
    yield '## CPU screen after verified residency'
    yield ''
    yield 'Rows show medians where repeated. First includes boot and execution.'
    yield 'CPU sums renderer CPU seconds since navigation through first output.'
    yield ''
    yield '| Round | Change | Runs | Bash | First | Repeat | CPU | RSS |'
    yield '|---:|---|---:|---:|---:|---:|---:|---:|'
    for n in range(18):
        rows=groups['screen'][n]
        values=[median(int(row[k]) for row in rows)/1000 for k in
                ('after_ready_prompt','after_ready_first','repeat','first_cpu')]
        rss=median(int(r['peak_KiB']) for r in rows)/1024
        text=' | '.join(f'{v:.2f}' for v in values)
        yield f'| {n} | {LABELS[n]} | {len(rows)} | {text} | {rss:.0f} |'
    yield ''
    yield '## Demand confirmation from navigation'
    yield ''
    yield 'Three fresh sessions per configuration. Median (minimum–maximum).'
    yield ''
    yield '| Metric | Original | Full | Compact |'
    yield '|---|---:|---:|---:|'
    for title,key,scale in [('Prompt','prompt',1000),('Checked Bash command','bash',1000),
                            ('First program','first',1000),('Compile and run','gcc',1000),
                            ('Repeat','repeat',1000),('Renderer CPU','first_cpu',1000),
                            ('RSS','peak_KiB',1024),('First body MiB','first_body',1048576)]:
        cells=[interval([int(r[key])/scale for r in groups['confirm'][n]]) for n in range(3)]
        yield '| '+title+' | '+' | '.join(cells)+' |'
    yield ''
    yield '## Replication from navigation'
    yield ''
    yield 'Two further pairs in opposite order after candidate selection.'
    yield 'Five-run summaries include the first three for each build.'
    yield 'The separate disk controls use a different batch and are excluded.'
    yield ''
    yield '| Metric | Original extra pair of runs | Full extra pair of runs | Original five | Full five |'
    yield '|---|---|---|---|---|'
    for title,key,scale in [('Prompt','prompt',1000),('Checked Bash command','bash',1000),
                            ('First program','first',1000),('Compile and run','gcc',1000),
                            ('Repeat','repeat',1000),('Renderer CPU','first_cpu',1000),
                            ('RSS','peak_KiB',1024)]:
        extra=[[int(r[key])/scale for r in groups['replicate'][n]] for n in range(2)]
        combined=[[int(r[key])/scale for r in groups['confirm'][n]]+extra[n] for n in range(2)]
        cells=[', '.join(f'{v:.3f}' for v in row) for row in extra]
        cells.extend(interval(row,3) for row in combined)
        yield '| '+title+' | '+' | '.join(cells)+' |'
    yield ''
    yield '## CPU samples'
    yield ''
    yield 'One fresh RAM run each. Shares of renderer leaf samples, including idle.'
    yield 'Inlining can move costs to another symbol. Shell includes the init interval.'
    yield ''
    yield '| Round | Through | Samples | Lookup | Long step | Page dispatch | Translation |'
    yield '|---:|---|---:|---:|---:|---:|---:|'
    for r in read_csv(root/'samples.csv'):
        count=int(r['samples'])
        shares=' | '.join(f'{100*int(r[k])/count:.1f}%' for k in
                          ['lookup','long_step','dispatch','translate'])
        yield f"| {r['case']} | {r['phase']} | {count} | {shares} |"
    yield ''
    yield '## C layer from navigation'
    yield ''
    yield 'Demand controls bracket the three storage trials. The table includes both controls.'
    yield ''
    yield '| Round | Change | Bash | First | Compile | Repeat | RSS | First body MiB |'
    yield '|---:|---|---:|---:|---:|---:|---:|---:|'
    for r in sorted((r for rows in groups['storage'].values() for r in rows),key=lambda r:int(r['order'])):
        n=int(r['case'])
        times=' | '.join(f'{int(r[k])/1000:.2f}' for k in ['prompt','first','gcc','repeat'])
        yield f"| {n} | {LABELS[n]} | {times} | {int(r['peak_KiB'])/1024:.0f} | {int(r['first_body'])/1048576:.2f} |"


if __name__=='__main__':
    print('\n'.join(tables(Path(sys.argv[1]))))
