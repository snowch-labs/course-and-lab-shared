#!/usr/bin/env python3
"""Resolve packages.amd64.in.json against the Debian archive and write packages.amd64.lock.json.

Run this only to change or update the pinned package set. The build (build.py)
reads the lock file and never consults the package indices.

Usage: python3 resolve.py [--snapshot 20261213T000000Z]

For each layer, the closure of Depends and Pre-Depends of its root packages is
computed, minus the packages in `exclude` and minus packages already in an
shared boot or base layer. For alternatives (a | b) the first available, non-excluded
choice is taken. Version constraints are not checked: a Debian stable suite
and its security and updates suites are consistent by construction. The newest
version across the configured sources wins.
"""

import argparse
import hashlib
import json
import lzma
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


# Debian version comparison (Debian Policy 5.6.12).
def _order(c):
    if c == "~":
        return -1
    if c.isdigit():
        return 0
    if c.isalpha():
        return ord(c)
    return ord(c) + 256


def _compare_part(a, b):
    while a or b:
        na = re.match(r"^[^0-9]*", a).group(0)
        nb = re.match(r"^[^0-9]*", b).group(0)
        a, b = a[len(na):], b[len(nb):]
        for i in range(max(len(na), len(nb))):
            ca = _order(na[i]) if i < len(na) else 0
            cb = _order(nb[i]) if i < len(nb) else 0
            if ca != cb:
                return ca - cb
        da = re.match(r"^[0-9]*", a).group(0)
        db = re.match(r"^[0-9]*", b).group(0)
        a, b = a[len(da):], b[len(db):]
        if int(da or 0) != int(db or 0):
            return int(da or 0) - int(db or 0)
    return 0


def compare_versions(a, b):
    def split(v):
        epoch, _, rest = v.rpartition(":") if ":" in v else ("0", "", v)
        upstream, _, revision = rest.rpartition("-") if "-" in rest else (rest, "", "0")
        return int(epoch or 0), upstream, revision
    ea, ua, ra = split(a)
    eb, ub, rb = split(b)
    if ea != eb:
        return ea - eb
    return _compare_part(ua, ub) or _compare_part(ra, rb)


def parse_packages(text, source):
    for block in text.split("\n\n"):
        fields, key = {}, None
        for line in block.splitlines():
            if line.startswith((" ", "\t")) and key:
                fields[key] += "\n" + line.strip()
            elif ":" in line:
                key, _, value = line.partition(":")
                fields[key] = value.strip()
        if "Package" in fields:
            fields["_source"] = source
            yield fields


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def dependencies(fields):
    result = []
    for key in ("Pre-Depends", "Depends"):
        for group in filter(None, (g.strip() for g in fields.get(key, "").split(","))):
            result.append([re.split(r"[\s(:]", alt.strip(), maxsplit=1)[0] for alt in group.split("|")])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", help="snapshot.debian.org timestamp to record (default: now, UTC)")
    parser.add_argument("--input", default=str(HERE / "packages.amd64.in.json"))
    parser.add_argument("--output", default=str(HERE / "packages.amd64.lock.json"))
    args = parser.parse_args()
    spec = json.loads(Path(args.input).read_text())
    arch = spec["architecture"]
    if arch != "amd64" or spec.get("assets"):
        raise SystemExit("v64 requires amd64 and external firmware")
    snapshot = args.snapshot or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    available = {}   # name -> fields (newest)
    provides = {}    # virtual -> [names]
    for source in spec["sources"]:
        url = f"{source['mirror']}/dists/{source['suite']}/{source['component']}/binary-{arch}/Packages.xz"
        print(f"index {url}", file=sys.stderr)
        for fields in parse_packages(lzma.decompress(fetch(url)).decode(), source):
            name = fields["Package"]
            current = available.get(name)
            if current is None or compare_versions(fields["Version"], current["Version"]) > 0:
                available[name] = fields
            for virtual in filter(None, (p.strip() for p in fields.get("Provides", "").split(","))):
                provides.setdefault(re.split(r"[\s(]", virtual, maxsplit=1)[0], set()).add(name)

    excluded = set(spec["exclude"]["packages"])
    chosen = {}      # name -> layer

    def pick(alternatives):
        for name in alternatives:
            if name in excluded:
                return None
            if name in chosen:
                return name
            if name in available:
                return name
            for provider in sorted(provides.get(name, ())):
                if provider not in excluded:
                    return provider
        raise SystemExit(f"unsatisfiable dependency: {' | '.join(alternatives)}")

    layers = []
    for layer in spec["layers"]:
        # hdb can carry only one optional layer. Never depend on a sibling.
        chosen = {n: owner for n, owner in chosen.items() if owner in ("boot", "base")}
        members = []
        queue = list(layer["roots"])
        while queue:
            name = pick([queue.pop(0)])
            if name is None or name in chosen:
                continue
            chosen[name] = layer["name"]
            members.append(name)
            for group in dependencies(available[name]):
                target = pick(group)
                if target and target not in chosen:
                    queue.append(target)
        layers.append((layer, sorted(members)))

    def entry(name):
        fields = available[name]
        source = fields["_source"]
        src = fields.get("Source", name)
        src_name, _, src_version = src.partition(" ")
        return {
            "name": name,
            "version": fields["Version"],
            "source": src_name,
            "source_version": src_version.strip("()") or fields["Version"],
            "suite": source["suite"],
            "path": fields["Filename"],
            "size": int(fields["Size"]),
            "installed_kib": int(fields.get("Installed-Size", 0)),
            "sha256": fields["SHA256"],
        }

    kernel = entry(spec["kernel"])
    lock = {
        "comment": "Generated by resolve.py from packages.amd64.in.json. Do not edit by hand.",
        "resolved": snapshot,
        "architecture": arch,
        "mirrors": {s["suite"]: s["mirror"] for s in spec["sources"]},
        "snapshots": {s["suite"]: f"{s['snapshot']}/{snapshot}" for s in spec["sources"]},
        "kernel": kernel,
        "distribution": spec["distribution"],
        "assets": spec["assets"],
        "modules": spec["modules"],
        "boot_modules": spec["boot_modules"],
        "layers": [
            {"name": layer["name"], "description": layer["description"], "packages": [entry(n) for n in members],
             **({"links": layer["links"]} if "links" in layer else {})}
            for layer, members in layers
        ],
    }
    Path(args.output).write_text(json.dumps(lock, indent=2) + "\n")
    for layer, members in layers:
        size = sum(available[n].get("Installed-Size", "0").isdigit() and int(available[n]["Installed-Size"]) for n in members)
        print(f"{layer['name']}: {len(members)} packages, {size} KiB installed (Debian metadata)", file=sys.stderr)


if __name__ == "__main__":
    main()
