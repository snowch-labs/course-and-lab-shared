#!/usr/bin/env python3
"""Build the lab guest from Debian packages: kernel, boot initramfs, squashfs layers.

Usage: python3 build.py [--build-dir DIR] [--target all|i386|amd64] [--lock FILE --out OUT]
                        [--offline] [--skip-npm] [--compression xz|zstd|lz4|gzip]

Builds both guests by default: i386 for v86 (packages.lock.json -> DIR/out)
and amd64 for v64 (packages.amd64.lock.json -> DIR/out-amd64). For each, reads
the lock file (pinned versions and SHA-256 sums), downloads what is not
already cached, verifies every file, and writes:

  linux.bin                  Debian's kernel image, unchanged
  boot.cpio                  boot initramfs: static busybox, disk modules, /init
  base.sqfs                  root filesystem layer (shell, iproute2, nftables,
                             ping, tcpdump, OpenSSH, drill, kmod, modules)
  dns.sqfs                   further layers, mounted above base
  seabios.bin, vgabios.bin   emulator firmware (from the lock file's assets)
  packages.txt               versions, licences and source locations
  manifest.json              sizes, SHA-256 sums and per-package costs

and installs the pinned v86 npm package into DIR/npm for the tests.

DIR defaults to $PLATFORM_GUEST_BUILD or <repository>/../platform-build/guest.

Packages are read straight from the .deb files into an in-memory image and
streamed as tar into sqfstar, so no package content (in particular no
absolute symbolic link) is ever unpacked onto the build host. The host needs
python3 (3.9+), npm, sqfstar (squashfs-tools 4.6+), and a kernel that can
execute the guest's programs (i386 or amd64 on an x86-64 host): the build runs
the guest's own busybox (to list its applets) and kmod's depmod (to index the
kernel modules), from a scratch directory of plain files.
The output is byte-for-byte reproducible.
"""

import argparse
import hashlib
import io
import json
import os
import posixpath
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

# Paths left out of every layer. Licence files usr/share/doc/*/copyright are kept.
DROP = re.compile(r"""^(
    usr/share/(man|info|locale|lintian|bug|bash-completion|zsh|fish|i18n|menu|apport|
               pam-configs|polkit-1|dbus-1|gdb|gcc|doc-base|common-licenses)(/|$)
  | usr/include(/|$)
  | usr/lib/[^/]+-linux-gnu/gconv(/|$)
  | usr/lib/[^/]+-linux-gnu/audit(/|$)
  | usr/lib/[^/]+-linux-gnu/pkgconfig(/|$)
  | usr/lib/[^/]+-linux-gnu/tc/q_atm\.so$
  | usr/sbin/arpd$
  | lib/[^/]+-linux-gnu/security/pam_userdb\.so$
  | (sbin/(devlink|dcb|tipc|vdpa)|usr/bin/rdma)$
  | (usr/)?lib/systemd(/|$)
  | usr/lib/(tmpfiles|sysusers)\.d(/|$)
  | etc/(init\.d|rc[0-6S]\.d|systemd|runit|sv|ufw|logrotate\.d|cron\.[a-z]+|default|apparmor\.d|dbus-1|insserv\.conf\.d)(/|$)
  | var/log/runit(/|$)
)""", re.X)

BUSYBOX_SKIP = {"dpkg", "dpkg-deb", "rpm", "rpm2cpio", "linuxrc"}
EXECUTABLE = {"init", "etc/lab/rc.sysinit", "usr/local/sbin/lab-agent"}
PRIVATE = {"etc/shadow": 0o600}
# Debian architecture -> multiarch triplet, dynamic loader, ELF class.
ARCHES = {
    "i386": {"triplet": "i386-linux-gnu", "loader": "ld-linux.so.2", "elf_class": 1},
    "amd64": {"triplet": "x86_64-linux-gnu", "loader": "ld-linux-x86-64.so.2", "elf_class": 2},
}
ARCH = ARCHES["i386"]          # set from the lock file in build_target()

# Guest targets built by default: lock file, output directory under DIR.
TARGETS = {
    "i386": ("packages.lock.json", "out"),          # v86
    "amd64": ("packages.amd64.lock.json", "out-amd64"),   # v64
}


def libdirs():
    return (f"lib/{ARCH['triplet']}", f"usr/lib/{ARCH['triplet']}", "lib64", "lib", "usr/lib")


def log(*args):
    print(*args, file=sys.stderr, flush=True)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Fetcher:
    def __init__(self, cache, offline):
        self.cache = cache
        self.offline = offline
        cache.mkdir(parents=True, exist_ok=True)

    def get(self, urls, digest):
        target = self.cache / digest
        if target.exists() and sha256(target) == digest:
            return target
        if self.offline:
            raise SystemExit(f"--offline: {digest} not in cache ({urls[0]})")
        errors = []
        for url in urls:
            tmp = target.with_suffix(".part")
            try:
                log(f"fetch {url}")
                with urllib.request.urlopen(url, timeout=300) as response, open(tmp, "wb") as out:
                    shutil.copyfileobj(response, out)
                got = sha256(tmp)
                if got != digest:
                    errors.append(f"{url}: sha256 {got}")
                    continue
                tmp.rename(target)
                return target
            except OSError as error:
                errors.append(f"{url}: {error}")
            finally:
                tmp.unlink(missing_ok=True)
        raise SystemExit("could not fetch a verified copy:\n  " + "\n  ".join(errors))


def package_urls(lock, item):
    return [f"{lock['mirrors'][item['suite']]}/{item['path']}",
            f"{lock['snapshots'][item['suite']]}/{item['path']}"]


# In-memory image ------------------------------------------------------------
# An image is a dict: path (no leading slash) -> (kind, mode, payload)
#   kind "d": payload b""   kind "f": file bytes   kind "l": link target (str)
#   kind "c": device number (int)

def read_deb(path):
    """Yield (path, kind, mode, payload) for the data archive of a .deb."""
    blob = Path(path).read_bytes()
    if not blob.startswith(b"!<arch>\n"):
        raise SystemExit(f"{path}: not a Debian package")
    pos, data = 8, None
    while pos < len(blob):
        header = blob[pos:pos + 60]
        name = header[:16].decode().strip().rstrip("/")
        size = int(header[48:58].decode().strip())
        if name.startswith("data.tar"):
            data = blob[pos + 60:pos + 60 + size]
        pos += 60 + size + (size & 1)
    if data is None:
        raise SystemExit(f"{path}: no data archive")
    hardlinks = []
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tar:
        for member in tar:
            name = posixpath.normpath(member.name.lstrip("./")) if member.name not in (".", "./") else ""
            if not name or name == "." or name.startswith(".."):
                continue
            mode = member.mode & 0o7777
            if member.isdir():
                yield name, "d", mode, b""
            elif member.issym():
                yield name, "l", 0o777, member.linkname
            elif member.islnk():
                hardlinks.append((name, posixpath.normpath(member.linkname.lstrip("./")), mode))
            elif member.isfile():
                content = tar.extractfile(member).read()
                files[name] = content
                yield name, "f", mode, content
    for name, target, mode in hardlinks:
        yield name, "f", mode, files[target]


def keep(rel):
    if DROP.match(rel):
        return False
    m = re.match(r"^usr/share/doc/([^/]+)(/(.*))?$", rel)
    if m:
        return m.group(3) in (None, "copyright")
    return True


def resolve(images, path, depth=0):
    """Follow symbolic links inside the image(s); return the final file entry."""
    if depth > 40:
        return None
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        prefix = "/".join(parts[:i])
        entry = next((img[prefix] for img in reversed(images) if prefix in img), None)
        if entry is None:
            return None
        if entry[0] == "l":
            target = entry[2]
            base = "" if target.startswith("/") else posixpath.dirname(prefix)
            joined = posixpath.normpath(posixpath.join(base, target.lstrip("/"))).lstrip("/")
            rest = "/".join(parts[i:])
            return resolve(images, posixpath.join(joined, rest) if rest else joined, depth + 1)
    return entry


def elf_needed(data):
    """DT_NEEDED entries of a little-endian ELF executable or library (32- or 64-bit)."""
    dynamic = elf_dynamic(data)
    return None if dynamic is None else dynamic[0]


def elf_dynamic(data):
    """(DT_NEEDED names, DT_RUNPATH/DT_RPATH directories) of an ELF file, or None."""
    if data[:4] != b"\x7fELF" or data[4] not in (1, 2):
        return None
    wide = data[4] == 2
    e_type, = struct.unpack_from("<H", data, 16)
    if e_type not in (2, 3):
        return None
    e_phoff, = struct.unpack_from("<Q" if wide else "<I", data, 32 if wide else 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54 if wide else 42)
    loads, dynamic = [], None
    for i in range(e_phnum):
        at = e_phoff + i * e_phentsize
        if wide:
            p_type, _, p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<IIQQQQ", data, at)
        else:
            p_type, p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<IIIII", data, at)
        if p_type == 1:
            loads.append((p_vaddr, p_offset, p_filesz))
        elif p_type == 2:
            dynamic = (p_offset, p_filesz)
    if not dynamic:
        return [], []

    def offset(addr):
        for vaddr, off, size in loads:
            if vaddr <= addr < vaddr + size:
                return addr - vaddr + off
        raise ValueError("address outside segments")

    needed, paths, strtab = [], [], None
    size = 16 if wide else 8
    for i in range(dynamic[1] // size):
        tag, val = struct.unpack_from("<qQ" if wide else "<iI", data, dynamic[0] + i * size)
        if tag == 0:
            break
        if tag == 1:
            needed.append(val)
        elif tag in (15, 29):       # DT_RPATH, DT_RUNPATH
            paths.append(val)
        elif tag == 5:
            strtab = offset(val)
    string = lambda o: data[strtab + o:data.index(b"\0", strtab + o)].decode()
    return [string(o) for o in needed], [d for o in paths for d in string(o).split(":") if d]


def find_library(images, name, extra_dirs=()):
    for d in (*extra_dirs, *libdirs()):
        entry = resolve(images, f"{d}/{name}")
        if entry and entry[0] == "f":
            return entry
    return None


def check_elf(images):
    problems = []
    for img in images:
        for path, (kind, _, payload) in img.items():
            if kind != "f" or path.endswith(".ko"):
                continue
            try:
                dynamic = elf_dynamic(payload)
            except (ValueError, struct.error):
                continue
            if dynamic is None:
                continue
            needed, runpath = dynamic
            dirs = [d.replace("$ORIGIN", "/" + posixpath.dirname(path)).lstrip("/") for d in runpath]
            for lib in needed:
                if not find_library(images, lib, dirs):
                    problems.append(f"{path} needs {lib}")
    return problems


def run_guest_program(images, program, args, files=None):
    """Run a program from the image on the build host (i386 or amd64).

    Copies the program, the dynamic loader and the libraries it needs into a
    scratch directory as plain files (symbolic links resolved inside the
    image) and runs it there. `files` maps extra scratch paths to bytes.
    """
    with tempfile.TemporaryDirectory(prefix="lab-guest-") as scratch:
        scratch = Path(scratch)
        (scratch / "lib").mkdir()
        exe = resolve(images, program)
        program_file = scratch / args[0]
        program_file.write_bytes(exe[2])
        os.chmod(program_file, 0o755)
        queue, seen = list(elf_needed(exe[2]) or []), set()
        while queue:
            lib = queue.pop()
            if lib in seen:
                continue
            seen.add(lib)
            entry = find_library(images, lib)
            (scratch / "lib" / lib).write_bytes(entry[2])
            queue.extend(elf_needed(entry[2]) or [])
        for rel, data in (files or {}).items():
            (scratch / rel).parent.mkdir(parents=True, exist_ok=True)
            (scratch / rel).write_bytes(data)
        if seen:
            loader = scratch / "lib" / ARCH["loader"]
            loader.write_bytes(find_library(images, ARCH["loader"])[2])
            os.chmod(loader, 0o755)
            cmd = [str(loader), "--library-path", str(scratch / "lib"), "--argv0", args[0], str(program_file), *args[1:]]
        else:
            cmd = [str(program_file), *args[1:]]
        cmd = [c.replace("@SCRATCH@", str(scratch)) for c in cmd]
        try:
            result = subprocess.run(cmd, check=True, capture_output=True)
        except OSError as error:
            raise SystemExit(f"cannot run the guest's {program} on this host ({error}); "
                             f"the build needs to execute {ARCH['triplet']} programs")
        outputs = {}
        for path in scratch.rglob("*"):
            if path.is_file():
                outputs[path.relative_to(scratch).as_posix()] = path.read_bytes()
        return result.stdout, outputs


# Kernel modules ---------------------------------------------------------------

def modinfo(data):
    m = re.search(rb"(?:^|\0)depends=([^\0]*)\0", data)
    return m.group(1).decode() if m else ""


def select_modules(kernel_image, release, spec):
    prefix = f"lib/modules/{release}/kernel/"
    every = {}
    for path, (kind, _, _) in kernel_image.items():
        if kind == "f" and path.startswith(prefix) and path.endswith(".ko"):
            rel = path[len(prefix):]
            every[posixpath.basename(rel)[:-3].replace("-", "_")] = rel
    excluded = {n.replace("-", "_") for n in spec.get("exclude", ())}
    wanted = {name for name, rel in every.items()
              if any(rel.startswith(d) for d in spec["directories"]) and name not in excluded}
    for name in spec["names"]:
        key = name.replace("-", "_")
        if key not in every:
            raise SystemExit(f"module {name} not in kernel package")
        wanted.add(key)
    queue = list(wanted)
    while queue:
        name = queue.pop()
        for dep in filter(None, modinfo(kernel_image[prefix + every[name]][2]).split(",")):
            dep = dep.replace("-", "_")
            if dep not in wanted:
                wanted.add(dep)
                queue.append(dep)
    return sorted(every[n] for n in wanted)


# cpio -----------------------------------------------------------------------

def write_cpio(image, out):
    def pad(n):
        return b"\0" * ((-n) % 4)
    kinds = {"d": stat.S_IFDIR, "f": stat.S_IFREG, "l": stat.S_IFLNK, "c": stat.S_IFCHR}
    with open(out, "wb") as f:
        names = sorted(image)
        for ino, name in enumerate(names + ["TRAILER!!!"], 1):
            kind, mode, payload = image.get(name, ("f", 0, b""))
            data = payload.encode() if kind == "l" else (b"" if kind in "dc" else payload)
            rdev = payload if kind == "c" else 0
            full_mode = 0 if name == "TRAILER!!!" else kinds[kind] | mode
            name_b = name.encode() + b"\0"
            fields = (ino, full_mode, 0, 0, 2 if kind == "d" else 1, 0, len(data), 0, 0,
                      rdev >> 8, rdev & 0xff, len(name_b), 0)
            header = b"070701" + "".join(f"{x:08x}" for x in fields).encode()
            f.write(header + name_b + pad(len(header) + len(name_b)))
            f.write(data + pad(len(data)))


def licences(image, package):
    entry = resolve([image], f"usr/share/doc/{package}/copyright")
    if not entry or entry[0] != "f":
        return "see Debian package"
    text = entry[2].decode(errors="replace")
    found = []
    for m in re.finditer(r"^License:\s*(\S.*)$", text, re.M):
        value = m.group(1).strip()
        if value not in found and len(value) < 60:
            found.append(value)
    if not found:
        for phrase, short in (("GNU General Public License", "GPL"), ("GNU Lesser General Public", "LGPL"),
                              ("BSD", "BSD"), ("MIT", "MIT"), ("public domain", "public-domain")):
            if phrase in text:
                found.append(short)
    return ", ".join(found[:6]) or "see copyright file"


def add_parents(image, path):
    parent = posixpath.dirname(path)
    while parent and parent not in image:
        image[parent] = ("d", 0o755, b"")
        parent = posixpath.dirname(parent)


# squashfs ---------------------------------------------------------------------

def write_squashfs(image, out, compression):
    """Stream the image as a tar archive into sqfstar (squashfs-tools >= 4.6).

    Nothing is unpacked on the build host: entries go straight from memory
    into the tar stream. Times and owners are fixed, so the output is
    reproducible.
    """
    if not shutil.which("sqfstar"):
        raise SystemExit("sqfstar not found: install squashfs-tools 4.6 or later (apt install squashfs-tools)")
    comp = {"xz": ["-comp", "xz", "-Xbcj", "x86"], "zstd": ["-comp", "zstd", "-Xcompression-level", "19"],
            "lz4": ["-comp", "lz4", "-Xhc"], "gzip": ["-comp", "gzip", "-Xcompression-level", "9"]}[compression]
    cmd = ["sqfstar", "-quiet", "-no-progress", "-reproducible", "-mkfs-time", "0", "-all-time", "0",
           "-force-uid", "0", "-force-gid", "0", "-no-xattrs", "-b", "131072", *comp, "-force", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with tarfile.open(fileobj=proc.stdin, mode="w|", format=tarfile.GNU_FORMAT) as tar:
        for name in sorted(image):
            kind, mode, payload = image[name]
            info = tarfile.TarInfo(name)
            info.mode, info.mtime, info.uid, info.gid = mode, 0, 0, 0
            if kind == "d":
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            elif kind == "l":
                info.type, info.linkname = tarfile.SYMTYPE, payload
                tar.addfile(info)
            elif kind == "c":
                info.type, info.devmajor, info.devminor = tarfile.CHRTYPE, payload >> 8, payload & 0xff
                tar.addfile(info)
            else:
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("sqfstar failed")


def module_order(kernel_image, release, names):
    """Modules `names` plus dependencies, dependencies first."""
    prefix = f"lib/modules/{release}/kernel/"
    every = {posixpath.basename(p)[:-3].replace("-", "_"): p for p, e in kernel_image.items()
             if e[0] == "f" and p.startswith(prefix) and p.endswith(".ko")}
    order, seen = [], set()

    def visit(name):
        if name in seen:
            return
        seen.add(name)
        if name not in every:
            raise SystemExit(f"boot module {name} not in kernel package (built in?)")
        for dep in filter(None, modinfo(kernel_image[every[name]][2]).split(",")):
            visit(dep.replace("-", "_"))
        order.append(every[name])
    for name in names:
        visit(name.replace("-", "_"))
    return order


# main -------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build-dir", default=os.environ.get("PLATFORM_GUEST_BUILD",
                                                              str(REPO.parent / "platform-build" / "guest")))
    parser.add_argument("--offline", action="store_true", help="use only the download cache")
    parser.add_argument("--skip-npm", action="store_true", help="do not install the v86 npm package")
    parser.add_argument("--compression", default="xz", choices=["xz", "zstd", "lz4", "gzip"],
                        help="squashfs compression (default xz: smallest download)")
    parser.add_argument("--target", default="all", choices=["all", *TARGETS],
                        help="which guest to build (default all: " + ", ".join(
                            f"{t} -> DIR/{o}" for t, (_, o) in TARGETS.items()) + ")")
    parser.add_argument("--out", help="output directory (one target only)")
    parser.add_argument("--lock", help="lock file from resolve.py (one target only; default by target)")
    args = parser.parse_args()
    build = Path(args.build_dir).resolve()
    if args.lock:                       # any lock file: one build, into --out
        if not args.out:
            raise SystemExit("--lock needs --out")
        jobs = [(Path(args.lock), Path(args.out).resolve())]
    else:
        if args.out and args.target == "all":
            raise SystemExit("--out needs --target i386 or --target amd64")
        jobs = [(HERE / TARGETS[t][0], Path(args.out).resolve() if args.out else build / TARGETS[t][1])
                for t in (TARGETS if args.target == "all" else [args.target])]
    for lock_file, out in jobs:
        build_target(json.loads(lock_file.read_text()), out, build, args)

    if not args.skip_npm:
        npm = build / "npm"
        npm.mkdir(exist_ok=True)
        for name in ("package.json", "package-lock.json"):
            shutil.copy(HERE / name, npm / name)
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund", "--loglevel=error"], cwd=npm, check=True)


def build_target(lock, out, build, args):
    global ARCH
    ARCH = ARCHES[lock["architecture"]]
    fetcher = Fetcher(build / "cache", args.offline)
    shutil.rmtree(out, ignore_errors=True)
    shutil.rmtree(build / "work", ignore_errors=True)
    out.mkdir(parents=True)

    for asset in lock["assets"]:
        shutil.copy(fetcher.get([asset["url"]], asset["sha256"]), out / asset["name"])

    # Kernel.
    kernel = lock["kernel"]
    kernel_image = {p: (k, m, d) for p, k, m, d in read_deb(fetcher.get(package_urls(lock, kernel), kernel["sha256"]))}
    (release,) = {p.split("/")[2] for p in kernel_image if p.startswith("lib/modules/") and p.count("/") >= 2}
    (out / "linux.bin").write_bytes(kernel_image[f"boot/vmlinuz-{release}"][2])

    # Packages, layer by layer.
    manifest = {"kernel": {"package": kernel["name"], "version": kernel["version"], "release": release},
                "compression": args.compression, "layers": []}
    text = ["Lab guest: software and corresponding source", "",
            f"Linux kernel {kernel['version']} ({kernel['name']}), GPL-2.0, "
            f"source: https://sources.debian.org/src/linux/{kernel['version']}/",
            "  Kernel modules from the same package are included in the boot initramfs and the base layer.", ""]
    text += [f"{a['name']}: {a['licence']}" for a in lock["assets"]] + [""]
    layers = {}
    for layer in lock["layers"]:
        image, costs = {}, []
        text.append(f"Layer {layer['name']}: {lock.get('distribution', 'Debian 12 (bookworm)')} {lock['architecture']} binary packages")
        for item in layer["packages"]:
            size = 0
            for path, kind, mode, payload in read_deb(fetcher.get(package_urls(lock, item), item["sha256"])):
                if not keep(path) or (kind == "d" and path in image):
                    continue
                image[path] = (kind, mode, payload)
                size += len(payload) if kind == "f" else 0
            costs.append({"package": item["name"], "version": item["version"], "bytes": size})
            src_version = item["source_version"].split(":", 1)[-1]
            text.append(f"  {item['name']} {item['version']} [{licences(image, item['name'])}] "
                        f"source: https://sources.debian.org/src/{item['source']}/{src_version}/")
        # Symbolic links that Debian's maintainer scripts would make (they are not run),
        # e.g. update-alternatives links. Listed in the inputs per layer.
        for link, target in sorted(layer.get("links", {}).items()):
            if resolve([image], posixpath.normpath(posixpath.join(posixpath.dirname(link), target))) is None:
                raise SystemExit(f"layer {layer['name']}: link {link} -> {target}: no such file")
            image[link] = ("l", 0o777, target)
        text.append("")
        for path in list(image):
            add_parents(image, path)
        layers[layer["name"]] = (image, costs)
    base = layers["base"][0]
    root_layers = [name for name in layers if name != "boot"]

    # Kernel modules in the base layer.
    modules = select_modules(kernel_image, release, lock["modules"])
    module_bytes = 0
    mod_prefix = f"lib/modules/{release}/"
    for rel in modules:
        base[mod_prefix + "kernel/" + rel] = ("f", 0o644, kernel_image[mod_prefix + "kernel/" + rel][2])
        module_bytes += len(kernel_image[mod_prefix + "kernel/" + rel][2])
    for name in ("modules.builtin", "modules.builtin.modinfo", "modules.order"):
        base[mod_prefix + name] = ("f", 0o644, kernel_image[mod_prefix + name][2])

    # Lab files from rootfs/.
    overlay = HERE / "rootfs"
    for path in sorted(overlay.rglob("*")):
        rel = path.relative_to(overlay).as_posix()
        if path.is_dir():
            base.setdefault(rel, ("d", 0o755, b""))
        else:
            base[rel] = ("f", 0o755 if rel in EXECUTABLE else PRIVATE.get(rel, 0o644), path.read_bytes())
    for d, mode in (("dev", 0o755), ("proc", 0o555), ("sys", 0o555), ("run", 0o755), ("tmp", 0o1777),
                    ("root", 0o700), ("home", 0o755), ("mnt", 0o755), ("var/log", 0o755), ("var/tmp", 0o1777),
                    ("etc/ssh/sshd_config.d", 0o755), ("usr/local/bin", 0o755)):
        base[d] = ("d", mode, b"")

    # Busybox applets that no Debian package provides.
    stdout, _ = run_guest_program([base], "bin/busybox", ["busybox", "--list"])
    present = {posixpath.basename(p) for name in root_layers for p in layers[name][0]
               if posixpath.dirname(p) in ("bin", "sbin", "usr/bin", "usr/sbin")}
    linked = []
    for applet in stdout.decode().split():
        if applet in present or applet in BUSYBOX_SKIP or applet == "busybox":
            continue
        base[f"bin/{applet}"] = ("l", 0o777, "busybox")
        linked.append(applet)

    # Module index, made by the guest's own depmod.
    files = {f"root/{p}": e[2] for p, e in base.items() if p.startswith(mod_prefix) and e[0] == "f"}
    _, outputs = run_guest_program([base], "bin/kmod", ["depmod", "-b", "@SCRATCH@/root", release], files)
    for rel, data in outputs.items():
        if rel.startswith(f"root/{mod_prefix}modules.") and rel not in files:
            base[rel[5:]] = ("f", 0o644, data)
    if mod_prefix + "modules.dep.bin" not in base:
        raise SystemExit("depmod produced no index")
    for path in list(base):
        add_parents(base, path)

    problems = check_elf([layers[name][0] for name in root_layers])
    if problems:
        raise SystemExit("missing shared libraries:\n  " + "\n  ".join(problems))

    # Boot initramfs: static busybox, the modules to reach the disks, /init.
    boot_busybox = layers["boot"][0]["bin/busybox"][2]
    boot = {"bin/busybox": ("f", 0o755, boot_busybox), "init": ("f", 0o755, (HERE / "boot/init").read_bytes()),
            "dev/console": ("c", 0o600, (5 << 8) | 1), "dev/null": ("c", 0o666, (1 << 8) | 3)}
    for d in ("bin", "dev", "proc", "sys", "newroot", "layers", "rw", "modules"):
        boot[d] = ("d", 0o755, b"")
    order = module_order(kernel_image, release, lock["boot_modules"]["names"])
    for index, path in enumerate(order):
        boot[f"modules/{index:02d}-{posixpath.basename(path)}"] = ("f", 0o644, kernel_image[path][2])
    write_cpio(boot, out / "boot.cpio")
    manifest["boot"] = {"bytes": (out / "boot.cpio").stat().st_size, "sha256": sha256(out / "boot.cpio"),
                        "modules": [posixpath.basename(p) for p in order]}

    # Root filesystem layers. Each layer names itself in etc/lab/layer.d/NN-name,
    # so boot/init can stack them in order whatever order the disks appear in
    # (AHCI probes ports asynchronously: hda is not always sda).
    for index, name in enumerate(root_layers):
        image, costs = layers[name]
        image[f"etc/lab/layer.d/{index:02d}-{name}"] = ("f", 0o644, f"{name}\n".encode())
        add_parents(image, f"etc/lab/layer.d/{index:02d}-{name}")
        sqfs = out / f"{name}.sqfs"
        write_squashfs(image, sqfs, args.compression)
        raw = sum(len(e[2]) for e in image.values() if e[0] == "f")
        entry = {"name": name, "file": sqfs.name, "bytes": sqfs.stat().st_size, "sha256": sha256(sqfs),
                 "uncompressed_file_bytes": raw, "entries": len(image),
                 "package_bytes": sorted(costs, key=lambda c: -c["bytes"])}
        if name == "base":
            entry["kernel_modules"] = {"count": len(modules), "bytes": module_bytes}
            entry["busybox_applets_linked"] = len(linked)
        manifest["layers"].append(entry)
        log(f"{name}: {raw:,} bytes in files -> {sqfs.name} {entry['bytes']:,} bytes ({args.compression})")
    manifest["linux.bin"] = {"bytes": (out / "linux.bin").stat().st_size, "sha256": sha256(out / "linux.bin")}
    manifest["modules"] = modules
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    text.append(f"Busybox applets linked into /bin: {' '.join(linked)}")
    (out / "packages.txt").write_text("\n".join(text) + "\n")

    log(f"done: {out}")


if __name__ == "__main__":
    main()
