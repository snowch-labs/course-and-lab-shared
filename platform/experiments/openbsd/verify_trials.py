"""Read back private inputs and entire CDs, including parts a trial never touches."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

import build


def site_check(mode, site, kernel):
    for entry in (build.HERE / "evidence.sha256").read_text().splitlines():
        digest, name = entry.split()
        build.check(site.parent / "evidence" / name, digest)
    build.check(site / "kernel.bin", build.KERNEL_GZIP)
    if gzip.decompress((site / "kernel.bin").read_bytes()) != kernel:
        raise ValueError("Kernel differs from verified release input")
    build.check(site / "profiles.mjs", "4942982624ae2c9ef5e9d5546314b2cbf325706e80d359da7595b1ba20912f57")
    build.check(site / "c-dev.json", "90554de165301ea5e4105935060c0e01f8dc8da981ed52808a87db4ab3128b87")
    files = json.loads((site / "c-dev.json").read_text())["files"]
    for name in ("libv86.mjs", "v86.wasm", "seabios.bin", "vgabios.bin"):
        build.check(site / name, files[name])
    build.check(site / "iso.json", build.IMAGES[mode][1])
    manifest = json.loads((site / "iso.json").read_text())
    parts = manifest["parts"]
    expected = {f"{i}.bin" for i in range(len(parts))}
    if {p.name for p in (site / "cd").iterdir()} != expected:
        raise ValueError("Wrong part inventory")
    disk = hashlib.sha256()
    remaining = manifest["size"]
    for i, digest in enumerate(parts):
        data = (site / "cd" / f"{i}.bin").read_bytes()
        if len(data) != min(remaining, build.DIRECT[mode]) or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Wrong bytes for part {i}")
        remaining -= len(data)
        disk.update(data)
    if remaining or disk.hexdigest() != build.DATA_CD:
        raise ValueError("Incorrect CD image")
    print(mode, len(parts), "parts passed", disk.hexdigest())


if __name__ == "__main__":
    inputs, kit, direct, small = map(Path, sys.argv[1:])
    build.verify(inputs, direct=True)
    build.check(kit, build.OFFLINE)
    for mode, site in (("direct", direct), ("small", small)):
        site_check(mode, site, (inputs / "bsd").read_bytes())
