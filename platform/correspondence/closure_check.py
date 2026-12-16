"""Compare normal release JS digests with Closure runtime injection switched off."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def check(repo,site):
    raw = (site/'licences/emulator/manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='8c7c827cc41a56147a2f15c6c9ebd3f97c308762d8ea44fe54a498b47dfbfa5c':
        raise ValueError('Wrong release manifest')
    jar = 'closure-compiler/compiler.jar'
    if hashlib.sha256((repo/jar).read_bytes()).hexdigest()!='64f161c65a3dba42c9a4f5a79db335ac0e757fcba486cd7928205ac4c258ef08':
        raise ValueError('Unexpected Closure version')
    pending = {'build/'+k:v['sha256'] for k,v in json.loads(raw)['outputs'].items()
               if k.endswith(('.js','.mjs'))}
    if len(pending)!=4:
        raise ValueError('Unexpected JS inputs')
    commands = subprocess.check_output(['make','-n','-W',jar,'build/libv86.mjs'],cwd=repo,text=True)
    results = {}
    with tempfile.TemporaryDirectory() as directory:
        for line in commands.replace('\\\n',' ').splitlines():
            if not line.startswith('java -jar '):
                continue
            args = shlex.split(line)
            if args[:4]!=['java','-jar',jar,'--js_output_file'] or args[4] not in pending:
                continue
            if 'cuda' in line.lower():
                raise ValueError('Excluded path')
            output = args[4]
            target = Path(directory)/Path(output).name
            args[4] = str(target)
            subprocess.run(args+['--inject_libraries=false','--rewrite_polyfills=false'],cwd=repo,check=True)
            results[output] = hashlib.sha256(target.read_bytes()).hexdigest()
            if results[output]!=pending.pop(output):
                raise ValueError('JS differs '+output)
    if pending:
        raise ValueError('Missing targets '+str(pending))
    print(json.dumps(results,indent=2,sort_keys=True))


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
