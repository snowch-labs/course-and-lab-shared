# SPDX-License-Identifier: MIT
"""Private single-guest experiment. Never writes the site or original emulator."""
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'harden-linux'))
spec = importlib.util.spec_from_file_location('hardened', HERE.parent/'harden-linux/run.py')
hard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hard)
hardened_loader = hard.loader
kernel = runpy.run_path(str(HERE.parent/'kernel-startup/experiment.py'))
bench = hard.bench
once = hard.stage.once
CASES = {'stock': {}, 'control': {'x64_first_heat': 2000}}
for i, heat in enumerate([1000, 4000, 8000, 16000, 24000, 32000, 64000], 1):
    CASES[f't{i:02}'] = {'x64_first_heat': heat}

# Change one factor relative to t04. Keep the guest and disk invariant.
for i, (key, value) in enumerate([
    ('recompile_misses', 256), ('recompile_misses', 1024),
    ('recompile_misses', 4096), ('jac_entries', 4096),
    ('legacy_heat', 100000), ('page_clusters', 0),
    ('hot_inline', 0), ('chaining', 1),
], 8):
    CASES[f't{i:02}'] = dict(CASES['t04'], **{'x64_'+key: value})

# Test whether the unmodified emulator is sufficient, then bracket t10.
CASES.update({
    't16': {'x64_recompile_misses': 1024},
    't17': {'x64_recompile_misses': 4096},
    't18': dict(CASES['t10'], x64_first_heat=8000),
    't19': dict(CASES['t10'], x64_first_heat=24000),
    't20': dict(CASES['t10'], x64_hot_inline=0),
})


def loader(site, name, replacements):
    switches = CASES[name]
    text = hardened_loader(site, 'lz4', replacements).decode()
    if 'x64_first_heat' in switches:
        text = kernel['replace_core'](text, replacements, Path(os.environ['CORE']))
    if switches:
        text = once(text, 'wasm_fn:', 'jit_switches: '+json.dumps(switches)+', wasm_fn:')
    text = once(text, '    vm = new V86({', '    let core;\n    vm = new V86({')
    text = once(text, 'async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,',
                'async imports => core = (await WebAssembly.instantiate(wasm, imports)).instance.exports,')
    probe = once((HERE/'probe.js').read_text(), 'EXPECTED_SETTINGS', json.dumps(switches))
    return once(text, '    return vm;', probe+'\n    return vm;').encode()


if __name__ == '__main__':
    os.umask(0o077)
    site = Path(os.environ['SITE']).resolve()
    name, mode = sys.argv[1:]
    if mode in ('lesson', 'extended'):
        # Reuse the existing read-only course path and its input checks.
        hard.loader = loader
        hard.run(site, name, mode)
    elif mode in ('screen', 'c-dev', 'accept'):
        bench.HERE = HERE
        bench.loader = loader
        bench.bench(site, name, mode)
    else:
        raise ValueError('Unsupported workload')
