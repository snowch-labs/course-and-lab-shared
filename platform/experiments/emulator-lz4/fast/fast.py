# SPDX-License-Identifier: MIT
"""Private LZ4 Fast candidate. Reuse pinned components without modifying the site."""
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'opcode'),str(HERE.parent/'ceiling')]
import trial
hard=trial.study.hard
once=trial.stage.once
original=hard.build.HERE


def build(site, changes, profile='fast'):
    if profile not in ('fast','direct'):
        raise ValueError('Unknown profile')
    body=trial.core(Path(os.environ['BUILDS']),'index')
    for copy in ('a','b'):
        for filename in ('LICENSE','LICENSE.MIT'):
            trial.stage.check(Path(os.environ['BUILDS'])/'index'/copy/filename,
                              trial.stage.sha((site/'licences/emulator'/filename).read_bytes()))
    delivery='pack' if profile=='fast' else 'demand'
    src=trial.parent['loader'](site,delivery,changes).decode()
    src=hard.measure.bind(src,changes,{'v86.wasm':body})
    return src.encode()


def lesson(site,profile,mode):
    if mode not in ('lesson','extended'):
        raise ValueError('Unknown course workload')
    src=(original/'trial.cjs').read_text()
    src=once(src,'const {bootProfile}', 'const {bootProfile,marks}')
    src=once(src,"mark('install');","""vm.measureTier();
        if (name==='fast') {
          if (typeof marks.compiler!=='function') throw Error('Missing compiler bundles');
          await marks.compiler();
        }
        mark('install');""")
    src=once(src,'return {events,bytes};',"""return {events,bytes, blocks:marks.misses,
          reads:marks.reads, unavailable:marks.unavailable||0,
          bundles:performance.getEntriesByType('resource').filter(r=>r.name.endsWith('.gz')).length};""")
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        (root/'trial.cjs').write_text(src)
        (root/'course.json').write_bytes((original/'course.json').read_bytes())
        (root/"pins.json").write_bytes((original/"pins.json").read_bytes())
        hard.build=SimpleNamespace(HERE=root,verify=hard.build.verify)
        hard.loader=lambda site,name,changes:build(site,changes,name)
        hard.run(site,profile,mode)


if __name__=='__main__':
    os.umask(0o077)
    lesson(Path(os.environ['SITE']).resolve(),*sys.argv[1:])
