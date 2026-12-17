# SPDX-License-Identifier: MIT
"""Evaluate C Foundry starters and reference outputs only in a disposable VM."""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace

from accept import loader
from fast import HERE, hard, once, original


def driver():
    script=(original/'trial.cjs').read_text()
    script=once(script,'const {bootProfile}', 'const {bootProfile,marks}')
    script=once(script,"mark('install');","""vm.measureTier();
        await marks.compiler();
        if (marks.unavailable) throw Error('Missing compiler input');
        mark('install');""")
    script=once(script,'async ({pins,token,name,mode})', 'async ({pins,token,name,mode,answers})')
    script=once(script,'},{pins,token,name,mode}));','},{pins,token,name,mode,answers}));')
    script=once(script,'async function main()', (HERE/'answers.cjs').read_text()+'\nasync function main()')
    script=once(script,'if (fatal) throw fatal;', (HERE/'practice.js').read_text()+'\n        if (fatal) throw fatal;')
    return once(script,'return {events,bytes};','return {events,bytes,starters,passes};')


if __name__=='__main__':
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        (root/'trial.cjs').write_text(driver())
        for name in ('course.json','pins.json'):
            (root/name).write_bytes((original/name).read_bytes())
        hard.build=SimpleNamespace(HERE=root,verify=hard.build.verify)
        hard.loader=loader
        hard.run(Path(os.environ['SITE']).resolve(),'fast','extended')
