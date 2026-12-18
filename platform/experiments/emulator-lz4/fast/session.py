# SPDX-License-Identifier: MIT
"""Build a private, cancellable Fast loader from the unmodified reviewed inputs."""
import json
import os
from pathlib import Path

from assemble import HERE, digest, verified


def section(text, start, end):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('Unexpected Fast source layout')
    a, b = text.index(start), text.index(end)
    if b <= a:
        raise ValueError('Reversed Fast source section')
    return text[a:b].rstrip()


def loader(source):
    if digest(source) != '84d9b5e31245f9a573d41cd6726a8d6eeb38ef52782a0f23be99b47b861762da':
        raise ValueError('Unknown upstream Fast loader')
    text = source.decode()
    index = (HERE / 'inventory.json').read_bytes()
    if digest(index) != '90cc70d111e41c9172bd5bd71609e0b3fc81036126f0bec02d0536ad2d99caf4':
        raise ValueError('Unknown Fast inventory')
    inventory = json.loads(index)
    # Keep the exact pack layout, disk protocol, decompression checks, emulator
    # configuration and active JIT settings. Exclude the experimental store.
    const = section(text, 'const packs = ', 'const all = false;').splitlines()[0]
    checks = section(text, 'async function check(', 'async function install(')
    disk = section(text, 'export function disk(', 'let prepared;').removeprefix('export ')
    # Never deliver a cached read back to a disposed emulator.
    disk = disk.replace('        done(result);', '        if (!signal.aborted) done(result);')
    machine = section(text, 'vm = new V86({', '    return vm;')
    # The prototype's inactive module-cache branch has no session lifetime.
    machine = machine.replace('const hit = !!prepared;', 'const hit = false;').replace(
        'prepared || await WebAssembly.compile(wasm);', 'await WebAssembly.compile(wasm);').replace(
        '          if (false) prepared = module;', '          signal.throwIfAborted();')
    if 'prepared' in machine:
        raise ValueError('Unexpected shared module state')
    template = (HERE / 'session.mjs').read_text()
    for tag, code in [
        ('INPUTS', 'const inventory = ' + json.dumps(inventory, sort_keys=True) +
         ';\n' + const + '\n' + checks),
        ('DISK', disk), ('MACHINE', machine),
    ]:
        key = '/* ' + tag + ' */'
        if template.count(key) != 1:
            raise ValueError('Invalid session template')
        template = template.replace(key, code)
    data = template.encode()
    if digest(data) != 'e08856bad278070c17e9745adc65bda74c1ebca11d63083fbca8a3036a644b88':
        raise ValueError('Session loader differs from reviewed bytes')
    return data


if __name__ == '__main__':
    import sys
    data = loader(verified(Path(os.environ['SITE']))['/profiles.mjs'])
    with Path(sys.argv[1]).open('xb') as f:
        f.write(data)
    print(digest(data))
