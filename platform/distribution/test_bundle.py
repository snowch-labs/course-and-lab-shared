import hashlib
from pathlib import Path
import tempfile
import unittest

import bundle


class TestBundle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.payload = self.root / "runtime"
        self.notice = self.root / "notice"
        self.payload.write_bytes(b"fixture")
        self.notice.write_bytes(b"example notice")
        self.files = {"runtime/test": self.payload, "licences/notice": self.notice}
        self.pins = {key: hashlib.sha256(p.read_bytes()).hexdigest() for key, p in self.files.items()}
        self.out = self.root / "review.tar"

    def test_missing_notice(self):
        self.notice.unlink()
        with self.assertRaises(FileNotFoundError):
            bundle.pack(self.files, self.pins, self.out)
        self.assertFalse(self.out.exists())

    def test_altered_notice(self):
        self.notice.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            bundle.pack(self.files, self.pins, self.out)
        self.assertFalse(self.out.exists())

    def test_unreviewed_extra(self):
        self.files["extra"] = self.payload
        with self.assertRaises(ValueError):
            bundle.pack(self.files, self.pins, self.out)

    def test_symlink(self):
        self.notice.unlink()
        self.notice.symlink_to(self.payload)
        with self.assertRaises(ValueError):
            bundle.pack(self.files, self.pins, self.out)

    def test_reproducible_and_tamper_evident(self):
        other = self.root / "other.tar"
        bundle.pack(self.files, self.pins, self.out)
        bundle.pack(dict(reversed(list(self.files.items()))), self.pins, other)
        self.assertEqual(other.read_bytes(), self.out.read_bytes())
        with self.assertRaises(FileExistsError):
            bundle.pack(self.files, self.pins, self.out)
        other.write_bytes(other.read_bytes().replace(b"example notice", b"changed notice"))
        with self.assertRaises(ValueError):
            bundle.verify(other, self.pins)


class TestReviewInventory(unittest.TestCase):
    def test_licences_and_sources(self):
        inventory = bundle.pins()
        for prefix, count in [("licences/notices/", 121), ("licences/sources/", 275),
                              ("runtime/v64/", 7), ("runtime/guest/", 6),
                              ("build/platform/machine/v64/patches/", 6)]:
            self.assertEqual(sum(k.startswith(prefix) for k in inventory), count)
        for name in ["LICENSE", "LICENSE.MIT", "SoftFloat-NOTICES.txt",
                     "Zstandard-LICENSE", "Zstandard-NOTICES.txt", "rust/LICENSE-MIT",
                     "rust/COPYRIGHT-library.html", "seabios/COPYING", "seabios/COPYING.LESSER",
                     "seabios/seabios-rel-1.16.2.tar.gz", "seabios/seabios.config"]:
            self.assertIn("licences/emulator/" + name, inventory)
        self.assertEqual(inventory["build/LICENSE"],
                         hashlib.sha256((bundle.REPO / "LICENSE").read_bytes()).hexdigest())
        self.assertEqual(inventory["NOTICE.md"],
                         hashlib.sha256((bundle.HERE / "NOTICE.md").read_bytes()).hexdigest())
        self.assertEqual(inventory["licences/reviewed-lock.json"],
                         inventory["build/platform/guest/packages.amd64.lock.json"])

class TestReleaseChecks(unittest.TestCase):
    def test_rebuild_firmware_and_supply_slurm_terms(self):
        inventory = bundle.pins()
        for name in ["build/firmware.py", "index.html", "licences/slurm/COPYING",
                     "licences/slurm/DISCLAIMER", "licences/slurm/LICENSE.OpenSSL",
                     "licences/slurm/review.md"]:
            self.assertIn(name, inventory.keys(), name)
        for name, old in [("seabios.bin", "73e3f359"), ("vgabios.bin", "a4bc0d80")]:
            self.assertFalse(inventory["runtime/v64/" + name].startswith(old))

    def test_reject_unreviewed_source_before_build(self):
        import firmware
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / firmware.ARCHIVE).write_bytes(b"unknown")
            with self.assertRaisesRegex(ValueError, "source"):
                firmware.build(folder)

    def test_offline_links(self):
        names = {"licences/notices/libstdc++6", "licences/sources/a.tar.gz", "NOTICE.md"}
        page = bundle.index(names)
        self.assertIn(b"libstdc%2B%2B6", page)
        self.assertEqual(bundle.links(page), names)
        for href in ["https://example.org", "../secrets", "/absolute", "file:///etc/passwd"]:
            with self.assertRaises(ValueError):
                bundle.links(f'<a href="{href}">bad</a>'.encode())
