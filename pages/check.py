"""Build and exercise the exact public artifact under the Pages project path."""
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading

import rc4
import runtime_pin

sys.path.insert(0, str(Path("platform/distribution").resolve()))
from source_check import screen


# The shared shell files the demo loads, copied unchanged from platform/shell/src.
SHELL = ("app-status.css", "backends.mjs", "code-runner-host.mjs", "code-runner-settings.mjs",
         "code-runner.css", "code-runner.mjs", "editor.css", "editor.mjs", "header-controls.LICENSE.txt",
         "header-controls.mjs", "runtime-frame.mjs", "runtime-offline.mjs", "runtime-recovery.css",
         "runtime-recovery.mjs", "settings-choice.mjs", "terminal.css", "terminal.mjs")
# Every way a file of the demo names another: import and export from, import(),
# new URL(..., import.meta.url), url() in a style, and src or href in the page.
NAMES = (r"""(?:\bfrom|\bimport)\s*\(?\s*["'](\.[^"']+)["']""", r"""new URL\(\s*["'](\.[^"']+)["']\s*,\s*import\.meta\.url""")
STYLE_NAMES = (r"""url\(\s*["']?(\.[^"')]+)""", r"""@import\s+["'](\.[^"']+)["']""")
PAGE_NAMES = (r"""(?:src|href)="(\./[^"#?]+\.(?:m?js|css))""",)


def check_demo_files(site, folder):
    """Each built page finds every script and style it names, and what those name
    in turn. A file that is copied but never named is refused as well."""
    found, waiting = set(), [site / "linux/index.html", site / "linux/gpu-check.html"]
    while waiting:
        file = waiting.pop()
        if file in found:
            continue
        if not file.is_file():
            raise ValueError("The demo names a file that is not in the site: " + str(file.relative_to(site)))
        found.add(file)
        if file.suffix not in (".html", ".js", ".mjs", ".css"):
            continue
        patterns = {".html": PAGE_NAMES, ".css": STYLE_NAMES}.get(file.suffix, NAMES)
        for pattern in patterns:
            waiting += [(file.parent / name).resolve() for name in re.findall(pattern, file.read_text())]
    unused = [p.name for p in sorted((site / folder).rglob("*.*js")) + sorted((site / folder).rglob("*.css")) if p.resolve() not in found]
    if unused:
        raise ValueError("The demo does not load " + ", ".join(unused))


def verify(site, installed=False):
    site = Path(site).resolve()
    files = sorted(str(p.relative_to(site)) for p in site.rglob("*")
                   if p.is_symlink() or not p.is_dir())
    if installed:
        files = [name for name in files if not name.startswith("linux/site/")
                 and name != "linux/"+rc4.SOURCE+".gz"]
    # The demo's own and shell files sit in one folder named after their content.
    demo = sorted(p for p in (site / "linux").iterdir() if re.fullmatch("[0-9a-f]{12}", p.name))
    if len(demo) != 1:
        raise ValueError("Expected one folder of demo files")
    demo = f"linux/{demo[0].name}/"
    allowed = {"linux/index.html", "linux/gpu-check.html", demo + "gpu-check.css", demo + "gpu-check.mjs", demo + "linux.css", demo + "linux.mjs", demo + "status.mjs",
               demo + "theme.js", "runtime.json", "style.css", "licence.txt", "lab/LICENSE", "lab/app.mjs",
               "lab/index.html", "lab/style.css"} | {demo + "shell/" + name for name in SHELL}
    for name in files:
        if name not in allowed and not ("/" not in name and name.endswith(".html")):
            raise ValueError("Unexpected Pages asset " + name)
    screen(site, files)
    check_demo_files(site, demo)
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
    for name in SHELL:
        if (site / demo / "shell" / name).read_bytes() != (Path("platform/shell/src") / name).read_bytes():
            raise ValueError("Shell file changed " + name)
    if (site / "runtime.json").read_bytes() != Path("runtime.json").read_bytes():
        raise ValueError("The served pin is not runtime.json")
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
    # The demo's runtime comes from its published release, for the browser test
    # only. It goes beside the site folder, never into it.
    runtime = root / "runtime"
    pin = runtime_pin.load_pin()
    if len(sys.argv) > 3:
        runtime.symlink_to(Path(sys.argv[3]).resolve())
    rows = runtime_pin.fetch_runtime(pin, runtime)
    runtime_pin.check_html(pin, rows, [site / "linux/index.html", site / "linux/gpu-check.html"])
    runtime_pin.check_site(rows, site)
    with tempfile.TemporaryDirectory() as tmp:
        rc4.install(site, Path(sys.argv[2] if len(sys.argv) > 2 else tmp))
    subprocess.run(["node", "pages/linux-test.cjs", site, runtime], check=True, timeout=720)
    subprocess.run(["node", "pages/gpu-check-test.cjs", site, runtime], check=True, timeout=720)
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/{site.name}/"
        try:
            subprocess.run(["node", "pages/test.cjs", url], check=True, timeout=90)
            subprocess.run(["node", "templates/minimal-lab/tests/browser.cjs", url + "lab/"],
                           check=True, timeout=60)
        finally:
            server.shutdown()
    subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=site/"linux/site", check=True)
    verify(site, installed=True)
