"""Intersect generated CFILES with earlier kernel review leads."""
import hashlib
import json
from pathlib import Path
import re
import sys

from configure import build

REVIEW = "747c2a60a56e3e010d5d006418a321a7e3089b81077db8d5bb55fde96f829762"


CFILES = {
    "generic": "51cf1da3b18208527893ce22550c8b2db416dbefa12add0d5f2b6cefce8de2c9",
    "trim": "5959d89b00898b774b1c6e0a063ba0a14117fd0e4c7a8018ed1e5a1849f05a67",
    "noamd": "6645b3456f2557674ddbccad59b125e9a9f4db9e874e47116e4b5a1f4458fcdb",
    "core": "18deb525a444ff1999ea9ef548aeb48c2e871cafbde8c866845904247acf4e79",
    "nodrm": "c3177fa468a0bd902daede34eac877b8acacaa4b1aad3a3e5e507dfa5f47b624",
    "serial": "6f850cdb25e3a2dc4ec56cc52bde0ae3ceea1928e5a95f6f6f19b42a1a3b5465",
}


def verified_paths(make, name):
    rows = re.findall("^CFILES=(.*)$", make, re.M)
    if len(rows) != 1:
        raise ValueError("Expected one CFILES list")
    paths = rows[0].split()
    canonical = ("\n".join(sorted(paths)) + "\n").encode()
    if hashlib.sha256(canonical).hexdigest() != CFILES[name]:
        raise ValueError("CFILES inventory drift")
    return {p.replace("$S/", "sys/").replace("${MACHINE_ARCH}", "amd64") for p in paths}


def compare(review, output):
    build.check(review, REVIEW)
    leads = json.loads(review.read_bytes())["candidates"]
    for name in ("generic", "trim", "noamd", "core", "nodrm", "serial"):
        make = (output / name / "Makefile").read_text().replace("\\\n", " ")
        files = verified_paths(make, name)
        hits = files & leads.keys()
        print(name, len(files), len(hits), sum(leads[p]["advertising"] for p in hits))


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
