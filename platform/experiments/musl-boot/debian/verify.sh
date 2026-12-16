#!/bin/bash
# Usage: bash verify.sh SITE DEBIAN_CACHE MUSL_INPUTS NEW_WORK_DIR
set -euo pipefail
site=$(realpath "$1")
cache=$(realpath "$2")
musl=$(realpath "$3")
work=$(realpath -m "$4")
cd "$(dirname "$(realpath "$0")")"
mkdir -m700 "$work"
mkdir -p "$cache"
sha256sum --strict -c recipe.sha256
(cd ../minimal; sha256sum --strict -c recipe.sha256)
for n in 1 2; do
    build="$work/build$n"
    disk="$work/disk$n"
    bash ../minimal/build.sh "$musl" "$build" "$site/boot.cpio"
    bash link.sh "$build"
    python3 -B guest.py "$site" "$build" "$cache" "$disk"
    python3 -B verify_guest.py "$disk" "$cache" "$build" "$musl/musl_1.2.3.orig.tar.gz"
done
for f in supervisor supervisor.full supervisor.map supervisor.o boot.cpio; do
    cmp "$work/build1/$f" "$work/build2/$f"
done
for f in modified new-sources.tar packages.json; do
    cmp "$work/disk1/$f" "$work/disk2/$f"
done
diff -qr "$work/disk1/web" "$work/disk2/web"
python3 -B rejection.py "$work/disk1" "$cache"
python3 -B exercise.py "$work/disk1" "$cache" "$work/build1"
