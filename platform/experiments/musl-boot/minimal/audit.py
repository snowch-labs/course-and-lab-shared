"""Fail closed on unexpected link inputs or missing licensing materials."""
from pathlib import Path
from hashlib import sha256
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MUSL = 'musl-1.2.3/COPYRIGHT'
OBJECTS = ['m/lib/crt1.o','m/lib/crti.o','init.o','m/lib/libc.a','m/lib/crtn.o']


def notice(root):
    sources = root/'musl-1.2.3'
    files = {
        HERE.parents[3]/'LICENSE': '89b9a52a43577e6aa215eeea3abf69008130d744bee3040ef6bf7e401072969b',
        sources/'COPYRIGHT': 'f9bc4423732350eb0b3f7ed7e91d530298476f8fec0c6c427a1c04ade22655af',
        sources/'src/stdlib/qsort.c': '3a838cc7f83f4746df6063f567be1ebb2f7d204243342122acd43f44d2434ec6',
        sources/'src/thread/x86_64/__set_thread_area.s': '9a6299228be5f8f467652263e8f98c1f9ab2e0937243589b8c5642f0ebe3236d',
    }
    sections = ['v64 init and musl 1.2.3']
    for path,pin in files.items():
        data = path.read_bytes()
        if sha256(data).hexdigest() != pin:
            raise ValueError('Missing or changed terms '+path.name)
        text = data.decode()
        if path.suffix in ('.s','.c'):
            text = text[:text.index('*/')+2]
        sections.append(path.name+'\n'+text)
    return '\n\n'.join(sections)+'\n'


def check(root):
    subprocess.run(['sha256sum','--strict','-c',HERE/'outputs.sha256'], cwd=root, check=True, stdout=subprocess.DEVNULL)
    link = (root/'init.map').read_text()
    if re.findall(r'^LOAD (.+)$',link,re.M) != OBJECTS:
        raise ValueError('Unexpected link inputs')
    headers = (root/'init.d').read_text().replace('\\\n',' ').split()
    if (headers[:1] != ['init.o:'] or Path(headers[1]) != HERE/'init.c' or
            not headers[2:] or any(not re.fullmatch(r'm/include/[\w/.-]+\.h',h)
                                  or '..' in h for h in headers[2:])):
        raise ValueError('Unexpected header')
    members = sorted(set(re.findall(r'm/lib/libc\.a\(([^()]+)\)',link)))
    if len(members) != 129:
        raise ValueError('Unexpected musl member list')
    if subprocess.check_output(['nm','-u',root/'init.full']).strip():
        raise ValueError('Unresolved symbols')
    if not (root/MUSL).read_text().startswith('musl as a whole is licensed'):
        raise ValueError('Missing musl terms')
    if (root/'INIT-NOTICES.txt').read_text() != notice(root):
        raise ValueError('Incomplete notices')
    return members


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    (directory/'INIT-NOTICES.txt').write_text(notice(directory))
    members = check(directory)
    (directory/'members.txt').write_text('\n'.join(members)+'\n')
