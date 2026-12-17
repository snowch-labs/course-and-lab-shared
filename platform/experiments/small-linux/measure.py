# SPDX-License-Identifier: MIT
"""Private v64 experiment. The stock guest and all reference pins stay intact."""
import json
import os
from pathlib import Path
import sys

from helpers import DEV, HERE, stage

sys.path.insert(0,str(DEV))
import bench
sys.path.pop(0)

BASE = '0a1426b476f9bf6d1d53af5b9855e54d6c3847310940a81818cae2cfdd138f8c'
BOOT = '65c77f47168eef26a0f6d8d8da9d64c7d7f7c191f92123b11f5e51a9c34d84c3'
original = bench.loader


def bind(text, replacements, assets):
    for profile in ('base','c-dev'):
        key = '/'+profile+'.json'
        before = replacements[key]
        info = json.loads(before)
        for filename, (data, pin) in assets.items():
            if stage.sha(data) != pin:
                raise ValueError('Trial asset digest mismatch')
            info['files'][filename] = pin
            replacements['/'+filename] = data
        after = (json.dumps(info,indent=2,sort_keys=True)+'\n').encode()
        text = stage.once(text,stage.sha(before),stage.sha(after))
        replacements[key] = after
    return text


def loader(site, name, replacements):
    if name == 'control':
        return original(site,'lean+direct',replacements)
    label, _, variant = name.partition('+')
    pins = json.loads((HERE/'kernels.json').read_text())
    if variant not in ('','acpi','trace') or label not in pins or label == 'lzo':
        raise ValueError('Unreviewed trial')
    root = Path(os.environ['TRIAL_DISKS'])
    bench.DISKS['built'] = BASE
    text = original(site,'lean+built',replacements).decode()
    item = pins[label]
    stage.check(root/(label+'.config'), item['config'])
    assets = {}
    for key,path,pin in [('linux.bin',root/(label+'.bin'),item['kernel']),
                         ('boot.cpio',root/'built.cpio',BOOT)]:
        stage.check(path,pin)
        assets[key] = (path.read_bytes(),pin)
    text = bind(text,replacements,assets)
    if variant == 'trace':
        text = stage.once(text,'loglevel=5','loglevel=7 debug earlyprintk=serial,ttyS0,115200')
    elif variant == 'acpi':
        text = stage.once(text,'acpi=off ', '')
    return text.encode()


if __name__ == '__main__':
    os.umask(0o077)
    stage.verify(Path(sys.argv[1]).resolve())
    bench.loader = loader
    bench.bench(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3])
