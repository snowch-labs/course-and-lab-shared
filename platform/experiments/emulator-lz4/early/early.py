# SPDX-License-Identifier: MIT
"""Private diagnostic only. Run without publishing guest output."""
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
prior = HERE.parent/'followup'
study = runpy.run_path(str(prior/'run.py'))


def configure(text, name):
    once = study['stage'].once
    kind, _, count = name.partition('-')
    if count not in ('', '0', '4', '16', '64', '256') or name.endswith('-'):
        raise ValueError('Unexpected count')
    if kind == 'compact':
        text = once(text, 'memory_size: 768 *', 'memory_size: 256 *')
        kind = 'normal'
    if count:
        text = once(text, 'loglevel=5', 'loglevel=5 pty.legacy_count='+count)
    if kind in ('verbose', 'calls'):
        flags = 'loglevel=7 earlycon=uart8250,io,0x3f8,115200n8'
        if kind == 'calls':
            flags += ' initcall_debug loglevel=8'
        text = once(text, 'loglevel=5', flags)
        text = once(text, '    return vm;', r'''
    let line = '', done = false;
    const marks = [];
    vm.phaseStats = () => marks;
    vm.add_listener('serial0-output-byte', byte => {
      if (done) return;
      if (byte !== 10) {
        line = (line + String.fromCharCode(byte)).slice(-600);
        return;
      }
      const v = vm.measureTier();
      marks.push([Math.round(performance.now()), v.at(-1), v[0], v[7], v[13],
        line.trim().replace(/^\[[ 0-9.]+\]\s*/, '').replace(/[a-f0-9]{8,}/gi, '_').slice(0,90)]);
      if (line.includes('v64-init: loading')) done = true;
      line = '';
    });
    return vm;''')
    elif kind != 'normal':
        raise ValueError('Unknown variant')
    return text


def loader(site, name, replacements):
    text = study['loader'](site, 't10', replacements).decode()
    return configure(text, name).encode()


def terminal(site, name, bench):
    import json
    import tempfile

    expected = name.partition('-')[2] or '256'
    test = json.dumps((HERE/'terminal.py').read_text())
    script = study['stage'].once((prior/'trial.cjs').read_text(), "mark('ping');", r"""
        mark('ping');
        await vm.create_file('/pty.py',new TextEncoder().encode(SCRIPT));
        await command('python3 -IS /mnt/host/pty.py COUNT', /\nUNIX98-OK\r?\n/);
        mark('terminals');""".replace('COUNT', expected).replace('SCRIPT', test))
    with tempfile.TemporaryDirectory() as tmp:
        bench.HERE = Path(tmp)
        (bench.HERE/'trial.cjs').write_text(script)
        bench.bench(site, name, 'terminal')


def run(site, name, mode):
    bench = study['bench']
    bench.loader = loader
    if mode == 'terminal':
        terminal(site, name, bench)
    elif mode == 'lesson':
        hard = study['study'].hard
        hard.loader = loader
        hard.run(site, name, mode)
    elif mode in ('full', 'screen', 'double', 'accept'):
        bench.HERE = prior.parent if mode == 'accept' else prior
        bench.bench(site, name, mode)
    else:
        raise ValueError('Unexpected test')


if __name__ == '__main__':
    os.umask(0o077)
    run(Path(os.environ['SITE']).resolve(), *sys.argv[1:])
