# SPDX-License-Identifier: MIT
"""Build the two private startup helpers without loadable module operations."""
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DEV = HERE.parent/'debian-startup'
MIN = HERE.parent/'musl-boot/minimal'
sys.path[:0] = [str(MIN), str(HERE.parent/'linux-compare')]
import audit
import stage


def sources(name):
    if name == 'init':
        path = MIN/'init.c'
        stage.check(path, 'c2574173a178d91801a8628a3331dfb1031a52d9f2a162f909f36258f42017f9')
        text = path.read_text()
        text = text[:text.index('static void modules(')]+text[text.index('struct layer {'):]
        return stage.once(text, '    modules();\n', '')
    path = DEV/'setup.c'
    stage.check(path,'047dbc241084d67d102ce114a73b5e6ceae36d0ec1f7343a7e931f7cc6f74632')
    text = path.read_text()
    text = text[:text.index('#ifdef DIRECT')]+text[text.index('    directory("/mnt/host");'):]
    return ''.join(line for line in text.splitlines(True) if '"/proc/sys/kernel/modprobe"' not in line)


def link(root, inputs, direct, name):
    out = root/name
    out.mkdir(mode=0o700)
    for key in ['m','musl-1.2.3']:
        (out/key).symlink_to(inputs/key)
    pins = (DEV/'link.sh').read_text().split("<<'PINS'\n")[1].split('PINS\n')[0]
    subprocess.run(['sha256sum','--strict','-c','-'],input=pins,text=True,cwd=out,check=True)
    (out/'helper.c').write_text(sources(name))
    env = {k:v for k,v in os.environ.items() if k not in ('CPATH','LIBRARY_PATH')}
    for line in ['gcc -std=c11 -Wall -Wextra -Werror -Os -fno-pie -nostdinc -I m/include -MD -MF init.d -c helper.c -o init.o',
                 'ld -static -z noexecstack --build-id=none -Map=init.map -o init.full m/lib/crt1.o m/lib/crti.o init.o m/lib/libc.a m/lib/crtn.o',
                 'strip -s -R .comment -o helper init.full']:
        subprocess.run(line.split(),check=True,cwd=out,env=env)
    text = (out/'init.map').read_text()
    heads = (out/'init.d').read_text().replace('\\\n',' ').split()
    if heads[:2] != ['init.o:', 'helper.c'] or not heads[2:] or any(
            not re.fullmatch(r'm/include/[\w/.-]+\.h',h) or '..' in h for h in heads[2:]):
        raise ValueError('Unexpected header')
    if re.findall('^LOAD (.+)$',text,re.M) != audit.OBJECTS or subprocess.check_output(['nm','-u',out/'init.full']):
        raise ValueError('Unexpected link')
    if re.search(b'INTERP|DYNAMIC',subprocess.check_output(['readelf','-lW',out/'helper'])):
        raise ValueError('Dynamic executable')
    members = sorted(set(re.findall(r'm/lib/libc\.a\(([^()]+)\)',text)))
    old = (inputs if name == 'init' else direct)/'members.txt'
    stage.check(old, '6e366afc968734984a723733391fa73cd0b151a4c4b2a493a413a08ba3a877e5' if name == 'init'
                else 'be71e5f3ccbfcb338b788d5a73ecb60e55bd66bf1324b85de183bd5a2f93a8fd')
    if not members or set(members)-set(old.read_text().splitlines()):
        raise ValueError('Unreviewed members')
    (out/'members.txt').write_text('\n'.join(members)+'\n')
    (out/'NOTICE').write_text(audit.notice(out).replace('v64 init and','v64 '+name+' and'))
    print(name,len(members),stage.sha((out/'helper').read_bytes()))


if __name__ == '__main__':
    root, inputs, direct = map(lambda a: Path(a).resolve(), sys.argv[1:])
    if root.is_relative_to(HERE.parents[2]):
        raise ValueError('Use private scratch')
    root.mkdir(mode=0o700)
    for name in ('init','setup'):
        link(root, inputs, direct, name)
