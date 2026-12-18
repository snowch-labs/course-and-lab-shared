# SPDX-License-Identifier: MIT
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import diagnostics
import experiment
import threshold


class Checks(TestCase):
    def test_reject_source_drift(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'pages.rs'
            path.write_text('test')
            with self.assertRaises(ValueError):
                threshold.insert(path, threshold.PAGES, 'test', 'changed')
            self.assertEqual(path.read_text(), 'test')

    def test_bad_kernel(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected kernel'):
            experiment.signatures(b'invalid')

    def test_reject_unlisted_variant(self):
        with patch.object(experiment, 'original', return_value=b'wasm_fn:'):
            with self.assertRaises(ValueError):
                experiment.loader(None, 'heat99999', {})
            with self.assertRaises(ValueError):
                experiment.loader(None, 'unknown', {})

    def test_bind_both_manifests_and_reject_drift(self):
        sha = experiment.bench.stage.sha
        with TemporaryDirectory() as tmp, patch.object(experiment, 'STOCK',sha(b'old')), \
                patch.object(experiment, 'EXPERIMENT',sha(b'new')):
            root = Path(tmp)
            for name, body in [('stock',b'old'), ('a',b'new'), ('b',b'new')]:
                (root/(name+'.wasm')).write_bytes(body)
            files = {'/'+k+'.json': (k+sha(b'old')).encode() for k in ('base','c-dev')}
            loader = ' '.join(map(sha, files.values()))
            revised = experiment.replace_core(loader,files,root)
            for key in ('/base.json','/c-dev.json'):
                self.assertIn(sha(files[key]), revised)
                self.assertIn(sha(b'new'), files[key].decode())
            self.assertEqual(files['/v86.wasm'], b'new')
            for name in ('b', 'a','stock'):
                path = root/(name+'.wasm')
                saved = path.read_bytes()
                path.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'Unexpected input'):
                    experiment.replace_core('',{},root)
                path.write_bytes(saved)

    def test_incomplete_brackets(self):
        samples = [f'OUTPUT {i} {i+1} {i+2}' for i in range(7)]
        self.assertEqual(len(diagnostics.brackets(samples)), 7)
        for bad in (samples[:5], samples+samples[:1], samples+['OUTPUT incomplete']):
            with self.assertRaises(ValueError):
                diagnostics.brackets(bad)

    def test_trace_export(self):
        with TemporaryDirectory() as tmp:
            log = Path(tmp)/'01.log'
            log.write_text('arbitrary unrelated log\nTIER init '+' '.join(['1']*16))
            out = StringIO()
            diagnostics.collect([log], out)
            self.assertNotIn('unrelated',out.getvalue())
            log.write_text('TIER init unknown')
            with self.assertRaises(ValueError):
                diagnostics.collect([log],out)

    def test_counters_match_reported_trials(self):
        import csv
        folder = Path(__file__).parent
        with (folder/'results.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        with (folder/'counters.csv').open() as stream:
            counters = list(csv.DictReader(stream))
        for r in rows:
            if r['loader'] == 'failed':
                continue
            self.assertLess(int(r['init']), int(r['handoff']))
            self.assertLess(int(r['handoff']), int(r['shell']))
            self.assertLessEqual(int(r['shell']), int(r['interactive']))
            self.assertLessEqual(int(r['interactive']), int(r['ping']))
            if r['profile'] == 'c-dev':
                self.assertLess(int(r['source']), int(r['first']))
                self.assertGreater(int(r['repeat_duration']), 0)
            if r['variant'].startswith(('progress','count-')):
                group = [v for v in counters if v['trial'] == r['id']]
                expected = ['setup','kernel','init','handoff','prompt']
                if r['profile'] == 'c-dev':
                    expected.append('program')
                self.assertEqual([v['phase'] for v in group], expected)
                self.assertTrue(all(v['failed'] == '0' for v in group))

    def test_pairs(self):
        import compare
        import csv
        with Path(__file__).with_name('results.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(list(compare.compare(rows))), 8)
        with self.assertRaises(ValueError):
            list(compare.compare([r for r in rows if r['id'] != '19']))
        with self.assertRaises(ValueError):
            list(compare.compare(rows+rows[:1]))
