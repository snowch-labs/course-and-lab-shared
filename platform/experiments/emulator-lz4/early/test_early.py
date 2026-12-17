# SPDX-License-Identifier: MIT
from unittest import TestCase

import early
import early_report as report

SAMPLE = """memory_size: 768 * 1024 * 1024
loglevel=5 mitigations=auto random.trust_cpu=off random.trust_bootloader=off
    return vm;"""


class Checks(TestCase):
    def test_single_factor(self):
        self.assertEqual(early.configure(SAMPLE, 'normal'), SAMPLE)
        reduced = early.configure(SAMPLE, 'normal-4')
        self.assertEqual(reduced.replace(' pty.legacy_count=4', ''), SAMPLE)
        self.assertEqual(early.configure(SAMPLE, 'compact-4').replace('256 *', '768 *'), reduced)
        self.assertIn('initcall_debug', early.configure(SAMPLE, 'calls-4'))
        self.assertNotIn('earlycon', reduced)

    def test_fail_closed(self):
        for name in ['normal-2', 'normal-4 other', 'other', 'normal-', 'calls-4-4']:
            with self.assertRaises(ValueError):
                early.configure(SAMPLE, name)
        for source in ['', SAMPLE*2]:
            with self.assertRaises(ValueError):
                early.configure(source, 'normal-4')

    def test_reject_bad_record(self):
        for field in [dict(name='normal-4'), dict(ok=False), dict(profile='screen')]:
            record = dict(name='normal', ok=True, profile='full')
            record.update(field)
            with self.assertRaises(ValueError):
                report.values(record, 'normal', True)
        for value in [-1, 'text', True, float('nan')]:
            with self.assertRaises(ValueError):
                report.numeric([value])

    def test_diagnostics(self):
        phases = []
        for start, end in report.INTERVALS.values():
            phases.extend([[0]*5 + [start+' private'], [2]*5 + [end+' returned 0 after']])
        rows = list(report.intervals(dict(phases=phases)))
        self.assertEqual(rows[0], ['pty_init']+[2]*5)
        for bad in [phases[1:], phases*2, phases[::-1][:-1]]:
            with self.assertRaises(ValueError):
                list(report.intervals(dict(phases=bad)))
        phases[1][-1] = phases[1][-1].replace('returned 0', 'returned 1')
        with self.assertRaises(ValueError):
            list(report.intervals(dict(phases=phases)))

    def test_timing_columns(self):
        baseline = [0]*17+[1]
        shell = [1]+[0]*16+[2]
        trial = dict(name='normal', profile='screen', ok=True, stats=dict(init=baseline, shell=shell),
                     events=dict(zip(report.MARKS, range(len(report.MARKS)))),
                     bytes=[12], peakKiB=1000, shellCpuMs=14, shellBlocks=0, blocks=[])
        values = report.values(trial, 'normal', False)
        self.assertEqual(len(values), len(report.HEADER)-3)
        trial['events']['init'] = 50
        with self.assertRaises(ValueError):
            report.values(trial, 'normal', False)
