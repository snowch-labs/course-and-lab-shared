"""Check the exact six files exported from the second verified rc.3 assembly."""
import hashlib
import html
from pathlib import Path
import json
import sys
import tarfile

HERE = Path(__file__).resolve().parent
RC3 = Path.cwd()/'platform/distribution/rc3' if HERE == Path('/delivery') else HERE.parent/'distribution/rc3'
INPUT = 'aa57d52019c38cd3cd599a8f59b7f9c8a34d17a85ec5cd59077a39e24fec399c'
VERSION = '0.1.0-rc.3'
PIN = '5afb5426d1bd59dcf086efba0572d5a9e86df953cf81e4233a2f371e818e06b6'
COMPLETE = 'complete-corresponding-source.tar'
OFFLINE = 'complete-offline-release.tar'
SOURCES = {
    'base-corresponding-source.tar': (419184640, 'e45e96507abd4550a552e108e7efd3e63b4a15c1c5d5718406378f7c1b1c3012'),
    'c-dev-corresponding-source.tar': (658176000, '9eee64f56e50a4ccb39b15666c1388a8ea77924428f7289b8b451051048a11bc'),
    COMPLETE: (816271360, '20f28a800b7cd161bba46823f44fc3b7c4fbdb9ced596bb67b6d5a4206a805d8'),
}
BINARY = {
    'SHA256SUMS': (388, PIN),
    'output.sha256': (65, 'eb5945bdf2f96dd3db77d75fb40def3286d0edd2ca81a5be9d3bcc889880fdd4'),
    OFFLINE: (1072066560, '7185eb3c794ef099acadc1d5269278813cd38b99f4fb85e1c11cb9595cceddb3'),
}
SOURCES.update({k:BINARY[k] for k in ('SHA256SUMS','output.sha256')})
FILES = SOURCES | BINARY


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(root):
    require(root.is_dir() and not root.is_symlink(), 'Invalid staging directory')
    require({f.name for f in root.iterdir()} == set(FILES), 'Unexpected or missing release files')
    for name, (size, pin) in FILES.items():
        path = root / name
        require(not path.is_symlink() and path.is_file() and path.stat().st_size == size,
                'Unexpected type or size '+name)
        with path.open('rb') as stream:
            require(digest(stream) == pin, 'Wrong digest '+name)
    require((RC3/'output.sha256').read_text() == INPUT+'\n', 'Wrong production input')
    require((root/'output.sha256').read_text() == PIN+'\n', 'Wrong reviewed inventory')
    index = {line[66:]: line[:64] for line in (root/'SHA256SUMS').read_text().splitlines()}
    require(index == {k:v[1] for k,v in FILES.items() if k.endswith('.tar')}, 'Wrong archive set')

    with tarfile.open(root/OFFLINE, 'r:') as archive:
        require(digest(archive.extractfile('sources/'+COMPLETE)) == SOURCES[COMPLETE][1],
                'Wrong embedded source')
        page = archive.extractfile('site/index.html').read()
        require(SOURCES[COMPLETE][1].encode() in page and b'../sources/'+COMPLETE.encode() in page
                and b'private review' not in page, 'Wrong offline source link')
        notice = archive.extractfile('site/NOTICE.txt').read()
        build = archive.extractfile('site/BUILD.txt').read()
        require(b'private candidate' not in notice and html.escape(notice.decode()).encode() in page and INPUT.encode() in build,
                'Incorrect delivery instructions')
        require(archive.extractfile('site/obligations.json').read() == (RC3/'obligations.json').read_bytes(),
                'Changed review record')

    for name, count in [('base-corresponding-source.tar',83), ('c-dev-corresponding-source.tar',89),
                        (COMPLETE,172)]:
        with tarfile.open(root/name, 'r:') as archive:
            require(len(json.load(archive.extractfile('packages.json'))) == count, 'Wrong package count')
            require(archive.extractfile('NOTICE.txt').read() == notice and
                    archive.extractfile('BUILD.txt').read() == build, 'Mismatched notices')
            if count == 89:
                require(b'base-corresponding-source.tar' in archive.extractfile('REQUIRES-BASE.txt').read(),
                        'Undeclared source dependency')
                continue
            require(archive.extractfile('delivery/package_rc3.py').read() ==
                    (HERE/'package_rc3.py').read_bytes(), 'Missing delivery recipe')
            for file in ('NOTICE.txt', 'BUILD.txt', 'obligations.json'):
                require(archive.extractfile('recipe/platform/distribution/rc3/'+file).read()
                        == (RC3/file).read_bytes(), 'Changed original recipe '+file)
    print('Verified rc.3 archives, embedded source, notices and external inventory', PIN)


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
