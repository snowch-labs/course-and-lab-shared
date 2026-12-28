#!/bin/sh
# Rebuild Network Lab's committed manual set with this tool, from its own pages.json and
# packages.lock plus the fields in network-lab.json, and compare it with the committed set
# byte for byte. Needs Docker and network access to the Debian archive.
#
#   tests/network_lab_rebuild.sh <network-lab checkout> [<work dir, kept for its download cache>]
set -eu
TOOL=$(cd "$(dirname "$0")/.." && pwd)
NL=$(cd "${1:?usage: network_lab_rebuild.sh <network-lab checkout> [<work dir>]}" && pwd)
WORK=${2:-$(mktemp -d)}
mkdir -p "$WORK/course" "$WORK/out"
cp "$NL/manuals/pages.json" "$NL/manuals/packages.lock" "$WORK/course/"
python3 - "$TOOL/tests/network-lab.json" "$WORK/course/pages.json" "$NL/manuals" <<'PY'
import json, os, sys
add = json.load(open(sys.argv[1]))["add"]
path = sys.argv[2]
cfg = json.load(open(path))
for key, value in add.items():
    if key == "kernel":
        cfg["kernel"].update(value)
    else:
        cfg[key] = value
# The guest's package list, from the checkout (its path is relative to manuals/).
cfg["guest_packages"] = os.path.normpath(os.path.join(sys.argv[3], cfg["guest_packages"]))
json.dump(cfg, open(path, "w"), indent=1, ensure_ascii=False)
PY
"$TOOL/build.sh" "$WORK/course" --out "$WORK/out"
status=0
for f in pages licences source index.json search.json NOTICE.md LICENCES.md; do
  diff -r "$NL/manuals/$f" "$WORK/out/$f" >/dev/null || { echo "differs: $f"; diff -r "$NL/manuals/$f" "$WORK/out/$f" | head -20; status=1; }
done
[ $status = 0 ] && echo "network_lab_rebuild.sh: the rebuilt set is byte for byte the committed set ($(cd "$NL" && git rev-parse HEAD))"
exit $status
