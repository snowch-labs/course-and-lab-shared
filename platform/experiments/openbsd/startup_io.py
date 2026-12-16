"""Attribute private guest CD reads for the pinned direct ISO. No guest code is loaded."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import struct
import sys

from build import DIRECT, IMAGES, check

# ISO 9660 start sectors and file lengths from isoinfo -R -l.
# Hard links cc/clang and ld/ld.lld each occupy one extent.
SECTOR = 2048
EXTENTS = [
    (1343, 127014176, "cc"),
    (63362, 84085080, "ld"),
    (104985, 4084640, "shared"),
    (106980, 1616512, "shared"),
    (107770, 7401720, "shared"),
    (111385, 600288, "shared"),
    (111679, 129360, "shared"),
    (111745, 347256, "loader"),
]


# ELF64 .init_array file offset, byte count and executable PT_LOAD
# virtual address minus file offset, measured with readelf -SW -lW.
ELF = {
    "cc": (0x7911ef8, 3696, 0x201000, "3d5e0fade0755b752fcd043c8dd348b3201ed33b2b842b8aab01ad9dd544e28a"),
    "ld": (0x50290e8, 3656, 0x201000, "d8c5988ae7fd04bfd475df698fbd2077b016a43216fbec3683e88dce4c49c2a6"),
}


def init_pages(site, name):
    check(site / "iso.json", IMAGES["direct"][1])
    sector, size, _ = next(row for row in EXTENTS if row[2] == name)
    chunk = DIRECT["direct"]
    start = sector * SECTOR
    offset, length, bias, pin = ELF[name]
    digest = hashlib.sha256()
    array = bytearray()
    # Read the two pinned executables from their ISO extents without
    # writing executable files. Retain only the initialization arrays.
    pos = 0
    while pos < size:
        part, index = divmod(start + pos, chunk)
        count = min(size - pos, chunk - index)
        buf = (site / "cd" / f"{part}.bin").read_bytes()[index:index + count]
        digest.update(buf)
        lo, hi = max(pos, offset), min(pos + count, offset + length)
        if lo < hi:
            array.extend(buf[lo - pos:hi - pos])
        pos += count
    if digest.hexdigest() != pin or len(array) != length:
        raise ValueError("Unexpected executable")
    return {(address - bias) // 4096 for address, in struct.iter_unpack("<Q", array)}


def group(offset):
    for start, length, name in EXTENTS:
        if 0 <= offset - start * SECTOR < length:
            return name
    return "other"


def attribute(record, raw):
    if (record["diskPin"] != IMAGES["direct"][1] or record.get("error")
            or record["readsHash"] != hashlib.sha256(raw).hexdigest()):
        raise ValueError("Expected a matching successful direct run and read log")
    rows = []
    for step, trace in zip(record["steps"], json.loads(raw), strict=True):
        counts = Counter()
        disk = trace["disk"]
        if step["label"] != trace["label"] or step["reads"] != len(disk):
            raise ValueError("Read count or stage mismatch")
        for offset, size in disk:
            if (offset < 0 or offset % SECTOR or size <= 0 or size % SECTOR
                    or offset + size > 229509120):
                raise ValueError("Read outside pinned CD or unaligned")
            for pos in range(offset, offset + size, SECTOR):
                counts[group(pos)] += SECTOR
        if sum(counts.values()) != step["readBytes"]:
            raise ValueError("Read size mismatch")
        rows.append(dict(step, sectorsByFile=dict(counts)))
    return rows


def touched(trace, name):
    start, size, _ = next(row for row in EXTENTS if row[2] == name)
    base = start * SECTOR
    return {pos - base for offset, length in trace["disk"]
            for pos in range(offset, offset + length, SECTOR)
            if base <= pos < base + size}


def coverage(sectors, pages):
    seen = {pos // 4096 for pos in sectors}
    return dict(sectors=len(sectors),
                runs=sum(pos - SECTOR not in sectors for pos in sectors),
                initializerPages=len(seen & pages), totalPages=len(pages))


def paired_edits(rows):
    edits = [row for row in rows if row["label"].startswith(("edit-a", "edit-b"))]
    expected = [f"edit-{arm}{i}" for i in range(1, 6)
                for arm in ("ab" if i % 2 else "ba")]
    if [row["label"] for row in edits] != expected:
        raise ValueError("Missing or out-of-order edit pair")
    values = {row["label"]: row["ms"] for row in edits}
    a, b = ([values[f"edit-{arm}{i}"] for i in range(1, 6)] for arm in "ab")
    delta = [left - right for left, right in zip(a, b, strict=True)]
    return {name: (min(data), median(data), max(data))
            for name, data in (("separate", a), ("combined", b), ("saved", delta))}


def report(site, paths):
    pages = {tool: init_pages(site, tool) for tool in ELF}
    reference = {}
    browser = plan = None
    for path in paths:
        record = json.loads(path.read_bytes())
        raw = path.with_suffix(".reads").read_bytes()
        rows = attribute(record, raw)
        if not browser:
            browser, plan = record["browser"], record["prefetchHash"]
        if (record["browser"] != browser or record["prefetchHash"] != plan
                or record["guest"] != "direct" or record["output"] != "Hello, C!"
                or record.get("jit") or record["delay"] != 40 or record["skipFloppy"]
                or not all(record[k] for k in ("sectors", "compress", "readAhead", "onCompile"))):
            raise ValueError("Unexpected measurement conditions")
        print(path.stem, record["trial"], browser, plan)
        if record["trial"] == "validation":
            print("min, median, max ms", paired_edits(rows))
        for row, trace in zip(rows, json.loads(raw), strict=True):
            print(path.stem, row["label"], row["ms"], row["readMs"],
                  row["instructions"], json.dumps(row["sectorsByFile"], sort_keys=True))
            for tool in ELF:
                if row["label"] == tool + "-first":
                    sectors = touched(trace, tool)
                    print(tool, coverage(sectors, pages[tool]))
                    if record["trial"] == "cc-first":
                        reference[tool] = sectors
                    elif record["trial"] == "ld-first" and tool in reference:
                        print(tool, "order symmetric difference", len(reference[tool] ^ sectors))
                if row["label"] == "cold-build" and tool in reference:
                    sectors = touched(trace, tool)
                    print(tool, "common version/build sectors", len(reference[tool] & sectors),
                          "of", len(sectors), "unique executable sectors read by the build")


if __name__ == "__main__":
    report(Path(sys.argv[1]), map(Path, sys.argv[2:]))
