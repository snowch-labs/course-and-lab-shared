"""Build a local OpenBSD 8.0 test image from authenticated sets. No uploads."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
# https://www.openbsd.org/80.html and the project source mirror
KEY = "RWSMSt0erHTctUxq2JDAgQRo64ztikp8JvQeiSPte3NZ0Geou0TkTEiE"
PINS = {
    "amd64.sig": "363a61a4ce9f55bf73db6acd4e42533b49210bf033b24da759190d4e8ba8dfa2",
    "x.sig": "69a1cccd2da56de6a771771b55d87d1944c22e810663677bf0727729df5fd331",
}
OFFLINE = "51936617e84c383700e0bd1274ee07a43b099a1db44cbad07e6682bc591b65e7"


def check(path, pin):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != pin:
            raise ValueError(f"Unexpected SHA-256 for {path.name}")


def signed_hashes(data):
    _, line, body = data.split(b"\n", 2)
    key = base64.b64decode(KEY, validate=True)
    signature = base64.b64decode(line, validate=True)
    if key[:2] != b"Ed" or key[:10] != signature[:10]:
        raise ValueError("Incorrect signify key")
    Ed25519PublicKey.from_public_bytes(key[10:]).verify(signature[10:], body)
    pins = {}
    for line in body.decode().splitlines():
        match = re.fullmatch(r"SHA256 \(([^)]+)\) = ([a-f0-9]{64})", line)
        if not match or match[1] in pins:
            raise ValueError("Invalid checksum list")
        pins[match[1]] = match[2]
    return pins


def verify(inputs, direct=False):
    for name, files in [
        ("x.sig", ["src.tar.gz", "sys.tar.gz"]),
        ("amd64.sig", ["base80.tgz", "comp80.tgz", "bsd", "BUILDINFO"]
         + ([] if direct else ["cdbr", "cdboot"])),
    ]:
        check(inputs / name, PINS[name])
        hashes = signed_hashes((inputs / name).read_bytes())
        for file in files:
            check(inputs / file, hashes[file])


def unpack(archive, dest, files):
    subprocess.run(["tar", "--no-same-owner", "--no-same-permissions",
                    "-xf", archive, "-C", dest, *files], check=True)


# The first prototype contained an empty relink directory tree. Preserve the
# layout so the raw/gzip comparison varies only the stored kernel and CD offsets.
DATA_CD = "ac379d9ae5516075bc1b987e9fa084b66ec92e568d7c0ecd7a0b72e3fd4662ab"
KERNEL_GZIP = "e81fb97b5f9987c5abf2e91dd7b5a4422f29a01154d59d5f1e9e3363bc639d09"
DIRECT = {"direct": 262144, "small": 65536}
IMAGES = {
    "direct": (DATA_CD, "98b88652f249397e06a5f313dd11e3d86c8180bcaab68291505354380c193818"),
    "small": (DATA_CD, "15a18583f8a94dc5499b2598f18268e40cf38a740d1b65157c2199906526133c"),
    "raw": ("07700207b7551ee06d228c72d361166d05c075b19ec1e52cff11daddfcd1dabc",
            "1efb9f189e34f69f2bfa21934f9a7a9ac587cc1e4e7513d57d32255b6590c510"),
    "gzip": ("4fed9a7c4a37502660c073fcd1d5f0903324bc4cde8ee238023f6e41c0ed861b",
             "a021a9659d53cd858c4e23fe2aa1f797205f0aa16a3d81296fc679cb8c74b80b"),
}


def prepare(inputs, work, mode):
    evidence = work / "evidence"
    evidence.mkdir()
    pins = {n: h for h, n in (s.split() for s in (HERE / "evidence.sha256").read_text().splitlines())}
    for source in ["sys", "src"]:
        unpack(inputs / (source + ".tar.gz"), evidence,
               [n for n in pins if n.startswith("sys/") == (source == "sys")])
    for name, digest in pins.items():
        check(evidence / name, digest)

    root = work / "root"
    legacy = [] if mode in DIRECT else ["usr/share/relink/usr/lib", "8.0/amd64"]
    for name in ["dev", "root", "tmp", "var/tmp", "var/run", *legacy]:
        (root / name).mkdir(parents=True)
    names = (HERE / "guest.list").read_text().splitlines()
    base = ["./" + n for n in names if not n.startswith(("etc/", "usr/include/"))]
    unpack(inputs / "base80.tgz", root, base + ["./usr/bin/c++", "./var/sysmerge/etc.tgz"])
    # cc and clang are hard links to c++ in the release set.
    (root / "usr/bin/c++").unlink()
    etc = root / "var/sysmerge/etc.tgz"
    unpack(etc, root, ["./" + n for n in names if n.startswith("etc/")])
    etc.unlink()
    unpack(inputs / "comp80.tgz", root, ["./" + n for n in names if n.startswith("usr/include/")])
    if mode not in DIRECT:
        for name in ["cdbr", "cdboot"]:
            shutil.copyfile(inputs / name, root / "8.0/amd64" / name)
        shutil.copyfile(HERE / "boot.conf", root / "etc/boot.conf")
    if mode == "raw":
        shutil.copyfile(inputs / "bsd", root / "bsd")
    else:
        # For direct boot this file stays outside the CD filesystem.
        packed = work / "kernel.bin" if mode in DIRECT else root / "bsd"
        with packed.open("wb") as f:
            subprocess.run(["gzip", "-n", "-6", "-c", inputs / "bsd"], stdout=f, check=True)
        check(packed, KERNEL_GZIP)
    subprocess.run(["fakeroot", "sh", HERE / "image.sh", root, mode], check=True)
    iso = work / "guest.iso"
    check(iso, IMAGES[mode][0])
    return iso


def build(mode, inputs, offline, out):
    if mode not in IMAGES:
        raise ValueError(f"Choose from {list(IMAGES)}")
    if any(p.is_relative_to(HERE.parents[2]) for p in (inputs, offline, out)):
        raise ValueError("Use a private location outside Git")
    os.umask(0o077)
    verify(inputs, mode in DIRECT)
    check(offline, OFFLINE)
    with tempfile.TemporaryDirectory(dir=out.parent) as name:
        work = Path(name)
        iso = prepare(inputs, work, mode)
        shutil.rmtree(work / "root")
        out.mkdir(mode=0o700)
        shutil.copytree(work / "evidence", out / "evidence")
        unpack(offline, out, ["site/" + n for n in ("profiles.mjs", "c-dev.json", "libv86.mjs",
                                                   "v86.wasm", "seabios.bin", "vgabios.bin")])
        site = out / "site"
        (site / "cd").mkdir()
        if mode in DIRECT:
            shutil.copyfile(work / "kernel.bin", site / "kernel.bin")
        parts = []
        with iso.open("rb") as f:
            while chunk := f.read(DIRECT.get(mode, 262144)):
                (site / "cd" / f"{len(parts)}.bin").write_bytes(chunk)
                parts.append(hashlib.sha256(chunk).hexdigest())
        manifest = json.dumps(dict(size=iso.stat().st_size, parts=parts)).encode()
        (site / "iso.json").write_bytes(manifest)
        check(site / "iso.json", IMAGES[mode][1])
        print("Verified CD bytes", iso.stat().st_size, "chunks", len(parts))


if __name__ == "__main__":
    build(sys.argv[1], *(Path(arg).resolve() for arg in sys.argv[2:]))
