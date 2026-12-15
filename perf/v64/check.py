"""Audit the five paired observations and derived timings, without a browser."""
import json
from pathlib import Path
import unittest

from report import metrics


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name('evidence') / 'runs.jsonl'
        cls.all_runs = list(map(json.loads, path.read_text().splitlines()))
        cls.rows = [r for r in cls.all_runs if r['variant'] == 'extended']

    def test_pairs(self):
        self.assertCountEqual([(r['pair'], r['cache']) for r in self.rows],
                              [(n, label) for n in range(1, 6) for label in ('cold', 'warm')])
        for row in self.rows:
            self.assertFalse(row.get('error'))
            self.assertNotIn('deadline', row['marks'])
            times = [row['marks'][k]['t'] for k in (
                'launch', 'manifest', 'wasmStart', 'wasmEnd', 'emulator-started',
                'firstNonHeader', 'agent', 'worker', 'workspace', 'prompt', 'shell',
                'first', 'repeat', 'end')]
            self.assertEqual(times, sorted(times))
            m = metrics(row)
            self.assertAlmostEqual(m['first'], m['shell'] + m['compile'])
            self.assertGreaterEqual(m['peak_MiB'], m['first_rss'])

    def test_resources(self):
        for row in self.rows:
            m = metrics(row)
            self.assertEqual(m['agent_disk'], 37)
            self.assertIn(m['shell_disk'], (61, 62))
            self.assertEqual(m['first_disk'], 167)
            self.assertEqual(m['repeat_disk'], 167)
            self.assertEqual(m['first_body'], 62960760 if row['cache'] == 'cold' else 0)
            self.assertGreaterEqual(row['marks']['first']['hashes'], m['first_disk'] + 10)

    def test_failures_retained(self):
        errors = [r for r in self.all_runs if r.get('error')]
        self.assertCountEqual([r['variant'] for r in errors], ['baseline', 'early'])
        for row in errors:
            self.assertNotIn('first', row['marks'])

    def test_restore_boundaries(self):
        for row in self.all_runs:
            if 'resume' not in row['marks']:
                continue
            m = metrics(row)
            self.assertGreater(m['resumeCost'], 0)
            self.assertNotIn('compile', m)
            if 'afterReset' in m:
                self.assertGreater(m['afterReset'], m['resume'])
            else:
                self.assertGreater(m['first'], m['resume'])
            if row['variant'].startswith('sparse'):
                cleared = row['marks']['restored']['clearedBytes']
                self.assertTrue(0 <= cleared < 768 * 1024 * 1024)


if __name__ == '__main__':
    unittest.main()
