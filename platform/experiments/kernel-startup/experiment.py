# SPDX-License-Identifier: MIT
"""Private timing controls. Reuse the pinned C guest and full browser checks."""
from pathlib import Path
import hashlib
import lzma
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'debian-startup'))
import bench
sys.path.pop(0)

sys.path.insert(0,str(HERE.parent/'jslinux-study'))
import payload
sys.path.pop(0)

original = bench.loader
SWITCHES = {
    'loops': {'x64_loops': 1},
    'inline': {'x64_hot_count': 65536},
    'chain': {'x64_chaining': 1},
    'cache': {'x64_jac_entries': 4096},
    'miss': {'x64_recompile_misses': 512},
}
OPTIONS = {
    'atomic': 'noreplace-smp',
    'atomic-trace': 'noreplace-smp debug earlyprintk=serial,ttyS0,115200',
    'plain-trace': 'debug earlyprintk=serial,ttyS0,115200',
    'control': '',
    'trace': 'debug earlyprintk=serial,ttyS0,115200 initcall_debug',
}


def signatures(image):
    # Verify layout, bounds, trailer and both digests before deriving private probes.
    payload.inspect(image)
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ,memlimit=64*1024*1024)
    raw = decoder.decompress(image[0x52cc:0x52cc+0x7c3aa0],max_length=payload.SIZE+1)
    if hashlib.sha256(raw).hexdigest() != payload.UNPACKED:
        raise ValueError('Wrong payload')
    result = []
    for offset in (0, 0x200000, 0x1000000, 0x2006040, 0x3e00000, 0x3edab00):
        sample = raw[offset:offset+32]
        if len(sample) != 32 or raw.count(sample) != 1 or sample in image:
            raise ValueError('Ambiguous probe')
        result.append([offset, hashlib.sha256(sample).hexdigest()])
    result.append([0, result[1][1]])
    return result


STOCK = 'b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35'
EXPERIMENT = 'd4596b03d4954ceca7a0dfaf537058305031b554b9ec128b6161db7a9375ed25'


def replace_core(text, replacements, root):
    if not EXPERIMENT:
        raise ValueError('Unreviewed core')
    for file, pin in [('stock', STOCK), ('a', EXPERIMENT), ('b', EXPERIMENT)]:
        bench.stage.check(root/(file+'.wasm'), pin)
    wasm = (root/'a.wasm').read_bytes()
    if bench.stage.sha(wasm) != EXPERIMENT:
        raise ValueError('Core drift')
    replacements['/v86.wasm'] = wasm
    for name in ('/base.json','/c-dev.json'):
        before = replacements[name]
        after = bench.stage.once(before.decode(), STOCK, EXPERIMENT).encode()
        text = bench.stage.once(text, bench.stage.sha(before), bench.stage.sha(after))
        replacements[name] = after
    return text


def loader(site, name, replacements):
    text = original(site, 'lean+direct', replacements).decode()
    if name == 'progress':
        expected = signatures((site/'linux.bin').read_bytes())
        monitor = (HERE/'progress.js').read_text()
        text = bench.stage.once(text, '    return vm;',
            monitor+'    vm.add_listener(\'emulator-started\', () => progress(vm, '+json.dumps(expected)+'));\n    return vm;')
        name = 'count-control'
    detailed = name.startswith('count-')
    if detailed:
        name = name.removeprefix('count-')
        observe = (HERE/'counters.js').read_text()
        text = bench.stage.once(text, '    vm = new V86({', observe+'    let stat;\n    vm = new V86({')
        text = bench.stage.once(text,
            'async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,',
            '''async imports => {
            const {instance} = await WebAssembly.instantiate(wasm, imports);
            stat = instance.exports.jit_stat;
            return instance.exports;
          },''')
        text = bench.stage.once(text, '    return vm;', '    observe(vm, (...args) => stat(...args));\n    return vm;')
    if name.startswith('heat'):
        value = name[4:]
        if value not in ('1000', '2000', '8000', '16000', '32000'):
            raise ValueError('Unsupported trial')
        text = replace_core(text, replacements, Path(os.environ['TRIAL_DISKS'])/'core')
        text = bench.stage.once(text, 'wasm_fn:',
            'jit_switches: {x64_first_heat: '+value+'}, wasm_fn:')
        name = 'control'
    if name not in OPTIONS and name not in SWITCHES:
        raise ValueError('Unknown variant')
    if name in SWITCHES:
        text = bench.stage.once(text, 'wasm_fn:', 'jit_switches: '+json.dumps(SWITCHES[name])+', wasm_fn:')
        name = 'control'
    flags = OPTIONS['plain-trace' if detailed else name]
    if flags:
        level = '8' if 'debug' in flags else '5'
        text = bench.stage.once(text, 'loglevel=5', 'loglevel='+level+' '+flags)
    return text.encode()


if __name__ == '__main__':
    os.umask(0o077)
    bench.loader = loader
    bench.bench(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3] if len(sys.argv)>3 else 'c-dev')
