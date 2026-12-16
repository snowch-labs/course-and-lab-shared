#!/bin/bash
# Inputs are a verified rc.2 intermediate, private historical checks, cache and new private directory.
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
here=$(dirname "$(realpath "$0")")
guest="$here/../../experiments/musl-boot/debian"
archive=$(realpath "$1")
history=$(realpath "$2")
cache=$(realpath -m "$3")
work=$(realpath -m "$4")
mkdir -m700 "$work"
mkdir -p "$cache"
cd "$here"
python3 -m unittest -v
python3 ../../profiles/stage.py "$archive" "$work/site"
musl=musl_1.2.3.orig.tar.gz
if [[ ! -e "$cache/$musl" ]]; then
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 \
      "https://deb.debian.org/debian/pool/main/m/musl/$musl" -o "$cache/$musl"
fi
bash "$guest/verify.sh" "$work/site" "$cache" "$cache" "$work/check"
python3 "$guest/../minimal/rejection.py" "$work/check/build1" "$work/site/boot.cpio"
for n in 1 2; do
    dest="$work/result$n"
    python3 assemble.py "$history/assets/complete-corresponding-source.tar" \
      "$work/check/disk$n" "$history/rust-src-1.97.0.tar.xz" "$dest"
    python3 gate.py "$dest"
    if [[ "$n" == 1 ]]; then
        cp "$dest/SHA256SUMS" "$work/first.sha256"
        rm -r -- "$dest"
    fi
done
cmp "$work/first.sha256" "$work/result2/SHA256SUMS"
python3 browser.py "$work/result2"
