#!/usr/bin/env bash
# Run from a clean checkout at the audited revision. No release credentials.
set -euo pipefail
umask 077
rc="$PWD/platform/distribution/rc2"
root=$(pwd)
: "${REVIEW:?Set REVIEW to the absolute path of the licence inputs}"
: "${GUEST_CACHE:?Set GUEST_CACHE to the absolute Debian runtime cache path}"
: "${C_CACHE:?Set C_CACHE to the absolute C cache path}"
: "${INDEX_DIR:?Set INDEX_DIR to the signed metadata directory}"
: "${OUT:?Set OUT to a new absolute private output path outside the checkout}"
# Pin the reviewed source trees even after squash merging the workflow.
test "$(git rev-parse HEAD:platform/c-dev)" = a4030eb5c2aef802ad477fac358a06c67fce0ef3
test "$(git rev-parse HEAD:platform/distribution/build)" = 1bb07e9eb75551943e0ab541385624c463c36642
test -z "$(git status --porcelain)"
case "$OUT/" in "$root/"*) exit 1;; /*) ;; *) exit 1;; esac
mkdir "$OUT"
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
(cd platform/distribution && python3 -m unittest discover && python3 -m unittest discover -s ci && python3 source_check.py && python3 release.py --preflight)
(cd platform/c-dev && python3 -m unittest discover && node --test ./*.test.* && python3 audit_indices.py "$INDEX_DIR")
name=v64-c-dev-0.1.0-rc.2.tar
for run in 1 2; do
  dir="$work/$run"
  mkdir "$dir"
  python3 - "$dir" "$REVIEW" "$GUEST_CACHE" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'platform/distribution')
import release
digest = release.build(*map(Path,sys.argv[1:]))
release.check(digest == release.ARCHIVE, 'Original archive mismatch')
PY
  mkdir "$dir/base"
  tar -xf "$dir/candidate.tar" -C "$dir/base"
  python3 platform/c-dev/layer.py --runtime "$dir/base" --cache "$C_CACHE" --offline "$dir/c"
  python3 "$rc/assemble.py" "$dir/base" "$dir/c" "$dir/$name"
  (cd "$dir" && sha256sum -c "$rc/SHA256SUMS")
  mv "$dir/$name" "$work/$run.tar"
  rm -rf -- "$dir"
done
cmp "$work/1.tar" "$work/2.tar"
mkdir "$work/combined"
tar -xf "$work/1.tar" -C "$work/combined"
(cd "$work/combined" && sha256sum --quiet -c SHA256SUMS)
cp -al "$work/combined/licences/c-dev" "$work/layer"
ln "$work/combined/runtime/guest/c-dev.sqfs" "$work/layer/c-dev.sqfs"
node platform/c-dev/smoke.cjs "$work/combined" "$work/layer"
# Loopback only. No private course inputs or network interception.
python3 platform/c-dev/site_export.py "$work/1.tar" "$(cut -d' ' -f1 "$rc/SHA256SUMS")" "$work/sites"
node platform/c-dev/static-integrity.cjs
python3 -u "$rc/check_site.py" "$work/sites" --local
mv "$work/1.tar" "$OUT/$name"
cp "$rc/SHA256SUMS" "$OUT/"
(cd "$OUT" && sha256sum -c SHA256SUMS)
