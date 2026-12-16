"""Correlate Debian runc build inputs with installed Go function names."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parent
NAMES = {
    'go-md2man-v2': 'github.com/cpuguy83/go-md2man',
    'golang-1.19': 'runtime.main',
    'golang-blackfriday-v2': 'github.com/russross/blackfriday',
    'golang-dbus': 'github.com/godbus/dbus',
    'golang-gocapability-dev': 'github.com/syndtr/gocapability',
    'golang-golang-x-sys': 'golang.org/x/sys',
    'golang-google-protobuf': 'google.golang.org/protobuf',
    'golang-logrus': 'github.com/sirupsen/logrus',
}
for module in ('checkpoint-restore/go-criu', 'cilium/ebpf', 'containerd/console',
               'coreos/go-systemd', 'cyphar/filepath-securejoin', 'docker/go-units',
               'moby/sys', 'mrunalp/fileutils', 'opencontainers/selinux',
               'opencontainers/runtime-spec', 'urfave/cli', 'vishvananda/netlink',
               'vishvananda/netns'):
    key = module.replace('/', '-').replace('runtime-spec', 'specs')
    NAMES['golang-github-' + key] = 'github.com/' + module


def sha(data):
    return hashlib.sha256(data).hexdigest()


def trace(work):
    binary = work / 'runc'
    image = binary.read_bytes()
    if sha(image) != '9a87d5bcdd630ec420ec56a6c21b70aa6960edcefe1cf4bb181cee290bdd6b98':
        raise ValueError('wrong installed runc')
    sections = subprocess.check_output(['readelf', '-SW', binary], text=True)
    offset, size = map(lambda x: int(x, 16), re.search(
        r'\.gopclntab\s+PROGBITS\s+\w+\s+(\w+)\s+(\w+)', sections).groups())
    table = image[offset:offset + size]
    inputs = json.loads((ROOT / 'extra.json').read_text())
    if {k.split()[0] for k in inputs} != set(NAMES):
        raise ValueError('review changed input list')
    records = {}
    for package, parts in inputs.items():
        token = NAMES[package.split()[0]]
        part, = [p for p in parts if '.debian.tar.' in p['path']]
        file = work / Path(part['path']).name
        if sha(file.read_bytes()) != part['sha256']:
            raise ValueError(package)
        with tarfile.open(file) as archive:
            member, = [m for m in archive if m.name.removeprefix('./') == 'debian/copyright']
            if not member.isfile():
                raise ValueError(package)
            notice = archive.extractfile(member).read()
        labels = re.findall(r'^License:[ \t]*(.+)$', notice.decode(), re.M)
        matches = [name for name in table.split(b'\0') if name.startswith(token.encode())
                   and b'.go' not in name[-3:] and len(name) < 512]
        records[package] = dict(prefix=token, matching_strings=len(matches),
                                copyright_sha256=sha(notice), package_labels=sorted(set(labels)))
    return dict(binary_sha256=sha(image), section_sha256=sha(table), inputs=records)


if __name__ == '__main__':
    print(json.dumps(trace(Path(sys.argv[1])), indent=2))
