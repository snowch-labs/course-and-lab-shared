import hashlib
import json
import unittest

from startup_io import attribute, EXTENTS, IMAGES, SECTOR, group, touched, coverage, paired_edits


class StartupReads(unittest.TestCase):
    def setUp(self):
        self.start = EXTENTS[0][0] * SECTOR
        self.step = dict(label="cc-first", reads=1, readBytes=2 * SECTOR)
        self.disk = [[self.start - SECTOR, 2 * SECTOR]]

    def measure(self, **overrides):
        raw = json.dumps([dict(label="cc-first", disk=self.disk)]).encode()
        record = dict(steps=[self.step], diskPin=IMAGES["direct"][1],
                      readsHash=hashlib.sha256(raw).hexdigest())
        return attribute({**record, **overrides}, raw)

    def test_crossing_boundary(self):
        self.assertEqual(self.measure()[0]["sectorsByFile"], {"cc": SECTOR, "other": SECTOR})
        for start, length, tool in EXTENTS:
            self.assertEqual(group(start * SECTOR), tool)
            self.assertEqual(group(start * SECTOR + length - 1), tool)

    def test_reject_unmatched_data(self):
        for change in [dict(readsHash="0"*64), dict(error="timeout"),
                       dict(diskPin=IMAGES["small"][1]), dict(steps=[])]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.measure(**change)
        for change in [dict(label="ld-first"), dict(readBytes=0), dict(reads=2)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.measure(steps=[{**self.step, **change}])

    def test_reject_bad_extent(self):
        for offset in [-SECTOR, 1, 229509120 - SECTOR]:
            self.disk[0][0] = offset
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                self.measure()

    def test_unique_sectors_and_page_coverage(self):
        trace = dict(disk=self.disk + [[self.start, SECTOR], [self.start + 4096, SECTOR]])
        seen = touched(trace, "cc")
        self.assertEqual(coverage(seen, {0, 1, 2}),
                         dict(sectors=2, runs=2, initializerPages=2, totalPages=3))

    def test_edit_comparison_respects_order_and_within_pair_savings(self):
        rows = [dict(label="edit-" + label, ms=i * 5)
                for i, label in enumerate("a1 b1 b2 a2 a3 b3 b4 a4 a5 b5".split(), 1)]
        self.assertEqual(paired_edits(rows)["saved"], (-5, -5, 5))
        with self.assertRaises(ValueError):
            paired_edits(rows[:-1])
        with self.assertRaises(ValueError):
            paired_edits(rows[::-1])
