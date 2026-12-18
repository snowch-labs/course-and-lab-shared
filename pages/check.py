"""Build and exercise the exact public artifact under the Pages project path."""
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

import rc4

sys.path.insert(0, str(Path("platform/distribution").resolve()))
from source_check import screen


def verify(site, installed=False):
    files = sorted(str(p.relative_to(site)) for p in site.rglob("*")
                   if p.is_symlink() or not p.is_dir())
    if installed:
        files = [name for name in files if not name.startswith("linux/site/")
                 and name != "linux/"+rc4.SOURCE+".gz"]
    allowed = {"linux/index.html", "linux/linux.css", "linux/guest.mjs",
               "linux/editor.mjs", "linux/editor.css",
               "linux/terminal.mjs", "linux/terminal.css", "linux/bash.mjs", "linux/linux.mjs",
               "style.css", "licence.txt", "lab/LICENSE", "lab/app.mjs",
               "lab/index.html", "lab/style.css"}
    for name in files:
        if name not in allowed and not ("/" not in name and name.endswith(".html")):
            raise ValueError("Unexpected Pages asset " + name)
    screen(site, files)
    inventory = ""
    for name in files:
        data = (site / name).read_bytes()
        data.decode("utf-8")
        inventory += f"{sha256(data).hexdigest()}  ./{name}\n"
    if inventory != Path("pages/SITE.sha256").read_text():
        raise ValueError("Review Pages output, provenance and SITE.sha256")
    for name in ("licence.txt", "lab/LICENSE"):
        if (site / name).read_bytes() != Path("LICENSE").read_bytes():
            raise ValueError("Incorrect MIT notice")
    for line in Path("templates/minimal-lab/SITE.sha256").read_text().splitlines():
        digest, name = line.split("  site/")
        if sha256((site / "lab" / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Template mismatch " + name)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir()
    site = root / "course-and-lab-shared"
    subprocess.run(["node", "pages/build.mjs", site], check=True)
    verify(site)
    with tempfile.TemporaryDirectory() as tmp:
        rc4.install(site, Path(sys.argv[2] if len(sys.argv) > 2 else tmp))
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/{site.name}/"
        try:
            subprocess.run(["node", "pages/linux-test.cjs", url], check=True, timeout=360)
            subprocess.run(["node", "pages/test.cjs", url], check=True, timeout=90)
            subprocess.run(["node", "templates/minimal-lab/tests/browser.cjs", url + "lab/"],
                           check=True, timeout=60)
        finally:
            server.shutdown()
    subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=site/"linux/site", check=True)
    verify(site, installed=True)
