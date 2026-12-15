"""Check cold profile parity, traffic and measured stages in the saved trials."""
import json
from pathlib import Path
from statistics import median
import unittest
import os

from build import plan

HERE = Path(__file__).parent


class Comparison(unittest.TestCase):
    def test_cold(self):
        rows = list(map(json.loads, Path(os.environ.get('V64_TRIALS', HERE / 'runs.jsonl')).read_text().splitlines()))
        self.assertEqual([x['variant'] for x in rows], ['minimal','planned','planned','minimal'])
        training = [x for x in map(json.loads, (HERE.parent/'evidence/runs.jsonl').read_text().splitlines())
                    if x['variant']=='minimal' and x['cache']=='cold']
        for stage in ['shell','first']:
            self.assertEqual(plan(training,stage), plan(training[::-1],stage))
            expected = {f'{name}/{i}.bin' for name,i in plan(training,stage)}
            for x in rows:
                self.assertFalse(x.get('error'))
                self.assertEqual(x['net'], [80,50])
                self.assertEqual(x['cache'], 'cold')
                end = x['marks'][stage]
                paths = [p for p,_,t,_,transfer in x['files']
                         if p.startswith(('base/','c-dev/')) and t <= end['t'] and transfer]
                self.assertCountEqual(paths,expected)
                self.assertEqual(end['requests'],len(expected))
                self.assertEqual(end['hashes'],len(expected)+7)
        for x in rows:
            self.assertEqual(x['marks']['repeat']['requests'],139)
            self.assertEqual(x['marks']['repeat']['hashes'],146)
            times = [x['marks'][stage]['t'] for stage in
                     ['launch','manifest','emulator-started','shell','minimal','first','repeat','end']]
            self.assertEqual(times, sorted(times))
        for label in ['minimal','planned']:
            group = [x for x in rows if x['variant']==label]
            print(label, {stage:median(x['marks'][stage]['t'] for x in group)
                          for stage in ['shell','first','repeat']},
                  'peak MiB', median(x['peak'] for x in group))


if __name__ == '__main__':
    unittest.main()
