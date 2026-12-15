import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pins = {}
        self.package = dict(name="kernel", version="1", sha256="binary",
                            source="kernel", source_version="1")
        self.lock = {"kernel": self.package, "layers": []}
        self.put("notices/kernel", "terms")
        self.put("sources/kernel.dsc", "source")
        self.put("sources.json", json.dumps({"kernel 1": [
            dict(path="pool/kernel.dsc", size=6, sha256=self.pins["licences/sources/kernel.dsc"])]}))
        self.put("package-inventory.csv",
                 "Disk,Package,Version,Package SHA256,Debian source,Source descriptor,Notice,Notice SHA256\n"
                 "kernel,kernel,1,binary,kernel 1,https://example.org/pool/kernel.dsc,notices/kernel,"
                 + self.pins["licences/notices/kernel"])

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
        self.pins["licences/" + name] = release.digest(path)

    def audit(self):
        release.audit(self.root, self.lock, self.pins)

    def test_notice_tampering(self):
        self.audit()
        (self.root / "notices/kernel").write_text("changed")
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            self.audit()

    def test_unmapped_disk(self):
        self.lock["layers"].append(dict(name="extra", packages=[self.package]))
        with self.assertRaisesRegex(ValueError, "Missing notices"):
            self.audit()

    def test_unmapped_source(self):
        self.put("sources.json", "{}")
        with self.assertRaisesRegex(ValueError, "source coverage"):
            self.audit()

    def test_package_drift(self):
        self.package["version"] = "2"
        with self.assertRaisesRegex(ValueError, "Incomplete coverage"):
            self.audit()

    def test_inventory_change(self):
        with patch.object(release, "INVENTORY", "0" * 64):
            with self.assertRaisesRegex(ValueError, "Inventory needs review"):
                release.preflight(self.root)

    def test_reproduction_requires_two_reviewed_results(self):
        for results, reason in [([release.ARCHIVE, "other"], "Builds differ"),
                                (["other", "other"], "reviewed candidate")]:
            with patch.object(release, "build", side_effect=results) as build:
                with self.assertRaisesRegex(ValueError, reason):
                    release.reproduce(self.root, None)
                first, second = [call.args[0] for call in build.call_args_list]
                self.assertNotEqual(first, second)
                self.assertFalse(first.exists() or second.exists())
