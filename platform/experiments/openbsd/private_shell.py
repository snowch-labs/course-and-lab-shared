"""Stage a loopback-only test fixture in a new private scratch directory."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import build
from verify_trials import site_check


def stage(inputs, kit, site, scratch):
    root = build.HERE.parents[2]
    if scratch == root or root in scratch.parents:
        raise ValueError("Use private scratch outside Git")
    build.verify(inputs, direct=True)
    build.check(kit, build.OFFLINE)
    kernel = (inputs / "bsd").read_bytes()
    site_check("direct", site, kernel)
    out = Path(tempfile.mkdtemp(dir=scratch, prefix="local-only-"))
    web = out / "openbsd"
    web.mkdir()
    for name in ("profiles.mjs", "c-dev.json", "libv86.mjs", "v86.wasm", "seabios.bin",
                 "vgabios.bin", "kernel.bin", "iso.json"):
        shutil.copyfile(site / name, web / name)
    shutil.copytree(site / "cd", web / "cd")
    for name in ("index.html", "console.mjs"):
        shutil.copyfile(build.HERE / "shell" / name, web / name)
    source = subprocess.check_output(
        ["node", "-e", "process.stdout.write(require('./boot.cjs').measure.toString())"],
        cwd=build.HERE, text=True)
    options = dict(diskPin=build.IMAGES["direct"][1], chunk=build.DIRECT["direct"],
                   bridge=(build.HERE / "multiboot.mjs").read_text(),
                   sectors=(build.HERE / "sector-cache.mjs").read_text())
    (web / "machine.mjs").write_text(source + "\nconst options = " + json.dumps(options) +
        ";\nexport const boot = interactive => measure({...options, prompt: /^# /m, interactive});\n")
    inventory = "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(web)}\n"
                        for path in sorted(web.rglob("*")) if path.is_file())
    (out / "SHA256SUMS").write_text(inventory)
    print("HOLD. Private shell inventory", hashlib.sha256(inventory.encode()).hexdigest())
    print(out)


if __name__ == "__main__":
    os.umask(0o077)
    stage(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
