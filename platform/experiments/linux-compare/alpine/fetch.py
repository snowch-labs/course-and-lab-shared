"""Extract the pinned private Alpine comparison inputs. Never run package hooks."""

import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BASE = "https://dl-cdn.alpinelinux.org/alpine/v3.23/main/x86_64/"
KEY = "alpine-devel@lists.alpinelinux.org-6165ee59.rsa.pub"
KEY_HASH = "207e4696d3c05f7cb05966aee557307151f1f00217af4143c1bcaf33b8df733f"
INDEX_HASH = "787e1740d1a8bd1a21628dd3d481eeab4979775f6f6a1a2c2a74beb96b8234c1"


def checked(work, url, digest):
    path = work / url.rsplit("/", 1)[1]
    if path.is_symlink():
        raise ValueError(f"unexpected link {path}")
    if path.exists():
        data = path.read_bytes()
    else:
        data = subprocess.check_output([
            "curl", "-q", "--fail", "--silent", "--show-error", "--retry", "2",
            "--max-time", "180", "--proto", "=https", url,
        ])
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch for {url}")
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    return data


def member(blob):
    """An APK v2 concatenates separate gzip members for signature, control, data."""
    reader = zlib.decompressobj(31)
    content = reader.decompress(blob)
    if not reader.eof:
        raise ValueError("truncated gzip member")
    return tarfile.open(fileobj=io.BytesIO(content), mode="r:"), reader.unused_data


def authenticate(work, blob):
    signatures, remainder = member(blob)
    signature = signatures.extractfile(".SIGN.RSA." + KEY).read()
    control, payload = member(remainder)
    # Alpine's v2 RSA signature covers the compressed control member only.
    signed = remainder[:len(remainder) - len(payload)]
    with tempfile.NamedTemporaryFile(dir=work) as sig:
        sig.write(signature)
        sig.flush()
        subprocess.run([
            "openssl", "dgst", "-sha1", "-verify", work / KEY, "-signature", sig.name,
        ], input=signed, stdout=subprocess.DEVNULL, check=True)
    return control, payload, signed


def read_index(work, archive):
    blob = archive.read_bytes()
    if hashlib.sha256(blob).hexdigest() != INDEX_HASH:
        raise ValueError("expected the original Alpine index snapshot")
    index, extra, _ = authenticate(work, blob)
    if extra:
        raise ValueError("unexpected trailing index data")
    records = index.extractfile("APKINDEX").read().decode().strip().split("\n\n")
    entries = (dict(line.split(":", 1) for line in r.splitlines()) for r in records)
    return {(entry["P"], entry["V"]): entry for entry in entries}


def private_filter(item, destination):
    # GCC's bfd plugin symlink is absolute in the guest. Keep it inside this root.
    if item.issym() and item.linkname.startswith("/"):
        target = os.path.relpath(item.linkname.lstrip("/"), os.path.dirname(item.name))
        item = item.replace(linkname=target)
    return tarfile.data_filter(item, destination)


def extract(work, root, pin, index):
    name, version = pin["name"], pin["version"]
    url = BASE + f"{name}-{version}.apk"
    blob = checked(work, url, pin["sha256"])
    control, payload, signed = authenticate(work, blob)
    if index is not None:
        entry = index[name, version]
        checksum = "Q1" + base64.b64encode(hashlib.sha1(signed).digest()).decode()
        if entry["A"] != "x86_64" or checksum != entry["C"] or len(blob) != int(entry["S"]):
            raise ValueError(f"index mismatch for {name}")
    metadata = control.extractfile(".PKGINFO").read().decode().splitlines()
    fields = {
        "pkgname": name, "pkgver": version, "arch": pin["arch"],
        "origin": pin["origin"], "commit": pin["revision"],
        "license": pin["declared_license"], "url": pin["upstream"],
        "datahash": hashlib.sha256(payload).hexdigest(),
    }
    if len(blob) != pin["size"] or any(f"{k} = {v}" not in metadata for k, v in fields.items()):
        raise ValueError(f"metadata or data checksum mismatch for {name}")
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as data:
        data.extractall(root, filter=private_filter)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="private work directory outside the checkout")
    parser.add_argument("--index", type=Path, help="also verify the retained signed APKINDEX.tar.gz")
    args = parser.parse_args()
    work = args.work.resolve()
    if work.is_relative_to(REPO):
        parser.error("keep all guest inputs outside the checkout")
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    if work.stat().st_mode & 0o077:
        parser.error("use a private directory with mode 0700")
    if os.path.lexists(work / "root"):
        parser.error("root already exists")
    checked(work, "https://alpinelinux.org/keys/" + KEY, KEY_HASH)
    index = read_index(work, args.index) if args.index else None
    pins = json.loads((HERE / "pins.json").read_text())
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        root = Path(tmp) / "root"
        root.mkdir()
        for pin in pins:
            extract(work, root, pin, index)
        root.rename(work / "root")
    print(f"Verified {len(pins)} Alpine packages in {work / 'root'}")


if __name__ == "__main__":
    main()
