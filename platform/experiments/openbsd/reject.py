"""Negative tests for the private experiment. Never modify the prepared inputs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import build


def reject(inputs, site, mode="raw"):
    extra = ("kernel.bin",) if mode in build.DIRECT else ()
    with tempfile.TemporaryDirectory(dir=site.parent) as temp:
        scratch = Path(temp)
        from cryptography.exceptions import InvalidSignature
        for name, source in [("x.sig", "src.tar.gz"), ("amd64.sig", "bsd")]:
            signed = (inputs / name).read_bytes()
            pins = build.signed_hashes(signed)
            try:
                build.signed_hashes(signed[:-1] + b"x")
            except InvalidSignature:
                pass
            else:
                raise RuntimeError("Accepted modified signed data")
            bad = scratch / source
            for present in (False, True):
                if present:
                    bad.write_bytes(b"wrong revision")
                try:
                    build.check(bad, pins[source])
                except (FileNotFoundError, ValueError):
                    continue
                raise RuntimeError(f"Accepted {bad.name}")
            print("Rejected tampering and missing or replaced", source)

        # Only serve the tiny subset needed to reach each deliberate failure.
        for name in ("profiles.mjs", "c-dev.json", "iso.json", "v86.wasm", "libv86.mjs",
                     "seabios.bin", "vgabios.bin", "cd/0.bin", *extra):
            dest = scratch / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(site / name, dest)
        if extra:
            trace = scratch / "wrong.json"
            pin = build.IMAGES[mode][1]
            for digest, order in [("0" * 64, [0]), (pin, [0, 0]), (pin, [-1]), (pin, [99999])]:
                trace.write_text(json.dumps(dict(pin=digest, order=order)))
                result = subprocess.run(["node", build.HERE / "boot.cjs", scratch, mode],
                                        env=dict(os.environ, PREFETCH=str(trace)),
                                        capture_output=True, text=True, timeout=45)
                if result.returncode != 1 or "Invalid disk trace" not in result.stdout:
                    raise RuntimeError(result.stdout + result.stderr)
            print("Rejected wrong disk, duplicate and out-of-range trace entries")
        for name in ("profiles.mjs", "iso.json", *extra, "cd/0.bin"):
            path = scratch / name
            data = path.read_bytes()
            path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
            result = subprocess.run(["node", build.HERE / "boot.cjs", scratch, mode],
                                    capture_output=True, text=True, timeout=45)
            if (result.returncode != 1 or "mismatch for" not in result.stdout
                    or name not in result.stdout):
                raise RuntimeError(result.stdout + result.stderr)
            path.write_bytes(data)
            print("Rejected altered", name)


if __name__ == "__main__":
    reject(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), *sys.argv[3:])
