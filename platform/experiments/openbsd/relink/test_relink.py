import hashlib
from pathlib import Path
import tempfile
import unittest

import launch
import relink


class Trial(unittest.TestCase):
    def test_private_only(self):
        with self.assertRaisesRegex(ValueError, "outside Git"):
            relink.run(None, None, None, None, relink.HERE)
        for plan in ("serial", "nodrm", "other"):
            with self.assertRaisesRegex(ValueError, "configuration-compatible"):
                relink.link(None, None, plan, None)

    def test_reject_bad_kernel_before_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "core.bin").write_bytes(b"tamper")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                launch.prepare(None, root, "core", True, root)
            self.assertFalse((root / "boot.cjs").exists())

    def test_harness_hashes_and_rom_omission(self):
        for profile, pin in relink.PINS.items():
            for omit in (False, True):
                boot, bridge = launch.adapt(profile, omit)
                self.assertIn(pin["gzip"], boot)
                self.assertIn(pin["raw"], bridge)
                self.assertIn("crypto.getRandomValues", bridge)
                self.assertNotIn(launch.SIGNED, bridge)
                for marker in ("seabios.bin", "vgabios.bin", "bios: {buffer"):
                    self.assertEqual(marker in boot, not omit)
                self.assertEqual("Unexpected ROM request" in boot, omit)
                self.assertEqual("words(28, [base + offset])" in bridge, omit)

    def test_harness_drift(self):
        for source in ("", "repeat repeat"):
            with self.assertRaises(ValueError):
                launch.once(source, "repeat", "new")

    def test_review_incomplete_changed_or_unexpected_data(self):
        rows = [dict(offset=i, size=1, sha256=hashlib.sha256(bytes([i])).hexdigest(),
                     symbol="spleen" if i >= 20 else "device") for i in range(24)]
        original = bytes(range(24))
        kept = original[20:]
        self.assertEqual(len(relink.check_arrays(kept, rows, original, False)), 4)
        for data, evidence, signed in ((kept, rows[:-1], original), (kept, rows, original[::-1]),
                                       (original, rows, original), (kept[1:], rows, original)):
            with self.assertRaises(ValueError):
                relink.check_arrays(data, evidence, signed, False)

    def test_secondary_executable_section(self):
        import struct
        table = bytearray(192)
        table[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<HH", table, 16, 1, 62)
        struct.pack_into("<Q", table, 40, 64)
        struct.pack_into("<HH", table, 58, 64, 2)
        struct.pack_into("<Q16xQ", table, 136, 4, 0)
        relink.check_table(table)
        struct.pack_into("<Q", table, 160, 1)
        with self.assertRaisesRegex(ValueError, "Executable"):
            relink.check_table(table)
