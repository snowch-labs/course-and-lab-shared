# SPDX-License-Identifier: MIT
"""Check the retained source package, licences and deterministic trial setup."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import early


def check(cache, site, core):
    pins = json.loads((early.HERE.parents[2]/'distribution/rc3/security.json').read_text())
    stage = early.study['stage']
    for suffix in ('-1.dsc', '.orig.tar.xz', '-1.debian.tar.xz'):
        file = 'linux_6.1.195'+suffix
        stage.check(cache/file, pins['pool/updates/main/l/linux/'+file])
    for file in ('LICENSE', 'LICENSE.MIT'):
        digest = sha256((site/'licences/emulator'/file).read_bytes()).hexdigest()
        for tree in ('stock', 'a', 'b'):
            stage.check(core/tree/file, digest)
    builds = []
    for _ in range(2):
        replacements = {}
        loader = early.loader(site, 'normal', replacements)
        builds.append((loader, {key: sha256(data).hexdigest() for key, data in replacements.items()}))
    if builds[0] != builds[1]:
        raise ValueError('Trial assembly drift')
    text = builds[0][0].decode()
    expected = 'mitigations=auto random.trust_cpu=off random.trust_bootloader=off'
    if expected not in text or 'pty.legacy_count=' in text:
        raise ValueError('Unexpected baseline')
    for setting in ['normal', 'normal-4', 'compact-4']:
        value = early.configure(text, setting)
        print(setting, sha256(value.encode()).hexdigest())


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(os.environ['SITE']), Path(os.environ['CORE']))
