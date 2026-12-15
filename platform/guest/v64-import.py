#!/usr/bin/env python3
"""Take a private, checksummed copy of a built v64 emulator for the amd64 guest.

Usage: python3 v64-import.py [--from SRC] [--to DIR]

SRC is a built v64 tree (default /home/user/platform-build/v64/patched: the
spike's patched checkout). DIR defaults to $PLATFORM_GUEST_BUILD/v64. The copy
holds what the Node harness loads: build/libv86.mjs, the wasm modules, the
vCPU workers, the device plug-ins that libv86.mjs loads from beside itself,
and bios/seabios.bin + bios/vgabios.bin. DIR/v64.json records the source
tree's git commit, whether its working tree was clean, and every file's
SHA-256, so a test result can name the exact emulator it ran on.

The harness takes the emulator directory from $PLATFORM_V64_DIR (default
DIR). When platform/machine/v64 produces its own build, point
PLATFORM_V64_DIR at that output (same layout) instead of re-importing.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

FILES = [
    "build/libv86.mjs",
    "build/v86.wasm",
    "build/v86-fallback.wasm",
    "build/v86-parallel.wasm",
    "build/vcpu-worker.js",
    "build/cpu-worker.js",
    "bios/seabios.bin",
    "bios/vgabios.bin",
]
PLUGIN_GLOB = "build/v86-*.js"     # device plug-ins (bochs-vga, ne2k, ...), loaded from beside libv86.mjs


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git(src, *args):
    return subprocess.run(["git", "-C", str(src), *args], capture_output=True, text=True, check=True).stdout.strip()


def main():
    build = Path(os.environ.get("PLATFORM_GUEST_BUILD", REPO.parent / "platform-build" / "guest"))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="src", default="/home/user/platform-build/v64/patched")
    parser.add_argument("--to", default=str(build / "v64"))
    args = parser.parse_args()
    src, dst = Path(args.src).resolve(), Path(args.to).resolve()

    names = FILES + sorted(p.relative_to(src).as_posix() for p in src.glob(PLUGIN_GLOB))
    missing = [n for n in names if not (src / n).is_file()]
    if missing:
        raise SystemExit(f"{src}: not a built v64 tree, missing {', '.join(missing)}")
    record = {
        "source": str(src),
        "commit": git(src, "rev-parse", "HEAD"),
        "log": git(src, "log", "--format=%h %ci %s", "-8").splitlines(),
        "working_tree_clean": git(src, "status", "--porcelain", "--untracked-files=no") == "",
        "files": {},
    }
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    for name in names:
        (tmp / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / name, tmp / name)
        record["files"][name] = {"bytes": (tmp / name).stat().st_size, "sha256": sha256(tmp / name)}
    (tmp / "v64.json").write_text(json.dumps(record, indent=1) + "\n")
    shutil.rmtree(dst, ignore_errors=True)
    tmp.rename(dst)
    print(f"v64 {record['commit'][:12]} (clean: {record['working_tree_clean']}) -> {dst}, {len(names)} files")


if __name__ == "__main__":
    main()
