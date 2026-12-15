"""Time the original init sequence with serial markers in a private newc copy."""
from hashlib import sha256
from pathlib import Path
import sys

sites = Path(sys.argv[1])
lab = sites / 'course/linux'
boot = (sites / 'v64-0.1.0-rc.2/boot.cpio').read_bytes()
if sha256(boot).hexdigest() != '132818fa9d9cbd768f3b0dc905032275d2601dbe1e258c6dcd004d3414bb5b76':
    raise ValueError('Unexpected initramfs')
script = (Path(__file__).resolve().parents[2] / 'platform/guest/boot/init').read_bytes()
start = boot.index(script)
header = start - 116
if (boot[header:header+6] != b'070701' or boot[start-6:start] != b'init\0\0'
        or int(boot[header+54:header+62],16) != len(script)):
    raise ValueError('Unexpected newc entry')
instrumented = script
for prefix, label in [
    ('B=/bin/busybox', 'initScript'),
    ('for m in /modules/', 'moduleStart'),
    ('# Wait for the disks', 'moduleEnd'),
    ('n=0\nfor dev', 'mountStart'),
    ('lower=\nfor d', 'mountEnd'),
    ('$B mount -t overlay', 'overlayStart'),
    ('$B mount -t tmpfs -o mode=755 tmpfs /newroot/run', 'overlayEnd'),
    ('exec $B switch_root', 'switchRoot'),
]:
    if instrumented.count(prefix.encode()) != 1:
        raise ValueError(prefix)
    instrumented = instrumented.replace(prefix.encode(), ('echo PERF_' + label + '\n' + prefix).encode())
image = (boot[:header+54] + f'{len(instrumented):08x}'.encode() + boot[header+62:start] +
         instrumented + bytes(-len(instrumented) % 4) + boot[start+len(script)+(-len(script) % 4):])
(lab / 'mounts.cpio').write_bytes(image)
loader = (lab / 'runtime.mjs').read_bytes()
if sha256(loader).hexdigest() != '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63':
    raise ValueError('Unexpected loader')
loader = loader.decode().replace('const file = name => read(',
    "const file = name => name === 'boot.cpio' ? read('./mounts.cpio', '" +
    sha256(image).hexdigest() + "') : read(")
(lab / 'mounts.mjs').write_text(loader)
print(sha256(image).hexdigest(), 'mounts.cpio')
