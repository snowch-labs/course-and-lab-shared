"""Build private Debian profiles from the pinned minimal-init experiment."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys

import inputs
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'minimal'))
import run

OLD = 'b01eaede758499526db8c8ccd159b0f773ef0ecb29c25952e5c1042f5168e4ec'
BIN = ['bin','usr/bin','sbin','usr/sbin']


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def unique(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(str(path))
    path.write_text(text.replace(old,new))


def remove(tree):
    if digest(tree/'bin/busybox') != OLD:
        raise ValueError('Unexpected original executable')
    names = set()
    for p in (tree/'bin').iterdir():
        if p.is_symlink() and str(p.readlink()) == 'busybox':
            names.add(p.name)
            p.unlink()
    if len(names) != 206:
        raise ValueError('Unexpected command inventory')
    for name in ['init','etc/inittab','bin/busybox','usr/share/doc/busybox/copyright',
                 'usr/share/initramfs-tools/hooks/zz-busybox',
                 'usr/share/initramfs-tools/conf-hooks.d/busybox']:
        (tree/name).unlink()
    (tree/'usr/share/doc/busybox').rmdir()
    agent = tree/'usr/local/sbin/lab-agent'
    for script in (tree/'etc/lab/rc.sysinit',agent):
        unique(script,'busybox init','the guest supervisor')
    unique(agent,'kill -KILL --','/bin/kill -KILL --')
    unique(tree/'etc/profile',r"PS1='\u@\h:\w\$ '","unset HISTFILE\nPS1='root@lab:\\w# '")
    return names


def normalize_modes(tree):
    # Root unsquashfs preserves these bits. Unprivileged extraction drops them.
    # Both must produce the reviewed guest, which has no set-ID executables.
    for name in ('bin/mount','bin/su','bin/umount','sbin/unix_chkpwd','usr/lib/openssh/ssh-keysign'):
        path = tree/name
        info = path.lstat()
        flag = stat.S_ISGID if name=='sbin/unix_chkpwd' else stat.S_ISUID
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or
                path.resolve()!=path.absolute() or stat.S_IMODE(info.st_mode) not in (0o755,0o755|flag)):
            raise ValueError('Unexpected executable mode or link '+name)
        path.chmod(0o755)


def install(tree,build,site,cache,record):
    normalize_modes(tree)
    names = remove(tree)
    subprocess.run(['sha256sum','--strict','-c',HERE/'supervisor.sha256'],cwd=build,check=True)
    shutil.copyfile(build/'supervisor',tree/'init')
    (tree/'init').chmod(0o755)
    packages = {}
    for name,meta in record['packages'].items():
        path = cache/Path(meta['path']).name
        if digest(path) != meta['sha256']:
            raise ValueError('Changed Debian input')
        root = tree.parent/name
        subprocess.run(['dpkg-deb','-x',path,root],check=True)
        copyright = 'usr/share/doc/'+name+'/copyright'
        wanted = [root/copyright]
        for folder in ('bin','usr/bin','usr/lib/x86_64-linux-gnu'):
            for p in (root/folder).glob('*'):
                if (p.name in names | {'toybox','dash','mawk','bash'} or p.name.startswith(('libacl.so.','libattr.so.'))):
                    wanted.append(p)
        if len(wanted)<2:
            raise ValueError(name)
        for p in sorted(wanted):
            dest = tree/p.relative_to(root)
            if dest.exists() or dest.is_symlink() or not dest.parent.resolve().is_relative_to(tree):
                raise ValueError(str(dest))
            dest.parent.mkdir(parents=True,exist_ok=True)
            if p.is_symlink() and str(p.readlink()) not in ('dash','libacl.so.1.1.2301','libattr.so.1.1.2501'):
                raise ValueError('Unexpected package link')
            shutil.copy2(p,dest,follow_symlinks=False)
            packages[str(p.relative_to(root))] = name
    for applet in (HERE/'toybox.txt').read_text().splitlines():
        if applet not in names:
            raise ValueError(applet)
        (tree/'bin'/applet).symlink_to('toybox')
    (tree/'usr/bin/awk').symlink_to('mawk')
    (tree/'usr/sbin/nologin').symlink_to('../../bin/false')
    (tree/'sbin/init').symlink_to('../init')
    for name in names:
        path = tree/'bin'/name
        if not path.is_symlink() and not path.exists():
            for folder in BIN[1:]:
                if (tree/folder/name).is_file():
                    path.symlink_to('../'+folder+'/'+name)
                    break
    missing = sorted(name for name in names if not (tree/'bin'/name).is_file())
    if missing != (HERE/'unavailable.txt').read_text().splitlines():
        raise ValueError('Command coverage changed')
    shutil.copytree(site/'licences/common-licenses',tree/'usr/share/common-licenses')
    shutil.copyfile(build/'INIT-NOTICES.txt',tree/'usr/share/doc/guest-init.txt')
    return packages


def build(site,build,cache,tmp):
    os.umask(0o022)
    record = inputs.check(cache)
    tmp.mkdir(mode=0o700)
    packages = {}
    def edit(tree):
        packages.update(install(tree,build,site,cache,record))
    root = run.prepare(site,build/'init',tmp,edit=edit)
    index = root/'index.html'
    index.write_text('<link rel="icon" href="data:,">'+index.read_text())
    (tmp/'packages.json').write_text(json.dumps(packages,indent=2,sort_keys=True)+'\n')
    print('Disk',digest(tmp/'modified'),flush=True)
    return root


if __name__=='__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:]))
