# SPDX-License-Identifier: MIT
"""Allowlisted export of wall times and aggregate counters from successful runs."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

GROUPS={
    'screen': ('ram', [*range(10),0,*range(10,18),1,0]),
    'confirm': ('demand', [0,1,2,1,2,0,2,0,1]),
    'profiles': ('cpu',[0,1,2]),
    'storage': ('demand',[1,18,19,20,1]),
    'replicate': ('demand',[1,0,0,1]),
}


def parse(t,n,mode):
    if (t.get('ok') is not True or t['name']!=str(n) or t['profile']!='full'
            or t['stats']['first'][2] or t['stats']['repeat'][2]):
        raise ValueError('Unexpected trial or failed translation')
    if t['chromium']!='160.0.8195.19' or t['module'][0] or t['cacheHits']:
        raise ValueError('Changed browser or reused resources')
    marks=t['marks']
    if mode in ('ram','cpu'):
        if t['after'] or marks['misses'] or marks['loaded']!=244629504:
            raise ValueError('Unexpected post-residency request')
    elif mode=='demand':
        if (marks['loaded'] or not marks['misses'] or not t['after']
                or len(marks['misses'])!=len(t['blocks'])):
            raise ValueError('Missing demand traffic')
    else:
        raise ValueError('Unknown mode')
    e=t['events']
    series='ready vm init handoff shell interactive ping source first repeat'.split()
    if any(type(e[key]) is not int or e[key]<1 for key in series):
        raise ValueError('Invalid duration')
    if any(e[a]>e[b] for a,b in zip(series,series[1:])):
        raise ValueError('Unexpected event order')
    shell=t['stats']['shell']
    v=t['stats']['first']
    row=dict(case=n,compile_us=round(1000*t['module'][1]),instantiate_us=round(1000*t['module'][2]),
             prompt_blocks=t['shellBlocks'],ready=e['ready'],vm=e['vm'],init=e['init'],handoff=e['handoff'],
             prompt=e['shell'],bash=e['interactive'],ping=e['ping'],first=e['first'],
             after_ready_prompt=e['shell']-e['ready'],after_ready_first=e['first']-e['ready'],
             gcc=e['first']-e['source'],repeat=e['repeat']-e['first'],
             prompt_cpu=t['shellCpuMs'],first_cpu=t['firstCpuMs'],peak_KiB=t['peakKiB'],
             prompt_body=t['bytes'][0],first_body=t['bytes'][1],individual=len(t['blocks']),
             prompt_jit=shell[0],first_jit=v[0],first_recompiled=v[3],first_walks=v[7],
             first_translated=v[11],first_steps=v[12],first_wasm=v[13],first_guest=v[-1])
    if any(type(z) is not int or z<0 for z in row.values()):
        raise ValueError('Invalid counter')
    return row


def profile(dx):
    labels={'decode10candidates':'lookup','cpu20run_long_instruction':'long_step',
            'pages13execute_inner':'dispatch','memory14translate_user':'translate'}
    for phase in ['init','shell','first','repeat']:
        parts=['init','handoff','shell'] if phase=='shell' else [phase]
        bins=Counter()
        for part in parts:
            for key,v in dx['cpu'][part].items():
                kind,_,symbol=key.split('|')
                group='other'
                if kind=='wasm':
                    group=next((g for end,g in labels.items() if symbol.endswith(end)),'other')
                bins[group]+=v
        yield dict(phase=phase,samples=bins.total(),**{k:bins[k] for k in labels.values()})


def export(root,output,groups):
    timing,profiles=[],[]
    for group in groups:
        mode,order=GROUPS[group]
        paths=sorted((root/group).glob('*.json'))
        for i,(path,n) in enumerate(zip(paths,order,strict=True),1):
            if path.name!=f'{i:02}-{n}-{mode}.json':
                raise ValueError('Order drift')
            t=json.loads(path.read_text())
            timing.append(dict(batch=group,order=i,**parse(t,n,mode)))
            if mode=='cpu':
                profiles.extend(dict(case=n,**r) for r in profile(t['diagnosis']))
    for name,rows in [('results',timing),('samples',profiles)]:
        if rows:
            with (output/(name+'.csv')).open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)


if __name__=='__main__':
    export(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:] or GROUPS)
