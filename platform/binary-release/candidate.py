"""Check the exact six files exported from the second verified rc.3 assembly."""
import hashlib
import html
from pathlib import Path
import json
import sys
import tarfile

HERE = Path(__file__).resolve().parent
RC3 = Path.cwd()/'platform/distribution/rc3' if HERE == Path('/delivery') else HERE.parent/'distribution/rc3'
INPUT = '6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89'
VERSION = '0.1.0-rc.3'
PIN = 'd92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8'
COMPLETE = 'complete-corresponding-source.tar'
OFFLINE = 'complete-offline-release.tar'
SOURCES = {
    'base-corresponding-source.tar': (419184640, '18368514ee5c77105a6d42adda64a041d9c9c90fb33b3a79f305d4aaa4f66fa6'),
    'c-dev-corresponding-source.tar': (658176000, '78bbca976031383da0e37eb44727d53a21fdbeff876d1ac91f5e39561e495cfa'),
    COMPLETE: (816271360, '69132ba410db854f4237ced83b5ba0e3f8487fc088f7a28378bbe668409f878a'),
}
BINARY = {
    'SHA256SUMS': (388, PIN),
    'output.sha256': (65, 'e639467d9e12260b05ee6960958f5fd6f64d244992f0d8060b3cb9997a75ea03'),
    OFFLINE: (1072066560, '51936617e84c383700e0bd1274ee07a43b099a1db44cbad07e6682bc591b65e7'),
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
