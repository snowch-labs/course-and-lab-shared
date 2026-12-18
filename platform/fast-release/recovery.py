# SPDX-License-Identifier: MIT
"""Private recovery exercise. Verify by restoring one member at a time."""
import argparse
from pathlib import Path
import os
import subprocess
import tarfile
import tempfile
from candidate import HERE, ROOT, require, sha, sums, OFFLINE, PROFILES

ASSETS = sorted([k+'-corresponding-source.tar' for k in PROFILES]+[OFFLINE])
NAMES = sorted(ASSETS + ['SHA256SUMS','output.sha256'])
BLOCK = 1024*1024


def check(root, expected):
    require(sorted(p.name for p in root.iterdir())==NAMES, 'Wrong recovery set')
    require(all(p.is_file() and not p.is_symlink() for p in root.iterdir()), 'Unsafe input')
    manifest = sums({n:root/n for n in ASSETS})
    require(sha(manifest)==expected and (root/'SHA256SUMS').read_bytes()==manifest and
            (root/'output.sha256').read_bytes()==(expected+'\n').encode(), 'Unexpected inventory')


def create(root, dest):
    with dest.open('xb') as sink:
        subprocess.run(['tar','--format=gnu','--mtime=@0','--owner=0','--group=0',
                        '--numeric-owner','--mode=0600','-I','zstd -q --long=30 -3 -T1',
                        '-cf','-',*NAMES],cwd=root,stdout=sink,check=True)


def restore(root, archive):
    with tempfile.TemporaryDirectory(dir=archive.parent) as tmp:
        restored = Path(tmp)/'restored'
        with subprocess.Popen(['zstd','-qdc','--long=30','--',archive],stdout=subprocess.PIPE) as proc:
            with proc.stdout as stream, tarfile.open(fileobj=stream,mode='r|',bufsize=BLOCK) as tar:
                for name in NAMES:
                    m = tar.next()
                    ref = root/name
                    require(m and m.name==name and m.isfile() and m.size==ref.stat().st_size and
                            m.mode==0o600 and m.uid==m.gid==m.mtime==0, 'Invalid backup member')
                    with restored.open('xb') as f:
                        data = tar.extractfile(m)
                        while block := data.read(BLOCK):
                            f.write(block)
                    with ref.open('rb') as a, restored.open('rb') as b:
                        while block := a.read(BLOCK):
                            require(block==b.read(BLOCK), 'Recovery byte mismatch')
                        require(not b.read(1),'Extra data')
                    restored.unlink()
                require(tar.next() is None, 'Unexpected member')
                while block := stream.read(BLOCK):
                    require(not block.strip(b'\0'), 'Extra stream')
            require(proc.wait()==0, 'Incomplete compressed stream')


if __name__=='__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['backup','check'])
    parser.add_argument('root',type=Path)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--digest')
    args = parser.parse_args()
    target = args.archive.resolve()
    root = args.root.resolve()
    require(not target.is_relative_to(ROOT) and not target.is_relative_to(root) and
            not args.archive.is_symlink(), 'Use separate private scratch')
    check(root,(HERE/'output.sha256').read_text().strip())
    if args.action=='backup':
        create(root,target)
    else:
        require(args.digest==sha(target),'Backup hash mismatch')
    restore(root,target)
    print('Restored and compared all six files',target.stat().st_size,sha(target))
