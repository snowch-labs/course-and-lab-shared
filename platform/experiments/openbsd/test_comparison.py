import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from summarise import comparison


class MatchedRuns(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        plan = b'{"order":[2,3]}'
        (self.root / "build.json").write_bytes(plan)
        self.row = dict(guest="direct", browser="test", diskPin="a"*64, trial="normal",
                        prefetchHash=hashlib.sha256(plan).hexdigest(),
                        compress=True, delay=40, readAhead=True, onCompile=True, skipFloppy=False,
                        ready=dict(s=12, chunks=2), source=dict(s=13, chunks=2, readMs=100),
                        first=dict(s=43, readMs=600, bytes=1048576), again=dict(s=51),
                        output="Hello, C!", peakRendererKiB=2048)
        for arm in ("a", "b"):
            for i in range(1, 6):
                (self.root / f"10{arm}{i}.out").write_text(json.dumps(dict(self.row, sectors=arm == "b")))

    def test_phase_boundaries(self):
        rows = comparison(self.root)
        self.assertEqual(len(rows["a"]), 5)
        self.assertEqual(rows["b"][-1], dict(shell=12, build=30, total=43, repeat=8, pending=.5, MiB=1, RSS=2))

    def test_reject_failed_or_unmatched_pair(self):
        for change in [dict(delay=0), dict(error="timeout"), dict(browser="other"),
                       dict(diskPin="c"*64), dict(prefetchHash="f"*64), dict(sectors=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                record = {**self.row, "sectors": False, **change}
                (self.root / "10a5.out").write_text(json.dumps(record))
                comparison(self.root)

    def test_reject_changed_list(self):
        (self.root / "build.json").write_bytes(b'{}')
        with self.assertRaises(ValueError):
            comparison(self.root)
