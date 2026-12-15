"""Private, read-only inputs. Run after the supported static export."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

REV = 'f2298336513007893a62746c25871af55816d7cd'
LOADER = '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63'
PIN = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a'
sites = Path(sys.argv[1])
runtime = sites / 'v64-0.1.0-rc.2'
course = sites / 'course'
linux = course / 'linux'
linux.mkdir(parents=True, exist_ok=True)
(linux / 'index.html').write_text('<!doctype html><title>Local timings</title><link rel="icon" href="data:,">')
shutil.copyfile(runtime / 'runtime.mjs', linux / 'runtime.mjs')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if digest(linux / 'runtime.mjs') != LOADER or digest(runtime / 'manifest.json') != PIN:
    raise ValueError('Unexpected release inputs')


def read(path):
    return subprocess.check_output(['git', '-C', sys.argv[2], 'show', REV + ':' + path])


if len(sys.argv) > 2:
    assets = course / 'assets'
    assets.mkdir(exist_ok=True)
    archive = assets / 'c-foundry-browser.tar.gz'
    archive.write_bytes(read('dist/assets/' + archive.name))
    with tarfile.open(archive) as bundle:
        for member in bundle:
            if not (member.isfile() or member.isdir()) or '..' in member.name.split('/') or member.name.startswith('/'):
                raise ValueError('Unsafe workspace')
    (linux / 'start.sh').write_bytes(read('integration/v64/start.sh'))
    with tarfile.open(linux / 'support.tar', 'w') as support:
        for name in ('native_example_worker.py', 'native_companion.py', 'terminal_resize.py',
                     'upload_worker.py', 'check_checkpoint_fixture.py', 'export_file', 'man',
                     'setup.sh', 'warm-library.sh'):
            if name == 'warm-library.sh':
                data = (runtime / 'build/platform/c-dev/warm-library.sh').read_bytes()
            elif name in ('setup.sh', 'man'):
                data = read('integration/v64/' + name)
            else:
                data = read(('tools/' if name == 'check_checkpoint_fixture.py' else 'tools/local-linux/') + name)
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            support.addfile(entry, io.BytesIO(data))
    adapter = read('integration/v64/machine.mjs').decode()
    for key, value in dict(START_PIN=digest(linux / 'start.sh'), SUPPORT_PIN=digest(linux / 'support.tar'),
                           COURSE_PIN=digest(archive), MANIFEST_PIN=PIN).items():
        if adapter.count(key) != 1:
            raise ValueError(key)
        adapter = adapter.replace(key, value)
    if hashlib.sha256(adapter.encode()).hexdigest() != '0c4a091849c69ae5a2866343a947f1cf3149982ee5bdac7e49fe07a4b44879f8':
        raise ValueError('Unexpected adapter or course file hashes')
    (linux / 'machine.mjs').write_text(adapter)
print(json.dumps({p.name: digest(p) for p in sorted(course.rglob('*')) if p.is_file()}))
