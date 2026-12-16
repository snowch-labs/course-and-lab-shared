"""Record only counters and timings, never course files, console output or URLs."""
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1])
target = Path(__file__).parent
kind = sys.argv[2]
names = {'breakdown':['breakdown'],'profile':['stock','single','sync','control'],
         'matrix':[f'{a}{n}' for n in range(1,6) for a in ['minimal','combined']]+['boot','gcc'],
         'course':['course1','course2']}[kind]
rows = []
for case in names:
    path = folder/(case+('.jsonl' if kind=='matrix' else '.json'))
    for line in path.read_text().splitlines():
        trial = json.loads(line)
        row = {k:trial[k] for k in ('browser','variant','pair','cache','peak','tick','net') if k in trial}
        row.update(case=case, passed=not bool(trial.get('error')), marks={})
        for stage,m in trial['marks'].items():
            record = {k:v for k,v in m.items() if k in ('t','rss','cpu','hashMs','hashes','requests','generated',
                                                        'jit','parts','passed','exercises')}
            if stage in ('shell','first','repeat'):
                files = [f for f in trial.get('files',[]) if f[2]<=m['t']]
                record['body'] = sum(f[3] for f in files if f[4])
                record['disk'] = sum(f[0].startswith(('base/','c-dev/')) for f in files)
            row['marks'][stage] = record
        rows.append(row)
        print(case, row['cache'], row['passed'], *(row['marks'].get(key,{}).get('t','-')
              for key in ['kernel','init','firstNonHeader','shell','first','repeat']),row['peak'],row.get('tick'))
with (target/(kind+'.jsonl')).open('w') as out:
    for row in rows:
        print(json.dumps(row,separators=(',',':')), file=out)
