"""Exercise modified library selection in two fresh, trusted rebuild.py trees."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MARKER = b'private libc replacement'
OLD = b'No such file or directory'
NEW = b'Private replacement libc!'


def pin(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relink(root, program, out):
    evidence = json.loads((HERE/'rebuild.json').read_text())[program]
    if program=='busybox':
        if pin(root/'rebuilt.compare')!=evidence['excluding_build_id_and_debuglink']:
            raise ValueError('Unexpected BusyBox comparison')
    elif pin(root/'rebuilt')!=evidence['installed']:
        raise ValueError('Unexpected tini')
    lib = root/'usr/lib/x86_64-linux-gnu'
    env = dict(os.environ,PATH=str(root/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(lib))
    dest = out/program
    with tempfile.TemporaryDirectory(dir=root) as scratch:
        tmp = Path(scratch)
        def run(*cmd, cwd=tmp):
            subprocess.run(cmd,cwd=cwd,env=env,check=True)
        # Combine a test constructor with the real startup member. Change only a private archive copy.
        library = tmp/'libc.a'
        library.write_bytes((lib/'libc.a').read_bytes())
        run('ar','x','libc.a','libc-start.o')
        (tmp/'libc-start.o').rename(tmp/'startup.o')
        (tmp/'probe.c').write_text(
            '#include <unistd.h>\n__attribute__((constructor)) static void probe(void) {\n'
            '  static const char msg[] = "private libc replacement\\n";\n'
            '  if (write(2,msg,sizeof(msg)-1)<0) _exit(125);\n}\n')
        flags = ['--sysroot='+str(root),'-B'+str(root/'usr/bin')+'/', '-B'+str(lib)+'/', '-L'+str(tmp)]
        run('gcc-12',*flags,'-c','probe.c')
        run('ld','-r','startup.o','probe.o','-o','libc-start.o')
        run('ar','rsD',library,'libc-start.o')
        if program=='busybox':
            build = root/'source/b/static'
            line = (build/'.busybox_unstripped.cmd').read_text().split(' := ',1)[1].split(' && ',1)[0]
            args = shlex.split(line)
            if args[:3]!=[str(root/'source/scripts/trylink'),'busybox_unstripped','gcc']:
                raise ValueError('Changed link command')
            args[1] = str(tmp/'busybox')
            args[2] = str(tmp/'cc')
            (tmp/'cc').write_text('#!/bin/sh\nexec gcc -L'+shlex.quote(str(tmp))+' "$@"\n')
            (tmp/'cc').chmod(0o700)
            run(*args,cwd=build)
            run('strip','-o',dest,tmp/'busybox')
            linkmap = tmp/'busybox.map'
            check = ['echo','ok']
        else:
            linkmap = tmp/'map'
            run('gcc-12',*flags,'-static','-s',root/'tini.o','-Wl,-Map='+str(linkmap),'-o',dest)
            check = ['--version']
        if str(library)+'(libc-start.o)' not in linkmap.read_text():
            raise ValueError('Replacement member missing')
        result = subprocess.run([dest,*check],check=True,capture_output=True)
        if result.stderr.strip()!=MARKER or pin(dest)==evidence['installed']:
            raise ValueError('Static replacement failed')


def replace(base, out):
    row = next(r for r in json.loads((HERE/'elf.json').read_text())
               if r['layer']=='base' and r['path']=='lib/x86_64-linux-gnu/libc.so.6')
    data = subprocess.check_output(['unsquashfs','-cat',base,row['path']])
    if hashlib.sha256(data).hexdigest()!=row['sha256'] or data.count(OLD)!=1 or len(OLD)!=len(NEW):
        raise ValueError('Unexpected dynamic library')
    (out/'libc.so.6').write_bytes(data.replace(OLD,NEW))


if __name__=='__main__':
    tini, busy, base, out = map(lambda f:Path(f).resolve(),sys.argv[1:])
    out.mkdir(mode=0o700)
    replace(base,out)
    for root,name in [(tini,'tini-static'),(busy,'busybox')]:
        relink(root,name,out)
