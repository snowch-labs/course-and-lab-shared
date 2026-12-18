#!/bin/bash
# SPDX-License-Identifier: MIT
# Unpack only exact, independently pinned build tools into a private prefix.
set -euo pipefail
umask 077
lock=$(realpath "$1")
prefix=$(realpath -m "$2")
mkdir "$prefix"
cd "$prefix"
echo "7d975b4c14f9d155e31c4f020446afd561ed7787455e3fe77fa00387a33f60fb  $lock" | sha256sum --strict -c -
while read -r digest path; do
    filename=${path##*/}
    if [[ $# == 3 ]]; then
        cp "$3/${filename%%_*}.deb" "$filename"
    else
        curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
          "https://deb.debian.org/debian/$path" -o "$filename"
    fi
    echo "$digest  $filename" | sha256sum --strict -c -
    dpkg-deb -x "$filename" .
done < "$lock"
ln -s /usr/lib/x86_64-linux-gnu/libelf.so.1 usr/lib/x86_64-linux-gnu/libelf.so.1
test -e usr/lib/x86_64-linux-gnu/libelf.so
