# SPDX-License-Identifier: MIT
"""Private hardening comparison. Preserve the original study and its pins."""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent/'small-linux'
sys.path.insert(0,str(SMALL))
import rebuild
import collect

REQUIRED = """CPU_MITIGATIONS PAGE_TABLE_ISOLATION RETPOLINE FORTIFY_SOURCE
SLUB HARDENED_USERCOPY SLAB_FREELIST_HARDENED SLAB_FREELIST_RANDOM
INIT_STACK_ALL_ZERO INIT_ON_ALLOC_DEFAULT_ON RANDOMIZE_KSTACK_OFFSET
RANDOMIZE_KSTACK_OFFSET_DEFAULT STRICT_KERNEL_RWX SECCOMP_FILTER
VMAP_STACK SECURITY_DMESG_RESTRICT RANDOMIZE_MEMORY""".split()


def validate(config, codec):
    collect.check_config(config,codec)
    lines = config.decode().splitlines()
    missing = [k for k in REQUIRED if 'CONFIG_'+k+'=y' not in lines]
    for key in ['SLOB','RANDOM_TRUST_CPU','RANDOM_TRUST_BOOTLOADER']:
        if 'CONFIG_'+key+'=y' in lines:
            raise ValueError(key)
    if missing:
        raise ValueError(missing)


def build(cache, work):
    if work.is_relative_to(HERE.parents[2]) or work.stat().st_mode & 0o077:
        raise ValueError('Use private scratch')
    security = json.loads((HERE.parents[1]/'distribution/rc3/security.json').read_text())
    names = ['linux_6.1.195'+s for s in ('-1.dsc','.orig.tar.xz','-1.debian.tar.xz')]
    rebuild.verify(cache, {n:security['pool/updates/main/l/linux/'+n] for n in names})
    src, out = work/'linux', work/'check'
    if src.exists() or src.is_symlink():
        raise ValueError('Use fresh scratch')
    out.mkdir(mode=0o700)
    subprocess.run(['dpkg-source','--no-check','-x',cache/names[0],src],cwd=work,check=True)
    rebuild.verify(src,rebuild.PROVENANCE)
    def run(*args):
        subprocess.run(args,cwd=src,check=True)
    run('sha256sum','--strict','-c',SMALL/'decoder.sha256')
    os.environ.update(KBUILD_BUILD_USER='lab',KBUILD_BUILD_HOST='builder',
                      KBUILD_BUILD_TIMESTAMP='@1765584000',KBUILD_BUILD_VERSION='1',
                      SOURCE_DATE_EPOCH='1765584000')
    run('make','tinyconfig')
    run('bash',SMALL/'configure.sh')
    run('scripts/config','-d','SLOB',*[v for k in REQUIRED for v in ('-e',k)])
    run('make','olddefconfig')
    validate((src/'.config').read_bytes(),'gzip')
    run('make','-j4','bzImage')
    with (out/'gzip.json').open('x') as stream:
        subprocess.run([sys.executable,SMALL/'collect.py',src,out,'gzip'],check=True,stdout=stream)
    run('bash',SMALL/'kernels.sh',src,out,'lz4')
    verify(out)


def verify(out):
    pins = json.loads((HERE/'pins.json').read_text())
    if set(pins) != {'gzip','lz4'}:
        raise ValueError('Missing codec')
    common = set()
    for codec, item in pins.items():
        if json.loads((out/(codec+'.json')).read_text()) != {codec:item}:
            raise ValueError('Build differs from reviewed image')
        rebuild.verify(out,{codec+'.config':item['config'],codec+'.bin':item['kernel']})
        conf = (out/(codec+'.config')).read_bytes()
        validate(conf,codec)
        common.add((tuple(l for l in conf.splitlines() if b'CONFIG_KERNEL_' not in l),
                    item['raw'],item['raw_bytes']))
    if len(common) != 1:
        raise ValueError('Kernel differences beyond codec')


if __name__ == '__main__':
    os.umask(0o077)
    build(*(Path(v).resolve() for v in sys.argv[1:]))
