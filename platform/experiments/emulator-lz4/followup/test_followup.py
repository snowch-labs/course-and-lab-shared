# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from unittest import TestCase

import expand
import plan

HERE = Path(__file__).resolve().parent
probe = runpy.run_path(str(HERE/'run.py'))
report = runpy.run_path(str(HERE/'report.py'))


class Checks(TestCase):
    def test_refuse_changed_source(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'paging.rs'
            path.write_bytes(b'invalid')
            with self.assertRaises(ValueError):
                expand.expand(path)
            self.assertEqual(path.read_bytes(), b'invalid')

    def test_plan_pin_and_manifest(self):
        pin = probe['PLAN_PIN']
        item = json.loads(plan.study.hard.course.checked(HERE/'plan.json', pin))
        self.assertEqual([len(item[k]) for k in ('startup','compiler')],[27,112])
        self.assertEqual(len(set(item['startup']+item['compiler'])),139)
        with self.assertRaisesRegex(ValueError, 'Unexpected disk'):
            probe['read_ahead']('', 'ahead', {'/c-dev.json': b'other'})

    def test_training_separates_stages(self):
        data = dict(name='train', profile='full', ok=True, events={'ping':9, 'first':15},
                    blocks=[['c-dev/0',10,2],['base/0',2,3],['base/1',20,1]])
        m = b'{"base":{"parts":["a","b"]},"c-dev":{"parts":["c"]}}'
        item = plan.make(data,m)
        self.assertEqual(item['startup'], ['base/0'])
        self.assertEqual(item['compiler'], ['c-dev/0'])
        for key in ['base/0','base/2','other/0','base/-1']:
            with self.assertRaises(ValueError):
                plan.make(dict(data, blocks=data['blocks']+[[key,11,1]]),m)

    def test_results_require_complete_set(self):
        with TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, 'Incomplete'):
            report['report'](Path(tmp),Path(tmp))
