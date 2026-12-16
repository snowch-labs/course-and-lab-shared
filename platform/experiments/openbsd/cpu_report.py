"""Read diagnostic samples for this exact direct image. No guest execution."""
from bisect import bisect_right
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

import build
from startup_io import init_pages, ELF


def elf_counts(site):
    # Inspect the signed executable, shared object and interpreter extents.
    names = ("usr/bin/cc", "usr/bin/ld", "usr/libexec/ld.so")
    pins = {row[0]: row[1] for row in
            map(str.split, (build.HERE / "userland/inventory.txt").read_text().splitlines())}
    chunk = build.DIRECT["direct"]
    for row in (build.HERE / "userland/sectors.txt").read_text().splitlines():
        name, sector, length = row.split()
        if name not in names and ".so." not in name:
            continue
        start, size = int(sector) * 2048, int(length)
        first, shift = divmod(start, chunk)
        last = (start + size - 1) // chunk
        data = b"".join((site / "cd" / f"{i}.bin").read_bytes()
                        for i in range(first, last + 1))[shift:shift + size]
        if hashlib.sha256(data).hexdigest() != pins[name]:
            raise ValueError("Wrong ELF input")
        off = struct.unpack_from("<Q", data, 40)[0]
        stride, n = struct.unpack_from("<HH", data, 58)
        counts = Counter()
        for i in range(n):
            _, kind, flags, _, _, length, _, _, _, width = struct.unpack_from(
                "<IIQQQQIIQQ", data, off + i * stride)
            if flags & 2 and kind in (4, 19, 14):
                expected = 24 if kind == 4 else 8
                if width not in (expected, 0) or length % expected:
                    raise ValueError("Unexpected ELF section layout")
                width = expected
                counts[{4: "rela", 19: "relrWords", 14: "initArray"}[kind]] += length // width
        print(name, dict(counts))


def load(record, raw):
    if (record.get("error") or record["output"] != "Hello, C!" or
            record["cpuHash"] != hashlib.sha256(raw).hexdigest() or
            record["diskPin"] != build.IMAGES["direct"][1]):
        raise ValueError("Unmatched guest profile")
    for step, sample in zip(record["steps"], json.loads(raw), strict=True):
        if (step["label"] != sample["label"] or sample["period"] != 997 or
                sample["samples"] != sum(sample["pcs"].values()) or
                sample["samples"] >= 2**20):
            raise ValueError("Unmatched or incomplete step")
        yield step, sample


def loader_window(events):
    # The final initarray is for the executable. Require unambiguous markers.
    start, *rest = events
    done, = (e for e in rest if e[0] == "dynamic loading done")
    last = [e for e in rest if e[0] == "doing initarray"][-1]
    end, = (e for e in rest if e[0] == "entry point:")
    if start[0] != "start" or not start[1] <= done[1] <= last[1] <= end[1] or last[3] > end[3]:
        raise ValueError("Invalid loader marker order")
    return dict(loadedMs=done[1], loadInstructions=(done[2] - start[2]) % 2**32,
                initStartMs=last[1], entryMs=end[1], windowMs=end[1] - last[1],
                windowInstructions=(end[2] - last[2]) % 2**32, cdReads=end[3] - last[3])


def report(site, kernel, paths):
    build.check(site / "kernel.bin", build.KERNEL_GZIP)
    if kernel.read_bytes() != gzip.decompress((site / "kernel.bin").read_bytes()):
        raise ValueError("Unexpected kernel")
    symbols = {}
    for line in subprocess.check_output(["nm", "-n", kernel], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0].startswith("ffffffff") and parts[1] in ("t", "T"):
            symbols[int(parts[0], 16)] = parts[2]
    addresses = sorted(symbols)
    pages = {tool: init_pages(site, tool) for tool in ELF}
    elf_counts(site)
    for path in paths:
        record = json.loads(path.read_bytes())
        print(path.stem, record["browser"], record["prefetchHash"])
        for step, sample in load(record, path.with_suffix(".cpu").read_bytes()):
            kernel_hits = Counter()
            near = hits = 0
            tool = step["label"].split("-")[0]
            for pc, count in sample["pcs"].items():
                addr = int(pc, 16)
                if addresses[0] <= addr <= addresses[-1]:
                    kernel_hits[symbols[addresses[bisect_right(addresses, addr) - 1]]] += count
                if tool in pages and (addr - ELF[tool][2]) // 4096 in pages[tool]:
                    near += count
                hits += count
            print(step["label"], step["ms"], step["instructions"], sample["jit"],
                  sample["faults"], hits, kernel_hits.total(), kernel_hits.most_common(4),
                  "init pages", near if tool in pages else None)
            if record["trial"] == "loader" and tool in pages:
                print(loader_window(step["milestones"]))


if __name__ == "__main__":
    report(Path(sys.argv[1]), Path(sys.argv[2]), map(Path, sys.argv[3:]))
