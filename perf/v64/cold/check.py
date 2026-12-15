"""Check the stored observations without a browser or private inputs."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from tables import tables

ROOT = Path(__file__).resolve().parent / 'evidence'


class Cold(unittest.TestCase):
    def setUp(self):
        with (ROOT/'trials.csv').open() as f:
            self.rows = [{k: (float(v) if k in ('hostCPU','throttled') or k.endswith(('_cpu','_hashMs'))
                              else int(v) if v.isdecimal() else v) for k, v in r.items() if v}
                         for r in csv.DictReader(f)]

    def test_controls(self):
        pairs = [r for r in self.rows if r['variant'] in ('resume','minimal') and not r['rtt']]
        self.assertCountEqual([(r['pair'],r['variant'],r['cache']) for r in pairs],
                              [(i,v,c) for i in range(1,6) for v in ('resume','minimal') for c in ('cold','warm')])
        for row in pairs:
            self.assertEqual(row['outcome'],'pass')
            stages = ['launch','page','loader']
            if row['variant']=='resume':
                stages.extend(['downloaded','verified'])
            stages.extend(['manifest','wasmStart','emulator-started','shell','minimal','first','repeat','end'])
            times=[row[k] for k in stages]
            self.assertEqual(times,sorted(times))
            self.assertEqual(row['first']-row['shell'],row['compile'])
            self.assertEqual(row['repeat']-row['first'],row['again'])
            self.assertGreaterEqual(row['peak'],row['first_rss'])
            self.assertEqual(row['cache']=='warm',row['first_bytes']==0)
            self.assertGreater(row['first_hashes'],row['first_requests'])

    def test_recalculate(self):
        with tempfile.TemporaryDirectory() as tmp:
            tables(self.rows,Path(tmp))
            for name in ('summary.csv','differences.csv'):
                with (ROOT/name).open() as f, (Path(tmp)/name).open() as g:
                    expected,generated=list(csv.DictReader(f)),list(csv.DictReader(g))
                if name=='summary.csv':
                    def order(row):
                        return row['condition'],row['cache'],row['metric']
                    expected.sort(key=order)
                    generated.sort(key=order)
                self.assertEqual(len(expected),len(generated))
                for left,right in zip(expected,generated):
                    self.assertEqual(left.keys(),right.keys())
                    for key,value in left.items():
                        if value != right[key]:
                            self.assertAlmostEqual(float(value),float(right[key]))

    def test_donors(self):
        env=json.loads((ROOT/'environment.json').read_text())
        first,second=env['donors']
        self.assertEqual(first['fingerprint'],second['fingerprint'])
        self.assertNotEqual(first['sha'],second['sha'])
        self.assertIn(first['browser'],env['browser'])


if __name__ == '__main__':
    unittest.main()
