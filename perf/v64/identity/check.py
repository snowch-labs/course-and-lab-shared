"""Validate the recorded experiment and print milliseconds, without a VM."""
import json
from pathlib import Path
from statistics import median
import unittest

ROOT = Path(__file__).resolve().parent


class Evidence(unittest.TestCase):
    def test_capture(self):
        for kind in ('normal', 'early', 'epoch'):
            row = json.loads((ROOT / (kind+'.json')).read_text())
            self.assertEqual(row['stableStopped'], [True, True])
            self.assertEqual(row['identical'], kind == 'epoch')
            common = row['sameAddressChanged'] + row['sameAddressIdentical']
            self.assertEqual(sum(row['populatedPages']), row['presenceChanged'] + 2*common)
            if kind != 'normal':
                self.assertEqual(row['presenceChanged'] + row['sameAddressChanged'], 0)
                self.assertEqual(row['metadataSlotsChanged'], int(kind == 'early'))

    def test_admission(self):
        rows = [json.loads(line) for line in (ROOT/'checks.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows), 5)
        results = []
        for i, row in enumerate(rows):
            events = row['events']
            shells = [e['machineId'] for e in events if e['stage']=='shell-ready']
            if i >= 3:
                self.assertEqual(shells, [1] if i == 3 else [])
                self.assertIn('repeated identity' if i == 3 else 'failed 21', row['failure'])
                continue
            self.assertNotIn('failure', row)
            self.assertEqual(shells, [1, 2])
            for guest in (1, 2):
                stages = [e['stage'] for e in events if e['machineId']==guest]
                self.assertEqual(stages[:8], ['startup-requested','snapshot-verified',
                    'snapshot-restored','agent-ready','reseeded','identity-checked','clock','shell-ready'])
                self.assertEqual(stages[-2:], ['environment-stopping','environment-stopped'])
            clocks = [e for e in events if e['stage']=='clock']
            self.assertEqual([e['machineId'] for e in clocks], [1,2,1])
            for clock in clocks:
                self.assertTrue(0 <= clock['error'] <= 2)
                self.assertTrue(0 <= clock['rtcErrorMs'] <= 2000)
            a,b,c = [e['ms'] for e in events if e['stage'] in ('shell-ready','first','repeat')
                     and e['machineId']==1]
            self.assertTrue(0 < a < b < c)
            results.append([a,b,b-a,c-b,row['bytes']])
        for name, values in zip(('shell','result','build','repeat','page bytes'), zip(*results)):
            print(name, 'median', median(values), 'range', min(values), max(values))


if __name__ == '__main__':
    unittest.main()
