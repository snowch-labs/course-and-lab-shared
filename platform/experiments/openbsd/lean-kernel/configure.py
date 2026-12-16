"""Generate private OpenBSD config(8) inputs and check its actual object lists."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build

# Guest requirements from the private q35 serial and CD boot. No SMALL_KERNEL
# or NO_PROPOLICE shortcuts from the boot media configurations.
DEVICES = set("""
    mainbus bios mpbios cpu ioapic isa pcib pci pchb ppb pvbus acpi acpihpet
    acpitimer acpicmos acpicpu acpipci acpiprt acpimadt acpimcfg com isadma
    ahci scsibus cd sd pciide atapiscsi
""".split())
OPTIONS = set("""
    DDB DIAGNOSTIC KTRACE KMEMSTATS PTRACE POOL_DEBUG CRYPTO UVM_SWAP_ENCRYPT
    FFS FFS2 MFS CD9660 FIFO BOOT_CONFIG SYSVMSG SYSVSEM SYSVSHM
""".split())
TRIM = {"ahc", "ahd", "aic", "adw", "qlw", "qla", "qle", "rge"}
AMD = {"amdgpu", "radeondrm"}
SHARED = {"TRIM", "NOAMD", "CORE"}


def directive(line):
    words = line.partition("#")[0].split()
    if len(words) > 2 and words[1] == "at":
        return "attach", re.sub(r"[0-9*]+$", "", words[0]), words[2].rstrip("?0123456789")
    return tuple((words[:2] + ["", "", ""])[:3])


def variant(name, arch, common):
    if name == "SERIAL":
        text = ["machine amd64\nmaxusers 80\n"]
        for line in common:
            kind, dev, _ = directive(line)
            if kind == "option" and dev in OPTIONS:
                text.append(line)
        text.append("config bsd swap generic\n")
        for line in arch:
            kind, dev, parent = directive(line)
            if kind == "attach" and dev in DEVICES and parent in DEVICES | {"root", "scsi"}:
                text.append(line)
        for line in common:
            kind, dev, _ = directive(line)
            if kind == "pseudo-device" and dev in {"loop", "pty", "bpfilter"}:
                text.append(line)
        return "".join(text)
    drop = set(TRIM)
    parents = set()
    if name in {"NOAMD", "NODRM", "CORE"}:
        drop.update(AMD)
        parents.update(AMD)
    if name == "NODRM":
        drop.add("inteldrm")
        parents.update({"intagp", "inteldrm"})
    if name == "CORE":
        drop.update((HERE / "core-drop.txt").read_text().split())
    text = []
    for line in arch:
        kind, dev, parent = directive(line)
        if name == "NODRM" and (kind, dev) == ("option", "I915"):
            continue
        if kind == "attach" and (dev in drop or parent in parents):
            continue
        text.append(line)
    return "".join(text)


def parse(directory):
    make = (directory / "Makefile").read_text().replace("\\\n", " ")
    objects = re.search(r"^OBJS=(.*)$", make, re.M)[1].split()
    if len(set(objects)) != len(objects) or not objects:
        raise ValueError("Missing or duplicate objects")
    shared = {p.name: p.read_bytes() for p in [*directory.glob("*.h"), directory / "options"]}
    for key in ("IDENT", "PARAM"):
        shared[key] = re.search("^" + key + "=(.*)$", make, re.M)[1].encode()
    return objects, shared


def generate(inputs, dest, tool):
    if dest.resolve().is_relative_to(HERE.parents[3]):
        raise ValueError("Use new scratch directory outside Git")
    build.verify(inputs, direct=True)
    dest.mkdir(mode=0o700)
    # Only configuration, dependency tables and build templates, no kernel build.
    subprocess.run(["tar", "--no-same-owner", "--no-same-permissions", "-xf",
                    inputs / "sys.tar.gz", "-C", dest, "--wildcards",
                    "sys/conf/*", "sys/arch/amd64/conf/*", "sys/dev/*/files.*", "sys/scsi/files.scsi"],
                   check=True)
    tree = dest / "sys"
    conf = tree / "arch/amd64/conf"
    arch = (conf / "GENERIC").read_text().splitlines(True)
    common = (tree / "conf/GENERIC").read_text().splitlines(True)
    pins = {name: hashes for name, *hashes in
            map(str.split, (HERE / "profiles.sha256").read_text().splitlines())}
    if list(pins) != ["GENERIC", "TRIM", "NOAMD", "CORE", "NODRM", "SERIAL"]:
        raise ValueError("Unexpected profile inventory")
    for name, hashes in pins.items():
        out = dest / name.lower()
        out.mkdir()
        if name != "GENERIC":
            (conf / name).write_text(variant(name, arch, common))
        # Use just the basename so generated comments have no scratch paths.
        subprocess.run([tool, "-s", tree, "-b", out, name], check=True, cwd=conf)
        objects, settings = parse(out)
        lines = "".join(x + "\n" for x in objects)
        data = [(conf / name).read_bytes(), (out / "ioconf.c").read_bytes(), lines.encode()]
        if [hashlib.sha256(buf).hexdigest() for buf in data] != hashes:
            raise ValueError("Unreviewed configuration or object list for " + name)
        if name == "GENERIC":
            baseline, expected = set(objects), settings
        if name in SHARED and settings != expected:
            raise ValueError("Generated headers, options or compile parameters changed")
        if not set(objects) <= baseline:
            raise ValueError("Unexpected extra objects")
        (out / "objects.txt").write_text(lines)
        removed = sorted(baseline - set(objects))
        (out / "omitted.txt").write_text("".join(x + "\n" for x in removed))
        print(name, len(objects), "objects,", len(removed), "omitted, matching settings", settings == expected)


if __name__ == "__main__":
    generate(*[Path(x).resolve() for x in sys.argv[1:]])
