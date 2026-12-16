"""Reproduce pinned private diagnostic kernels. Never stage as a distribution."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build

PINS = json.loads((HERE / "pins.json").read_bytes())
REVIEW = "747c2a60a56e3e010d5d006418a321a7e3089b81077db8d5bb55fde96f829762"
MAKEFILE = "ca14c6d7f58977a10526061eeae5b2136fadb0605efd0a8266fa956c26adf5ee"


def objects(inputs, work):
    # Stream the nested archive. No extraction of MP objects or execution
    # of the relink set's Makefile or scripts.
    obj = work / "obj"
    obj.mkdir()
    with tarfile.open(inputs / "base80.tgz", "r|gz") as pkg:
        for item in pkg:
            if item.name.removeprefix("./") != "usr/share/relink/kernel.tgz":
                continue
            with tarfile.open(fileobj=pkg.extractfile(item), mode="r|gz") as archive:
                for part in archive:
                    if not part.name.startswith("GENERIC/") or not part.isfile():
                        continue
                    name = Path(part.name).name
                    if not name.endswith(".o") and name not in ("Makefile", "ld.script"):
                        continue
                    dest = obj / name
                    with dest.open("xb") as f:
                        f.write(archive.extractfile(part).read())
                    if name.endswith(".o"):
                        subprocess.run(["objcopy", "--strip-debug", dest], check=True)
            break
    build.check(obj / "Makefile", MAKEFILE)
    build.check(obj / "ld.script", "930f9806dd309194e854826af71dcac4ba7e80078fce29af00201bdd4481cff7")
    build.unpack(inputs / "sys.tar.gz", work, [
        "sys/sys", "sys/arch/amd64/include", "sys/uvm", "sys/lib/libkern",
        "sys/crypto", "sys/miscfs"])
    for name in ("machine", "amd64"):
        (work / "sys" / name).symlink_to("arch/amd64/include")
    return obj


def check_arrays(data, records, original, full):
    if len(records) != 24:
        raise ValueError("Incomplete baseline")
    matched = []
    for row in records:
        offset = row["offset"]
        block = original[offset:offset + row["size"]]
        if hashlib.sha256(block).hexdigest() != row["sha256"]:
            raise ValueError("Wrong signed array")
        hit = block in data
        if hit != (full or row["symbol"].startswith("spleen")):
            raise ValueError("Unexpected embedded data for " + row["symbol"])
        if hit:
            matched.append(row["symbol"])
    return matched


def check_layout(data, pin):
    # Decode the exact ELF layout required by the private flat-image bridge.
    # Run after digest verification. Never accept guest-provided addresses.
    if (data[:6] != b"\x7fELF\x02\x01" or
            struct.unpack_from("<HHHHH", data, 52) != (64, 56, 5, 64, 15)):
        raise ValueError("Unexpected ELF header")
    entry, ph, sh = struct.unpack_from("<QQQ", data, 24)
    segments = [struct.unpack_from("<IIQQQQQQ", data, ph + i * 56) for i in range(5)]
    bss, entropy = segments[3:]
    size = 16 * 64
    for i in range(12, 15):
        size += (struct.unpack_from("<Q", data, sh + i * 64 + 32)[0] + 7) & ~7
    if (entry != 0xffffffff81001000 or bss[5] or bss[4] + bss[6] != pin["symbols"]
            or any(p[0] != 1 or p[4] != 0x1000000 + p[2] for p in segments[:4])
            or [[p[2], p[5]] for p in segments[:3]] != pin["loads"]
            or [entropy[2], entropy[5]] != pin["entropy"] or size != pin["size"]):
        raise ValueError("Unexpected ELF layout")


def check_table(data):
    if data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<HH", data, 16) != (1, 62):
        raise ValueError("Expected amd64 relocatable table")
    offset, = struct.unpack_from("<Q", data, 40)
    stride, count = struct.unpack_from("<HH", data, 58)
    if stride != 64 or not count or offset + stride * count > len(data):
        raise ValueError("Invalid section table")
    for i in range(count):
        flags, size = struct.unpack_from("<Q16xQ", data, offset + stride * i + 8)
        if flags & 4 and size:
            raise ValueError("Executable code in generated table")


def link(obj, config, name, lld):
    if name not in ("generic", "core", "noamd"):
        raise ValueError("Only reviewed, configuration-compatible profiles")
    cfg = config / name
    pins = (HERE.parent / "lean-kernel/profiles.sha256").read_text().splitlines()
    row, = (r.split() for r in pins if r.startswith(name.upper() + " "))
    build.check(cfg / "ioconf.c", row[2])
    build.check(cfg / "objects.txt", row[3])
    names = (cfg / "objects.txt").read_text().splitlines()
    make = (obj / "Makefile").read_text()
    flags = [flag for line in make.splitlines()[:2]
             for flag in line.split("=", 1)[1].replace('"', '').split()]
    if not all(re.fullmatch(r"-D[A-Z0-9_]+(?:=[0-9]+)?", flag) for flag in flags):
        raise ValueError("Unexpected kernel flags")
    work = obj.parent
    ioconf = work / (name + ".o")
    subprocess.run(["cc", "-c", "-ffreestanding", "-Isys", "-nostdinc", "-D_KERNEL",
                    "-mcmodel=kernel", "-fno-pic", "-mno-red-zone", "-fno-strict-aliasing",
                    "-O2", *flags, cfg / "ioconf.c", "-o", ioconf], cwd=work, check=True)
    check_table(ioconf.read_bytes())
    kernel = work / "trial.bsd"
    subprocess.run([lld, "-flavor", "gnu", "-T", "ld.script", "-X", "--warn-common",
                    "-no-pie", "-S", "-o", kernel, "locore0.o", "gap.o", *names,
                    "param.o", ioconf, "vers.o", "swapgeneric.o"], cwd=obj, check=True)
    build.check(kernel, PINS[name]["raw"])
    return kernel.read_bytes()


def run(inputs, config, review, lld, out):
    if out.is_relative_to(HERE.parents[3]):
        raise ValueError("Keep private builds outside Git")
    build.check(lld, "8e5130a02d8f3473ed4c4b971d43c301205c89854bb467257e64eafe4bf21ca8")
    build.verify(inputs, direct=True)
    original = (inputs / "bsd").read_bytes()
    build.check(review, REVIEW)
    records = json.loads(review.read_bytes())["arrays"]
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        obj = objects(inputs, Path(scratch))
        for name in ("generic", "noamd", "core"):
            data = link(obj, config, name, lld)
            check_layout(data, PINS[name])
            matched = check_arrays(data, records, original, name == "generic")
            packed = gzip.compress(data, compresslevel=6, mtime=0)
            if hashlib.sha256(packed).hexdigest() != PINS[name]["gzip"]:
                raise ValueError("Compressed bytes differ")
            (out / (name + ".bin")).write_bytes(packed)
            print("HOLD", name, len(data), len(packed), len(matched), "matched arrays")


if __name__ == "__main__":
    os.umask(0o077)
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
