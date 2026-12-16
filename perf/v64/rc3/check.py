"""Recalculate the saved summaries and reject invalid performance evidence."""
import json
from pathlib import Path
import tempfile
import unittest

from results import generate

ROOT = Path(__file__).resolve().parent


def load(name):
    return list(map(json.loads,(ROOT/(name+'.jsonl')).read_text().splitlines()))


class Evidence(unittest.TestCase):
    def test_profiles(self):
        rows = load('profile')
        self.assertEqual([x['case'] for x in rows],['stock','single','sync','control'])
        for row in rows:
            self.assertTrue(row['passed'])
            m = row['marks']
            self.assertEqual(m['shell']['generated']==0,row['case']=='sync')
            self.assertGreater(m['shell']['jit']['retired'],m['kernel']['jit']['retired'])

    def test_course(self):
        a,b = load('course')
        self.assertTrue(a['passed'] and b['passed'])
        m = b['marks']
        self.assertEqual(m['examples']['passed'],27)
        self.assertEqual((m['part1']['exercises'],m['part1']['passed']),(6,24))
        for key in ['shell','first']:
            self.assertEqual(a['marks'][key]['disk'],m[key]['disk'])
            self.assertEqual(sum(p['unused'] for p in m[key]['parts']),0)

    def test_fleet(self):
        trials = load('fleet')
        self.assertIn([t['case'] for t in trials if not t['passed']], ([], ['initial-stall']))
        cycle,separate,pair,four = [t for t in trials if t['passed']]
        for trial in (cycle,separate,pair,four):
            self.assertTrue(trial['fresh'])
            self.assertFalse(trial['duplicateIds'] or trial['duplicateRandom'])
            self.assertEqual(len(trial['records']),trial['count'])
            if trial['shared']:
                stats = trial['freshStats']
                self.assertEqual(stats['modules'],1)
                self.assertEqual(stats['reads'],stats['unique'])
        self.assertEqual([t['count'] for t in (cycle,separate,pair,four)],[2,2,2,4])
        self.assertEqual({e['stage'] for e in cycle['events']} & {'recovered','clean'},
                         {'recovered','clean'})
        self.assertLess(pair['freshStats']['hashes'],separate['freshStats']['hashes'])

    def test_breakdown(self):
        row, = load('breakdown')
        self.assertTrue(row['passed'])
        m = row['marks']
        order = ('launch','manifest','wasmStart','wasmEnd','emulator-started','kernel',
                 'init','moduleStart','moduleEnd','mountStart','demand','mountEnd',
                 'switchRoot','shell','first','repeat')
        times = [m[key]['t'] for key in order]
        self.assertEqual(times,sorted(times))
        self.assertLess(m['firstNonHeader']['t'],m['demand']['t'])
        self.assertEqual(m['kernel']['requests'],m['shell']['requests'])

    def test_matrix(self):
        rows = load('matrix')
        for r in rows:
            m = r['marks']
            for stage, count in [('shell',37),('first',139),('repeat',139)]:
                v = m[stage]
                self.assertEqual(v['disk'],count)
                self.assertEqual(v['requests'],count)
                self.assertEqual(v['hashes'],count+7)
                self.assertEqual(v['body']==0,r['cache']=='warm')
                if r['variant']=='minimal':
                    continue
                self.assertEqual(sum(p['used'] for p in v['parts']),count)
                scheduled = sum(p['count'] for p in v['parts'])
                self.assertEqual(scheduled,sum(p['hits'] for p in v['parts']))
                self.assertEqual(sum(p['unused'] for p in v['parts']),0)
                if stage=='shell' and r['variant']=='gcc':
                    self.assertEqual(scheduled,0)
                elif r['variant']=='boot' or stage=='shell':
                    self.assertLessEqual(scheduled,37)
            self.assertLess(m['shell']['t'],m['first']['t'])
            self.assertLess(m['first']['t'],m['repeat']['t'])
        with tempfile.TemporaryDirectory() as tmp:
            generate(rows,Path(tmp))
            for name in ['runs.csv','summary.csv']:
                self.assertEqual((Path(tmp)/name).read_bytes(),(ROOT/name).read_bytes())

if __name__ == "__main__":
    unittest.main()
