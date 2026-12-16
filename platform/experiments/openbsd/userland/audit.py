"""Inventory the signed userland and pinned direct ISO without running guest code."""
import hashlib
import io
import json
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


def digest(data):
    return hashlib.sha256(data).hexdigest()


def members(stream, names):
    files = {}
    links = {}
    with tarfile.open(fileobj=stream, mode="r|gz") as archive:
        for item in archive:
            name = item.name.removeprefix("./")
            if name not in names:
                continue
            if name in files or name in links:
                raise ValueError("Duplicate set entry " + name)
            if item.islnk():
                links[name] = item.linkname.removeprefix("./")
            elif item.issym() and name == "usr/include/machine" and item.linkname == "amd64":
                files[name] = "link:amd64"
            elif item.isfile():
                with archive.extractfile(item) as f:
                    if name == "var/sysmerge/etc.tgz":
                        files[name] = f.read()
                    else:
                        h = hashlib.sha256()
                        while block := f.read(262144):
                            h.update(block)
                        files[name] = h.hexdigest()
            else:
                raise ValueError(name)
    for name, target in links.items():
        files[name] = files[target]
    if files.keys() != names:
        raise ValueError(names - files.keys())
    return files


def packages(inputs, names):
    etc = {n for n in names if n.startswith("etc/")}
    headers = {n for n in names if n.startswith("usr/include/")}
    nested = "var/sysmerge/etc.tgz"
    with (inputs / "base80.tgz").open("rb") as f:
        files = members(f, names - etc - headers | {nested, "usr/bin/c++"})
    del files["usr/bin/c++"]
    files.update(members(io.BytesIO(files.pop(nested)), etc))
    with (inputs / "comp80.tgz").open("rb") as f:
        files.update(members(f, headers))
    return files


def source_check(inputs, signed):
    records = (HERE / "evidence.sha256").read_text().splitlines()
    records += (HERE / "builtins.sha256").read_text().splitlines()
    pins = {name: pin for pin, name in (line.split() for line in records)}
    if len(pins) != len(records):
        raise ValueError("Duplicate source path")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for tree in ("src", "sys"):
            names = [n for n in pins if n.startswith("sys/") == (tree == "sys")]
            build.unpack(inputs / (tree + ".tar.gz"), root, names)
        for name, pin in pins.items():
            build.check(root / name, pin)
        for path, pin in signed.items():
            if path.startswith("usr/include/") and path != "usr/include/machine":
                name = path.replace("usr/include/amd64/", "sys/arch/amd64/include/")
                name = name.replace("usr/include/sys/", "sys/sys/").replace("usr/include/", "include/")
                if pins[name] != pin:
                    raise ValueError("Installed header differs from source " + name)
        if pins["etc/group"] != signed["etc/group"] or pins["etc/etc.amd64/login.conf"] != signed["etc/login.conf"]:
            raise ValueError("Unexpected configuration revision")
        # Reviewed signed host shell script generates the pseudoterminal lines.
        ptys = subprocess.check_output(["/bin/sh", root / "etc/ttys.pty"], env={"LC_ALL": "C"})
        if digest((root / "etc/etc.amd64/ttys").read_bytes() + ptys) != signed["etc/ttys"]:
            raise ValueError("Wrong generated ttys")
        source = (root / "gnu/llvm/llvm/lib/Support/xxhash.cpp").read_text()
        array = source.split("kSecret[XXH_SECRET_DEFAULT_SIZE] = {", 1)[1].split("}", 1)[0]
        table = bytes(int(x, 16) for x in re.findall(r"0x([a-fA-F0-9]{2})", array))
        if len(table) != 192:
            raise ValueError("Unexpected xxHash table")
        return table


def inspect_elf(read):
    # Only inspect ELF64 little-endian amd64 bytes on the authenticated disk.
    raw = read(0, 64)
    if raw[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", raw, 18)[0] != 62:
        raise ValueError("Expected amd64 ELF")
    kind = struct.unpack_from("<H", raw, 16)[0]
    off = struct.unpack_from("<Q", raw, 40)[0]
    width, count = struct.unpack_from("<HH", raw, 58)
    if width != 64:
        raise ValueError("Bad section size")
    sections = list(struct.iter_unpack("<IIQQQQIIQQ", read(off, count * width)))
    needed = []
    for _, typ, _, _, pos, size, link, *_ in sections:
        if typ == 6:
            table = read(*sections[link][4:6])
            for key, at in struct.iter_unpack("<qQ", read(pos, size)):
                if key == 1:
                    needed.append(table[at:table.index(b"\0", at)].decode("ascii"))
    return {1: "REL", 2: "EXEC", 3: "DYN"}[kind], needed


def audit(inputs, site):
    build.verify(inputs, direct=True)
    build.check(site / "iso.json", build.IMAGES["direct"][1])
    iso = json.loads((site / "iso.json").read_bytes())
    part = build.DIRECT["direct"]
    image = hashlib.sha256()
    for i, pin in enumerate(iso["parts"]):
        data = (site / "cd" / f"{i}.bin").read_bytes()
        if digest(data) != pin or len(data) != min(part, iso["size"] - i * part):
            raise ValueError("Wrong sector data")
        image.update(data)
    if image.hexdigest() != build.DATA_CD:
        raise ValueError("Wrong direct image")
    extents = [line.split() for line in (HERE / "sectors.txt").read_text().splitlines()]
    if [n for n, _, _ in extents] != sorted((build.HERE / "guest.list").read_text().splitlines()):
        raise ValueError("Review guest list changes")
    names = {n for n, _, _ in extents}
    signed = packages(inputs, names)
    table = source_check(inputs, signed)
    rows = []
    for name, sector, length in extents:
        size = int(length)

        def read(offset, n):
            if offset < 0 or n < 0 or offset + n > size:
                raise ValueError("Outside reviewed extent")
            pos = int(sector) * 2048 + offset
            result = bytearray()
            while n:
                i, start = divmod(pos, part)
                wanted = min(n, part - start)
                with (site / "cd" / f"{i}.bin").open("rb") as f:
                    f.seek(start)
                    block = f.read(wanted)
                if len(block) != wanted:
                    raise ValueError("Truncated part")
                result.extend(block)
                pos += wanted
                n -= wanted
            return bytes(result)

        location = {"usr/bin/cc": 37832528, "usr/bin/ld": 5009920}.get(name)
        if location is not None and read(location, len(table)) != table:
            raise ValueError("Review xxHash attribution evidence")
        h = hashlib.sha256()
        for offset in range(0, size, part):
            h.update(read(offset, min(size - offset, part)))
        if signed[name] == "link:amd64":
            # Reviewed Rock Ridge name and symlink records in /usr/include.
            at = 28 * 2048 + 302
            directory = (site / "cd/0.bin").read_bytes()
            entry = directory[at:at + directory[at]]
            if size or not entry.endswith(b"NM\x0c\x01\x00machineSL\x0c\x01\x00\x00\x05amd64"):
                raise ValueError("Unexpected symlink extent")
            kind, needed = "link", []
        elif h.hexdigest() != signed[name]:
            raise ValueError("Set and disk differ for " + name)
        elif name.endswith(".a"):
            with tempfile.TemporaryDirectory() as temp:
                archive = Path(temp) / "compiler.a"
                archive.write_bytes(read(0, size))
                objects = subprocess.check_output(["ar", "t", archive]).splitlines()
                sources = (HERE / "builtins.sha256").read_text().splitlines()
                if [Path(line.split()[1]).stem + ".o" for line in sources] != [o.decode() for o in objects]:
                    raise ValueError("Missing compiler-rt source candidate")
                kind, needed = "archive", [str(len(objects)), digest(b"\n".join(objects))]
        elif name.startswith(("etc/", "usr/include/")):
            kind, needed = "text", []
        else:
            kind, needed = inspect_elf(read)
            if any("usr/lib/" + lib not in names for lib in needed):
                raise ValueError("Unresolved shared library for " + name)
        rows.append(" ".join([name, signed[name], kind, *needed]))
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    actual = audit(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    if actual.encode() != (HERE / "inventory.txt").read_bytes():
        raise ValueError("Review userland inventory differences")
    print("Matched signed sets, direct CD, userland inventory and selected source records")
