# SPDX-License-Identifier: MIT
"""Instrument the pinned RAM trial without modifying the guest disks."""
import base64
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
parent = runpy.run_path(str(HERE.parent/'ceiling/run.py'))
once, bench = parent['once'], parent['bench']


def loader(site, name, replacements):
    text = parent['loader'](site, 'ram', replacements).decode()
    if name == 'kernel':
        text = once(text, 'loglevel=5',
                    'loglevel=7 earlycon=uart8250,io,0x3f8,115200n8 initcall_debug loglevel=8')
        text = once(text, '    return vm;', (HERE/'boot.js').read_text()+'\n    return vm;')
    return text.encode()


def trial(name):
    js = parent['trial']('ram', 'full')
    js = once(js, 'return {marks:', 'return {diagnosis,marks:')
    js = once(js, 'const {bootProfile,marks}', 'const diagnosis={}; const {bootProfile,marks}')
    commands = (HERE.parent/'ceiling/commands.js').read_text()
    if name == 'kernel':
        replacement = 'diagnosis.kernel=vm.bootSamples();'
    elif name in ('cpu','symbols'):
        replacement = commands
        if name == 'symbols':
            replacement += (HERE/'symbols.js').read_text()
        js = once(js, 'await page.goto(url,', (HERE/'start.js').read_text()+'\n    await page.goto(url,')
        js = once(js, 'Object.assign(result,await measure(0));',
                  'Object.assign(result,await measure(0));\n'+(HERE/'stop.js').read_text())
    else:
        replacement = compiler(name, commands)
    if name == 'build':
        dest = Path(os.environ['OUT']).resolve()
        if dest.exists() or dest.is_relative_to(HERE.parents[3]):
            raise ValueError('Use a fresh private output outside Git')
        js = once(js, 'result.ok = true;', """
    const bytes = Buffer.from(result.diagnosis.binary,'base64');
    delete result.diagnosis.binary;
    fs.writeFileSync(process.env.OUT,bytes,{mode:0o600,flag:'wx'});
    result.ok = true;""")
    return once(js, commands, replacement)


SOURCE = '9acf036b213110a3f35efc7e70a4166c421ace858d2109e6e7a9ca8f1d9175c4'
BINARY = '68973ab5972180dd490ef732745fc926f050aa6857374b9c630477e71459696b'


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Diagnostic file drift')
    return data


def compiler(name, commands):
    if name == 'build':
        return once((HERE/'build.js').read_text(), 'PROBE_SOURCE',
                    json.dumps(checked(HERE/'probe.c', SOURCE).decode()))
    if name not in ('linker', 'split', 'stages', 'calls', 'touch'):
        raise ValueError(name)
    script = (HERE/('stages.js' if name in ('calls', 'touch') else name+'.js')).read_text()
    if name in ('stages','calls','touch'):
        body = checked(Path(os.environ['PROBE']), BINARY)
        script = once(script, 'CONTENT', json.dumps(base64.b64encode(body).decode()))
        script = once(script, 'PIN', json.dumps(BINARY))
        script = script.replace('PREFIX', 'COUNT_CALLS=1 ' if name=='calls' else '')
    if name == 'touch':
        script = once(script, "mark('source');", """
        mark('prepare');
        await command('cat /usr/lib/gcc/x86_64-linux-gnu/12/cc1 > /dev/null', /EXIT=0/);
        mark('source');""")
    start = commands.index("mark('source');")
    end = commands.index('await command("echo ')
    return commands[:start]+script+commands[end:]


def main():
    os.umask(0o077)
    name, = sys.argv[1:]
    parent['Slow'].cache = False
    parent['Slow'].audit = False
    parent['Slow'].wait = 0
    bench.Handler = parent['Slow']
    bench.loader = loader
    with tempfile.TemporaryDirectory() as tmp:
        bench.HERE = Path(tmp)
        (bench.HERE/'trial.cjs').write_text(trial(name))
        bench.bench(Path(os.environ['SITE']).resolve(), name, 'full')


if __name__ == '__main__':
    main()
