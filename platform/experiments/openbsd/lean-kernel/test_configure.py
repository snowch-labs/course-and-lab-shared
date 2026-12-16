from pathlib import Path
import tempfile
import unittest

import configure


class KernelPlan(unittest.TestCase):
    def test_trim_exact_match(self):
        lines = ["ahc* at pci?\n", "ahci* at pci?\n", "rge* at pci?\n", "rgephy* at mii?\n"]
        self.assertEqual(configure.variant("TRIM", lines, []), lines[1] + lines[3])

    def test_serial_avoids_orphans(self):
        rows = ["ahci* at jmb?\n", "ahci* at pci?\n", "com0 at isa? port 0x3f8 irq 4\n"]
        cfg = configure.variant("SERIAL", rows, ["option MFS\n", "option NO_PROPOLICE\n"])
        self.assertIn("option MFS", cfg)
        self.assertNotIn("NO_PROPOLICE", cfg)
        self.assertNotIn("jmb?", cfg)
        for row in rows[1:]:
            self.assertIn(row, cfg)

    def test_refuse_checkout(self):
        with self.assertRaisesRegex(ValueError, "outside Git"):
            configure.generate(None, configure.HERE, None)

    def test_duplicate_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "Makefile").write_text("OBJS= x.o x.o\n")
            with self.assertRaises(ValueError):
                configure.parse(Path(tmp))

    def test_refuse_unreviewed_cfiles(self):
        import compare
        for data in ("", "CFILES=", "CFILES= a.c a.c", "CFILES= a.c\nCFILES= b.c"):
            with self.assertRaises(ValueError):
                compare.verified_paths(data, "core")
