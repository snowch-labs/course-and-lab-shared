"""Run only in a fresh offline rc.2 guest before exposing either console."""
import fcntl
import os
import sys

if (__name__ != '__main__' or __file__ != '/mnt/host/guest-helper' or
        ' /mnt/host 9p ' not in open('/proc/mounts').read()):
    raise SystemExit('Requires isolated guest')

with open('/mnt/host/seed', 'r+b', buffering=0) as stream:
    material = bytearray(80)
    if (stream.readinto(material) != 80 or stream.read(1) or
            not any(material[:64]) or not any(material[64:])):
        sys.exit(21)
    stream.seek(0)
    if stream.write(bytes(80)) != 80:
        sys.exit(22)
os.unlink('/mnt/host/seed')
with open('/dev/urandom', 'wb', buffering=0) as rng:
    if rng.write(memoryview(material)[:64]) != 64:
        sys.exit(23)
    fcntl.ioctl(rng, 0x5207, 0)  # Linux x86 RNDRESEEDCRNG, no entropy credit
machine = material[64:].hex()
material[:] = bytes(80)
with open('/proc/sys/kernel/hostname', 'w') as host:
    host.write('lab-' + machine[:16])
with open('/etc/machine-id', 'w') as identity:
    identity.write(machine + '\n')
print('prepared')
