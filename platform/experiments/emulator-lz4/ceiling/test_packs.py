# SPDX-License-Identifier: MIT
from pathlib import Path
import json
from unittest import TestCase

import bundles


class Check(TestCase):
    def test_training(self):
        item = dict(name='ram', profile='full', after=0, ok=True,
                    marks=dict(misses=[], reads=[['base/1',1],['c-dev/7',5],['c-dev/3',10]]),
                    events=dict(source=3,first=8))
        self.assertEqual(bundles.select(item),dict(manifest=bundles.MANIFEST,
                                                    boot=['base/1'],gcc=['c-dev/7']))
        for change in [dict(after=1),dict(ok=False),dict(name='other'),
                       dict(marks=dict(misses=['base/1'])),
                       dict(marks=dict(misses=[],reads=[['base/1',1],['base/1',5]]))]:
            with self.assertRaises(ValueError):
                bundles.select({**item,**change})

    def test_manifest_and_plan(self):
        plan = json.loads(bundles.PLAN.read_text())
        self.assertEqual(bundles.digest(bundles.PLAN.read_bytes()),
                         'c5a8d39ccb34c95067994919d07f2e79177221cb76674a881cae2a8ac97d995d')
        with self.assertRaises(ValueError):
            bundles.assemble(Path('.'),{'/c-dev.json':b'other revision'},plan)
        self.assertEqual(len(set(plan['boot']+plan['gcc'])),140)
        self.assertEqual(bundles.compress(b'abc'),bundles.compress(b'abc'))

    def test_unreviewed_pack(self):
        expected = bundles.reviewed()
        spec = {group: [dict(sha256=p['sha256'], raw=p['raw'], bytes=p['compressed'],
                              keys=list(range(p['blocks']))) for p in expected[group]]
                for group in ('boot', 'gcc')}
        bundles.verify_pack_pins(spec)
        spec['gcc'][-1]['sha256'] = '0'*64
        with self.assertRaises(ValueError):
            bundles.verify_pack_pins(spec)
