"""Isolated build-only deterministic clock test. Never replace rc.2."""
from hashlib import sha256
from pathlib import Path
import sys

root = Path(sys.argv[1]) / 'course/linux'
loader = (root / 'runtime.mjs').read_bytes()
if sha256(loader).hexdigest() != '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63':
    raise ValueError('Wrong rc.2 loader')
options = b"""cpu_cores: 1, ir_sync_publication: true,
      cpu_clock: {mode:'deterministic', instructions_per_ms:100000, wall_epoch_ms:1767225600000},"""
(root / 'fixed.mjs').write_bytes(loader.replace(b'cpu_cores: 1,', options))
(root / 'early.mjs').write_bytes(
    (root / 'fixed.mjs').read_bytes().replace(b'autostart: true', b'autostart: false'))
