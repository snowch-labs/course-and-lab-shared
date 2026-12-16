"""Private native OpenBSD LLVM registration study. No guest or distribution builder."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build

NATIVE = Path("gnu/usr.bin/clang")
CONFIG = NATIVE / "include/llvm/Config"
LLVM = Path("gnu/llvm/llvm")
CLANG = Path("gnu/llvm/clang/tools/driver")
DRIVERS = {**{name: CLANG / (name + ".cpp") for name in
              ("driver", "cc1_main", "cc1as_main", "cc1gen_reproducer_main")},
           "lldELF": Path("gnu/llvm/lld/ELF/Driver.cpp")}
DEFS = ("Targets.def", "AsmParsers.def", "AsmPrinters.def", "Disassemblers.def", "TargetMCAs.def")
AMD = ("AsmParser", "CodeGen", "Desc", "Disassembler", "Info", "Utils")
EDIT = "# Modified for a private X86 registration study. Do not install.\n"


def signed_sources(inputs, root):
    build.verify(inputs, direct=True)
    lines = (HERE / "pins.sha256").read_text().splitlines()
    pins = {n: h for h, n in map(str.split, lines)}
    if len(pins) != len(lines) or any(Path(n).is_absolute() or ".." in Path(n).parts
                                      or not n.startswith(("gnu/", "share/mk/")) for n in pins):
        raise ValueError("Unexpected source list")
    build.unpack(inputs / "src.tar.gz", root, list(pins))
    for name, digest in pins.items():
        build.check(root / name, digest)


def x86_rules(original):
    # Keep the native registration and its undef, replacing append with truncate.
    lines = original.splitlines(keepends=True)
    omitted = retained = 0
    output = []
    for line in lines:
        if line.startswith('\tprintf "LLVM_'):
            if "(AMDGPU)" in line or "(RISCV)" in line:
                omitted += 1
                continue
            if not (("(${LLVM_ARCH})" in line or "(X86)" in line) and ">>$@" in line):
                raise ValueError("Unexpected registration")
            line = line.replace(">>$@", ">$@")
            retained += 1
        output.append(line)
    if (omitted, retained) != (6, 5):
        raise ValueError("Unexpected recipe count")
    return EDIT + "".join(output)


def overlay(root, out):
    rules = x86_rules((root / CONFIG / "Makefile").read_text())
    archive = (root / NATIVE / "libLLVM/Makefile").read_text()
    units = {}
    for kind in AMD:
        path = f"libLLVMAMDGPU{kind}/Makefile"
        include = f'.include "../{path}"\n'
        if archive.count(include) != 1:
            raise ValueError("Unexpected archive input")
        archive = archive.replace(include, "")
        units[kind] = len(re.findall(r"\b\w+\.cpp\b", (root / NATIVE / path).read_text()))
    if "AMDGPU" in archive or sum(units.values()) != 165:
        raise ValueError("Review backend list")
    for file, text in [(CONFIG / "Makefile", rules), (NATIVE / "libLLVM/Makefile", EDIT + archive)]:
        dest = out / file
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text)
    return units


def compile_probe(root, work, rules):
    # Run only the portable generation recipes from the verified Makefile.
    target = work / "llvm/Config"
    target.mkdir(parents=True)
    recipe = rules[rules.index("AsmParsers.def:"):rules.index("install includes:")]
    (target / "study.mk").write_text(recipe)
    (target / "llvm-config.h.in").write_bytes((root / CONFIG / "llvm-config.h.in").read_bytes())
    subprocess.run(["make", "-s", "-f", "study.mk", "LLVM_ARCH=X86",
                    "TRIPLE=amd64-unknown-openbsd8.0", ".CURDIR=.",
                    *DEFS, "llvm-config.h"], cwd=target, check=True)
    result = {}
    for name, path in DRIVERS.items():
        calls = re.findall(r"^\s*(?:llvm::)?InitializeAll(\w+)\(\);", (root / path).read_text(), re.M)
        body = "".join(f"llvm::InitializeAll{call}();\n" for call in calls)
        src = '#include "llvm/Support/TargetSelect.h"\nvoid check(){\n' + body + '}\n'
        obj = work / (name + ".o")
        subprocess.run(["g++", "-I", work, "-I", root / LLVM / "include", "-O2",
                        "-std=c++17", "-x", "c++", "-c", "-o", obj, "-"],
                       input=src, text=True, check=True)
        undefined = subprocess.check_output(["nm", "-u", obj], text=True)
        result[name] = sorted(line.split()[-1] for line in undefined.splitlines())
    return result


def compare(control, trial):
    expected = {"driver": 2, "cc1_main": 5, "cc1as_main": 3,
                "cc1gen_reproducer_main": 0, "lldELF": 5}
    if control.keys() != trial.keys() or control.keys() != expected.keys():
        raise ValueError("Missing driver")
    for name, count in expected.items():
        native = [s for s in control[name] if s.startswith("LLVMInitializeX86")]
        other = [s.replace("LLVMInitializeX86", "LLVMInitializeAMDGPU") for s in native]
        if (len(native) != count or control[name] != sorted(native + other)
                or trial[name] != native):
            raise ValueError("Registration drift in " + name)


def binary_evidence(root, site):
    # Look up the four target descriptions independently in each signed tool.
    build.check(site / "iso.json", build.IMAGES["direct"][1])
    labels = []
    for arch in ("X86", "AMDGPU"):
        path = root / LLVM / "lib/Target" / arch / "TargetInfo" / (arch + "TargetInfo.cpp")
        body = path.read_text().split('extern "C"', 1)[1]
        names = re.findall(r'"([^"\n]{10,})"', body)
        if len(names) != 2:
            raise ValueError("Recheck target labels")
        labels.extend(name.encode() + b"\0" for name in names)
    pins = {row[0]: row[1] for row in
            map(str.split, (HERE.parent / "userland/inventory.txt").read_text().splitlines())}
    offsets = {}
    for line in (HERE.parent / "userland/sectors.txt").read_text().splitlines():
        name, sector, size = line.split()
        if name not in ("usr/bin/cc", "usr/bin/ld"):
            continue
        digest = hashlib.sha256()
        tail, pos, hits = b"", 0, [-1] * len(labels)
        while pos < int(size):
            i, k = divmod(int(sector) * 2048 + pos, build.DIRECT["direct"])
            data = (site / "cd" / f"{i}.bin").read_bytes()[k:k + int(size) - pos]
            if not data:
                raise ValueError("Truncated tool image")
            digest.update(data)
            chunk = tail + data
            for j, label in enumerate(labels):
                index = chunk.find(label)
                if hits[j] < 0 and index >= 0:
                    hits[j] = pos - len(tail) + index
            pos += len(data)
            tail = chunk[-max(map(len, labels)):]
        if min(hits) < 0 or digest.hexdigest() != pins[name]:
            raise ValueError("Missing target marker or wrong tool")
        offsets[name] = hits
    if set(offsets) != {"usr/bin/cc", "usr/bin/ld"}:
        raise ValueError("Missing tool")
    return offsets


def study(inputs, site, dest):
    if dest.is_relative_to(HERE.parents[3]):
        raise ValueError("Use new private scratch outside Git")
    dest.mkdir(mode=0o700)
    root = dest / "pinned"
    root.mkdir()
    signed_sources(inputs, root)
    labels = binary_evidence(root, site)
    edit = dest / "overlay"
    units = overlay(root, edit)
    a = compile_probe(root, dest / "baseline", (root / CONFIG / "Makefile").read_text())
    b = compile_probe(root, dest / "x86", (edit / CONFIG / "Makefile").read_text())
    compare(a, b)
    hashes = {str(p.relative_to(dest)): hashlib.sha256(p.read_bytes()).hexdigest()
              for folder in ("overlay", "baseline", "x86")
              for p in (dest / folder).rglob("*") if p.is_file() and p.name not in ("study.mk", "llvm-config.h.in")}
    data = dict(status="HOLD", markerOffsets=labels, units=units, baseline=a, x86=b, outputs=hashes)
    report = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    (dest / "study.json").write_bytes(report)
    build.check(dest / "study.json", "0a712e04f6379c9e97d5a3d6ea381bbe5dec2e7ea49e7916c563198306969b11")
    print("HOLD", hashlib.sha256(report).hexdigest(), "private registration probes only")


if __name__ == "__main__":
    os.umask(0o077)
    study(*(Path(arg).resolve() for arg in sys.argv[1:]))
