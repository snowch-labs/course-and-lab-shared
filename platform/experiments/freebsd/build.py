"""Private FreeBSD boot experiment. All inputs must already be local."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SIGNER = "82563B84D0620EDC0DFB86413897F2E22E65AD3F"
OFFLINE = "51936617e84c383700e0bd1274ee07a43b099a1db44cbad07e6682bc591b65e7"
BOOT = "33dd8e0bc682a08fc22b67313f44f8932e0e4aef7d2c9004b75840d03c0f79e9"
SETS = {
    "base.txz": "d16b68fe0e9e136ce67ab1084042c848bbffecd1eb295f206bd1c6785deb45a4",
    "kernel.txz": "79e394b02af6c6b598674f6bcc77fe25304e1c01cef690309b5c8c89a71934e0",
    "src.txz": "267fb92d47160d81011127dbd742a96a98e783c27f00886612520940d9e688aa",
}


def check(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected SHA-256 for {path.name}")


def authenticate(inputs, work):
    signed = inputs / "sums.asc"
    check(signed, "c8e711814ae213232afb04c17fd70363d2f61c803486eb41d1aad36a1664522d")
    check(inputs / "cperciva.key", "b269e105c32cbf23fe19de706ed66af2db7e2f69dac3f738fc92d2547f5aa4f7")
    gpg = ["gpg", "--homedir", work, "--batch", "--no-options", "--no-auto-key-retrieve"]
    subprocess.run([*gpg, "--import", inputs / "cperciva.key"], check=True)
    status = subprocess.check_output([*gpg, "--status-fd=1", "--verify", signed], text=True)
    if f"[GNUPG:] VALIDSIG {SIGNER} " not in status or (
        f"SHA256 (FreeBSD-14.5-RELEASE-amd64-bootonly.iso) = {BOOT}"
    ) not in signed.read_text().splitlines():
        raise ValueError("Unexpected signer or missing ISO identity")
    boot = inputs / "boot.iso"
    check(boot, BOOT)
    manifest = subprocess.check_output(
        ["isoinfo", "-R", "-i", boot, "-x", "/usr/freebsd-dist/MANIFEST"])
    if hashlib.sha256(manifest).hexdigest() != "9db56d800e62929587237bd80d062689dfce96c84f5b9cee984c2a7eaa576435":
        raise ValueError("Unknown release manifest")
    hashes = dict(line.split()[:2] for line in manifest.decode().splitlines())
    for name, digest in SETS.items():
        if hashes.get(name) != digest:
            raise ValueError(f"Unconfirmed pin for {name}")
        check(inputs / name, digest)

    terms = {name: pin for pin, name in (
        line.split() for line in (HERE / "terms.sha256").read_text().splitlines())}
    unpack(inputs / "src.txz", work / "terms", list(terms))
    for name, pin in terms.items():
        check(work / "terms" / name, pin)


def unpack(archive, dest, names):
    dest.mkdir(exist_ok=True)
    subprocess.run(["tar", "--no-same-owner", "--no-same-permissions",
                    "-xf", archive, "-C", dest, *names], check=True)


def image(inputs, work):
    root = work / "root"
    names = (HERE / "base.list").read_text().splitlines()
    # The archive stores cc, clang and rm as hard links.
    targets = ["bin/unlink", "usr/bin/clang-cpp"]
    unpack(inputs / "base.txz", root, ["./" + n for n in names + targets])
    if (root / "COPYRIGHT").read_bytes() != (work / "terms/usr/src/COPYRIGHT").read_bytes():
        raise ValueError("Binary and source copyright notices differ")
    for name in targets:
        (root / name).unlink()
    unpack(inputs / "kernel.txz", root, ["./boot/kernel/kernel"])
    (root / "boot/loader_simp").rename(root / "boot/loader")
    shutil.copyfile(HERE / "loader.rc", root / "boot/loader.rc")
    (root / "etc/fstab").touch()
    for name in ["root", "tmp", "dev", "var/run"]:
        (root / name).mkdir(parents=True, exist_ok=True)
    epoch = 1788540780
    for path in [root, *root.rglob("*")]:
        if path.is_symlink():
            path.resolve(strict=True).relative_to(root)
        os.utime(path, (epoch, epoch), follow_symlinks=False)
    iso = work / "guest.iso"
    subprocess.run(["xorriso", "-as", "mkisofs", "-quiet", "-r", "-V", "FBSD",
                    "-b", "boot/cdboot", "-no-emul-boot", "-boot-load-size", "4",
                    "-o", iso, root], check=True,
                   env={**os.environ, "TZ": "UTC", "SOURCE_DATE_EPOCH": str(epoch)})
    check(iso, "d9963f226ebe96b1bbe84042eb90c462d27b14b850ec68bceacd225b3e1ee127")
    return iso


def stage(inputs, offline, output):
    if any(p.is_relative_to(HERE.parents[2]) for p in (inputs, offline, output)):
        raise ValueError("Use private storage outside the repository")
    os.umask(0o077)
    check(offline, OFFLINE)
    with tempfile.TemporaryDirectory(dir=output.parent) as name:
        work = Path(name)
        authenticate(inputs, work)
        iso = image(inputs, work)
        output.mkdir(mode=0o700)
        shutil.copytree(work / "terms", output / "terms")
        unpack(offline, output, ["site/" + n for n in (
            "profiles.mjs", "libv86.mjs", "v86.wasm", "seabios.bin", "vgabios.bin",
            "c-dev.json", "base", "c-dev", "linux.bin", "boot.cpio")])
        site = output / "site"
        (site / "cd").mkdir()
        parts = []
        with iso.open("rb") as f:
            while chunk := f.read(262144):
                (site / "cd" / f"{len(parts)}.bin").write_bytes(chunk)
                parts.append(hashlib.sha256(chunk).hexdigest())
        manifest = json.dumps(dict(size=iso.stat().st_size, parts=parts)).encode()
        print("Verified image bytes", iso.stat().st_size)
        print("Disk manifest SHA-256", hashlib.sha256(manifest).hexdigest())
        (site / "iso.json").write_bytes(manifest)


if __name__ == "__main__":
    stage(*(Path(p).resolve() for p in sys.argv[1:]))
