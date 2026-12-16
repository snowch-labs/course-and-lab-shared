"""Negative tests for the private experiment. Never modify the prepared inputs."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import build


def reject(site):
    with tempfile.TemporaryDirectory(dir=site.parent) as temp:
        scratch = Path(temp)
        # Check omissions and substitutions in the source gate without copying a set.
        for name in ("src.txz", "base.txz", "kernel.txz"):
            bad = scratch / name
            for present in (False, True):
                if present:
                    bad.write_bytes(b"wrong revision")
                try:
                    build.check(bad, build.SETS[name])
                except (FileNotFoundError, ValueError):
                    continue
                raise RuntimeError(f"Accepted {bad.name}")

        # Only serve the tiny subset needed to reach each deliberate failure.
        for name in ("profiles.mjs", "c-dev.json", "iso.json", "v86.wasm", "libv86.mjs",
                     "seabios.bin", "vgabios.bin", "cd/0.bin"):
            dest = scratch / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(site / name, dest)
        for name in ("profiles.mjs", "iso.json", "cd/0.bin"):
            path = scratch / name
            data = path.read_bytes()
            path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
            result = subprocess.run(["node", build.HERE / "compare.cjs", scratch, "freebsd"],
                                    capture_output=True, text=True, timeout=45)
            if (result.returncode != 1 or "mismatch for" not in result.stdout
                    or name not in result.stdout):
                raise RuntimeError(result.stdout + result.stderr)
            path.write_bytes(data)
            print("Rejected altered", name)


if __name__ == "__main__":
    reject(Path(sys.argv[1]).resolve())
