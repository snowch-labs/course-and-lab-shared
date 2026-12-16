"""Verify retrieved recovery copies privately. Never use a release token or the network."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

import candidate
import release

historical = release.historical
require = candidate.require
KIT = '21d16eed2baed4c235e247fcd0e67461751e905c2f4b20062c6ea44f652bf264'


def read_archive(stream, dest):
    seen = set()
    with tarfile.open(fileobj=stream, mode='r|', bufsize=1024*1024) as archive:
        for entry in archive:
            name = entry.name
            require(entry.isfile() and name in candidate.FILES and name not in seen,
                    'Unexpected backup entry')
            size, pin = candidate.FILES[name]
            require(entry.mode == 0o600 and entry.size == size, 'Unexpected entry metadata')
            with (dest/name).open('xb') as output:
                shutil.copyfileobj(archive.extractfile(entry), output, 1024*1024)
            require(historical.recovery.sha(dest/name) == pin, 'Incorrect restored bytes')
            seen.add(name)
    require(seen == candidate.FILES.keys(), 'Incomplete recovery')


def restore(kit, dest):
    require(kit.is_file() and not kit.is_symlink(), 'Expected regular backup file')
    with kit.open('rb') as source:
        require(candidate.digest(source) == KIT, 'Unexpected compressed backup')
        source.seek(0)
        with subprocess.Popen(['zstd', '-qdc', '--long=31'], stdin=source,
                              stdout=subprocess.PIPE) as proc:
            try:
                read_archive(proc.stdout, dest)
                while block := proc.stdout.read(1024*1024):
                    require(not block.strip(b'\0'), 'Unexpected trailing data')
                require(proc.wait() == 0, 'Damaged compressed stream')
            finally:
                if proc.poll() is None:
                    proc.kill()


def inventory(path):
    # Only called on files already checked against the delivery pins.
    with tarfile.open(path, 'r:') as archive:
        lines = archive.extractfile('SHA256SUMS').read().decode().splitlines()
        expected = {line[66:]: line[:64] for line in lines}
        seen = {}
        for item in archive:
            if item.name == 'SHA256SUMS':
                continue
            require(item.name in expected and item.name not in seen, 'Unexpected member')
            if item.islnk():
                require(item.linkname in seen, 'Unknown hard link')
                pin = seen[item.linkname]
            else:
                require(item.isfile(), 'Unexpected member type')
                pin = candidate.digest(archive.extractfile(item))
            require(pin == expected[item.name], 'Member digest mismatch')
            seen[item.name] = pin
        require(len(lines) == len(seen) and seen == expected, 'Incomplete inventory')
        return len(seen)


def wording(previous, current):
    # Check the proposed communications alongside the restored source notices.
    credits = ('NetBSD Foundation', 'Bill Paul', 'Carnegie Mellon University',
               'Kungliga Tekniska', 'RSA Data Security')
    for body in (previous, current):
        require(all(credit in body for credit in credits), 'Missing acknowledgement')
    require(historical.recovery.TAR_SHA in previous and historical.recovery.NAME in previous,
            'Historical correction identity missing')
    require(all(name in current for name in ('db5.3', 'python3.11', 'cyrus-sasl2')),
            'Missing Berkeley DB source directions')
    for stage in ('sources', 'binary'):
        body = release.metadata(stage, '0'*40)['body']
        require(current in body, 'Missing release wording')
        for group in (['sources'] if stage == 'sources' else ['sources', 'binary']):
            for name, (size, pin) in release.ASSETS[group].items():
                tag = 'v0.1.0-rc.3-sources' if group == 'sources' else 'v0.1.0-rc.3'
                link = f'https://github.com/snowch-labs/course-and-lab-shared/releases/download/{tag}/{name}'
                require(f'[{name}]({link}) — {size:,} bytes, SHA-256 `{pin}`' in body,
                        'Source or offline download mismatch')


def terms(source):
    # Regression markers and linkage scope. Eligibility requires separate review.
    markers = {
        'licences/notices/kmod': (b'License: GPL-2+', b'License: LGPL-2.1+'),
        'licences/notices/libkmod2': (b'License: LGPL-2.1+',),
        'licences/notices/libssl3': (b'License: Apache-2.0',),
        'licences/c-dev/notices/libgcc-12-dev': (b'GCC RUNTIME LIBRARY EXCEPTION',
                                               b'Eligible Compilation Process'),
        'licences/c-dev/notices/clang-14': (b'LLVM Exceptions to the Apache 2.0 License',),
    }
    with tarfile.open(source, 'r:') as archive:
        for name, needles in markers.items():
            notice = archive.extractfile(name).read()
            require(all(item in notice for item in needles), 'Review changed terms '+name)
        records = json.load(archive.extractfile('review/object-terms.json'))
        soft = {Path(k).stem for k, item in records.items()
                if k.startswith('libgcc/soft-fp/') and
                item['terms'] == 'LGPL-2.1-or-later with file-specific linking permission'}
        require(soft == {'addtf3', 'letf2', 'multf3', 'unordtf2'}, 'Review soft-fp permissions')
        libs = json.load(archive.extractfile('libraries.json'))
        for name in ('/bin/kmod', '/usr/lib/x86_64-linux-gnu/libkmod.so.2.4.0'):
            require('libcrypto.so.3' in libs['base'][name], 'Review changed OpenSSL scope')
        db = {(group, path) for group, disk in libs.items() for path, deps in disk.items()
              if 'libdb-5.3.so' in deps}
        require(db == {
            ('c-dev', '/usr/lib/python3.11/lib-dynload/_dbm.cpython-311-x86_64-linux-gnu.so'),
            ('c-dev', '/usr/lib/x86_64-linux-gnu/sasl2/libsasldb.so.2.0.25')
        }, 'Review changed Berkeley DB scope')


def verify_stage(dest):
    candidate.verify(dest)
    terms(dest/candidate.COMPLETE)
    counts = {p.name: inventory(p) for p in sorted(dest.glob('*.tar'))}
    wording(historical.BODY, (candidate.HERE/'NOTICE.md').read_text().strip())
    return counts


def rehearse(correction, kit):
    with tempfile.TemporaryDirectory() as tmp:
        historical.recovery.restore(correction, Path(tmp)/'correction')
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        restore(kit, dest)
        counts = verify_stage(dest)
    return dict(scope='Offline restore only. Custody, public access and approvals unverified.',
                historical_zip=historical.recovery.ZIP_SHA, rc3_backup=KIT,
                delivery=candidate.PIN, verified_members=counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    sub.add_parser('stage').add_argument('directory', type=Path)
    drill = sub.add_parser('restore')
    drill.add_argument('correction', type=Path)
    drill.add_argument('kit', type=Path)
    args = parser.parse_args()
    report = (verify_stage(args.directory) if args.operation == 'stage'
              else rehearse(args.correction, args.kit))
    print(json.dumps(report, indent=2))
