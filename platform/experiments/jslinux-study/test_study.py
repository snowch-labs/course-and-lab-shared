# SPDX-License-Identifier: MIT
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import measure
import payload
import report


class Study(TestCase):
    def setUp(self):
        with Path(__file__).with_name('results.csv').open() as stream:
            self.rows = list(csv.DictReader(stream))

    def test_report(self):
        report.validate(self.rows)
        self.assertEqual([r['failure'] for r in self.rows if r['ok'] == 'False'][:2],
                         ['cd', 'body'])

    def test_compiler_drift(self):
        record = next(r for r in self.rows if r['id'] == 'j1')
        record['gcc'] = '12.2.0'
        with self.assertRaisesRegex(ValueError, 'Toolchain'):
            report.validate(self.rows)

    def test_missing_warm(self):
        with self.assertRaisesRegex(ValueError, 'visit'):
            report.validate([r for r in self.rows if r['warm'] == 'False'])

    def test_missing_disk_or_wrong_site(self):
        with TemporaryDirectory() as tmp, patch.object(measure.subprocess, 'run') as launch:
            with self.assertRaises(ValueError):
                measure.measure(Path(tmp), 'v256', 'cold')
            launch.assert_not_called()

    def test_local_diagnostic_boundary(self):
        with patch.object(measure.subprocess, 'run') as launch:
            for mode in ('trace', 'cachepair'):
                with self.assertRaisesRegex(ValueError, 'Local'):
                    measure.measure(None, 'public', mode)
            launch.assert_not_called()

    def test_wrong_kernel_before_decode(self):
        with patch.object(payload.lzma, 'LZMADecompressor') as decoder:
            with self.assertRaisesRegex(ValueError, 'Unexpected kernel'):
                payload.inspect(bytes(8267712))
            decoder.assert_not_called()
