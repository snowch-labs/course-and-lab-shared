#!/usr/bin/env bash
# Private build and readback only. Inputs are outside the repository.
set -euo pipefail
umask 077
: "${BASE:?Path to extracted verified rc.1}"
: "${INDEX_DIR:?Path to six locked Debian index files}"
: "${CACHE:?Debian download cache}"
: "${OUT:?New absolute output directory}"
cd "$(dirname "$0")/../../.."
case "$OUT/" in "$PWD/"*) exit 1;; /*) ;; *) exit 1;; esac
mkdir "$OUT"
rc="$PWD/platform/distribution/rc2"
c="$PWD/platform/c-dev"
name=v64-c-dev-0.1.0-rc.2.tar
(cd platform/distribution && python3 source_check.py && python3 release.py --preflight)
(cd "$c" && python3 -m unittest discover && node --test ./*.test.*)
python3 "$c/audit_indices.py" "$INDEX_DIR"
for pass in 1 2; do
  dir="$OUT/$pass"
  mkdir "$dir"
  python3 "$c/layer.py" --runtime "$BASE" --cache "$CACHE" "$dir/c"
  python3 "$rc/assemble.py" "$BASE" "$dir/c" "$dir/$name"
  (cd "$dir" && sha256sum -c "$rc/SHA256SUMS")
done
cmp "$OUT/1/$name" "$OUT/2/$name"
python3 "$c/site_export.py" "$OUT/1/$name" "$(cut -d' ' -f1 "$rc/SHA256SUMS")" "$OUT/sites"
node "$c/static-integrity.cjs"
python3 "$rc/check_site.py" "$OUT/sites" --local "${LESSON_TAR:-}"
