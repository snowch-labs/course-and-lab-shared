"""Run from the lab root after staging changes."""
import hashlib
import http.server
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest

from tools.checks.source_check import screen

MIT = "89b9a52a43577e6aa215eeea3abf69008130d744bee3040ef6bf7e401072969b"


def verify(root):
    site = root / "site"
    if site.is_symlink() or not site.is_dir():
        raise ValueError("Expected site directory")
    names = sorted(str(p.relative_to(root)) for p in site.rglob("*")
                   if p.is_symlink() or not p.is_dir())
    screen(root, names)
    if "site/LICENSE" not in names or hashlib.sha256((site / "LICENSE").read_bytes()).hexdigest() != MIT:
        raise ValueError("Missing or changed MIT notice")
    inventory = ""
    for name in names:
        data = (root / name).read_bytes()
        data.decode("utf-8")
        inventory += f"{hashlib.sha256(data).hexdigest()}  {name}\n"
    if inventory != Path("SITE.sha256").read_text():
        raise ValueError("Site inventory changed. Review rights and hashes before updating SITE.sha256")


class InventoryTests(unittest.TestCase):
    def test_reject(self):
        for case in ("missing", "modified", "extra", "symlink"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                site = shutil.copytree("site", root / "site")
                if case == "missing":
                    (site / "LICENSE").unlink()
                elif case == "modified":
                    (site / "index.html").write_text("changed")
                elif case == "extra":
                    (site / "unknown").touch()
                else:
                    (site / "link").symlink_to("LICENSE")
                with self.assertRaises(ValueError):
                    verify(root)


if __name__ == "__main__":
    subprocess.run(["python3", "tools/checks/source_check.py"], check=True)
    verify(Path("."))
    if not unittest.main(exit=False).result.wasSuccessful():
        raise SystemExit(1)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run(["node", "tests/browser.cjs", f"http://127.0.0.1:{server.server_port}/site/"],
                           check=True, timeout=60)
        finally:
            server.shutdown()
