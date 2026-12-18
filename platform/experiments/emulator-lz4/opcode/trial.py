# SPDX-License-Identifier: MIT
"""Single verified local browser trial. All experimental files stay private."""
from pathlib import Path
import json
import os
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
prior=runpy.run_path(str(HERE.parent/'diagnostic/run.py'))
parent=prior['parent']
study=parent['prev']['study']
bench=parent['bench']
stage=parent['stage']
CASES={
  0:('control',{}),
  1:('index',{}),
  2:('compact',{}),
  3:('index',{'first_heat':8000}),
  4:('index',{'first_heat':24000}),
  5:('index',{'recompile_misses':1024}),
  6:('index',{'recompile_misses':8192}),
  7:('index',{'miss_run':0}),
  8:('index',{'hot_count':65536}),
  9:('index',{'chaining':1}),
  10:('index',{'bucket_dispatch':0}),
  11:('index',{'outline':0}),
  12:('index',{'span_crossings':1024}),
  13:('index',{'page_clusters':0}),
  14:('index',{'jac_entries':4096}),
  15:('index',{'jac_entries':1024}),
  16:('wide',{}),
  17:('wide',{'jac_entries':4096}),
  18:('index',{}),19:('index',{}),20:('index',{})
}


def core(root,kind):
    pin=json.loads((HERE/'cores.json').read_text())[kind]
    for name in ['a','b']:
        stage.check(root/kind/(name+'.wasm'),pin)
    return (root/kind/'a.wasm').read_bytes(),pin


def loader(site, name, replacements):
    n=int(name)
    kind,settings=CASES[n]
    original=study.CASES['t10']
    study.CASES['t10']=dict(original,**{'x64_'+k:v for k,v in settings.items()})
    try:
        text=parent['loader'](site,delivery,replacements).decode()
    finally:
        study.CASES['t10']=original
    if n:
        body=core(Path(os.environ['BUILDS']),kind)
        text=study.hard.measure.bind(text,replacements,{'v86.wasm':body})
    if n>=18:
        from storage import install
        text=install(n,text,replacements,site,stage)
    return text.encode()


def main():
    global delivery
    os.umask(0o077)
    name, mode=sys.argv[1:]
    if int(name) not in CASES or mode not in ('ram','demand','cpu','accept'):
        raise ValueError('Unknown trial')
    delivery='ram' if mode in ('ram','cpu') else 'demand'
    if int(name)>=18 and delivery=='ram':
        raise ValueError('Storage tests must include demand traffic')
    handler=parent['Slow']
    handler.cache=False
    handler.audit=mode=='accept'
    handler.wait=0
    bench.Handler=handler
    bench.loader=loader
    with tempfile.TemporaryDirectory() as tmp:
        bench.HERE=Path(tmp)
        if mode=='accept':
            bench.HERE=HERE.parent
        else:
            script=prior['trial']('cpu') if mode=='cpu' else parent['trial'](delivery,'full')
            (bench.HERE/'trial.cjs').write_text(script)
        bench.bench(Path(os.environ['SITE']).resolve(),name,'accept' if mode=='accept' else 'full')
        if handler.unexpected_errors:
            raise ValueError('Unexpected HTTP error')


if __name__=='__main__':
    main()
