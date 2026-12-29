#!/bin/sh
# Rebuild Network Lab's committed manual set with this tool, from its own pages.json and
# packages.lock plus the fields in network-lab.json, and compare it with the committed set
# byte for byte (search.json: see below). Needs Docker and network access to the Debian archive.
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
files="pages licences source index.json NOTICE.md LICENCES.md"
# A set that this tool built has checksums.json too.
[ -f "$NL/manuals/checksums.json" ] && files="$files checksums.json"
for f in $files; do
  diff -r "$NL/manuals/$f" "$WORK/out/$f" >/dev/null || { echo "differs: $f"; diff -r "$NL/manuals/$f" "$WORK/out/$f" | head -20; status=1; }
done
# search.json: Network Lab's own build ended some excerpts in a scrap of the next anchor's tag
# ('... tunnels <h1 class="Sh"'), which the shared tool no longer does. Everything else in it must
# be the same, and each excerpt the same or the committed one without that scrap.
python3 - "$NL/manuals/search.json" "$WORK/out/search.json" <<'PY' || status=1
import json, re, sys
old, new = (json.load(open(f)) for f in sys.argv[1:3])
SCRAP = r"\s*</?[A-Za-z][^<>]*$"   # the start of a tag, left unclosed at the end
def bare(t):
    return re.sub(SCRAP, "", re.sub(r" …$", "", t))
problems, fixed = [], 0
if {k: v for k, v in old.items() if k != "pages"} != {k: v for k, v in new.items() if k != "pages"}:
    problems.append("search.json: its header differs")
if [p["id"] for p in old["pages"]] != [p["id"] for p in new["pages"]]:
    problems.append("search.json: the pages differ")
for po, pn in zip(old["pages"], new["pages"]):
    if {k: v for k, v in po.items() if k != "c"} != {k: v for k, v in pn.items() if k != "c"}:
        problems.append(f"search.json {po['id']}: differs outside the excerpts")
    chunks = dict(pn["c"])
    if [a for a, _ in pn["c"]] != [a for a, t in po["c"] if a in chunks]:
        problems.append(f"search.json {po['id']}: the excerpts' anchors differ")
    for aid, t in po["c"]:
        n = chunks.get(aid)
        if n == t:
            continue
        if n is None and bare(t).strip() == "" or n is not None and (
                bare(t) == bare(n) and not re.search(SCRAP, n)
                or t.endswith(" …") and n.startswith(bare(t)) and len(n) <= 122):
            fixed += 1
            continue
        problems.append(f"search.json {po['id']} #{aid}: {t!r} became {n!r}")
print("\n".join(problems[:20]))
print(f"network_lab_rebuild.sh: search.json: {fixed} excerpts lose a scrap of markup; nothing else differs"
      if not problems else f"differs: search.json ({len(problems)} problems)")
sys.exit(1 if problems else 0)
PY
[ $status = 0 ] && echo "network_lab_rebuild.sh: the rebuilt set is byte for byte the committed set, except the search excerpts' markup scraps ($(cd "$NL" && git rev-parse HEAD))"
exit $status
