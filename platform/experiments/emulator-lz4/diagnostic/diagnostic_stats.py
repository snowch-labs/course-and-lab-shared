# SPDX-License-Identifier: MIT
"""Export allowlisted metrics, never guest files, addresses or browser profiles."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

ROUNDS = ('control1 control2 control3 kernel1 kernel2 kernel3 kernel4 cpu1 cpu2 cpu3 cpu4 '
          'stages1 stages2 stages3 split1 linker1 calls1 symbols1 touch1 touch2').split()
PILOTS = {'kernel2','cpu1'}
USAGE = 'user_us system_us minor major peak_KiB calls openat read mmap mprotect newfstatat write'.split()
WATCH = ('pty_init','chr_dev_init','param_sysfs_init','ahci_pci_driver_init','inet6_init',
         'slab_sysfs_init','kswapd_init')
SYMBOLS = {'decode10candidates':'lookup','cpu20run_long_instruction':'long_step',
           'pages13execute_inner':'dispatch','memory14translate_user':'translation',
           'execute7execute':'execute'}


def load(root, name):
    path = root/(name+'.json')
    if name.startswith('control'):
        path = root/name/'01-ram-full-0.json'
    result = json.loads(path.read_text())
    if (result.get('ok') is not True or result['after'] or result['marks']['misses']
            or result['marks']['loaded'] != 244629504):
        raise ValueError('Invalid verified RAM trial '+name)
    return result


def kernel(records):
    begin, rows = {}, []
    for row in records:
        name,kind,at,guest,jit,wasm,us=row
        if kind=='begin':
            if name in begin:
                raise ValueError('Duplicate start')
            begin[name]=row
        elif kind=='end':
            prior=begin.pop(name)
            if not re.fullmatch('[a-zA-Z0-9_.]+',name):
                raise ValueError('Unrecognised symbol')
            rows.append(dict(call=name,start_ms=prior[2],wall_ms=at-prior[2],
                             guest=guest-prior[3],compiled=jit-prior[4],
                             emitted=wasm-prior[5],reported_us=us))
    if begin or not set(WATCH).issubset({r['call'] for r in rows}):
        raise ValueError('Incomplete trace')
    return rows


def category(key):
    kind, _, symbol=key.split('|')
    if kind!='wasm':
        return 'idle' if symbol=='(idle)' else 'browser_js'
    if symbol.startswith('x64_page_'):
        return 'high_pages' if symbol.startswith('x64_page_ffffffff') else 'other_pages'
    for suffix,label in SYMBOLS.items():
        if symbol.endswith(suffix):
            return label
    return 'other_wasm'


def cpu(groups):
    for phase in ['init','handoff','shell','source','first','repeat']:
        data=Counter()
        for key,n in groups[phase].items():
            data[category(key)]+=n
        if not data.total():
            raise ValueError('Empty CPU interval')
        yield dict(through=phase,samples=data.total(),**{k:data[k] for k in
                   [*SYMBOLS.values(),'other_wasm','high_pages','other_pages','browser_js','idle']})


def stages(rows):
    if len(rows)!=16:
        raise ValueError('Incomplete phases')
    for i,(a,b) in enumerate(zip(rows[::2],rows[1::2])):
        name=['cc1','as','collect2','hello'][i%4]
        if (a['kind'],b['kind'],a['stage'],b['stage'])!=('START','FINISH',name,name):
            raise ValueError('Invalid pair')
        yield dict(run=1+i//4,stage=name,wall_ms=b['at']-a['at'],
                   guest=b['v'][-1]-a['v'][-1],jit=b['v'][0]-a['v'][0],
                   **dict(zip(USAGE,b['usage'],strict=True)))


def write(path, rows):
    with path.open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def report(root, output):
    times, profiles, calls, costs = [], [], [], []
    for name in ROUNDS:
        t=load(root,name)
        e=t['events']
        meta=dict(trial=name,pilot=int(name in PILOTS))
        after=e.get('prepare',e.get('source'))
        v=t['stats']['shell']
        times.append(dict(**meta,ready=e['ready'],vm=e['vm'],init=e['init'],
                          handoff=e['handoff'],prompt=e['shell'],bash=e['interactive'],
                          ping=e['ping'],resident_prompt=e['shell']-e['ready'],
                          init_count=t['stats']['init'][-1],shell_count=v[-1],
                          shell_jit=v[0],shell_emitted=v[13],peak_KiB=t['peakKiB'],
                          prepare=e['source']-after if after else None,
                          compile=e['first']-e['source'] if after else None,
                          inclusive=e['first']-after if after else None,
                          first=e.get('first'),repeat=e['repeat']-e['first'] if after else None))
        dx=t.get('diagnosis',{})
        for key,fn,dest in [('kernel',kernel,calls),('cpu',cpu,profiles),('phases',stages,costs)]:
            if key in dx:
                dest.extend(dict(**meta,**r) for r in fn(dx[key]))
        if name=='symbols1':
            mapping=[]
            for phase in ['init','first','repeat']:
                pages=dx['pages'][phase]
                for rank,row in enumerate(pages,1):
                    only_lz4=bool(row['symbols']) and all(s.startswith('LZ4_') for s in row['symbols'])
                    mapping.append(dict(phase=phase,rank=rank,samples=row['samples'],
                                        lz4_only=int(only_lz4)))
            write(output/'pages.csv',mapping)
        if name=='linker1':
            metrics=[]
            for phase in ['first','repeat']:
                if len(dx[phase])!=6:
                    raise ValueError('Unexpected number of process starts')
                for index,values in enumerate(dx[phase],1):
                    if len(values)!=4 or not all(type(v) is int and v>=0 for v in values):
                        raise ValueError('Invalid loader readings')
                    metrics.append(dict(phase=phase,ordinal=index,start_ticks=values[0],
                                        relocation_ticks=values[1],relocations=values[2],
                                        load_ticks=values[3]))
            write(output/'loader.csv',metrics)
        if name=='split1':
            steps=dx['steps']
            if [row['stage'] for row in steps]!=['preprocess','compile','assemble','link','execute']*2:
                raise ValueError('Unexpected step')
            write(output/'split.csv',[dict(run=1+i//5,stage=r['stage'],ms=r['duration'])
                                      for i,r in enumerate(steps)])
    for file,rows in [('timings',times),('initcalls',calls),('cpu',profiles),('stages',costs)]:
        write(output/(file+'.csv'),rows)


if __name__ == '__main__':
    report(*map(Path,sys.argv[1:]))
