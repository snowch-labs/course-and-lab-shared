#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Reuse the reviewed rc.3 Rust inputs and C objects in new private directories.
set -euo pipefail
umask 077
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
export SOURCE_DATE_EPOCH=1765584000 CARGO_NET_OFFLINE=true
parts=(.cargo src/rust tools/rust-lld-wrapper Cargo.toml Cargo.lock build/jit-defaults
       build/softfloat.o build/zstddeclib.o LICENSE LICENSE.MIT)
for trial in stock a b; do
    mkdir "$out/$trial"
    cd "$src"
    cp -R --parents "${parts[@]}" "$out/$trial/"
    cd "$out/$trial"
    if [[ -n $(find . ! -type f ! -type d -print -quit) ]]; then exit 1; fi
    find "${parts[@]}" -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum >inputs
    echo '477ff814709089b314070e4e396465f6a7cebeeb21ef61f225dcac34cdc418da  inputs' | sha256sum -c -
    if [[ "$trial" != stock ]]; then python3 "$here/threshold.py" "$PWD"; fi
    export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$PWD=/v64"$'\x1f'"--remap-path-prefix=$HOME/.cargo=/cargo"
    cargo rustc --locked --offline --release --target wasm32-unknown-unknown -- \
        -C linker=tools/rust-lld-wrapper -C link-args="--import-table --global-base=4096 " \
        -C link-args=build/softfloat.o -C link-args=build/zstddeclib.o \
        --verbose -C target-feature=+bulk-memory -C target-feature=+multivalue -C target-feature=+simd128
    cp build/wasm32-unknown-unknown/release/v86.wasm "$out/$trial.wasm"
    if [[ "$trial" == stock ]]; then
        echo 'b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35  ../stock.wasm' | sha256sum -c -
    fi
done
cd "$out"
cmp a.wasm b.wasm
sha256sum *.wasm
echo 'd4596b03d4954ceca7a0dfaf537058305031b554b9ec128b6161db7a9375ed25  a.wasm' | sha256sum -c -
