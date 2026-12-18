# SPDX-License-Identifier: MIT
"""Inspect the private kernel with the corresponding host codec and compare to Kbuild."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

CODECS = {'gzip':'gzip', 'bzip2':'bzip2', 'xz':'xz', 'lzma':'lzma',
          'lzo':'lzop', 'lz4':'lz4', 'zstd':'zstd'}
REQUIRED = '''64BIT X86_64 PRINTK RANDOMIZE_BASE STACKPROTECTOR_STRONG
DEVTMPFS TTY SERIAL_8250_CONSOLE UNIX98_PTYS SCSI BLK_DEV_SD SATA_AHCI
PCI VIRTIO_PCI NET_9P_VIRTIO 9P_FS CGROUPS TMPFS TMPFS_XATTR OVERLAY_FS
SQUASHFS SQUASHFS_LZ4 SQUASHFS_XZ BLK_DEV_INITRD PROC_FS SYSFS
BINFMT_ELF BINFMT_SCRIPT MULTIUSER FUTEX INET UNIX'''.split()


def check_config(config, codec):
    lines = set(config.decode().splitlines())
    missing = [key for key in REQUIRED if 'CONFIG_'+key+'=y' not in lines]
    selected = [k for k in CODECS if 'CONFIG_KERNEL_'+k.upper()+'=y' in lines]
    if missing or selected != [codec] or '# CONFIG_MODULES is not set' not in lines:
        raise ValueError(f'Invalid kernel selection {selected}, missing {missing}')


def payload(kernel):
    if kernel[0x202:0x206] != b'HdrS' or kernel[0x1fe:0x200] != b'\x55\xaa':
        raise ValueError('Not a bzImage')
    offset, size = struct.unpack_from('<II', kernel, 0x248)
    start = (kernel[0x1f1]+1)*512 + offset
    if size < 5 or start+size > len(kernel):
        raise ValueError('Invalid payload bounds')
    return kernel[start:start+size]


def inspect(source, codec):
    config = (source/'.config').read_bytes()
    check_config(config, codec)
    base = source/'arch/x86/boot'
    kernel = (base/'bzImage').read_bytes()
    stream = payload(kernel)
    raw = b''.join((base/'compressed'/n).read_bytes() for n in ['vmlinux.bin','vmlinux.relocs'])
    if not raw.startswith(b'\x7fELF') or stream[-4:] != struct.pack('<I',len(raw)):
        raise ValueError('Unexpected kernel input or size trailer')
    decoded = subprocess.run([CODECS[codec],'-dc'],check=True,stdout=subprocess.PIPE,
                             input=stream if codec=='gzip' else stream[:-4]).stdout
    if decoded != raw:
        raise ValueError('Payload differs from Kbuild output')
    return config,kernel,dict(config=sha256(config).hexdigest(),kernel=sha256(kernel).hexdigest(),
                              bytes=len(kernel),raw=sha256(raw).hexdigest(),raw_bytes=len(raw))


if __name__ == '__main__':
    source, dest = map(Path,sys.argv[1:3])
    codec = sys.argv[3]
    config,kernel,info = inspect(source,codec)
    if dest.resolve().is_relative_to(Path(__file__).resolve().parents[3]) or dest.stat().st_mode & 0o077:
        raise ValueError('Use private scratch')
    for suffix,data in [('config',config),('bin',kernel)]:
        with (dest/(codec+'.'+suffix)).open('xb') as output:
            output.write(data)
    print(json.dumps({codec:info},sort_keys=True))
