#!/bin/bash
# Build and exercise the private experiment only. Requires an existing verified site.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
inputs=$(realpath "$1")
site=$(realpath "$2")
work=$(realpath -m "$3")
cd "$here"
sha256sum --strict -c recipe.sha256
mkdir -m700 "$work"
for n in 1 2; do
    bash build.sh "$inputs" "$work/$n" "$site/boot.cpio"
done
for file in init init.full init.map boot.cpio members.txt INIT-NOTICES.txt; do
    cmp "$work/1/$file" "$work/2/$file"
done
python3 -B rejection.py "$work/1" "$site/boot.cpio"
python3 -B run.py "$site" "$work/1/init"
python3 -B disks.py "$site" "$work/2/init"
