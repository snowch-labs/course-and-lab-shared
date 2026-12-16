#!/bin/bash
# Rebuild only the Wasm core. Never modify the historical export.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
source_tar=$(realpath "$1")
fix=$(realpath "$2")
mkdir "$3"
cd "$3"
sha256sum -c - <<HASHES
598bba2e87ab53733704e8b672c33e20f8554c6f38c69767f4359f73cc756a83  $source_tar
90921df445d34a802175cb32e929ff93b3d5037ed25342abd55980e2e217622b  $fix
HASHES
tar xf "$source_tar"
for p in "$here"/../build/platform/machine/v64/patches/*.patch; do
    git apply "$p"
done
# Upstream file is part of the v64 single-file amalgamation.
patch --batch --forward --fuzz=0 lib/zstd/zstd.c < "$fix"
sha256sum -c - <<'HASHES'
7055266497633c9025b777c78eb7235af13922117480ed5c674677adc381c9d8  lib/zstd/LICENSE
4040983416ba52920d183745c8488aa88cda26fab83f60c37643315441209b9f  lib/zstd/zstd.c
HASHES
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$PWD=/v64"$'\x1f'"--remap-path-prefix=$HOME/.cargo=/cargo"
export SOURCE_DATE_EPOCH=1765584000 CARGO_NET_OFFLINE=true
make build/v86.wasm
echo 'b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35  build/v86.wasm' | sha256sum -c -
