"""Tests of check.py that need no build and no network."""
from pathlib import Path
import tempfile
import unittest

import check


class DemoFiles(unittest.TestCase):
    FILES = {
        "index.html": '<link rel="stylesheet" href="./abc/linux.css"><script type="module" src="./abc/linux.mjs"></script>',
        "gpu-check.html": '<link rel="stylesheet" href="./abc/linux.css"><script type="module" src="./abc/gpu-check.mjs"></script>',
        "abc/gpu-check.mjs": "import './shell/b.mjs';",
        "abc/linux.css": "body { color: red }",
        "abc/linux.mjs": "import { a } from './shell/a.mjs';\nconst later = () => import('./shell/c.mjs');",
        "abc/shell/a.mjs": 'import {\n  b,\n} from "./b.mjs";\nexport const a = b;',
        "abc/shell/b.mjs": "export const b = 1;",
        "abc/shell/c.mjs": "export * from './b.mjs';",
    }

    def check(self, leave_out=None, **more):
        with tempfile.TemporaryDirectory() as temp:
            site = Path(temp).resolve()
            for name, text in {**self.FILES, **more}.items():
                if name != leave_out:
                    path = site / "linux" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
            check.check_demo_files(site, "linux/abc/")

    def test_every_named_file_is_there(self):
        self.check()
        for name in self.FILES:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "not in the site: linux/" + name):
                self.check(leave_out=name)

    def test_a_file_nothing_loads_is_refused(self):
        with self.assertRaisesRegex(ValueError, "does not load old.mjs"):
            self.check(**{"abc/shell/old.mjs": ""})


if __name__ == "__main__":
    unittest.main()
