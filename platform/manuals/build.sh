#!/bin/sh
# Build a course's offline manual set from the inputs pinned in its packages.lock.
#
#   build.sh <manuals dir>                 build into <manuals dir>/out, check, and copy the
#                                          committed parts into <manuals dir>
#   build.sh <manuals dir> --out <dir>     build into <dir> and check it; <manuals dir> is not changed
#   UPDATE_LOCK=1 build.sh <manuals dir>   re-pin packages.lock first (Debian versions, and the
#                                          SHA-256 of files at the commits already pinned)
#
# A CA bundle at /root/.ccr/ca-bundle.crt (an HTTPS proxy's) is given to the container.
# Needs Docker. Runs everything inside a debian:bookworm container (see stage.sh), on the
# platform pages.json names (default linux/amd64). MANUALS_IMAGE overrides the image.
set -eu
TOOL=$(cd "$(dirname "$0")" && pwd)
[ $# -ge 1 ] || { echo "usage: build.sh <manuals dir> [--out <dir>]" >&2; exit 2; }
COURSE=$(cd "$1" && pwd); shift
OUT=""
if [ "${1:-}" = --out ]; then OUT=${2:?--out needs a directory}; fi
WORK=${OUT:-$COURSE/out}
mkdir -p "$WORK"; WORK=$(cd "$WORK" && pwd)
PLATFORM=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("platform", "linux/amd64"))' "$COURSE/pages.json")
RO=":ro"; [ "${UPDATE_LOCK:-0}" = 1 ] && RO=""
docker info >/dev/null 2>&1 || { echo "build.sh: Docker is not running" >&2; exit 1; }
docker run --rm --platform "$PLATFORM" --network host \
  -e HTTPS_PROXY="${HTTPS_PROXY:-}" -e https_proxy="${HTTPS_PROXY:-}" -e http_proxy="${HTTPS_PROXY:-}" \
  -e UPDATE_LOCK="${UPDATE_LOCK:-0}" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
  $( [ -f /root/.ccr/ca-bundle.crt ] && echo "-v /root/.ccr/ca-bundle.crt:/etc/manuals-ca.crt:ro" ) \
  -v "$TOOL":/t:ro -v "$COURSE":/m$RO -v "$WORK":/o "${MANUALS_IMAGE:-debian:bookworm}" sh /t/stage.sh
python3 "$TOOL/check.py" "$WORK" --course "$COURSE"
[ -n "$OUT" ] && exit 0
# The committed copy: pages, index, search data, licences and the original sources.
for d in pages licences source; do rm -rf "$COURSE/$d"; cp -r "$WORK/$d" "$COURSE/$d"; done
cp "$WORK/NOTICE.md" "$WORK/LICENCES.md" "$WORK/index.json" "$WORK/search.json" "$COURSE/"
python3 "$TOOL/check.py" "$COURSE"
du -sh "$COURSE/pages" "$COURSE/licences" "$COURSE/source"
