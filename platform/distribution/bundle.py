"""Assemble or verify an offline review archive. This has no publication step."""
import argparse
import hashlib
from html import escape
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import re
import tarfile
import tempfile
from urllib.parse import quote, unquote

import firmware

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
def build_input(name):
    if name == "build/LICENSE":
        return REPO / "LICENSE"
    if name.startswith("build/platform/"):
        return HERE / name
    raise ValueError(f"Unknown build input {name}")


def pins():
    result = {}
    for line in (HERE / "review.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if (not re.fullmatch("[0-9a-f]{64}", digest) or name in result
                or name.startswith("/") or set(name.split("/")) & {"", ".", ".."}):
            raise ValueError(f"Invalid inventory entry: {line}")
        result[name] = digest
    return result


def checksums(expected):
    return "".join(f"{expected[k]}  {k}\n" for k in sorted(expected)).encode()


def verify(archive, expected):
    remaining = dict(expected)
    remaining["SHA256SUMS"] = hashlib.sha256(checksums(expected)).hexdigest()
    with tarfile.open(archive, "r:") as tar:
        for member in tar:
            if not member.isfile() or member.name not in remaining:
                raise ValueError(f"Unexpected or repeated archive member: {member.name}")
            with tar.extractfile(member) as stream:
                if member.name == "index.html":
                    page = stream.read()
                    targets = {k for k in expected if k.startswith(("licences/", "build/")) or k == "NOTICE.md"}
                    if links(page) != targets:
                        raise ValueError("Offline links do not cover the licence and build materials")
                    actual = hashlib.sha256(page).hexdigest()
                else:
                    actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != remaining.pop(member.name):
                raise ValueError(f"Unreviewed bytes: {member.name}")
    if remaining:
        raise ValueError(f"Missing archive members: {sorted(remaining)}")


def pack(files, expected, output):
    if set(files) != set(expected):
        raise ValueError("Candidate inventory differs from review")
    # Never expose a partial archive or replace a previous candidate.
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / "candidate.tar"
        with tarfile.open(candidate, "w", format=tarfile.GNU_FORMAT) as tar:
            for name, src in sorted({**files, "SHA256SUMS": checksums(expected)}.items()):
                info = tarfile.TarInfo(name)
                if isinstance(src, bytes):
                    stream = io.BytesIO(src)
                    info.size = len(src)
                else:
                    if src.is_symlink():
                        raise ValueError(f"Unexpected link: {src}")
                    if not src.is_file():
                        raise FileNotFoundError(src)
                    info.size = src.stat().st_size
                    stream = src.open("rb")
                with stream:
                    tar.addfile(info, stream)
        verify(candidate, expected)
        os.link(candidate, output)


def index(names):
    page = ['<!doctype html><html lang="en"><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            '<title>v64 licences and source</title>',
            '<style>body{font:1rem/1.6 system-ui;max-width:60rem;margin:auto;padding:1rem;'
            'overflow-wrap:anywhere}li{margin-block:.5rem}a{color:#07449b}</style>',
            '<h1>v64 licences and source</h1>',
            '<p>Private review only. Publication is on hold. Open NOTICE.md for build instructions. '
            'The package inventory maps each package to its copyright record and source descriptor. '
            'Use the files below offline, including all archives listed by each descriptor.</p>']
    for title, prefix in [
            ("Start here", ""), ("Slurm licence review", "licences/slurm/"),
            ("Emulator and firmware", "licences/emulator/"),
            ("Standard licence texts", "licences/common-licenses/"),
            ("Debian copyright records", "licences/notices/"),
            ("Matching Debian sources", "licences/sources/"), ("Build materials", "build/")]:
        page.append(f"<h2>{title}</h2><ul>")
        for name in sorted(names):
            if prefix:
                if not name.startswith(prefix):
                    continue
            elif name != "NOTICE.md" and not (name.startswith("licences/") and name.count("/") == 1):
                continue
            page.append(f'<li><a href="{quote(name)}">{escape(name.removeprefix(prefix))}</a></li>')
        page.append("</ul>")
    return ("\n".join(page) + "</html>\n").encode()


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.names = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs)["href"]
        name = unquote(href)
        if (quote(name) != href or ":" in name or name in self.names
                or set(name.split("/")) & {"", ".", ".."}):
            raise ValueError(f"Invalid offline link: {href}")
        self.names.add(name)


def links(page):
    parser = LocalLinks()
    parser.feed(page.decode())
    parser.close()
    return parser.names


def slurm_materials(review, expected):
    src = "sources/slurm-wlm_22.05.8.orig.tar.gz"
    data = firmware.checked(review / src, expected["licences/" + src], "Slurm source")
    notice = firmware.checked(review / "notices/slurmd", expected["licences/notices/slurmd"], "notice")
    paths = [path for group in notice.decode().split("\n\n")
             if group.startswith("Files:") and "License: None" in group
             for path in group.split("Copyright:")[0].split()[1:]]
    materials = {"paths.txt": ("\n".join(paths) + "\n").encode(), "review.md": HERE / "slurm-review.md"}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as source:
        root = "slurm-slurm-22-05-8-1/"
        for path in paths:
            if not source.getmember(root + path).isfile():
                raise ValueError(f"Unexpected Slurm source entry: {path}")
        for name in ("COPYING", "DISCLAIMER", "LICENSE.OpenSSL", "README.rst"):
            with source.extractfile(root + name) as stream:
                materials[name] = stream.read()
    return materials


def release_manifest(expected):
    original = firmware.checked(build_input("build/platform/machine/v64/manifest.json"),
                                expected["build/platform/machine/v64/manifest.json"], "v64 manifest")
    manifest = json.loads(original)
    for name, digest in firmware.ROMS.items():
        manifest["outputs"][name]["sha256"] = digest
        manifest["firmware"][name] = {
            "sha256": digest,
            "source": "SeaBIOS ea1b7a0733906b8425d948ae94fba63c32b1d425 built from supplied source by build/firmware.py"}
    manifest["outputs_note"] = "Distribution inventory. Firmware replaces both v64 prebuilt ROMs. See NOTICE.md."
    return (json.dumps(manifest, indent=2) + "\n").encode()


def inputs(args, expected):
    roms = firmware.build(args.review / "emulator/seabios")
    slurm = slurm_materials(args.review, expected)
    for name in expected:
        if name == "NOTICE.md":
            yield name, HERE / name
        elif name == "index.html":
            yield name, index(expected)
        elif name == "build/firmware.py":
            yield name, HERE / "firmware.py"
        elif name.startswith("licences/slurm/"):
            yield name, slurm[Path(name).name]
        elif name == "licences/emulator/manifest.json":
            yield name, release_manifest(expected)
        elif name.startswith("build/"):
            yield name, build_input(name)
        elif name == "licences/emulator/Zstandard-NOTICES.txt":
            source = (args.v64 / "v64/lib/zstd/zstd.c").read_bytes()
            blocks = dict.fromkeys(b for b in re.findall(rb"/\*.*?\*/", source, re.S) if b"Copyright" in b)
            yield name, b"\n\n".join(blocks) + b"\n"
        elif name.startswith("licences/"):
            yield name, args.review / name.removeprefix("licences/")
        elif name.startswith("runtime/guest/"):
            yield name, args.guest / Path(name).name
        elif name.startswith("runtime/v64/"):
            file = Path(name).name
            yield name, roms[file] if file in roms else args.v64 / "out" / file
        else:
            raise ValueError(f"Unknown input: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage = commands.add_parser("stage")
    for flag in ("review", "guest", "v64"):
        stage.add_argument("--" + flag, type=Path, required=True)
    stage.add_argument("archive", type=Path)
    commands.add_parser("verify").add_argument("archive", type=Path)
    args = parser.parse_args()
    expected = pins()
    if args.command == "stage":
        if args.archive.resolve().is_relative_to(REPO):
            parser.error("Keep the review archive outside Git")
        pack(dict(inputs(args, expected)), expected, args.archive)
    else:
        verify(args.archive, expected)
    print(f"Verified {len(expected)} pinned files. Publication remains on hold.")


if __name__ == "__main__":
    main()
