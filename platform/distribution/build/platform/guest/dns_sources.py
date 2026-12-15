"""Collect DNS notices and corresponding Debian sources outside the repository."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tarfile

from build import Fetcher, HERE, REPO, package_urls, read_deb


def collect(build, offline):
    dest = build / "dns-sources"
    if dest.is_relative_to(REPO) or build.is_relative_to(REPO):
        raise SystemExit("Keep packages and sources outside the repository")
    lock = json.loads((HERE / "packages.amd64.lock.json").read_text())
    pins = json.loads((HERE / "dns-sources.json").read_text())
    fetcher = Fetcher(build / "cache", offline)
    packages = {layer["name"]: layer["packages"] for layer in lock["layers"]}
    sources = dest / "source"
    notices = dest / "notices"
    sources.mkdir(parents=True, exist_ok=True)
    notices.mkdir(exist_ok=True)

    def fetch(item):
        return fetcher.get(package_urls(lock, item), item["sha256"])

    # Debian copyright notices refer to these standard texts by filename.
    common = fetch({"suite": "bookworm", "path": "pool/main/b/base-files/base-files_12.4+deb12u15_amd64.deb",
                    "sha256": "3eb1ea6d85488f488cc2a163b98ad640ef88cee4c79287cf14e361aaf6206f47"})
    for path, kind, _, data in read_deb(common):
        if path.startswith("usr/share/common-licenses/") and kind == "f":
            (notices / Path(path).name).write_bytes(data)
        elif path.startswith("usr/share/common-licenses/") and kind == "l":
            # Debian's unversioned GPL, LGPL and GFDL aliases.
            shutil.copyfile(notices / Path(data).name, notices / Path(path).name)
    seen = set()
    for pkg in packages["dns"]:
        name = pkg["name"]
        version = pkg["source_version"].split(":")[-1]
        dsc = f"{pkg['source']}_{version}.dsc"
        pool = Path(pkg["path"]).parent

        def copy(filename, digest):
            if Path(filename).name != filename:
                raise SystemExit(f"Unexpected source filename {filename}")
            item = dict(pkg, path=str(pool / filename), sha256=digest)
            shutil.copyfile(fetch(item), sources / filename)

        if dsc not in seen:
            if dsc not in pins:
                raise SystemExit(f"Review source and licence changes for {dsc}")
            copy(dsc, pins[dsc])
            lines = (sources / dsc).read_text().split("\nChecksums-Sha256:\n")[1].splitlines()
            if not lines[0].startswith(" "):
                raise SystemExit(f"No source hashes in {dsc}")
            for line in lines:
                if not line.startswith(" "):
                    break
                digest, _, filename = line.split()
                copy(filename, digest)
            seen.add(dsc)

        # libpython's doc link points to an omitted stdlib package. Use
        # the notice in the exact Debian source. libstdc++ points to base.
        if name == "libpython3.11":
            with tarfile.open(sources / dsc.replace(".dsc", ".debian.tar.xz")) as archive:
                notice = archive.extractfile("debian/copyright").read()
        else:
            owner = pkg
            if name == "libstdc++6":
                owner = next(p for p in packages["base"] if p["name"] == "gcc-12-base"
                             and p["source_version"] == pkg["source_version"])
            notice = next(data for path, kind, _, data in read_deb(fetch(owner))
                          if path == f"usr/share/doc/{owner['name']}/copyright" and kind == "f")
        if not notice:
            raise SystemExit(f"Missing copyright notice for {name}")
        (notices / f"{name}.copyright").write_bytes(notice)
    if seen != pins.keys():
        raise SystemExit("Review obsolete DNS source pins")
    print(f"{len(seen)} source sets and {len(packages['dns'])} package notices in {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--build-dir", type=Path, default=os.environ.get("PLATFORM_GUEST_BUILD",
                        REPO.parent / "platform-build" / "guest"))
    args = parser.parse_args()
    collect(args.build_dir.resolve(), args.offline)
