# SPDX-License-Identifier: MIT
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import experiment
import measurements as report


class Study(TestCase):
    def test_distinct_settings(self):
        self.assertEqual(set(experiment.CASES),
                         {'stock', 'control'} | {f't{i:02}' for i in range(1,21)})
        self.assertEqual(len({tuple(sorted(x.items())) for x in experiment.CASES.values()}), 22)

    def test_no_unreviewed_variant(self):
        with self.assertRaises(KeyError):
            experiment.loader(None, 'trial', {})

    def test_stock_module_and_fixed_guest(self):
        template = (b'    vm = new V86({wasm_fn: async imports => '
                    b'(await WebAssembly.instantiate(wasm, imports)).instance.exports,});    return vm;')
        with patch.object(experiment, 'hardened_loader', return_value=template) as load:
            for key in ('stock', 't16', 't17'):
                replacements = {}
                data = experiment.loader(None, key, replacements)
                load.assert_called_with(None, 'lz4', replacements)
                self.assertFalse(replacements)
                self.assertEqual(b'jit_switches:' in data, key != 'stock')
                self.assertNotIn(b'x64_first_heat', data)
                self.assertNotIn(b'EXPECTED_SETTINGS', data)

    def test_report_rejects_failure_or_mixed_trial(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'01-t10.json'
            data = dict(ok=True, name='t10', profile='screen', peakKiB=500,
                        events=dict(zip(report.TIMES, range(1, 9))), bytes=[6],
                        stats={k: [1]+[0]*10 for k in report.PHASES[:3]},
                        shellCpuMs=35, blocks=27)
            p.write_text(json.dumps(data))
            self.assertEqual(report.parse(p, 'jit')[0][2], 't10')
            for field in [dict(ok=False), dict(name='control'), dict(profile='c-dev'),
                          dict(stats={'init': [1]*11}), dict(peakKiB=-1)]:
                p.write_text(json.dumps(data | field))
                with self.assertRaises(ValueError):
                    report.parse(p, 'jit')

    def test_no_partial_report(self):
        with TemporaryDirectory() as d, self.assertRaises(ValueError):
            report.report(Path(d), Path(d))
