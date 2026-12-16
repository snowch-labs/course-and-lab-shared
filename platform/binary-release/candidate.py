"""Check the exact six files exported from the second verified rc.3 assembly."""
import hashlib
import html
from pathlib import Path
import json
import sys
import tarfile

HERE = Path(__file__).resolve().parent
RC3 = Path.cwd()/'platform/distribution/rc3' if HERE == Path('/delivery') else HERE.parent/'distribution/rc3'
INPUT = 'b28362ed0c79d34ebd2e3f355e41e517fa22b2c45afe1510fcce0c21c28168d4'
VERSION = '0.1.0-rc.3'
PIN = '378e524fad923b7b5af691478e21078df637b9a9b93b84e920d35c2b8a380c43'
COMPLETE = 'complete-corresponding-source.tar'
OFFLINE = 'complete-offline-release.tar'
SOURCES = {
    'base-corresponding-source.tar': (419133440, 'a66153d63b6749290a00d6de6ac42094a8b19c8f9bb979d178d1bc19428e0876'),
    'c-dev-corresponding-source.tar': (658155520, '6b158daf62d924e323aabd036bb4274bb46ffd31efeb87357c074e58b1ca0374'),
    COMPLETE: (816220160, '65ca11617dff69bbe576cf9a4b9e4a4dd39a079e33a922814442a311e223c20c'),
}
BINARY = {
    'SHA256SUMS': (388, PIN),
    'output.sha256': (65, '7d262d6dae0d2a5443d24607ce0365b119a1ce03da19b83b3631e6381eb5b40b'),
    OFFLINE: (1072005120, 'e6b71a98cab105845e668b441a1e558b7b66e5131f0784919612a3146f625580'),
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
