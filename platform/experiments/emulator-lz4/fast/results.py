# SPDX-License-Identifier: MIT
"""Export numeric observations only, without guest output or private input paths."""
import csv
import json
from pathlib import Path
import sys

PAIRS=('short','short2','short3','short4','short5')
RECOVERY=('cold','repair','eviction','clear','disabled')
COURSE=('direct','extended','course/cold','course/warm','practice')
FIELDS=('prompt','interactive','agent','install','uploaded','workspace','first',
        'library','examples','entropy','practice')


def require(test, description):
    if not test:
        raise ValueError(description)


def row(root, key):
    result=json.loads((root/(key+'.json')).read_text())
    require(result['ok'] is True and result['chromium']=='160.0.8195.19',key)
    e=result['events']
    require(0<e['prompt']<e['first']<e['repeat'],key)
    out={'trial':key}
    for field in FIELDS:
        if field in e:
            out[field+'_ms']=e[field]
    out['repeat_duration_ms']=e['repeat']-e['first']
    if key in COURSE:
        require(e['agent']<e['workspace']<e['first'],key)
        out['peak_KiB']=result['peakKiB']
        out['first_bytes']=result['bytes']['first']
        if key in ('extended','practice'):
            require(e['repeat']<e['library']<e['examples']<e['policy']<e['entropy'],key)
        if key=='practice':
            require(result['starters']==6 and result['passes']==24,key)
        if key in ('direct','extended'):
            require(result['unavailable']==0 and result['bundles']==(5 if key=='extended' else 0),key)
            for stage in ('workspace','first','examples'):
                if stage in e:
                    out[stage+'_demand']=sum(t<=e[stage] and name in result['blocks']
                                            for name,t in result['reads'])
    else:
        require(e['prompt']<=e['interactive']<e['first'],key)
        out['repeat_bytes']=result['bytes']
    if 'reuse' in result:
        cache=result['reuse']
        step=key.split('/')[1]
        require(result['name']==step and cache['errors']==0,key)
        require(cache['rejected']==int(step=='repair'),key)
        if step=='cold':
            require(cache['hits']==0 and cache['writes']>=11 and result['bundles']==5,key)
        elif step=='warm':
            require(cache['hits']>=11 and result['bundles']==0,key)
        elif step in ('eviction','repair'):
            require(cache['hits']>=10 and cache['writes']>=1 and result['bundles']==1,key)
        else:
            require(step in ('disabled','clear') and not cache['hits'] and not cache['writes'],key)
        for field in ('hits','reused','writes','stored','rejected'):
            out[field]=cache[field]
    if 'bundles' in result:
        out['bundles']=result['bundles']
    require(all(type(v) is int and v>=0 for k,v in out.items() if k!='trial'),key)
    return out


def export(root, stream):
    keys=list(COURSE)
    keys+=[pair+'/'+step for pair in PAIRS for step in ('cold','warm')]
    keys+=['recover/'+step for step in RECOVERY]
    rows=[row(root,key) for key in keys]
    writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                          lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


if __name__=='__main__':
    export(Path(sys.argv[1]),sys.stdout)
