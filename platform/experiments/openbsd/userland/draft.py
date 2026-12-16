"""Recover private notice leads from pinned signed userland sources."""
from pathlib import Path
import re
import sys
import tempfile

from audit import HERE, build, digest


def candidate(name, data):
    if name.endswith(("/LICENSE.TXT", "/LEGAL")):
        return data
    # Retain whole C comments or contiguous line comments including terms.
    blocks = re.findall(rb"/\*.*?\*/|(?:^[ \t]*(?://|\#)[^\n]*(?:\n|$))+", data, re.M | re.S)
    return b"\n".join(b for b in blocks if re.search(
        rb"copyright|permission to use|redistribution|spdx-license|public domain|licen[cs]e",
        b, re.I))


def collect(inputs, dest):
    if dest.resolve().is_relative_to(HERE.parents[3]):
        raise ValueError("Private scratch outside Git required")
    build.verify(inputs, direct=True)
    pins = {}
    for file in ("evidence.sha256", "builtins.sha256"):
        for row in (HERE / file).read_text().splitlines():
            sha, name = row.split()
            if name in pins or Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Unexpected record")
            pins[name] = sha
    result = bytearray(b"HOLD. Private review leads only. No distribution.\n")
    missing = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for tree in ("sys", "src"):
            names = [name for name in pins if name.startswith("sys/") == (tree == "sys")]
            build.unpack(inputs / (tree + ".tar.gz"), root, names)
        for name, sha in sorted(pins.items()):
            data = (root / name).read_bytes()
            if digest(data) != sha:
                raise ValueError("Source changed")
            text = candidate(name, data)
            if not text:
                missing.append(name)
            if name.endswith("/xxhash.cpp") and not all(
                    token in text for token in (b"Yann Collet", b"binary form", b"DISCLAIMED")):
                raise ValueError("Check complete xxHash notice")
            result.extend(f"\n--- {name} {sha}\n".encode())
            result.extend(text or b"[manual review required]")
            result.extend(b"\n")
    dest.mkdir(mode=0o700, exist_ok=False)
    (dest / "candidate-comments.txt").write_bytes(result)
    print("HOLD", digest(result), len(pins), "records,", len(missing), "without hits")


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
