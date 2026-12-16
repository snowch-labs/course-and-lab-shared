import hashlib
import io
import json
import tarfile
import unittest

import build
from cpu_report import load, loader_window
from private_shell import stage
from userland.audit import inspect_elf, members


class PrivateChecks(unittest.TestCase):
    def test_reject_collecting_a_guest_in_git(self):
        with self.assertRaisesRegex(ValueError, "outside Git"):
            stage(None, None, None, build.HERE)

    def test_reject_missing_or_duplicate_entries(self):
        for n in (0, 2):
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode="w:gz") as tar:
                for i in range(n):
                    tar.addfile(tarfile.TarInfo("example"))
            stream.seek(0)
            with self.assertRaises(ValueError):
                members(stream, {"example"})

    def test_reject_non_elf(self):
        with self.assertRaises(ValueError):
            inspect_elf(lambda offset, length: bytes(length))

    def test_constructor_window(self):
        events = [("start", 0, 1, 0), ("dynamic loading done", 20, 10, 1),
                  ("doing initarray", 30, 123, 1), ("doing initarray", 44, 2**32 - 1, 9),
                  ("entry point:", 58, 5, 12)]
        row = loader_window(events)
        self.assertEqual((row["windowInstructions"], row["windowMs"], row["cdReads"]), (6, 14, 3))
        for malformed in [events[:-1], events + events[-1:], events + [("doing initarray", 70, 6, 12)]]:
            with self.assertRaises(ValueError):
                loader_window(malformed)

    def test_profile_binding(self):
        raw = json.dumps([dict(label="first", period=997, samples=3, pcs={"1": 3})]).encode()
        row = dict(output="Hello, C!", diskPin=build.IMAGES["direct"][1],
                   cpuHash=hashlib.sha256(raw).hexdigest(), steps=[dict(label="first")])
        self.assertEqual(len(list(load(row, raw))), 1)
        for change in [dict(error="timeout"), dict(diskPin="other"), dict(steps=[]),
                       dict(cpuHash="0" * 64), dict(steps=[dict(label="again")])]:
            with self.assertRaises(ValueError):
                list(load({**row, **change}, raw))
