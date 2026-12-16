"""Check the reviewed inputs or reproduce the private candidate twice."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import bundle

INVENTORY = "af98b468eb6aa6b0d160db90bbd3863255b45eadeb699dc4a421c60581b6515b"
ARCHIVE = "c20accac4bb0364245406f41b2e356cb0974c2910160699ba187e4f9c3e7e75e"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def preflight(root):
    check(digest(bundle.HERE / "review.sha256") == INVENTORY, "Inventory needs review")
    pins = bundle.pins()
    for name, expected in pins.items():
        if name.startswith("build/platform/") or name == "build/LICENSE":
            source = bundle.build_input(name)
            check(not source.is_symlink(), f"Unexpected link {name}")
            data = source.read_bytes()
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        elif name in ("build/firmware.py", "NOTICE.md", "licences/slurm/review.md"):
            target = bundle.HERE / ("slurm-review.md" if name.endswith("review.md") else Path(name).name)
        elif name == "index.html":
            check(hashlib.sha256(bundle.index(pins)).hexdigest() == expected, "Index changed")
            continue
        else:
            continue
        check(digest(target) == expected, f"Unreviewed input {name}")
    return pins


def audit(review, lock, pins):
    for name, expected in pins.items():
        if (name.startswith("licences/") and not name.startswith("licences/slurm/")
                and name != "licences/emulator/Zstandard-NOTICES.txt"):
            path = review / name.removeprefix("licences/")
            if name == "licences/emulator/manifest.json":
                continue  # Derived from the verified build manifest during assembly.
            check(not path.is_symlink() and digest(path) == expected, f"Unreviewed {name}")

    sources = json.loads((review / "sources.json").read_bytes())
    parts = set()
    descriptors = {}
    for source, records in sources.items():
        for record in records:
            name = "sources/" + Path(record["path"]).name
            check(pins["licences/" + name] == record["sha256"]
                  and (review / name).stat().st_size == record["size"], name)
            parts.add("licences/" + name)
            if name.endswith(".dsc"):
                check(source not in descriptors, f"Duplicate descriptor for {source}")
                descriptors[source] = record["path"]
    check(parts == {n for n in pins if n.startswith("licences/sources/")}
          and set(descriptors) == set(sources), "Incomplete source coverage")

    packages = {("kernel", lock["kernel"]["name"]): lock["kernel"]}
    for layer in lock["layers"]:
        for pkg in layer["packages"]:
            packages[layer["name"], pkg["name"]] = pkg
    with (review / "package-inventory.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            entries = [packages.pop((disk, row["Package"])) for disk in row["Disk"].split(" + ")]
            pkg = entries[0]
            check(all(p == pkg for p in entries), "Different package across disks")
            source = pkg["source"] + " " + pkg["source_version"]
            check(row["Version"] == pkg["version"] and row["Package SHA256"] == pkg["sha256"]
                  and row["Debian source"] == source
                  and row["Source descriptor"].endswith("/" + descriptors[source])
                  and pins["licences/" + row["Notice"]] == row["Notice SHA256"],
                  f"Incomplete coverage for {pkg['name']}")
    check(not packages, f"Missing notices for {list(packages)}")


def build(root, review, cache):
    pins = preflight(root)
    guest = root / "build/platform/guest"
    emulator = root / "build/platform/machine/v64"
    audit(review, json.loads((guest / "packages.amd64.lock.json").read_bytes()), pins)
    work = root / "work"
    work.mkdir()
    if cache:
        shutil.copytree(cache, work / "cache")
    subprocess.run([sys.executable, guest / "build.py", "--build-dir", work,
                    *(["--offline"] if cache else [])], check=True)
    # preflight copied the verified historical files into disposable storage.
    # Use a patched build tool without changing the original archive recipe,
    # its expected output bytes or any of the six emulator patches.
    manifest = emulator / "manifest.json"
    settings = json.loads(manifest.read_bytes())
    settings["toolchain"]["node"] = json.loads((bundle.HERE/"rc3/node.json").read_bytes())
    manifest.write_text(json.dumps(settings))
    v64 = root / "v64"
    subprocess.run(["bash", emulator / "build.sh", v64], check=True)
    subprocess.run(["node", emulator / "scripts/check.mjs", v64], check=True)
    args = argparse.Namespace(review=review, guest=work / "out-amd64", v64=v64)
    archive = root / "candidate.tar"
    bundle.pack(dict(bundle.inputs(args, pins)), pins, archive)
    return digest(archive)


def reproduce(review, cache):
    hashes = []
    for attempt in (1, 2):
        print(f"Private build {attempt}/2", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            hashes.append(build(Path(tmp), review, cache))
    check(hashes[0] == hashes[1], "Builds differ")
    check(hashes[0] == ARCHIVE, "Archive differs from reviewed candidate")
    print(f"Two verified builds matched SHA-256 {ARCHIVE}. Publication held.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--review", type=Path)
    parser.add_argument("--guest-cache", type=Path)
    args = parser.parse_args()
    if args.preflight:
        with tempfile.TemporaryDirectory() as tmp:
            preflight(Path(tmp))
        print("Build inputs checked. Full reproduction still required.")
    else:
        reproduce(args.review.resolve(), args.guest_cache)
