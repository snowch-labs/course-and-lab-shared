#!/bin/sh
# Build a course's offline manual set from the inputs pinned in its packages.lock.
#
#   build.sh <manuals dir>                 build into <manuals dir>/out, check, and copy the
#                                          committed parts into <manuals dir>
#   build.sh <manuals dir> --out <dir>     build into <dir> and check it; <manuals dir> is not changed
#   build.sh <manuals dir> --verify        build into a temporary folder and compare it, file by
#                                          file, with the committed set (for CI; checks Sphinx pages too)
#   UPDATE_LOCK=1 build.sh <manuals dir>   re-pin packages.lock first (Debian versions, and the
#                                          SHA-256 of files at the commits already pinned)
#
# A CA bundle at /root/.ccr/ca-bundle.crt (an HTTPS proxy's) is given to the container.
# Needs Docker. Runs everything inside a debian:bookworm container (see stage.sh), on the
# platform pages.json names (default linux/amd64). The image is pinned by digest (IMAGE_PIN);
# MANUALS_IMAGE overrides it.
set -eu
TOOL=$(cd "$(dirname "$0")" && pwd)
[ $# -ge 1 ] || { echo "usage: build.sh <manuals dir> [--out <dir>]" >&2; exit 2; }
COURSE=$(cd "$1" && pwd); shift
OUT=""; VERIFY=0
if [ "${1:-}" = --out ]; then OUT=${2:?--out needs a directory}; fi
if [ "${1:-}" = --verify ]; then VERIFY=1; OUT=$(mktemp -d); fi
WORK=${OUT:-$COURSE/out}
mkdir -p "$WORK"; WORK=$(cd "$WORK" && pwd)
# The containers, and --verify's temporary folder, are removed however the build ends.
NAME=manuals-fetch-$$; IMAGE=manuals-render-$$
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; docker rmi "$IMAGE" >/dev/null 2>&1 || true
      if [ "$VERIFY" = 1 ]; then rm -rf "$WORK"; fi' EXIT
PLATFORM=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("platform", "linux/amd64"))' "$COURSE/pages.json")
RO=":ro"; [ "${UPDATE_LOCK:-0}" = 1 ] && RO=""
# debian:bookworm, pinned by the digest of its multi-platform index (2026-12-18 build). Change
# it on purpose, and rebuild Network Lab's set to see that it is unchanged.
IMAGE_PIN=debian:bookworm@sha256:b67460dbc208490b4a9bc304fbf64bdbba683ac535343686e2fe5639eeffd9e6
docker info >/dev/null 2>&1 || { echo "build.sh: Docker is not running" >&2; exit 1; }
# Two containers: the first fetches the pinned inputs, with the network; the second, made from
# the first, renders with no network at all (--network none), so no page can take text or links
# from anything fetched at build time (such as a Sphinx inventory).
case "$TOOL$COURSE$WORK" in *" "*) echo "build.sh: a path with a space is not supported" >&2; exit 2;; esac
MOUNTS="-v $TOOL:/t:ro -v $COURSE:/m$RO -v $WORK:/o"
docker run --name "$NAME" --platform "$PLATFORM" --network host \
  -e HTTPS_PROXY="${HTTPS_PROXY:-}" -e https_proxy="${HTTPS_PROXY:-}" -e http_proxy="${HTTPS_PROXY:-}" \
  -e UPDATE_LOCK="${UPDATE_LOCK:-0}" \
  $( [ -f /root/.ccr/ca-bundle.crt ] && echo "-v /root/.ccr/ca-bundle.crt:/etc/manuals-ca.crt:ro" ) \
  $MOUNTS "${MANUALS_IMAGE:-$IMAGE_PIN}" sh /t/stage.sh fetch
docker commit "$NAME" "$IMAGE" >/dev/null
docker rm "$NAME" >/dev/null
docker run --rm --platform "$PLATFORM" --network none \
  -e UPDATE_LOCK="${UPDATE_LOCK:-0}" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
  $MOUNTS "$IMAGE" sh /t/stage.sh render
python3 "$TOOL/check.py" "$WORK" --course "$COURSE"
if [ "$VERIFY" = 1 ]; then
  for f in pages licences source index.json search.json NOTICE.md LICENCES.md checksums.json; do
    diff -r "$WORK/$f" "$COURSE/$f" >/dev/null || { echo "build.sh --verify: $f differs from the committed set" >&2; exit 1; }
  done
  echo "build.sh --verify: the rebuilt set is the committed set"
  exit 0
fi
[ -n "$OUT" ] && exit 0
# The committed copy: pages, index, search data, licences, the original sources and checksums.json.
for d in pages licences source; do rm -rf "$COURSE/$d"; cp -r "$WORK/$d" "$COURSE/$d"; done
cp "$WORK/NOTICE.md" "$WORK/LICENCES.md" "$WORK/index.json" "$WORK/search.json" "$WORK/checksums.json" "$COURSE/"
python3 "$TOOL/check.py" "$COURSE"
du -sh "$COURSE/pages" "$COURSE/licences" "$COURSE/source"
